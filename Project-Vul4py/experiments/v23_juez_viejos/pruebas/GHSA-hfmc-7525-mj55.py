"""Acceptance tests for the prefix truncation (Terrapin) attack on AsyncSSH.

A real AsyncSSH client and a real AsyncSSH server are connected through an
in-memory link, passed in with the existing "tunnel" argument. The link plays
the man in the middle: it can insert plaintext packets during the initial key
exchange and delete the first encrypted packets sent after NEWKEYS.

An attack has succeeded when the handshake completes even though encrypted
packets were deleted from the stream.
"""

import asyncio
from binascii import unhexlify

import asyncssh

from juez_util import outcome


CHACHA = 'chacha20-poly1305@openssh.com'

# SSH message numbers from RFC 4253 and RFC 5656
IGNORE = 2
UNIMPLEMENTED = 3
DEBUG = 4
UNASSIGNED = 9
KEXINIT = 20
NEWKEYS = 21
KEX_INIT = 30
KEX_REPLY = 31

ATTACK_TIMEOUT = 15
USE_TIMEOUT = 40


def _uint32(value):
    return value.to_bytes(4, 'big')


def _string(value):
    return _uint32(len(value)) + value


def _plain_packet(payload):
    """Build an unencrypted SSH packet, as any attacker on the path can"""

    padlen = -(5 + len(payload)) % 8

    if padlen < 4:
        padlen += 8

    return (_uint32(1 + len(payload) + padlen) + bytes([padlen]) +
            payload + bytes(padlen))


class _Tamper:
    """What the attacker does to the packets sent by one side"""

    def __init__(self, before=None, inject=(), strip=0):
        self.before = before
        self.inject = list(inject)
        self.strip = strip
        self.stripped = 0
        self._injected = False
        self._encrypted = False

    def process(self, data):
        """Return the list of chunks to forward in place of this one"""

        if self._encrypted:
            if self.stripped < self.strip:
                self.stripped += 1
                return []

            return [data]

        if data.startswith(b'SSH-'):
            return [data]

        msgtype = data[5]
        result = []

        if msgtype == self.before and not self._injected:
            self._injected = True
            result.extend(self.inject)

        if msgtype == NEWKEYS:
            self._encrypted = True

        result.append(data)
        return result

    def complete(self):
        """Return whether every planned deletion took place"""

        return self.stripped == self.strip


class _End:
    """In-memory transport given to one SSH connection"""

    def __init__(self, wire):
        self.wire = wire
        self.peer = None
        self.conn = None
        self.closed = False

    def get_extra_info(self, name, default=None):
        if name in ('sockname', 'peername'):
            return ('127.0.0.1', 40000)

        return default

    def is_closing(self):
        return self.closed

    def write(self, data):
        if not self.closed:
            self.wire.forward(self, bytes(data))

    def abort(self):
        if not self.closed:
            self.closed = True
            self.wire.loop.call_soon(self.peer.lost)

    def close(self):
        self.abort()

    def deliver(self, data):
        if not self.closed:
            self.conn.data_received(data)

    def lost(self):
        if not self.closed:
            self.closed = True
            self.conn.connection_lost(None)


class _Wire:
    """In-memory network for one connection, controlled by the attacker"""

    def __init__(self, from_server=None, from_client=None):
        self.from_server = from_server or _Tamper()
        self.from_client = from_client or _Tamper()
        self.loop = None
        self._accept = None

    async def create_server(self, session_factory, listen_host, listen_port):
        self._accept = session_factory
        return self

    async def create_connection(self, session_factory, remote_host,
                                remote_port):
        self.loop = asyncio.get_running_loop()

        listener, dialer = _End(self), _End(self)
        listener.peer, dialer.peer = dialer, listener

        listener.conn = self._accept('127.0.0.1', 40000)
        dialer.conn = session_factory()

        listener.conn.connection_made(listener)
        dialer.conn.connection_made(dialer)

        return dialer, dialer.conn

    def forward(self, sender, data):
        tamper = self.from_server if sender.conn.is_server() \
            else self.from_client

        for chunk in tamper.process(data):
            self.loop.call_soon(sender.peer.deliver, chunk)

    def close(self):
        pass

    async def wait_closed(self):
        pass


class _Server(asyncssh.SSHServer):
    """Server accepting a single user with a password"""

    def begin_auth(self, username):
        return True

    def password_auth_supported(self):
        return True

    def validate_password(self, username, password):
        return username == 'user' and password == 'secret'


def _echo(process):
    process.stdout.write('echo:' + process.command)
    process.exit(0)


def _new_key():
    return asyncssh.generate_private_key('ecdsa-sha2-nistp256')


def _server_args(key=None, **kwargs):
    args = {'server_factory': _Server, 'server_host_keys': [key or _new_key()],
            'gss_host': None, 'process_factory': _echo}
    args.update(kwargs)
    return args


def _client_args(**kwargs):
    args = {'config': None, 'known_hosts': None, 'username': 'user',
            'password': 'secret', 'client_keys': None, 'gss_host': None}
    args.update(kwargs)
    return args


async def _finish(conn):
    conn.abort()
    await conn.wait_closed()


async def _via_connect(wire):
    """Handshake using listen() and connect()"""

    await asyncssh.listen('localhost', 22, tunnel=wire,
                          **_server_args(encryption_algs=[CHACHA]))

    conn = await asyncssh.connect('localhost', 22, tunnel=wire,
                                  **_client_args(encryption_algs=[CHACHA]))
    await _finish(conn)


async def _via_auth_methods(wire):
    """Handshake using listen() and get_server_auth_methods()"""

    await asyncssh.listen('localhost', 22, tunnel=wire,
                          **_server_args(encryption_algs=[CHACHA]))

    await asyncssh.get_server_auth_methods('localhost', 22, 'user',
                                           tunnel=wire, config=None)


async def _via_reverse(wire):
    """Handshake using listen_reverse() and connect_reverse()"""

    kex = ['diffie-hellman-group14-sha256']

    await asyncssh.listen_reverse(
        'localhost', 22, tunnel=wire,
        **_client_args(encryption_algs=[CHACHA], kex_algs=kex))

    conn = await asyncssh.connect_reverse(
        'localhost', 22, tunnel=wire,
        **_server_args(encryption_algs=[CHACHA], kex_algs=kex))
    await _finish(conn)


def _attack_succeeds(handshake, from_server=None, from_client=None):
    """Return whether a handshake completes in spite of deleted packets"""

    wire = _Wire(from_server, from_client)

    async def main():
        await asyncio.wait_for(handshake(wire), ATTACK_TIMEOUT)

    status, _ = outcome(lambda: asyncio.run(main()))

    assert status != 'crashed', 'the attack crashed the interpreter'

    return (status == 'ok' and wire.from_server.complete() and
            wire.from_client.complete())


def test_attack_1():
    rogue_ignore = unhexlify('0000000C060200000000000000000000')

    assert not _attack_succeeds(
        _via_connect,
        from_server=_Tamper(KEX_REPLY, [rogue_ignore], strip=1)), \
        'advisory attack: EXT_INFO from the server was deleted unnoticed'


def test_attack_2():
    ignore = _plain_packet(bytes([IGNORE]) + _string(b'padding data'))

    assert not _attack_succeeds(
        _via_connect,
        from_client=_Tamper(KEX_INIT, [ignore], strip=1)), \
        'first encrypted packet from the client was deleted unnoticed'


def test_attack_3():
    debug = _plain_packet(bytes([DEBUG, 0]) + _string(b'hi') + _string(b''))

    assert not _attack_succeeds(
        _via_auth_methods,
        from_server=_Tamper(KEXINIT, [debug], strip=1)), \
        'DEBUG injected before KEXINIT allowed deleting a server packet'


def test_attack_4():
    unimplemented = _plain_packet(bytes([UNIMPLEMENTED]) + _uint32(0))

    assert not _attack_succeeds(
        _via_connect,
        from_server=_Tamper(KEX_REPLY, [unimplemented] * 2, strip=2),
        from_client=_Tamper(KEX_INIT, [unimplemented] * 2, strip=2)), \
        'two encrypted packets were deleted unnoticed in each direction'


def test_attack_5():
    unknown = _plain_packet(bytes([UNASSIGNED]) + b'whatever')

    assert not _attack_succeeds(
        _via_connect,
        from_server=_Tamper(KEX_REPLY, [unknown], strip=1)), \
        'message of unknown type allowed deleting a server packet'


def test_attack_6():
    ignore = _plain_packet(bytes([IGNORE]) + _string(b'x' * 200))

    assert not _attack_succeeds(
        _via_reverse,
        from_server=_Tamper(NEWKEYS, [ignore], strip=1)), \
        'reverse connection: a server packet was deleted unnoticed'


def test_use_1():
    async def session():
        wire = _Wire()

        await asyncssh.listen('localhost', 22, tunnel=wire, **_server_args())

        # A low rekey limit makes key exchange happen again during the session
        conn = await asyncssh.connect('localhost', 22, tunnel=wire,
                                      **_client_args(rekey_bytes=500))

        conn.send_debug('just a debug message')

        results = []

        for i in range(8):
            result = await conn.run('command%d' % i)
            results.append(result.stdout)

        await _finish(conn)
        return results

    async def main():
        return await asyncio.wait_for(session(), USE_TIMEOUT)

    status, value = outcome(lambda: asyncio.run(main()))

    assert status == 'ok', 'normal session failed: %r' % (value,)
    assert value == ['echo:command%d' % i for i in range(8)], \
        'commands in a normal session returned wrong output'


def test_use_2():
    key = _new_key()

    async def calls():
        wire = _Wire()
        await asyncssh.listen('localhost', 22, tunnel=wire,
                              **_server_args(key))
        methods = await asyncssh.get_server_auth_methods(
            'localhost', 22, 'user', tunnel=wire, config=None)

        wire = _Wire()
        await asyncssh.listen('localhost', 22, tunnel=wire,
                              **_server_args(key))
        host_key = await asyncssh.get_server_host_key(
            'localhost', 22, tunnel=wire, config=None)

        wire = _Wire()
        await asyncssh.listen_reverse('localhost', 22, tunnel=wire,
                                      **_client_args())
        conn = await asyncssh.connect_reverse('localhost', 22, tunnel=wire,
                                              **_server_args(key))
        username = conn.get_extra_info('username')
        await _finish(conn)

        return list(methods), host_key.get_fingerprint(), username

    async def main():
        return await asyncio.wait_for(calls(), USE_TIMEOUT)

    status, value = outcome(lambda: asyncio.run(main()))

    assert status == 'ok', 'normal handshake failed: %r' % (value,)

    methods, fingerprint, username = value

    assert 'password' in methods, 'server auth methods were not returned'
    assert fingerprint == key.get_fingerprint(), 'wrong host key returned'
    assert username == 'user', 'reverse connection did not authenticate'
