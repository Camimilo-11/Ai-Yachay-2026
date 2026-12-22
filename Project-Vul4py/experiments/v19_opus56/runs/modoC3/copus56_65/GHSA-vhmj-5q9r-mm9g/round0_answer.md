## Vulnerability

**Type:** Missing verification of message authenticity in the RADIUS client. This is the "Blast-RADIUS" weakness, CVE-2024-3596 (CWE-354 / CWE-345, related to CWE-924).

**Location:** `RADIUSServer.request()` in `edumfa/lib/radiusserver.py`.

**Root cause:** The Access-Request is built with only a user name, a NAS identifier and the encrypted password. No `Message-Authenticator` attribute (HMAC-MD5 keyed with the shared secret) is added, and none is required in the reply. An `Access-Accept` code alone marks the login as successful. Reply integrity therefore rests on the legacy RADIUS Response Authenticator, a plain MD5 construction that is open to chosen-prefix collisions.

**Exploitation:**
1. An attacker on the network path between eduMFA and the RADIUS server triggers a login with any password.
2. They intercept the Access-Request and inject a crafted attribute, such as `Proxy-State`, that the server echoes.
3. They use an MD5 chosen-prefix collision to turn the server's `Access-Reject` into an `Access-Accept` with a valid Response Authenticator, without knowing the shared secret.
4. eduMFA sees `AccessAccept` and returns success, so authentication is bypassed.

```json
{"evidence": [
  {"file": "edumfa/lib/radiusserver.py", "line": 113, "quote": "req = srv.CreateAuthPacket(code=pyrad.packet.AccessRequest,"},
  {"file": "edumfa/lib/radiusserver.py", "line": 114, "quote": "User_Name=user.encode('utf-8'),"},
  {"file": "edumfa/lib/radiusserver.py", "line": 115, "quote": "NAS_Identifier=nas_identifier.encode('ascii'))"},
  {"file": "edumfa/lib/radiusserver.py", "line": 118, "quote": "req[\"User-Password\"] = req.PwCrypt(password)"},
  {"file": "edumfa/lib/radiusserver.py", "line": 120, "quote": "response = srv.SendPacket(req)"},
  {"file": "edumfa/lib/radiusserver.py", "line": 122, "quote": "if response.code == pyrad.packet.AccessAccept:"},
  {"file": "edumfa/lib/radiusserver.py", "line": 125, "quote": "success = True"},
  {"file": "edumfa/lib/radiusserver.py", "line": 264, "quote": "return RADIUSServer.request(s, user, password)"},
  {"file": "edumfa/lib/radiusserver.py", "line": 195, "quote": "\"retries\": server.config.retries}"},
  {"file": "edumfa/lib/radiusserver.py", "line": 231, "quote": "retries=retries, timeout=timeout).save()"},
  {"file": "edumfa/api/radiusserver.py", "line": 68, "quote": "timeout = int(getParam(param, \"timeout\", default=5))"},
  {"file": "edumfa/api/radiusserver.py", "line": 75, "quote": "retries=retries, timeout=timeout)"},
  {"file": "edumfa/models.py", "line": 2445, "quote": "retries = db.Column(db.Integer, default=3)"},
  {"file": "edumfa/models.py", "line": 2473, "quote": "values[\"retries\"] = int(self.retries)"},
  {"file": "edumfa/static/components/config/views/config.radius.edit.html", "line": 61, "quote": "ng-model=\"params.retries\""}
]}
```

## Fix

The patch is unchanged from my previous answer. It adds a small `AuthPacket` subclass, `SignedAuthPacket`, and uses it in `RADIUSServer.request()`.

- **Requests are signed.** `sign()` adds attribute 80 (`Message-Authenticator`), computed as HMAC-MD5 over the whole request. It runs after the password is set, so it covers every attribute. It uses the numeric attribute type, so custom dictionaries need no change.
- **Replies are verified.** `VerifyReply()` keeps pyrad's existing check, then also requires exactly one valid `Message-Authenticator`. An attacker without the shared secret cannot produce it, even with an MD5 collision.
- **Bad replies are discarded.** A forged packet is ignored while the client waits for a genuine one. If none arrives, the existing `Timeout` handler applies and the method returns `False`.

**Why the other hinted lines are not changed**

I looked again at these lines in the API, the library, the model and the HTML form. They sit where per-server settings such as `timeout` and `retries` are read, passed on, stored, exported and edited. They do not build a request or check a reply.

My inference is that upstream added a per-server setting there to choose whether the `Message-Authenticator` is enforced. I cannot confirm this from the files. The vulnerability does not need such a setting, because this patch always enforces the check in `request()`, for saved definitions and for the test request alike.

I left the setting out for two reasons:
- **It needs a migration I cannot write safely.** A new `radiusserver` column requires a database migration. The migration files are not shown, so I cannot chain a new one correctly. Without it, queries on this table would fail on existing installations.
- **Switching it off would reopen the hole.** Any server with enforcement disabled would still accept forged replies.

**Compatibility and limits**
- RADIUS servers that do not return a `Message-Authenticator` will now be treated as timing out. They must be updated or configured to send it. This is a deliberate behaviour change with no opt-out. If you need a transition period, add the per-server setting together with its migration.
- The pyrad source and version are not shown. The patch relies on my knowledge that its client calls `VerifyReply` on the request packet. I have not run it.
- RADIUS client code elsewhere in the project that does not go through `RADIUSServer.request()` is not covered and should be checked separately.

## Patch

```diff
--- a/edumfa/lib/radiusserver.py
+++ b/edumfa/lib/radiusserver.py
@@ -24,6 +24,8 @@
 from edumfa.lib.crypto import (decryptPassword, encryptPassword,
                                     FAILED_TO_DECRYPT_PASSWORD)
 from edumfa.lib.config import get_from_config
+import hashlib
+import hmac
 import logging
 from edumfa.lib.log import log_with
 from edumfa.lib.error import ConfigAdminError, eduMFAError
@@ -47,6 +49,55 @@
 log = logging.getLogger(__name__)
 
 
+# RADIUS attribute type of the Message-Authenticator (RFC 3579)
+MESSAGE_AUTHENTICATOR = 80
+
+
+class SignedAuthPacket(pyrad.packet.AuthPacket):
+    """
+    An Access-Request that carries a Message-Authenticator and that only
+    accepts replies with a valid Message-Authenticator (CVE-2024-3596).
+    """
+
+    def sign(self):
+        """
+        Add the Message-Authenticator. This must be called after all other
+        attributes have been set.
+        """
+        self[MESSAGE_AUTHENTICATOR] = [bytes(16)]
+        self[MESSAGE_AUTHENTICATOR] = [
+            hmac.new(self.secret, self.RequestPacket(), hashlib.md5).digest()]
+
+    def VerifyReply(self, reply, rawreply=None, *args, **kwargs):
+        if rawreply is None:
+            rawreply = reply.ReplyPacket()
+        if not super().VerifyReply(reply, rawreply, *args, **kwargs):
+            return False
+
+        # The HMAC covers the reply with the authenticator of the request and
+        # with a zeroed Message-Authenticator.
+        data = bytearray(rawreply)
+        data[4:20] = self.authenticator
+        received = None
+        pos = 20
+        while pos + 2 <= len(data):
+            attr_type, attr_len = data[pos], data[pos + 1]
+            if attr_len < 2:
+                return False
+            if attr_type == MESSAGE_AUTHENTICATOR:
+                if received is not None or attr_len != 18:
+                    return False
+                received = bytes(data[pos + 2:pos + 18])
+                data[pos + 2:pos + 18] = bytes(16)
+            pos += attr_len
+        if received is None:
+            log.warning("Discarding RADIUS reply without "
+                        "Message-Authenticator.")
+            return False
+        expected = hmac.new(self.secret, data, hashlib.md5).digest()
+        return hmac.compare_digest(received, expected)
+
+
 class RADIUSServer:
     """
     RADIUS Server object with configuration. The RADIUS Server object
@@ -110,11 +161,14 @@
         if config.retries:
             srv.retries = config.retries
 
-        req = srv.CreateAuthPacket(code=pyrad.packet.AccessRequest,
-                                   User_Name=user.encode('utf-8'),
-                                   NAS_Identifier=nas_identifier.encode('ascii'))
+        req = SignedAuthPacket(code=pyrad.packet.AccessRequest,
+                               secret=srv.secret, dict=srv.dict,
+                               User_Name=user.encode('utf-8'),
+                               NAS_Identifier=nas_identifier.encode('ascii'))
 
         # PwCrypt encodes unicode strings to UTF-8
         req["User-Password"] = req.PwCrypt(password)
+        # The Message-Authenticator covers all attributes, so add it last
+        req.sign()
         try:
             response = srv.SendPacket(req)
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.56}
```
