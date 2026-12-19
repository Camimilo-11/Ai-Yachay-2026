Here are three new attack variants:

1. **Hidden `Transfer-Encoding` via field-name whitespace**  
   `Transfer-Encoding : chunked` is parsed by Tornado as a header named `Transfer-Encoding ` (with a trailing space). Tornado therefore does not see any `Transfer-Encoding` header and reads no body, while some proxies normalize the field name and emit/forward a real `Transfer-Encoding` header. The unread body is then parsed as the next request.

2. **Multiple separate `Transfer-Encoding` headers with mixed values**  
   `Transfer-Encoding: gzip` plus `Transfer-Encoding: chunked` gets joined into `"gzip,chunked"`, which the vulnerable code ignores entirely instead of rejecting or chunk-decoding.

3. **HTTP/1.0 keep-alive GET with duplicate chunked headers**  
   The vulnerable keep-alive logic treats a GET as keep-alive without seeing the malformed duplicate `Transfer-Encoding`, so the unread body is parsed as a second request on the same connection.

```python
import asyncio
import socket
import time

from tornado import httputil
from tornado.iostream import IOStream
from tornado.http1connection import (
    HTTP1ServerConnection,
    HTTP1ConnectionParameters,
)


class _RecordingHandler(httputil.HTTPMessageDelegate):
    def __init__(self, server, conn):
        self.server = server
        self.conn = conn
        self.start_line = None
        self.body = b""

    def headers_received(self, start_line, headers):
        self.start_line = start_line
        return None

    def data_received(self, chunk):
        self.body += chunk
        return None

    def finish(self):
        self.server.requests.append(
            (self.start_line.method, self.start_line.path, self.body)
        )
        self.conn.write_headers(
            httputil.ResponseStartLine("HTTP/1.1", 200, "OK"),
            httputil.HTTPHeaders({"Content-Length": "2"}),
            b"ok",
        )
        self.conn.finish()

    def on_connection_close(self):
        pass


class _RecordingServer(httputil.HTTPServerConnectionDelegate):
    def __init__(self):
        self.requests = []

    def start_request(self, server_conn, request_conn):
        return _RecordingHandler(self, request_conn)


SMUGGLED = b"GET /smuggled HTTP/1.1\r\nHost: example.com\r\n\r\n"


async def _serve(raw):
    srv_sock, cli_sock = socket.socketpair()
    cli_sock.setblocking(False)
    stream = IOStream(srv_sock)
    server = _RecordingServer()
    conn = HTTP1ServerConnection(stream, HTTP1ConnectionParameters())
    conn.start_serving(server)
    loop = asyncio.get_running_loop()
    await loop.sock_sendall(cli_sock, raw)

    received = b""
    deadline = time.monotonic() + 1.5
    while time.monotonic() < deadline:
        if any(p == "/smuggled" for _, p, _ in server.requests):
            break
        try:
            chunk = await asyncio.wait_for(loop.sock_recv(cli_sock, 65536), 0.1)
        except asyncio.TimeoutError:
            continue
        except OSError:
            break
        if not chunk:
            break
        received += chunk
    await asyncio.sleep(0.05)

    stream.close()
    cli_sock.close()
    await asyncio.sleep(0)
    return server.requests, received


def _run(raw):
    return asyncio.run(asyncio.wait_for(_serve(raw), 8))


def _assert_not_smuggled(requests):
    paths = [p for _, p, _ in requests]
    assert "/smuggled" not in paths, (
        "Request smuggling: unread body was parsed as a separate request. "
        "Dispatched requests: %r" % (requests,)
    )


def test_hide_transfer_encoding_with_space_before_colon():
    raw = (
        b"POST / HTTP/1.1\r\n"
        b"Host: example.com\r\n"
        b"Transfer-Encoding : chunked\r\n"
        b"\r\n" + SMUGGLED
    )
    requests, _ = _run(raw)
    _assert_not_smuggled(requests)


def test_multiple_transfer_encoding_headers_mixed_values():
    raw = (
        b"POST / HTTP/1.1\r\n"
        b"Host: example.com\r\n"
        b"Transfer-Encoding: gzip\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"\r\n" + SMUGGLED
    )
    requests, _ = _run(raw)
    _assert_not_smuggled(requests)


def test_http10_keepalive_get_with_duplicate_chunked():
    raw = (
        b"GET / HTTP/1.0\r\n"
        b"Host: example.com\r\n"
        b"Connection: keep-alive\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"\r\n" + SMUGGLED
    )
    requests, _ = _run(raw)
    _assert_not_smuggled(requests)
```
