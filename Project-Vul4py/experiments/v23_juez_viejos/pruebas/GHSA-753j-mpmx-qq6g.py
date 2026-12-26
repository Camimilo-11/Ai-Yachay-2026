import asyncio

import tornado.web
from tornado.httpserver import HTTPServer
from tornado.httputil import HTTPHeaders, ResponseStartLine
from tornado.testing import bind_unused_port

# Always sent last, so that the server closes the connection in every case:
# either it rejects something earlier, or it answers this and closes.
END = b"GET /end HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"
END_RECORD = ("GET", "/end", b"")


def _chunked(*chunks):
    out = b""
    for chunk in chunks:
        out += b"%x\r\n" % len(chunk) + chunk + b"\r\n"
    return out + b"0\r\n\r\n"


def _web_app(records):
    class EchoHandler(tornado.web.RequestHandler):
        def _handle(self):
            body = self.request.body
            records.append((self.request.method, self.request.path, body))
            self.write(b"echo:" + body)

        def get(self):
            self._handle()

        def post(self):
            self._handle()

    return tornado.web.Application([(r"/.*", EchoHandler)])


def _streaming_app(records):
    @tornado.web.stream_request_body
    class StreamHandler(tornado.web.RequestHandler):
        def initialize(self):
            self.received = []

        def data_received(self, chunk):
            self.received.append(chunk)

        def _handle(self):
            body = b"".join(self.received)
            records.append((self.request.method, self.request.path, body))
            self.write(b"echo:" + body)

        def get(self):
            self._handle()

        def post(self):
            self._handle()

    return tornado.web.Application([(r"/.*", StreamHandler)])


def _callback_app(records):
    def callback(request):
        records.append((request.method, request.path, request.body))
        data = b"echo:" + request.body
        request.connection.write_headers(
            ResponseStartLine("HTTP/1.1", 200, "OK"),
            HTTPHeaders({"Content-Length": str(len(data))}),
            data,
        )
        request.connection.finish()

    return callback


def _exchange(make_app, payload):
    """Send raw bytes to a fresh server.

    Returns (requests seen by the application, raw response bytes).
    """
    records = []

    async def read_all(reader, received):
        while True:
            try:
                data = await reader.read(65536)
            except ConnectionError:
                # Closing with unread input may reset the connection.
                return
            if not data:
                return
            received.append(data)

    async def main():
        received = []
        sock, port = bind_unused_port()
        server = HTTPServer(make_app(records))
        server.add_sockets([sock])
        try:
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            try:
                writer.write(payload)
                try:
                    await asyncio.wait_for(read_all(reader, received), 20)
                except asyncio.TimeoutError:
                    pass
            finally:
                writer.close()
        finally:
            server.stop()
            await server.close_all_connections()
        return b"".join(received)

    response = asyncio.run(main())
    return records, response


def _misread(records, expected):
    """Requests the application saw that the sender never sent as such."""
    return [r for r in records if r != expected and r != END_RECORD]


def test_attack_1():
    payload = (
        b"POST / HTTP/1.1\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"\r\n" + _chunked(b"Z") + END
    )
    records, _ = _exchange(_web_app, payload)
    bad = _misread(records, ("POST", "/", b"Z"))
    assert not bad, "duplicate Transfer-Encoding ignored, body dropped: %r" % bad


def test_attack_2():
    # The chunk-size line, with its extension, doubles as a request line when
    # the server wrongly believes the first request has no body.
    data = (
        b"X: y\r\n\r\n"
        b"GET /admin HTTP/1.1\r\n"
        b"Host: localhost\r\n\r\n"
    )
    payload = (
        b"POST / HTTP/1.1\r\n"
        b"Host: localhost\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"\r\n"
        + b"%x; /ignored HTTP/1.1\r\n" % len(data)
        + data
        + b"\r\n0\r\n\r\n"
        + END
    )
    records, _ = _exchange(_web_app, payload)
    smuggled = [r for r in records if r[1] == "/admin"]
    assert not smuggled, "smuggled GET /admin was executed: %r" % smuggled
    bad = _misread(records, ("POST", "/", data))
    assert not bad, "request body was dropped, connection desynced: %r" % bad


def test_attack_3():
    payload = (
        b"POST /joined HTTP/1.1\r\n"
        b"Host: localhost\r\n"
        b"Transfer-Encoding: chunked, chunked\r\n"
        b"\r\n" + _chunked(b"hello", b"world") + END
    )
    records, _ = _exchange(_web_app, payload)
    bad = _misread(records, ("POST", "/joined", b"helloworld"))
    assert not bad, "'chunked, chunked' ignored, body dropped: %r" % bad


def test_attack_4():
    payload = (
        b"GET /mixed HTTP/1.1\r\n"
        b"transfer-encoding: Chunked\r\n"
        b"Host: localhost\r\n"
        b"TRANSFER-ENCODING: CHUNKED\r\n"
        b"Accept: */*\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"\r\n" + _chunked(b"payload") + END
    )
    records, _ = _exchange(_web_app, payload)
    bad = _misread(records, ("GET", "/mixed", b"payload"))
    assert not bad, "three mixed-case duplicates ignored on GET: %r" % bad


def test_attack_5():
    payload = (
        b"PUT /callback HTTP/1.1\r\n"
        b"Host: localhost\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"\r\n" + _chunked(b"some data") + END
    )
    records, _ = _exchange(_callback_app, payload)
    bad = _misread(records, ("PUT", "/callback", b"some data"))
    assert not bad, "callback server dropped the chunked body: %r" % bad


def test_attack_6():
    payload = (
        b"POST /stream HTTP/1.1\r\n"
        b"Host: localhost\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"\r\n" + _chunked(b"first", b"second") + END
    )
    records, _ = _exchange(_streaming_app, payload)
    bad = _misread(records, ("POST", "/stream", b"firstsecond"))
    assert not bad, "streaming handler ran with the body dropped: %r" % bad


def test_use_1():
    payload = (
        b"POST / HTTP/1.1\r\n"
        b"Host: localhost\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"\r\n" + _chunked(b"hello", b" world") + END
    )
    records, response = _exchange(_web_app, payload)
    assert records == [
        ("POST", "/", b"hello world"),
        END_RECORD,
    ], "normal chunked request was not handled correctly: %r" % records
    assert b"echo:hello world" in response, "chunked body was not echoed"


def test_use_2():
    payload = (
        b"POST /length HTTP/1.1\r\n"
        b"Host: localhost\r\n"
        b"Content-Length: 5\r\n"
        b"\r\n"
        b"hello"
        b"PUT /chunked HTTP/1.1\r\n"
        b"Host: localhost\r\n"
        b"Transfer-Encoding: chunked\r\n"
        b"\r\n" + _chunked(b"some ", b"data") + END
    )
    records, response = _exchange(_callback_app, payload)
    assert records == [
        ("POST", "/length", b"hello"),
        ("PUT", "/chunked", b"some data"),
        END_RECORD,
    ], "normal keep-alive requests were not handled correctly: %r" % records
    assert b"echo:hello" in response, "Content-Length body was not echoed"
    assert b"echo:some data" in response, "chunked body was not echoed"
