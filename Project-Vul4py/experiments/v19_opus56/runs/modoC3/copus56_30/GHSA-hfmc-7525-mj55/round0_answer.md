## Vulnerability

**Type:** SSH prefix truncation, known as the "Terrapin" attack (CVE-2023-48795). It maps to CWE-354 (Improper Validation of Integrity Check Value) and CWE-222 (Truncation of Security-relevant Information).

**Location:** `asyncssh/connection.py`, in `_recv_packet`, `send_packet`, `_send_kexinit` and `_process_kexinit`.

**Root cause:**
- Packets received before encryption is enabled are taken from the wire with no integrity protection, but they still advance the receive sequence number.
- The sequence number is always incremented and never reset when new keys take effect. The implicit counter used for the encrypted channel therefore depends on how many unauthenticated packets came before it.
- Unexpected packets during the handshake are tolerated. An unknown type only produces a log message and an `MSG_UNIMPLEMENTED` reply.
- The key exchange advertises only the ext-info marker. The peers never negotiate the "strict kex" countermeasure (`kex-strict-c-v00@openssh.com` / `kex-strict-s-v00@openssh.com`).

**Exploitation:** 
1. A man-in-the-middle injects an extra plaintext packet, such as `MSG_IGNORE`, before `NEWKEYS`. This raises the victim's receive counter by one.
2. The attacker then drops the first encrypted packet sent to that victim, typically `MSG_EXT_INFO`.
3. The counters line up again, so with susceptible modes (ChaCha20-Poly1305, and CBC with encrypt-then-MAC) the deletion can go undetected.
4. This silently removes security-relevant negotiation data, such as `server-sig-algs`.

```json
{"evidence": [
  {"file": "asyncssh/connection.py", "line": 1517, "quote": "packet_data = self._packet[4:] + rest"},
  {"file": "asyncssh/connection.py", "line": 1584, "quote": "self.logger.debug1('Unknown packet type %d received', pkttype)"},
  {"file": "asyncssh/connection.py", "line": 1585, "quote": "self.send_packet(MSG_UNIMPLEMENTED, UInt32(seq))"},
  {"file": "asyncssh/connection.py", "line": 1594, "quote": "self._recv_seq = (seq + 1) & 0xffffffff"},
  {"file": "asyncssh/connection.py", "line": 1618, "quote": "if self._send_encryption and pkttype not in (MSG_IGNORE, MSG_EXT_INFO):"},
  {"file": "asyncssh/connection.py", "line": 1648, "quote": "self._send_seq = (seq + 1) & 0xffffffff"},
  {"file": "asyncssh/connection.py", "line": 1404, "quote": "return [b'ext-info-c' if self.is_client() else b'ext-info-s']"},
  {"file": "asyncssh/connection.py", "line": 1692, "quote": "self._get_ext_info_kex_alg()"},
  {"file": "asyncssh/connection.py", "line": 2194, "quote": "if b'ext-info-c' in peer_kex_algs and not self._session_id:"},
  {"file": "asyncssh/connection.py", "line": 2199, "quote": "if b'ext-info-s' in peer_kex_algs and not self._session_id:"}
]}
```

## Fix

The patch implements the OpenSSH "strict kex" extension:

- **Negotiation:** Each side adds its strict-kex marker to the key exchange algorithm list. Strict mode turns on when the peer's initial KEXINIT carries the matching marker. The markers are not added to the list used to choose an algorithm, so they can never be selected.
- **No injected packets:** In strict mode, the peer's KEXINIT must be the first packet. `MSG_IGNORE`, `MSG_UNIMPLEMENTED`, `MSG_DEBUG` and unknown packet types end the connection if they arrive before encryption is active.
- **Sequence reset:** In strict mode, the send and receive sequence numbers return to 0 after every `NEWKEYS`, including on rekey. Counter shifts from the plaintext phase cannot carry over into the encrypted channel.
- **Rollover check:** A sequence number that wraps before encryption is active is now a protocol error, in both modes.

**Compatibility:** Peers that do not advertise strict kex keep the previous behaviour, apart from the rollover check. AsyncSSH's automatic `MSG_IGNORE` packets are only sent once encryption is active, so they do not break the strict rules.

**Remaining limit:** The attack is only prevented when both peers support strict kex. Connections to unpatched peers using susceptible ciphers remain exposed. Disabling those ciphers would close that gap but would reduce interoperability.

## Patch

```diff
--- a/asyncssh/connection.py
+++ b/asyncssh/connection.py
@@ -861,6 +861,7 @@
         self._kexinit_sent = False
         self._kex_complete = False
         self._ignore_first_kex = False
+        self._strict_kex = False
 
         self._gss: Optional[GSSBase] = None
         self._gss_kex = False
@@ -1403,6 +1404,16 @@
 
         return [b'ext-info-c' if self.is_client() else b'ext-info-s']
 
+    def _get_extra_kex_algs(self) -> List[bytes]:
+        """Return the extra kex algs to add"""
+
+        if self.is_client():
+            strict_kex_alg = b'kex-strict-c-v00@openssh.com'
+        else:
+            strict_kex_alg = b'kex-strict-s-v00@openssh.com'
+
+        return self._get_ext_info_kex_alg() + [strict_kex_alg]
+
     def _send(self, data: bytes) -> None:
         """Send data to the SSH connection"""
 
@@ -1546,6 +1557,11 @@
             else:
                 skip_reason = 'kex not in progress'
                 exc_reason = 'Key exchange not in progress'
+        elif (self._strict_kex and not self._recv_encryption and
+              MSG_IGNORE <= pkttype <= MSG_DEBUG):
+            skip_reason = 'strict kex violation'
+            exc_reason = 'Strict key exchange violation: ' \
+                         'unexpected packet type %d received' % pkttype
         elif MSG_USERAUTH_FIRST <= pkttype <= MSG_USERAUTH_LAST:
             if self._auth:
                 handler = self._auth
@@ -1581,17 +1597,29 @@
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
 
         if pkttype > MSG_USERAUTH_LAST:
             self._auth_final = True
 
         if self._transport:
-            self._recv_seq = (seq + 1) & 0xffffffff
+            if seq == 0xffffffff and not self._recv_encryption:
+                raise ProtocolError('Sequence rollover before kex complete')
+
+            if pkttype == MSG_NEWKEYS and self._strict_kex:
+                self._recv_seq = 0
+            else:
+                self._recv_seq = (seq + 1) & 0xffffffff
+
             self._recv_handler = self._recv_pkthdr
 
         return True
@@ -1645,7 +1673,15 @@
             mac = b''
 
         self._send(packet + mac)
-        self._send_seq = (seq + 1) & 0xffffffff
+
+        if seq == 0xffffffff and not self._send_encryption:
+            self._send_seq = 0
+            raise ProtocolError('Sequence rollover before kex complete')
+
+        if pkttype == MSG_NEWKEYS and self._strict_kex:
+            self._send_seq = 0
+        else:
+            self._send_seq = (seq + 1) & 0xffffffff
 
         if self._kex_complete:
             self._rekey_bytes_sent += pktlen
@@ -1689,7 +1725,7 @@
 
         kex_algs = expand_kex_algs(self._kex_algs, gss_mechs,
                                    bool(self._server_host_key_algs)) + \
-                   self._get_ext_info_kex_alg()
+                   self._get_extra_kex_algs()
 
         host_key_algs = self._server_host_key_algs or [b'null']
 
@@ -2191,13 +2227,26 @@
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
+        if (self._strict_kex and not self._recv_encryption and
+                self._recv_seq != 0):
+            raise ProtocolError('Strict key exchange violation: '
+                                'KEXINIT was not the first packet')
 
         if self._kexinit_sent:
             self._kexinit_sent = False
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.93}
```
