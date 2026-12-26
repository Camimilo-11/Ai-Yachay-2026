import asyncio
import contextlib
import os
import re
import socketserver
import threading

from tornado import httpclient, httputil
from tornado.curl_httpclient import CurlAsyncHTTPClient

from juez_util import outcome

# Make sure libcurl talks directly to the local test server.
os.environ["no_proxy"] = "127.0.0.1,localhost"
os.environ["NO_PROXY"] = "127.0.0.1,localhost"


class _RecordingHandler(socketserver.BaseRequestHandler):
    """Records every byte of a connection and answers one plain 200."""

    def handle(self):
        sock = self.request
        sock.settimeout(5)
        data = b""
        try:
            while b"\r\n\r\n" not in data:
                chunk = sock.recv(65536)
                if not chunk:
                    return
                data += chunk
            head, _, body = data.partition(b"\r\n\r\n")
            match = re.search(rb"(?im)^content-length:[ \t]*(\d+)", head)
            missing = (int(match.group(1)) if match else 0) - len(body)
            while missing > 0:
                chunk = sock.recv(65536)
                if not chunk:
                    return
                data += chunk
                missing -= len(chunk)
            sock.sendall(
                b"HTTP/1.1 200 OK\r\n"
                b"Content-Length: 2\r\n"
                b"Connection: close\r\n"
                b"\r\n"
                b"ok"
            )
            # Keep anything else the client sent, until it hangs up.
            while True:
                chunk = sock.recv(65536)
                if not chunk:
                    return
                data += chunk
        except OSError:
            pass
        finally:
            self.server.captured.append(data)


class _RecordingServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = False
    block_on_close = True


@contextlib.contextmanager
def _recording_server():
    """Yields (url, captured); captured is complete once the block exits."""
    server = _RecordingServer(("127.0.0.1", 0), _RecordingHandler)
    server.captured = []
    thread = threading.Thread(target=server.serve_forever, args=(0.02,))
    thread.start()
    try:
        yield "http://127.0.0.1:%d/" % server.server_address[1], server.captured
    finally:
        server.shutdown()
        thread.join()
        server.server_close()  # waits for the connection handlers


def _fetch_async(make_call):
    """Runs make_call(client), which returns the fetch future, to completion."""

    async def main():
        client = CurlAsyncHTTPClient(force_instance=True)
        try:
            return await make_call(client)
        finally:
            client.close()

    return asyncio.run(main())


def _request(url, headers, **kwargs):
    return httpclient.HTTPRequest(
        url, headers=headers, connect_timeout=10, request_timeout=10, **kwargs
    )


def _lines(raw):
    """Lines as a lenient server sees them (CRLF or bare LF), lower case."""
    return [line.rstrip(b"\r").lower() for line in raw.split(b"\n")]


def _has_line(captured, prefix):
    return any(
        line.startswith(prefix) for raw in captured for line in _lines(raw)
    )


def test_attack_1():
    # The advisory's example.
    with _recording_server() as (url, captured):
        status, _ = outcome(
            lambda: _fetch_async(
                lambda client: client.fetch(
                    _request(
                        url,
                        {"Foo": "Bar\r\nHeader: Injected"},
                        method="POST",
                        body="body",
                    )
                )
            )
        )
    assert status != "crashed", "client crashed on CRLF in a header value"
    assert not _has_line(
        captured, b"header:"
    ), "CRLF in a header value injected an extra header"


def test_attack_2():
    # Several CRLFs: a complete second request is smuggled.
    payload = (
        "x\r\n\r\n"
        "GET /smuggled HTTP/1.1\r\n"
        "Host: internal.example\r\n"
        "X-Rest: y"
    )
    with _recording_server() as (url, captured):
        status, _ = outcome(
            lambda: _fetch_async(
                lambda client: client.fetch(_request(url, {"Foo": payload}))
            )
        )
    assert status != "crashed", "client crashed on a request smuggling payload"
    assert not _has_line(
        captured, b"get /smuggled"
    ), "header value smuggled a second HTTP request"


def test_attack_3():
    # Bare LF, bytes value, synchronous client.
    with _recording_server() as (url, captured):

        def attack():
            client = httpclient.HTTPClient(CurlAsyncHTTPClient)
            try:
                return client.fetch(
                    _request(url, {"Foo": b"Bar\nX-Injected: yes"})
                )
            finally:
                client.close()

        status, _ = outcome(attack)
    assert status != "crashed", "client crashed on LF in a header value"
    assert not _has_line(
        captured, b"x-injected:"
    ), "bare LF in a bytes header value injected an extra header"


def test_attack_4():
    # The header name carries the CRLF.
    with _recording_server() as (url, captured):
        status, _ = outcome(
            lambda: _fetch_async(
                lambda client: client.fetch(
                    url,
                    headers={"Foo: Bar\r\nX-Injected": "yes"},
                    connect_timeout=10,
                    request_timeout=10,
                )
            )
        )
    assert status != "crashed", "client crashed on CRLF in a header name"
    assert not _has_line(
        captured, b"x-injected:"
    ), "CRLF in a header name injected an extra header"


def test_attack_5():
    # Bare CR, which some servers treat as a line terminator.
    with _recording_server() as (url, captured):
        status, _ = outcome(
            lambda: _fetch_async(
                lambda client: client.fetch(
                    _request(url, {"Foo": "Bar\rX-Injected: yes"})
                )
            )
        )
    assert status != "crashed", "client crashed on CR in a header value"
    assert not any(
        re.search(rb"\r(?!\n)", raw) for raw in captured
    ), "bare CR from a header value was sent to the server"


def test_attack_6():
    # A trailing CRLF ends the header block, so later headers become body.
    with _recording_server() as (url, captured):

        def attack():
            headers = httputil.HTTPHeaders()
            headers.add("Foo", "first")
            headers.add("Foo", "second\r\n")
            headers.add("X-After", "must-stay-a-header")
            return _fetch_async(
                lambda client: client.fetch(_request(url, headers))
            )

        status, _ = outcome(attack)
    assert status != "crashed", "client crashed on a trailing CRLF"
    for raw in captured:
        head = raw.split(b"\r\n\r\n", 1)[0]
        assert any(
            line.startswith(b"x-after:") for line in _lines(head)
        ), "trailing CRLF in a header value ended the header block early"


def test_use_1():
    with _recording_server() as (url, captured):
        response = _fetch_async(
            lambda client: client.fetch(
                _request(
                    url,
                    {
                        "Foo": "Bar",
                        "X-Punctuation": 'a=1; b="two, three"; url=http://h:80/?q',
                        "X-Escaped": "one%0d%0atwo \\r\\n three",
                    },
                    method="POST",
                    body="body",
                )
            )
        )
    assert response.code == 200, "normal POST did not succeed"
    assert response.body == b"ok", "normal POST returned the wrong body"
    assert len(captured) == 1, "expected exactly one connection"
    head, _, body = captured[0].partition(b"\r\n\r\n")
    lines = _lines(head)
    assert lines[0].startswith(b"post / "), "request line is wrong"
    assert b"foo: bar" in lines, "simple header was not sent"
    assert (
        b'x-punctuation: a=1; b="two, three"; url=http://h:80/?q' in lines
    ), "header with punctuation was not sent intact"
    assert (
        b"x-escaped: one%0d%0atwo \\r\\n three" in lines
    ), "harmless escaped text was not sent intact"
    assert body == b"body", "request body was not sent intact"


def test_use_2():
    with _recording_server() as (url, captured):
        client = httpclient.HTTPClient(CurlAsyncHTTPClient)
        try:
            for i in range(3):
                headers = httputil.HTTPHeaders()
                headers.add("X-Multi", "one")
                headers.add("X-Multi", "two")
                headers.add("X-Bytes", b"raw value")
                headers.add("X-Number", str(i))
                response = client.fetch(_request(url, headers))
                assert response.code == 200, "normal GET did not succeed"
                assert response.body == b"ok", "normal GET returned a wrong body"
        finally:
            client.close()
    assert len(captured) == 3, "expected one connection per request"
    seen_numbers = set()
    for raw in captured:
        lines = _lines(raw.split(b"\r\n\r\n", 1)[0])
        assert lines[0].startswith(b"get / "), "request line is wrong"
        multi = b",".join(
            line.split(b":", 1)[1] for line in lines if line.startswith(b"x-multi:")
        )
        values = [value.strip() for value in multi.split(b",")]
        assert values == [b"one", b"two"], "repeated header was not sent intact"
        assert b"x-bytes: raw value" in lines, "bytes header was not sent intact"
        seen_numbers.update(
            line.split(b":", 1)[1].strip()
            for line in lines
            if line.startswith(b"x-number:")
        )
    assert seen_numbers == {b"0", b"1", b"2"}, "per-request header was not sent"
