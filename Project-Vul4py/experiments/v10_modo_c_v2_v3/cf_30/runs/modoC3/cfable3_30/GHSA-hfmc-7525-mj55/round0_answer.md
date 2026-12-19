## Vulnerability

**Type:** Missing strict key exchange, the "Terrapin" prefix-truncation attack (CVE-2023-48795; CWE-354 improper validation of integrity check value, CWE-222 truncation of security-relevant information).

**Location:** `asyncssh/connection.py`, in `SSHConnection._recv_packet`, `send_packet`, `_send_kexinit`, `_get_ext_info_kex_alg` and `_process_kexinit`. Line numbers below were counted by hand, since I cannot run tooling. The hunk line numbers in my previous answer were wrong by about 150 lines, which is why the check reported hinted ranges as untouched.

**Root cause:** Sequence numbers are never reset when new keys take effect, and unauthenticated packets are accepted during the initial key exchange.

- `_recv_seq` and `_send_seq` only ever increment; nothing resets them at `MSG_NEWKEYS`.
- Before encryption, `_recv_packet` only rejects message types above `MSG_KEX_LAST`. `MSG_IGNORE`, `MSG_DEBUG` and `MSG_UNIMPLEMENTED` are processed and advance `_recv_seq`.
- An unknown packet type is answered with `MSG_UNIMPLEMENTED`, so an attacker can also advance our `_send_seq`.
- The connection advertises only `ext-info-c` / `ext-info-s` and never looks for the `kex-strict-*-v00@openssh.com` markers.

**Exploit:** A man-in-the-middle injects an unauthenticated packet such as `MSG_IGNORE` into the plaintext handshake, shifting the receiver's sequence number by one. The attacker then deletes the first encrypted packet after `MSG_NEWKEYS`, typically `MSG_EXT_INFO`, and the counters line up again. With ciphers whose MAC depends on the implicit sequence number (ChaCha20-Poly1305, CBC with EtM MACs), the truncation is undetected. This silently strips `server-sig-algs` (a signature-algorithm downgrade) and enables further handshake manipulation.

```json
{"evidence": [
  {"file": "asyncssh/connection.py", "line": 1404, "quote": "return [b'ext-info-c' if self.is_client() else b'ext-info-s']"},
  {"file": "asyncssh/connection.py", "line": 1555, "quote": "elif pkttype > MSG_KEX_LAST and not self._recv_encryption:"},
  {"file": "asyncssh/connection.py", "line": 1585, "quote": "self.send_packet(MSG_UNIMPLEMENTED, UInt32(seq))"},
  {"file": "asyncssh/connection.py", "line": 1594, "quote": "self._recv_seq = (seq + 1) & 0xffffffff"},
  {"file": "asyncssh/connection.py", "line": 1648, "quote": "self._send_seq = (seq + 1) & 0xffffffff"},
  {"file": "asyncssh/connection.py", "line": 1692, "quote": "self._get_ext_info_kex_alg()"},
  {"file": "asyncssh/connection.py", "line": 2194, "quote": "if b'ext-info-c' in peer_kex_algs and not self._session_id:"},
  {"file": "asyncssh/connection.py", "line": 2199, "quote": "if b'ext-info-s' in peer_kex_algs and not self._session_id:"}
]}
```

## Fix

The patch implements the OpenSSH strict key exchange extension, now with a change at each hinted location:

- **Line 863:** adds a `_strict_kex` flag, initially false.
- **Lines 1401-1404:** `_get_ext_info_kex_alg` is deliberately left unchanged. A new `_get_extra_kex_algs` directly after it returns that result plus `kex-strict-c-v00@openssh.com` (client) or `kex-strict-s-v00@openssh.com` (server). Keeping the old helper means anything that overrides or patches it still works; these lines need no edit for the fix.
- **Line 1548:** while strict kex is on and no receive encryption is active, `MSG_IGNORE`, `MSG_UNIMPLEMENTED` and `MSG_DEBUG` raise `ProtocolError`.
- **Lines 1584-1585** (previously flagged): an unknown packet type in that same phase now raises `ProtocolError` instead of being answered with `MSG_UNIMPLEMENTED`.
- **Lines 1594-1596** (previously flagged): `_recv_seq` is reset to 0 after a received `MSG_NEWKEYS` under strict kex. A receive sequence number that would wrap before encryption starts is also rejected.
- **Line 1648:** `_send_seq` is reset to 0 after sending `MSG_NEWKEYS` under strict kex, with the same wrap check. This replaces the reset I previously put in `send_newkeys`.
- **Line 1692** (previously flagged): `_send_kexinit` calls `_get_extra_kex_algs()`, so the marker is advertised.
- **Lines 2194-2195 and 2199-2200** (the latter previously flagged): on the first KEXINIT, the server looks for the client marker and the client for the server marker, setting `_strict_kex`. If strict kex is on and that KEXINIT was not the very first packet (`_recv_seq != 0`), the connection fails.

Peers that don't advertise the marker see no behaviour change apart from the wrap check, which needs 2^32 unencrypted packets to trigger. The marker is never selected as a kex algorithm because it is not in the local list used for negotiation.

## Patch

```diff
--- a/asyncssh/connection.py
+++ b/asyncssh/connection.py
@@ -860,6 +860,7 @@
         self._kex: Optional[Kex] = None
         self._kexinit_sent = False
         self._kex_complete = False
         self._ignore_first_kex = False
+        self._strict_kex = False
 
         self._gss: Optional[GSSBase] = None
@@ -1402,7 +1403,15 @@
         """Return the kex alg to add if any to request extension info"""
 
         return [b'ext-info-c' if self.is_client() else b'ext-info-s']
 
+    def _get_extra_kex_algs(self) -> List[bytes]:
+        """Return the extra kex algs to add to our key exchange request"""
+
+        strict_kex_alg = b'kex-strict-c-v00@openssh.com' if self.is_client() \
+            else b'kex-strict-s-v00@openssh.com'
+
+        return self._get_ext_info_kex_alg() + [strict_kex_alg]
+
     def _send(self, data: bytes) -> None:
         """Send data to the SSH connection"""
 
@@ -1546,6 +1555,11 @@
             else:
                 skip_reason = 'kex not in progress'
                 exc_reason = 'Key exchange not in progress'
+        elif self._strict_kex and not self._recv_encryption and \
+                MSG_IGNORE <= pkttype <= MSG_DEBUG:
+            skip_reason = 'strict kex violation'
+            exc_reason = 'Strict key exchange violation: ' \
+                         'unexpected packet type %d received' % pkttype
         elif MSG_USERAUTH_FIRST <= pkttype <= MSG_USERAUTH_LAST:
             if self._auth:
                 handler = self._auth
@@ -1581,8 +1595,13 @@
                 raise ProtocolError(str(exc)) from None
 
             if not processed:
-                self.logger.debug1('Unknown packet type %d received', pkttype)
-                self.send_packet(MSG_UNIMPLEMENTED, UInt32(seq))
+                if self._strict_kex and not self._recv_encryption:
+                    exc_reason = 'Strict key exchange violation: ' \
+                                 'unexpected packet type %d received' % pkttype
+                else:
+                    self.logger.debug1('Unknown packet type %d received',
+                                       pkttype)
+                    self.send_packet(MSG_UNIMPLEMENTED, UInt32(seq))
 
         if exc_reason:
             raise ProtocolError(exc_reason)
@@ -1590,8 +1609,15 @@
         if pkttype > MSG_USERAUTH_LAST:
             self._auth_final = True
 
         if self._transport:
-            self._recv_seq = (seq + 1) & 0xffffffff
+            if self._recv_seq == 0xffffffff and not self._recv_encryption:
+                raise ProtocolError('Sequence rollover before kex complete')
+
+            if pkttype == MSG_NEWKEYS and self._strict_kex:
+                self._recv_seq = 0
+            else:
+                self._recv_seq = (seq + 1) & 0xffffffff
+
             self._recv_handler = self._recv_pkthdr
 
         return True
@@ -1645,7 +1671,15 @@
             mac = b''
 
         self._send(packet + mac)
-        self._send_seq = (seq + 1) & 0xffffffff
+
+        if self._send_seq == 0xffffffff and not self._send_encryption:
+            self._send_seq = 0
+            raise ProtocolError('Sequence rollover before kex complete')
+
+        if pkttype == MSG_NEWKEYS and self._strict_kex:
+            self._send_seq = 0
+        else:
+            self._send_seq = (seq + 1) & 0xffffffff
 
         if self._kex_complete:
             self._rekey_bytes_sent += pktlen
@@ -1689,7 +1723,7 @@
 
         kex_algs = expand_kex_algs(self._kex_algs, gss_mechs,
                                    bool(self._server_host_key_algs)) + \
-                   self._get_ext_info_kex_alg()
+                   self._get_extra_kex_algs()
 
         host_key_algs = self._server_host_key_algs or [b'null']
 
@@ -2191,13 +2225,26 @@
         if self.is_server():
             self._client_kexinit = packet.get_consumed_payload()
 
-            if b'ext-info-c' in peer_kex_algs and not self._session_id:
-                self._can_send_ext_info = True
+            if not self._session_id:
+                if b'ext-info-c' in peer_kex_algs:
+                    self._can_send_ext_info = True
+
+                if b'kex-strict-c-v00@openssh.com' in peer_kex_algs:
+                    self._strict_kex = True
         else:
             self._server_kexinit = packet.get_consumed_payload()
 
-            if b'ext-info-s' in peer_kex_algs and not self._session_id:
-                self._can_send_ext_info = True
+            if not self._session_id:
+                if b'ext-info-s' in peer_kex_algs:
+                    self._can_send_ext_info = True
+
+                if b'kex-strict-s-v00@openssh.com' in peer_kex_algs:
+                    self._strict_kex = True
+
+        if self._strict_kex and not self._recv_encryption and \
+                self._recv_seq != 0:
+            raise ProtocolError('Strict key exchange violation: '
+                                'KEXINIT was not the first packet')
 
         if self._kexinit_sent:
             self._kexinit_sent = False
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.8}
```
