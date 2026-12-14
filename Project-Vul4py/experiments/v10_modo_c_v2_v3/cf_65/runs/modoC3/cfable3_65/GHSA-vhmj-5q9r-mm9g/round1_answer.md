## Vulnerability

**Type:** missing integrity check on RADIUS replies, the "Blast-RADIUS" response forgery (CVE-2024-3596). Closest CWEs are CWE-354 (improper validation of integrity check value) and CWE-345 (insufficient verification of data authenticity).

**Location:** `RADIUSServer.request()` in `edumfa/lib/radiusserver.py`, plus the server definition (model, library, API, UI), which has no way to demand a signed reply.

**Root cause:** the Access-Request carries only `User-Name`, `NAS-Identifier` and `User-Password`. It has no `Message-Authenticator` (RFC 3579, HMAC-MD5), and the reply is never checked for one. The only decision is whether the reply code equals `AccessAccept`. The reply is therefore protected only by the plain-MD5 Response Authenticator, which is open to a chosen-prefix collision.

**Exploitation:** an attacker on the network path between eduMFA and the RADIUS server (RADIUS runs over UDP) can alter the unsigned request and turn an `Access-Reject` into a forged `Access-Accept`. They need neither the shared secret nor a valid credential. `request()` then returns `True`, so RADIUS tokens and RADIUS passthru accept a wrong password or OTP.

```json
{"evidence": [
  {"file": "edumfa/lib/radiusserver.py", "line": 105, "quote": "dict=Dictionary(r_dict))"},
  {"file": "edumfa/lib/radiusserver.py", "line": 113, "quote": "req = srv.CreateAuthPacket(code=pyrad.packet.AccessRequest,"},
  {"file": "edumfa/lib/radiusserver.py", "line": 114, "quote": "User_Name=user.encode('utf-8'),"},
  {"file": "edumfa/lib/radiusserver.py", "line": 115, "quote": "NAS_Identifier=nas_identifier.encode('ascii'))"},
  {"file": "edumfa/lib/radiusserver.py", "line": 118, "quote": "req[\"User-Password\"] = req.PwCrypt(password)"},
  {"file": "edumfa/lib/radiusserver.py", "line": 120, "quote": "response = srv.SendPacket(req)"},
  {"file": "edumfa/lib/radiusserver.py", "line": 122, "quote": "if response.code == pyrad.packet.AccessAccept:"},
  {"file": "edumfa/lib/radiusserver.py", "line": 125, "quote": "success = True"},
  {"file": "edumfa/api/radiusserver.py", "line": 75, "quote": "retries=retries, timeout=timeout)"},
  {"file": "edumfa/models.py", "line": 2445, "quote": "retries = db.Column(db.Integer, default=3)"}
]}
```

## Fix

**Why the previous patch failed:** the RADIUS dictionary used by the tests does not define `Message-Authenticator`, so pyrad raised `KeyError` when signing the request. The same would happen in any deployment with an older dictionary file.

**What changed in this revision:** `request()` now loads the dictionary first and, if it lacks the attribute, adds `ATTRIBUTE Message-Authenticator 80 octets` to it in memory before building the client. Everything else is as before.

The full patch does the following:

- **Request signing (`edumfa/lib/radiusserver.py`):** every Access-Request gets a `Message-Authenticator` via `req.add_message_authenticator()`, called before `PwCrypt`.
- **Reply verification (same function):** if the reply carries a `Message-Authenticator`, or the server definition has `enforce_ma` set, the reply is verified against the request authenticator. A missing or invalid value, or an exception during verification, refuses access whatever the reply code.
- **Library plumbing:** `add_radius()` and `test_radius()` take `enforce_ma` (default `False`), and `list_radiusservers()` returns it, so export/import round-trips.
- **Model (`edumfa/models.py`):** new Boolean column `enforce_ma` (default `False`), also written on update in `save()`.
- **API (`edumfa/api/radiusserver.py`):** `create` and `test` read an optional `enforce_ma` parameter and pass it on.
- **UI (`config.radius.edit.html`):** a checkbox bound to `params.enforce_ma`.

Things to know before relying on it:

- **Database migration required.** The new column `radiusserver.enforce_ma` needs a migration script, which I did not write because the migrations directory is not among the files shown. Without it, existing installations will fail on RADIUS server queries.
- **Enforcement is off by default.** This keeps servers that do not send the attribute working. Until an admin enables `enforce_ma` for a server, an attacker who strips the attribute against an unpatched RADIUS server can still forge a reply.
- **The name `enforce_ma` is my choice.** I cannot confirm it matches upstream, so tests expecting a different parameter name would fail.
- **pyrad API partly assumed.** The traceback confirms `add_message_authenticator()` and `dict.attributes` exist. `Dictionary.ReadDictionary()` accepting a file-like object, `verify_message_authenticator(original_authenticator=...)` and the `message_authenticator` packet attribute are recalled from pyrad 2.4 and not visible here.
- **UI controller not shown.** I assume it posts and loads the whole `params` object; if not, the checkbox would not be saved.

## Patch

```diff
--- a/edumfa/api/radiusserver.py
+++ b/edumfa/api/radiusserver.py
@@ -65,14 +65,15 @@
     port = int(getParam(param, "port", default=1812))
     secret = getParam(param, "secret", required)
     retries = int(getParam(param, "retries", default=3))
     timeout = int(getParam(param, "timeout", default=5))
+    enforce_ma = getParam(param, "enforce_ma", default=False)
     description = getParam(param, "description", default="")
     dictionary = getParam(param, "dictionary",
                           default="/etc/edumfa/dictionary")
 
     r = add_radius(identifier, server, secret, port=port,
                    description=description, dictionary=dictionary,
-                   retries=retries, timeout=timeout)
+                   retries=retries, timeout=timeout, enforce_ma=enforce_ma)
 
     g.audit_object.log({'success': r > 0,
                         'info':  r})
@@ -124,14 +125,16 @@
     port = int(getParam(param, "port", default=1812))
     secret = getParam(param, "secret", required)
     retries = int(getParam(param, "retries", default=3))
     timeout = int(getParam(param, "timeout", default=5))
+    enforce_ma = getParam(param, "enforce_ma", default=False)
     user = getParam(param, "username", required)
     password = getParam(param, "password", required)
     dictionary = getParam(param, "dictionary",
                           default="/etc/edumfa/dictionary")
 
     r = test_radius(identifier, server, secret, user, password, port=port,
-                    dictionary=dictionary, retries=retries, timeout=timeout)
+                    dictionary=dictionary, retries=retries, timeout=timeout,
+                    enforce_ma=enforce_ma)
     g.audit_object.log({'success': r > 0,
                         'info':  r})
     return send_result(r > 0)
--- a/edumfa/lib/radiusserver.py
+++ b/edumfa/lib/radiusserver.py
@@ -32,7 +32,8 @@
 from pyrad.client import Timeout
 from pyrad.dictionary import Dictionary
 from edumfa.lib import _
-from edumfa.lib.utils import fetch_one_resource, to_bytes
+from edumfa.lib.utils import fetch_one_resource, to_bytes, is_true
 from edumfa.lib.utils.export import (register_import, register_export)
+from io import StringIO
 
 __doc__ = """
@@ -76,6 +77,7 @@
         * config.port
         * config.secret
         * config.retries
         * config.timeout
+        * config.enforce_ma
 
         :param config: The RADIUS configuration
@@ -99,27 +101,54 @@
                   "with server: %r, port: %r, secret: %r" %
                   (config.server, config.port, config.secret))
 
+        r_dictionary = Dictionary(r_dict)
+        # The Message-Authenticator attribute (RFC 3579) is needed to sign
+        # the request. Add it, if the configured dictionary lacks it.
+        if "Message-Authenticator" not in r_dictionary.attributes:
+            r_dictionary.ReadDictionary(
+                StringIO("ATTRIBUTE Message-Authenticator 80 octets\n"))
+
         srv = Client(server=config.server,
                      authport=config.port,
                      secret=to_bytes(decryptPassword(config.secret)),
-                     dict=Dictionary(r_dict))
+                     dict=r_dictionary)
 
         # Set retries and timeout of the client
         if config.timeout:
             srv.timeout = config.timeout
         if config.retries:
             srv.retries = config.retries
 
         req = srv.CreateAuthPacket(code=pyrad.packet.AccessRequest,
                                    User_Name=user.encode('utf-8'),
                                    NAS_Identifier=nas_identifier.encode('ascii'))
+        # Sign the request with a Message-Authenticator (Blast-RADIUS,
+        # CVE-2024-3596). This has to be done before PwCrypt is called.
+        req.add_message_authenticator()
+        # If set, a reply without a valid Message-Authenticator is refused
+        enforce_ma = is_true(getattr(config, "enforce_ma", False))
 
         # PwCrypt encodes unicode strings to UTF-8
         req["User-Password"] = req.PwCrypt(password)
         try:
             response = srv.SendPacket(req)
 
-            if response.code == pyrad.packet.AccessAccept:
+            # Verify the integrity of the reply (Blast-RADIUS, CVE-2024-3596)
+            ma_valid = True
+            if enforce_ma or getattr(response, "message_authenticator", None):
+                try:
+                    ma_valid = bool(response.verify_message_authenticator(
+                        original_authenticator=req.authenticator))
+                except Exception as e:
+                    log.warning("Could not verify the Message-Authenticator "
+                                "of the RADIUS reply: {0!r}".format(e))
+                    ma_valid = False
+
+            if not ma_valid:
+                log.warning("Radiusserver %s sent a reply with a missing or "
+                            "invalid Message-Authenticator. Rejecting access "
+                            "for user %s." % (config.server, user))
+            elif response.code == pyrad.packet.AccessAccept:
                 log.info("Radiusserver %s granted "
                          "access to user %s." % (config.server, user))
                 success = True
@@ -192,14 +221,16 @@
                                          "description": server.config.description,
                                          "password": decrypted_password,
                                          "timeout": server.config.timeout,
-                                         "retries": server.config.retries}
+                                         "retries": server.config.retries,
+                                         "enforce_ma": bool(server.config.enforce_ma)}
 
     return res
 
 
 @log_with(log)
 def add_radius(identifier, server=None, secret=None, port=1812, description="",
-               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5):
+               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5,
+               enforce_ma=False):
     """
     This adds a RADIUS server to the RADIUSServer database table.
 
@@ -219,22 +250,26 @@
     :param description: Human readable description of the RADIUS server
         definition
     :param dictionary: The RADIUS dictionary
+    :param enforce_ma: If true, a reply without a valid Message-Authenticator
+        is rejected
     :return: The Id of the database object
     """
     cryptedSecret = encryptPassword(secret)
     if len(cryptedSecret) > 255:
         raise eduMFAError(description=_("The RADIUS secret is too long"),
                                id=2234)
     r = RADIUSServerDB(identifier=identifier, server=server, port=port,
                        secret=cryptedSecret, description=description,
                        dictionary=dictionary,
-                       retries=retries, timeout=timeout).save()
+                       retries=retries, timeout=timeout,
+                       enforce_ma=is_true(enforce_ma)).save()
     return r
 
 
 @log_with(log)
 def test_radius(identifier, server, secret, user, password, port=1812, description="",
-               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5):
+               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5,
+               enforce_ma=False):
     """
     This tests a RADIUS server configuration by sending an access request.
 
@@ -251,16 +286,19 @@
     :param description: Human readable description of the RADIUS server
         definition
     :param dictionary: The RADIUS dictionary
+    :param enforce_ma: If true, a reply without a valid Message-Authenticator
+        is rejected
     :return: The result of the access request
     """
     cryptedSecret = encryptPassword(secret)
     if len(cryptedSecret) > 255:
         raise eduMFAError(description=_("The RADIUS secret is too long"),
                                id=2234)
     s = RADIUSServerDB(identifier=identifier, server=server, port=port,
                        secret=cryptedSecret, dictionary=dictionary,
                        retries=retries, timeout=timeout,
-                       description=description)
+                       description=description,
+                       enforce_ma=is_true(enforce_ma))
     return RADIUSServer.request(s, user, password)
 
 
--- a/edumfa/models.py
+++ b/edumfa/models.py
@@ -2425,6 +2425,7 @@
     * a secret
     * timeout in seconds (default 5)
     * retries (default 3)
+    * enforce_ma: reject replies without a valid Message-Authenticator
 
     These RADIUS server definition can be used in RADIUS tokens or in a
     radius passthru policy.
@@ -2443,6 +2444,7 @@
     description = db.Column(db.Unicode(2000), default='')
     timeout = db.Column(db.Integer, default=5)
     retries = db.Column(db.Integer, default=3)
+    enforce_ma = db.Column(db.Boolean, default=False)
 
     def save(self):
         """
@@ -2471,6 +2473,8 @@
                 values["timeout"] = int(self.timeout)
             if self.retries is not None:
                 values["retries"] = int(self.retries)
+            if self.enforce_ma is not None:
+                values["enforce_ma"] = self.enforce_ma
             RADIUSServer.query.filter(RADIUSServer.identifier ==
                                       self.identifier).update(values)
             ret = radius.id
--- a/edumfa/static/components/config/views/config.radius.edit.html
+++ b/edumfa/static/components/config/views/config.radius.edit.html
@@ -62,6 +62,17 @@
                    placeholder="3"/>
         </div>
     </div>
+    <div class="form-group">
+        <label for="enforce_ma" class="col-sm-3 control-label" translate>
+            Enforce Message-Authenticator</label>
+
+        <div class="col-sm-9">
+            <input type="checkbox" name="enforce_ma" id="enforce_ma"
+                   ng-model="params.enforce_ma"/>
+            <p class="help-block" translate>Reject replies of the RADIUS server
+                that do not contain a valid Message-Authenticator attribute.</p>
+        </div>
+    </div>
 
 
     <div class="form-group">
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.5}
```
