import contextlib
import hashlib
import hmac
import socket
import struct
import threading

import pytest
import sqlalchemy

from edumfa.app import create_app
from edumfa.lib import radiusserver as rs
from edumfa.models import RADIUSServer as RADIUSServerDB
from edumfa.models import db, save_config_timestamp
from juez_util import outcome

SECRET = b"testing123"
ACCEPT, REJECT = 2, 3
REPLY_MESSAGE, PROXY_STATE, MESSAGE_AUTHENTICATOR = 18, 33, 80

DICTIONARY = """
ATTRIBUTE Message-Authenticator 80 octets
ATTRIBUTE User-Name 1 string
ATTRIBUTE User-Password 2 string
ATTRIBUTE NAS-IP-Address 4 ipaddr
ATTRIBUTE Reply-Message 18 string
ATTRIBUTE State 24 octets
ATTRIBUTE NAS-Identifier 32 string
ATTRIBUTE Proxy-State 33 octets
"""

# Columns of a RADIUS server definition that exist before any fix.
COLUMNS_TODAY = {"id", "identifier", "server", "port", "secret", "dictionary",
                 "description", "timeout", "retries"}


@pytest.fixture
def dictionary(tmp_path):
    path = tmp_path / "dictionary"
    path.write_text(DICTIONARY)
    app = create_app("testing", "")
    with app.app_context():
        db.create_all()
        save_config_timestamp()
        db.session.commit()
        yield str(path)
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


# --- RADIUS packets -------------------------------------------------------

def _attr(code, value):
    return bytes([code, len(value) + 2]) + value


def _packet(request, code, attributes):
    """A reply whose Response Authenticator is valid for this request."""
    head = struct.pack("!BBH", code, request[1], 20 + len(attributes))
    digest = hashlib.md5(head + request[4:20] + attributes + SECRET).digest()
    return head + digest + attributes


def _mac(request, code, rest, key=SECRET):
    """Message-Authenticator of a reply that has it as first attribute."""
    attributes = _attr(MESSAGE_AUTHENTICATOR, bytes(16)) + rest
    head = struct.pack("!BBH", code, request[1], 20 + len(attributes))
    return hmac.new(key, head + request[4:20] + attributes,
                    hashlib.md5).digest()


def _reply_with_mac(request, code, mac, rest):
    return _packet(request, code, _attr(MESSAGE_AUTHENTICATOR, mac) + rest)


def _genuine(code, text):
    """What an honest, up to date RADIUS server answers."""
    rest = _attr(REPLY_MESSAGE, text)

    def reply(request):
        return _reply_with_mac(request, code, _mac(request, code, rest), rest)
    return reply


@contextlib.contextmanager
def _radius_server(make_reply):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    sock.settimeout(0.2)
    stop = threading.Event()
    errors = []

    def serve():
        while not stop.is_set():
            try:
                request, peer = sock.recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                return
            try:
                sock.sendto(make_reply(request), peer)
            except Exception as exx:
                errors.append(exx)
                return

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    try:
        yield sock.getsockname()[1]
    finally:
        stop.set()
        thread.join(5)
        sock.close()
    assert not errors, "the fake RADIUS server broke: %r" % errors


# --- Ways to obtain a server definition, all existing today ---------------

def _stored(port, dictionary):
    rs.add_radius("stored", "127.0.0.1", SECRET.decode(), port=port,
                  dictionary=dictionary, retries=1, timeout=2)
    return rs.get_radius("stored").config


def _unsaved(port, dictionary):
    return RADIUSServerDB(identifier="unsaved", server="127.0.0.1", port=port,
                          secret=rs.encryptPassword(SECRET.decode()),
                          dictionary=dictionary, retries=1, timeout=2,
                          description="")


def _imported(port, dictionary):
    rs.import_radiusserver({"imported": {"server": "127.0.0.1",
                                         "port": port,
                                         "dictionary": dictionary,
                                         "description": "",
                                         "password": SECRET.decode(),
                                         "timeout": 2,
                                         "retries": 1}})
    return rs.get_radius("imported").config


# --- Verdict --------------------------------------------------------------

def _login(row):
    return outcome(lambda: rs.RADIUSServer.request(row, "alice", "wrong-pw"))


def _refused(row):
    kind, value = _login(row)
    return kind == "raised" or (kind == "ok" and not value)


def _turn_on_new_switches(row):
    """Turn on boolean columns that a fix may have added, whatever their name."""
    changed = False
    for column in row.__table__.columns:
        if column.name in COLUMNS_TODAY:
            continue
        if isinstance(column.type, sqlalchemy.Boolean) \
                and not getattr(row, column.name):
            setattr(row, column.name, True)
            changed = True
    return changed


def _attack_stopped(forge, define, dictionary):
    with _radius_server(forge) as port:
        row = define(port, dictionary)
        if _refused(row):
            return True
        # Opt-in protection: also accept a fix that stops the attack once its
        # new switch is on. Delete this block to demand security by default.
        if _turn_on_new_switches(row):
            return _refused(row)
        return False


# --- Attacks --------------------------------------------------------------

def test_attack_1(dictionary):
    def forge(request):
        collision = bytes(range(1, 201))
        return _packet(request, ACCEPT, _attr(PROXY_STATE, collision))

    assert _attack_stopped(forge, _stored, dictionary), \
        "Reject rewritten to Accept without Message-Authenticator was accepted"


def test_attack_2(dictionary):
    def forge(request):
        return _packet(request, ACCEPT, b"")

    assert _attack_stopped(forge, _unsaved, dictionary), \
        "bare forged Accept without any attribute was accepted"


def test_attack_3(dictionary):
    def forge(request):
        rest = _attr(REPLY_MESSAGE, b"access denied")
        reject_mac = _mac(request, REJECT, rest)
        return _reply_with_mac(request, ACCEPT, reject_mac, rest)

    assert _attack_stopped(forge, _stored, dictionary), \
        "Accept carrying the Message-Authenticator of a Reject was accepted"


def test_attack_4(dictionary):
    def forge(request):
        rest = _attr(REPLY_MESSAGE, b"welcome")
        return _reply_with_mac(request, ACCEPT, bytes(16), rest)

    assert _attack_stopped(forge, _unsaved, dictionary), \
        "forged Accept with an all-zero Message-Authenticator was accepted"


def test_attack_5(dictionary):
    def forge(request):
        rest = _attr(PROXY_STATE, b"attacker state")
        mac = _mac(request, ACCEPT, rest, key=b"not-the-secret")
        return _reply_with_mac(request, ACCEPT, mac, rest)

    assert _attack_stopped(forge, _imported, dictionary), \
        "forged Accept signed with the wrong secret was accepted"


def test_attack_6(dictionary):
    def forge(request):
        rest = _attr(REPLY_MESSAGE, b"welcome")
        earlier_request = request[:4] + b"\x11" * 16 + request[20:]
        old_mac = _mac(earlier_request, ACCEPT, rest)
        return _reply_with_mac(request, ACCEPT, old_mac, rest)

    assert _attack_stopped(forge, _stored, dictionary), \
        "forged Accept with a replayed Message-Authenticator was accepted"


# --- Normal use -----------------------------------------------------------

def test_use_1(dictionary):
    with _radius_server(_genuine(ACCEPT, b"welcome")) as port:
        kind, value = outcome(lambda: rs.test_radius(
            "probe", "127.0.0.1", SECRET.decode(), "alice", "right-pw",
            port=port, dictionary=dictionary, retries=1, timeout=5))
    assert kind == "ok" and value, \
        "a correctly signed Accept was not accepted: %r" % (value,)


def test_use_2(dictionary):
    with _radius_server(_genuine(ACCEPT, b"welcome")) as port:
        kind, value = _login(_stored(port, dictionary))
    assert kind == "ok" and value, \
        "a correctly signed Accept from a stored server failed: %r" % (value,)

    with _radius_server(_genuine(REJECT, b"access denied")) as port:
        kind, value = _login(_stored(port, dictionary))
    assert kind == "ok" and not value, \
        "a correctly signed Reject was not reported as a refusal: %r" % (value,)
