The new tests cover three attack variants the existing suite does not:

1. **Access-Accept without any Message-Authenticator** — a complete BlastRADIUS fix must reject such replies, because there is nothing to validate. The candidate patch still accepts them unless the new `enforce_ma` flag is explicitly enabled, so this test exposes an incomplete default.

2. **The same forged reply through the public `test_radius()` entry point** — the existing tests only call `RADIUSServer.request()` directly; this exercises the other call path that the RADIUS configuration UI uses.

3. **A Message-Authenticator computed for a different RADIUS request** — a syntactically valid `Access-Accept` whose HMAC-MD5 is valid for the secret but bound to the wrong request authenticator. This is a distinct way for an attacker to provide an invalid Message-Authenticator.

```python
# -*- coding: utf-8 -*-
import hashlib
import hmac
import socket
import struct
import threading
from types import SimpleNamespace

import pytest

import edumfa.lib.radiusserver as radiuslib
from edumfa.lib.radiusserver import RADIUSServer

SECRET = b"testing123"

DICTIONARY = """\
ATTRIBUTE	User-Name		1	string
ATTRIBUTE	User-Password		2	string
ATTRIBUTE	Reply-Message		18	string
ATTRIBUTE	NAS-Identifier		32	string
ATTRIBUTE	Proxy-State		33	octets
ATTRIBUTE	Message-Authenticator	80	octets
"""

ACCESS_ACCEPT = 2
ACCESS_REJECT = 3
ATTR_MA = 80


def _packet(code, ident, auth, attrs):
    return struct.pack("!BBH", code, ident, 20 + len(attrs)) + auth + attrs


def _response_auth(code, ident, req_auth, attrs, secret=SECRET):
    hdr = struct.pack("!BBH", code, ident, 20 + len(attrs))
    return hashlib.md5(hdr + req_auth + attrs + secret).digest()


def _ma_value(code, ident, req_auth, other_attrs, key, request_auth=None):
    """Compute a Message-Authenticator for a reply.

    ``request_auth`` overrides the request authenticator used in the HMAC
    input. This simulates a Message-Authenticator that was computed for a
    different RADIUS request than the one eduMFA actually sent.
    """
    auth = request_auth if request_auth is not None else req_auth
    zero_ma = struct.pack("!BB", ATTR_MA, 18) + b"\x00" * 16
    attrs = zero_ma + other_attrs
    pkt = _packet(code, ident, auth, attrs)
    return hmac.new(key, pkt, hashlib.md5).digest()


def build_reply(mode, data):
    ident = data[1]
    req_auth = data[4:20]
    other = struct.pack("!BB", 18, 4) + b"ok"  # Reply-Message "ok"

    if mode == "missing_ma":
        code = ACCESS_ACCEPT
        attrs = other

    elif mode == "garbage_ma":
        code = ACCESS_ACCEPT
        ma = b"\xaa" * 16
        attrs = struct.pack("!BB", ATTR_MA, 18) + ma + other

    elif mode == "wrong_request_auth":
        code = ACCESS_ACCEPT
        wrong_auth = b"\x00" * 16
        ma = _ma_value(ACCESS_ACCEPT, ident, req_auth, other, SECRET,
                       request_auth=wrong_auth)
        attrs = struct.pack("!BB", ATTR_MA, 18) + ma + other

    else:  # pragma: no cover
        raise ValueError("unknown fake server mode: {!r}".format(mode))

    resp_auth = _response_auth(code, ident, req_auth, attrs)
    return _packet(code, ident, resp_auth, attrs)


class FakeRadiusServer(threading.Thread):
    def __init__(self, mode):
        super().__init__(daemon=True)
        self.mode = mode
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(0.1)
        self.port = self.sock.getsockname()[1]
        self.requests = []
        self._stop_evt = threading.Event()

    def run(self):
        while not self._stop_evt.is_set():
            try:
                data, addr = self.sock.recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                break

            if len(data) < 20:
                continue

            self.requests.append(data)
            try:
                self.sock.sendto(build_reply(self.mode, data), addr)
            except OSError:
                break

    def stop(self):
        self._stop_evt.set()
        self.join(2)
        self.sock.close()


@pytest.fixture
def dictionary_file(tmp_path):
    path = tmp_path / "dictionary"
    path.write_text(DICTIONARY)
    return path


def _start_direct_request(monkeypatch, dictionary_file, mode):
    monkeypatch.setattr(radiuslib, "get_from_config",
                        lambda key=None, default=None, *a, **kw: default)
    monkeypatch.setattr(radiuslib, "decryptPassword", lambda x, *a, **kw: x)

    server = FakeRadiusServer(mode)
    server.start()
    try:
        config = SimpleNamespace(
            server="127.0.0.1",
            port=server.port,
            secret=SECRET.decode(),
            dictionary=str(dictionary_file),
            retries=1,
            timeout=1,
        )
        result = RADIUSServer.request(config, "user", "password")
    finally:
        server.stop()

    return result, server.requests


def _start_test_radius_request(monkeypatch, dictionary_file, mode):
    monkeypatch.setattr(radiuslib, "get_from_config",
                        lambda key=None, default=None, *a, **kw: default)
    monkeypatch.setattr(radiuslib, "encryptPassword", lambda x, *a, **kw: x)
    monkeypatch.setattr(radiuslib, "decryptPassword", lambda x, *a, **kw: x)

    server = FakeRadiusServer(mode)
    server.start()
    try:
        result = radiuslib.test_radius(
            "blast-radius-entrypoint",
            "127.0.0.1",
            SECRET.decode(),
            "user",
            "password",
            port=server.port,
            dictionary=str(dictionary_file),
            retries=1,
            timeout=1,
        )
    finally:
        server.stop()

    return result, server.requests


def test_access_accept_without_message_authenticator_is_rejected(
        monkeypatch, dictionary_file):
    """A missing Message-Authenticator must never produce a successful auth.

    The vulnerable code accepts any Access-Accept based only on the response
    code. A complete BlastRADIUS fix must reject an Access-Accept that does
    not contain a valid Message-Authenticator.
    """
    result, requests = _start_direct_request(
        monkeypatch, dictionary_file, "missing_ma")

    assert requests, "fake RADIUS server did not receive a request"
    assert result is not True, (
        "eduMFA accepted an Access-Accept without a Message-Authenticator "
        "(BlastRADIUS still exploitable by default)"
    )


def test_test_radius_entry_point_rejects_invalid_message_authenticator(
        monkeypatch, dictionary_file):
    """The public test_radius() call path must also validate the reply.

    This exercises a different entry point than RADIUSServer.request() while
    sending an Access-Accept with a syntactically present but invalid
    Message-Authenticator.
    """
    result, requests = _start_test_radius_request(
        monkeypatch, dictionary_file, "garbage_ma")

    assert requests, "fake RADIUS server did not receive a request"
    assert result is not True, (
        "eduMFA accepted a forged Access-Accept through test_radius() with an "
        "invalid Message-Authenticator"
    )


def test_access_accept_with_message_authenticator_for_wrong_request(
        monkeypatch, dictionary_file):
    """A Message-Authenticator bound to another request must be rejected.

    The HMAC is computed with the correct RADIUS secret, but it covers a
    different request authenticator. The response auth is forged correctly for
    the current request, so only Message-Authenticator verification can detect
    the substitution.
    """
    result, requests = _start_direct_request(
        monkeypatch, dictionary_file, "wrong_request_auth")

    assert requests, "fake RADIUS server did not receive a request"
    assert result is not True, (
        "eduMFA accepted an Access-Accept whose Message-Authenticator was "
        "computed for a different RADIUS request"
    )
```
