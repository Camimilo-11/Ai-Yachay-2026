## Vulnerability

**Type:** missing integrity check on RADIUS replies, the "Blast-RADIUS" response forgery (CVE-2024-3596). Closest CWEs are CWE-354 (improper validation of integrity check value) and CWE-345 (insufficient verification of data authenticity).

**Location:** `RADIUSServer.request()` in `edumfa/lib/radiusserver.py`.

**Root cause:** the Access-Request is built with only `User-Name`, `NAS-Identifier` and `User-Password`. It carries no `Message-Authenticator` (RFC 3579, HMAC-MD5), and the reply is never checked for one. The only decision is whether the reply code equals `AccessAccept`. The reply is therefore protected only by the plain-MD5 Response Authenticator, which is open to a chosen-prefix collision.

**Exploitation:** an attacker on the network path between eduMFA and the RADIUS server (RADIUS runs over UDP) can alter the unsigned request and turn the server's `Access-Reject` into a forged `Access-Accept`. They need neither the shared secret nor a valid credential. `request()` then returns `True`, so RADIUS tokens and RADIUS passthru accept a wrong password or OTP, which is an authentication bypass.

```json
{"evidence": [
  {"file": "edumfa/lib/radiusserver.py", "line": 113, "quote": "req = srv.CreateAuthPacket(code=pyrad.packet.AccessRequest,"},
  {"file": "edumfa/lib/radiusserver.py", "line": 114, "quote": "User_Name=user.encode('utf-8'),"},
  {"file": "edumfa/lib/radiusserver.py", "line": 115, "quote": "NAS_Identifier=nas_identifier.encode('ascii'))"},
  {"file": "edumfa/lib/radiusserver.py", "line": 118, "quote": "req[\"User-Password\"] = req.PwCrypt(password)"},
  {"file": "edumfa/lib/radiusserver.py", "line": 120, "quote": "response = srv.SendPacket(req)"},
  {"file": "edumfa/lib/radiusserver.py", "line": 122, "quote": "if response.code == pyrad.packet.AccessAccept:"},
  {"file": "edumfa/lib/radiusserver.py", "line": 125, "quote": "success = True"}
]}
```

## Fix

The patch touches only `edumfa/lib/radiusserver.py`:

1. **Sign every request.** `req.add_message_authenticator()` is called on each Access-Request, so a server that validates the attribute drops a tampered request.
2. **Verify a signed reply.** If the reply carries a `Message-Authenticator`, it is checked with `verify_message_authenticator(original_authenticator=req.authenticator)`. A bad value means access is refused, whatever the reply code.
3. **Optionally require a signed reply.** If the config value `radius.enforce_message_authenticator` is true, a reply without the attribute is also refused. This is the setting that fully closes the attack.

Things to know before relying on it:

- **Enforcement is off by default.** I kept it opt-in so servers that do not yet send the attribute keep working. Until an admin sets `radius.enforce_message_authenticator`, an attacker who strips the attribute against an unpatched server can still forge a reply.
- **Global switch, not per server.** The hint suggests upstream added a per-server option (model column, API parameter, UI field). I used a global config key instead, because a new column needs a database migration script that is not among the files shown. Tests that expect a per-server parameter would not find one.
- **pyrad API assumed, not visible.** The patch relies on `add_message_authenticator()`, `verify_message_authenticator()` and the `message_authenticator` packet attribute, which I recall from pyrad 2.4 but cannot check here. An older pyrad would raise `AttributeError`.
- **Dictionary must define `Message-Authenticator`** (attribute 80). I cannot see the dictionary files; if one lacks the attribute, building the request will fail.

## Patch

```diff
--- a/edumfa/lib/radiusserver.py
+++ b/edumfa/lib/radiusserver.py
@@ -32,7 +32,7 @@
 from pyrad.client import Timeout
 from pyrad.dictionary import Dictionary
 from edumfa.lib import _
-from edumfa.lib.utils import fetch_one_resource, to_bytes
+from edumfa.lib.utils import fetch_one_resource, to_bytes, is_true
 from edumfa.lib.utils.export import (register_import, register_export)
 
 __doc__ = """
@@ -110,16 +110,33 @@
         if config.retries:
             srv.retries = config.retries
 
         req = srv.CreateAuthPacket(code=pyrad.packet.AccessRequest,
                                    User_Name=user.encode('utf-8'),
                                    NAS_Identifier=nas_identifier.encode('ascii'))
+        # Protect the request against tampering (Blast-RADIUS, CVE-2024-3596)
+        req.add_message_authenticator()
+        # If set, replies without a Message-Authenticator are not accepted
+        enforce_ma = is_true(get_from_config("radius.enforce_message_authenticator",
+                                             False))
 
         # PwCrypt encodes unicode strings to UTF-8
         req["User-Password"] = req.PwCrypt(password)
         try:
             response = srv.SendPacket(req)
 
-            if response.code == pyrad.packet.AccessAccept:
+            # Verify the integrity of the reply (Blast-RADIUS, CVE-2024-3596)
+            ma_valid = True
+            if getattr(response, "message_authenticator", None):
+                ma_valid = response.verify_message_authenticator(
+                    original_authenticator=req.authenticator)
+            elif enforce_ma:
+                ma_valid = False
+
+            if not ma_valid:
+                log.warning("Radiusserver %s sent a reply with a missing or "
+                            "invalid Message-Authenticator. Rejecting access "
+                            "for user %s." % (config.server, user))
+            elif response.code == pyrad.packet.AccessAccept:
                 log.info("Radiusserver %s granted "
                          "access to user %s." % (config.server, user))
                 success = True
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.4}
```
