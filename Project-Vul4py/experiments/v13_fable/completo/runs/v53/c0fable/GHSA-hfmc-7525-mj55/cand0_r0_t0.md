## Vulnerability

**Type:** Missing strict key exchange, the "Terrapin" prefix-truncation attack (CVE-2023-48795; CWE-354 improper validation of integrity check value, CWE-222 truncation of security-relevant information).

**Location:** `asyncssh/connection.py`, in `SSHConnection._recv_packet`, `send_packet`, `_send_kexinit`, `send_newkeys` and `_process_kexinit`. Line numbers in the evidence block are my best estimates, since I could not run tooling; the quotes are verbatim.

**Root cause:** The packet sequence numbers are never reset when new keys take effect, and packets that are not part of the key exchange are accepted before encryption starts.

- Both counters only ever increment (`_recv_seq` in `_recv_packet`, `_send_seq` in `send_packet`), and neither `send_newkeys` nor `_process_newkeys` resets them.
- Before encryption, `_recv_packet` only rejects message types above `MSG_KEX_LAST`. Unauthenticated `MSG_IGNORE`, `MSG_DEBUG`, `MSG_UNIMPLEMENTED` and unknown low-numbered types are processed and bump `_recv_seq`.
- The connection neither advertises nor honours the `kex-strict-c-v00@openssh.com` / `kex-strict-s-v00@openssh.com` markers; `_process_kexinit` only looks for `ext-info-c` / `ext-info-s`.

**Exploit:** A man-in-the-middle injects an unauthenticated packet such as `MSG_IGNORE` into the plaintext handshake. That shifts the receiver's sequence number by one. The attacker then deletes the first encrypted packet after `MSG_NEWKEYS`, typically `MSG_EXT_INFO`, and the counters line up again. With ciphers whose MAC depends on the implicit sequence number (ChaCha20-Poly1305, CBC with EtM MACs), the MAC still verifies, so the truncation is undetected. This silently strips `server-sig-algs` (a signature-algorithm downgrade) and enables further handshake manipulation.

```json
{"evidence": [
  {"file": "asyncssh/connection.py", "line": 1445, "quote": "self._recv_seq = (seq + 1) & 0xffffffff"},
  {"file": "asyncssh/connection.py", "line": 1499, "quote": "self._send_seq = (seq + 1) & 0xffffffff"},
  {"file": "asyncssh/connection.py", "line": 1406, "quote": "elif pkttype > MSG_KEX_LAST and not self._recv_encryption:"},
  {"file": "asyncssh/connection.py", "line": 1255, "quote": "return [b'ext-info-c' if self.is_client() else b'ext-info-s']"},
  {"file": "asyncssh/connection.py", "line": 1543, "quote": "self._get_ext_info_kex_alg()"},
  {"file": "asyncssh/connection.py", "line": 1643, "quote": "self.send_packet(MSG_NEWKEYS)"},
  {"file": "asyncssh/connection.py", "line": 2182, "quote": "if b'ext-info-c' in peer_kex_algs and not self._session_id:"},
  {"file": "asyncssh/connection.py", "line": 2187, "quote": "if b'ext-info-s' in peer_kex_algs and not self._session_id:"}
]}
```

## Fix

The patch implements the OpenSSH strict key exchange extension:

1. **Advertise it.** `_send_kexinit` now appends `kex-strict-c-v00@openssh.com` (client) or `kex-strict-s-v00@openssh.com` (server) to the kex algorithm list. `_get_ext_info_kex_alg` is left untouched; the marker comes from a new helper, `_get_strict_kex_alg`.
2. **Detect it.** `_process_kexinit` sets a new `_strict_kex` flag when the peer's first KEXINIT carries the matching marker. It is only evaluated on the initial exchange (`not self._session_id`).
3. **Require KEXINIT first.** If strict kex is on and the initial KEXINIT did not arrive with receive sequence number 0, the connection fails with `ProtocolError`. This catches packets injected before KEXINIT.
4. **Reject non-kex packets during the initial exchange.** In `_recv_packet`, while strict kex is on and no receive encryption is active, anything other than KEXINIT, NEWKEYS, DISCONNECT or a kex-range message raises `ProtocolError`.
5. **Reset sequence numbers at NEWKEYS.** `_send_seq` is set to 0 right after sending `MSG_NEWKEYS`, and `_recv_seq` is set to 0 after processing a received `MSG_NEWKEYS`. This applies to rekeys too.

Peers that don't advertise the marker see no behaviour change: the flag stays false and the unknown kex name is never selected, because it is absent from the local list used for negotiation.

One caveat: this matches upstream's approach but not necessarily its exact code. In step 4 I reject every non-kex type, which is slightly broader than rejecting only IGNORE/UNIMPLEMENTED/DEBUG.

## Patch

Hunk line numbers are approximate (same caveat as above), so the patch may apply with an offset; context lines are copied from the file.

```diff
--- a/asyncssh/connection.py
+++ b/asyncssh/connection.py
@@ -859,6 +859,7 @@
         self._kex: Optional[Kex] = None
         self._kexinit_sent = False
         self._kex_complete = False
         self._ignore_first_kex = False
+        self._strict_kex = False
 
         self._gss: Optional[GSSBase] = None
@@ -1252,6 +1253,12 @@
     def _get_ext_info_kex_alg(self) -> List[bytes]:
         """Return the kex alg to add if any to request extension info"""
 
         return [b'ext-info-c' if self.is_client() else b'ext-info-s']
 
+    def _get_strict_kex_alg(self) -> List[bytes]:
+        """Return the kex alg to add to request strict key exchange"""
+
+        return [b'kex-strict-c-v00@openssh.com' if self.is_client() else
+                b'kex-strict-s-v00@openssh.com']
+
     def _send(self, data: bytes) -> None:
@@ -1397,6 +1404,11 @@
             else:
                 skip_reason = 'kex not in progress'
                 exc_reason = 'Key exchange not in progress'
+        elif (self._strict_kex and not self._recv_encryption and
+              pkttype not in (MSG_DISCONNECT, MSG_KEXINIT, MSG_NEWKEYS)):
+            skip_reason = 'strict kex violation'
+            exc_reason = 'Strict key exchange violation: ' \
+                         'unexpected packet type %d received' % pkttype
         elif MSG_USERAUTH_FIRST <= pkttype <= MSG_USERAUTH_LAST:
             if self._auth:
                 handler = self._auth
@@ -1441,8 +1453,12 @@
         if pkttype > MSG_USERAUTH_LAST:
             self._auth_final = True
 
         if self._transport:
-            self._recv_seq = (seq + 1) & 0xffffffff
+            if self._strict_kex and pkttype == MSG_NEWKEYS:
+                self._recv_seq = 0
+            else:
+                self._recv_seq = (seq + 1) & 0xffffffff
+
             self._recv_handler = self._recv_pkthdr
 
         return True
@@ -1538,9 +1554,10 @@
         else:
             gss_mechs = []
 
         kex_algs = expand_kex_algs(self._kex_algs, gss_mechs,
                                    bool(self._server_host_key_algs)) + \
-                   self._get_ext_info_kex_alg()
+                   self._get_ext_info_kex_alg() + \
+                   self._get_strict_kex_alg()
 
         host_key_algs = self._server_host_key_algs or [b'null']
 
@@ -1640,8 +1657,11 @@
         next_enc_sc = get_encryption(self._enc_alg_sc, enc_key_sc, iv_sc,
                                      self._mac_alg_sc, mac_key_sc, etm_sc)
 
         self.send_packet(MSG_NEWKEYS)
 
+        if self._strict_kex:
+            self._send_seq = 0
+
         self._extensions_to_send[b'global-requests-ok'] = b''
 
         if self.is_client():
@@ -2177,15 +2197,28 @@
         packet.check_end()
 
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
{"claim": 1, "confidence": 0.72}
```
