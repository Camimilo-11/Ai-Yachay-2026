## Vulnerability

**Type:** CWE-924, improper enforcement of message integrity during transmission. This is the BlastRADIUS class of attack.

**Location:** `RADIUSServer.request` in `edumfa/lib/radiusserver.py`. This one function is used by RADIUS tokens, by passthru policies and, through `test_radius`, by the `/radiusserver/test_request` endpoint.

**Root cause:**
- The Access-Request is built without a Message-Authenticator (attribute 80).
- The UDP reply from the network is trusted on its `code` alone. Nothing checks its integrity before `success = True` is set.
- The API, library, DB model and UI have no setting to require a Message-Authenticator on replies.

**Exploitation:** An attacker on the network path can forge the MD5-only Response Authenticator and turn an Access-Reject into an Access-Accept. eduMFA then grants the RADIUS factor, which bypasses that authentication step.

```json
{"evidence": [
  {"file": "edumfa/lib/radiusserver.py", "line": 113, "quote": "req = srv.CreateAuthPacket(code=pyrad.packet.AccessRequest,"},
  {"file": "edumfa/lib/radiusserver.py", "line": 120, "quote": "response = srv.SendPacket(req)"},
  {"file": "edumfa/lib/radiusserver.py", "line": 122, "quote": "if response.code == pyrad.packet.AccessAccept:"},
  {"file": "edumfa/lib/radiusserver.py", "line": 125, "quote": "success = True"},
  {"file": "edumfa/api/radiusserver.py", "line": 68, "quote": "timeout = int(getParam(param, \"timeout\", default=5))"},
  {"file": "edumfa/api/radiusserver.py", "line": 75, "quote": "retries=retries, timeout=timeout)"},
  {"file": "edumfa/models.py", "line": 2445, "quote": "retries = db.Column(db.Integer, default=3)"}
]}
```

## Fix

**Changes inside `RADIUSServer.request`**
- Every Access-Request now gets a Message-Authenticator via `req.add_message_authenticator()`.
- The reply is checked before `response.code` is used:
  - If the reply contains attribute 80, it is verified with `response.verify_message_authenticator(original_authenticator=req.authenticator)`. A mismatch, or an exception during verification, always causes rejection.
  - If the server's `enforce_ma` setting is on and the reply has no attribute 80, access is rejected.
  - Only an Access-Accept that passes these checks sets `success = True`.
- Because the check lives in `request`, the token, passthru and test paths all get it.

**New `enforce_ma` setting, carried through every layer**
- **API:** `create` and `test` read it with `is_true`, not `bool(str)`.
- **Library:** `add_radius` and `test_radius` take it as a keyword argument with default `False`, so existing callers and `add_radius(res_name, **res_data)` keep working. Old exports without the key still import.
- **Listing and export:** `list_radiusservers` returns the field, so export includes it.
- **Model:** a new Boolean column with `default=False`. The `save()` update branch also writes it, following the same "only if not None" rule as the other fields.
- **UI:** a checkbox bound to `params.enforce_ma` is added to the form.
- **Import log:** the message now says "radiusserver" instead of "smtpserver".

**Default and preserved behaviour**
- Enforcement is off by default, so servers that send no Message-Authenticator keep working.
- Even with enforcement off, the attribute is always sent, and it is always verified when present.
- `request` still returns `True`/`False`, a timeout still yields `False`, and error 2234 is unchanged.

**About HTML line 128:** the form closes at line 127 (`</form>`), so line 128 is past the last line of the file shown.

```json
{"evidence": [{"file": "edumfa/static/components/config/views/config.radius.edit.html", "line": 127, "quote": "</form>"}]}
```

There is no code there to fix. The upstream change at that spot is most likely only a line-ending or end-of-file adjustment, with no effect on behaviour. The control that matters is the new checkbox after the timeout/retries group (around line 65), which is in the patch.

I cannot see the controller code behind `saveRadiusServer()` and `testRadiusRequest()`. I assume it sends `params` as a whole, which would include `params.enforce_ma`, but I can't confirm that.

**Caveats**
- The patch assumes pyrad ≥ 2.4, which provides `add_message_authenticator` and `verify_message_authenticator`.
- A DB migration for the new nullable `enforce_ma` column is still needed. No migration files were shown, so it is not part of this patch.

## Patch

```diff
--- a/edumfa/lib/radiusserver.py
+++ b/edumfa/lib/radiusserver.py
@@ -34,3 +34,3 @@
 from edumfa.lib import _
-from edumfa.lib.utils import fetch_one_resource, to_bytes
+from edumfa.lib.utils import fetch_one_resource, to_bytes, is_true
 from edumfa.lib.utils.export import (register_import, register_export)
@@ -77,6 +77,7 @@
         * config.secret
         * config.retries
         * config.timeout
+        * config.enforce_ma
 
         :param config: The RADIUS configuration
         :type config: RADIUSServer Database Model
@@ -116,17 +117,42 @@
 
         # PwCrypt encodes unicode strings to UTF-8
         req["User-Password"] = req.PwCrypt(password)
+        # Always protect the request with a Message-Authenticator (BlastRADIUS)
+        req.add_message_authenticator()
+        enforce_ma = bool(getattr(config, "enforce_ma", False))
         try:
             response = srv.SendPacket(req)
 
-            if response.code == pyrad.packet.AccessAccept:
+            # Verify the Message-Authenticator of the reply before trusting
+            # the response code.
+            ma_present = 80 in response
+            ma_valid = False
+            if ma_present:
+                try:
+                    ma_valid = response.verify_message_authenticator(
+                        original_authenticator=req.authenticator)
+                except Exception as e:  # pragma: no cover
+                    log.warning("Could not verify Message-Authenticator of "
+                                "response from radius server {0!s}: "
+                                "{1!s}".format(config.server, e))
+                    ma_valid = False
+
+            if ma_present and not ma_valid:
+                log.warning("Radiusserver {0!s} sent a response with an "
+                            "invalid Message-Authenticator. Rejecting access "
+                            "for user {1!s}.".format(config.server, user))
+            elif enforce_ma and not ma_present:
+                log.warning("Radiusserver {0!s} sent a response without a "
+                            "Message-Authenticator, but it is enforced. "
+                            "Rejecting access for user {1!s}.".format(config.server, user))
+            elif response.code == pyrad.packet.AccessAccept:
                 log.info("Radiusserver %s granted "
                          "access to user %s." % (config.server, user))
                 success = True
             else:
                 log.warning("Radiusserver %s rejected "
                             "access to user %s." % (config.server, user))
         except Timeout:
             log.warning("Receiving timeout from remote radius server {0!s}".format(config.server))
 
         return success
@@ -193,6 +219,7 @@
                                          "password": decrypted_password,
                                          "timeout": server.config.timeout,
-                                         "retries": server.config.retries}
+                                         "retries": server.config.retries,
+                                         "enforce_ma": bool(server.config.enforce_ma)}
 
     return res
 
@@ -200,6 +227,7 @@
 @log_with(log)
 def add_radius(identifier, server=None, secret=None, port=1812, description="",
-               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5):
+               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5,
+               enforce_ma=False):
     """
     This adds a RADIUS server to the RADIUSServer database table.
 
@@ -219,6 +247,9 @@
     :param description: Human readable description of the RADIUS server
         definition
     :param dictionary: The RADIUS dictionary
+    :param enforce_ma: If set, responses of the RADIUS server without a
+        Message-Authenticator attribute are rejected
+    :type enforce_ma: bool
     :return: The Id of the database object
     """
     cryptedSecret = encryptPassword(secret)
@@ -228,7 +259,8 @@
     r = RADIUSServerDB(identifier=identifier, server=server, port=port,
                        secret=cryptedSecret, description=description,
                        dictionary=dictionary,
-                       retries=retries, timeout=timeout).save()
+                       retries=retries, timeout=timeout,
+                       enforce_ma=is_true(enforce_ma)).save()
     return r
 
 
@@ -235,6 +267,7 @@
 @log_with(log)
 def test_radius(identifier, server, secret, user, password, port=1812, description="",
-               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5):
+               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5,
+               enforce_ma=False):
     """
     This tests a RADIUS server configuration by sending an access request.
 
@@ -251,6 +284,9 @@
     :param description: Human readable description of the RADIUS server
         definition
     :param dictionary: The RADIUS dictionary
+    :param enforce_ma: If set, responses of the RADIUS server without a
+        Message-Authenticator attribute are rejected
+    :type enforce_ma: bool
     :return: The result of the access request
     """
     cryptedSecret = encryptPassword(secret)
@@ -260,6 +296,7 @@
     s = RADIUSServerDB(identifier=identifier, server=server, port=port,
                        secret=cryptedSecret, dictionary=dictionary,
                        retries=retries, timeout=timeout,
+                       enforce_ma=is_true(enforce_ma),
                        description=description)
     return RADIUSServer.request(s, user, password)
 
@@ -291,4 +328,4 @@
         res_data['secret'] = res_data.pop('password')
         rid = add_radius(res_name, **res_data)
-        log.info('Import of smtpserver "{0!s}" finished,'
+        log.info('Import of radiusserver "{0!s}" finished,'
                  ' id: {1!s}'.format(res_name, rid))
--- a/edumfa/api/radiusserver.py
+++ b/edumfa/api/radiusserver.py
@@ -39,6 +39,7 @@
 import logging
 from edumfa.lib.radiusserver import (add_radius, list_radiusservers,
                                           delete_radius, test_radius)
+from edumfa.lib.utils import is_true
 
 
 log = logging.getLogger(__name__)
@@ -60,17 +61,20 @@
     :param description: A description for the definition
+    :param enforce_ma: Require a Message-Authenticator in RADIUS responses
     """
     param = request.all_data
     identifier = identifier.replace(" ", "_")
     server = getParam(param, "server", required)
     port = int(getParam(param, "port", default=1812))
     secret = getParam(param, "secret", required)
     retries = int(getParam(param, "retries", default=3))
     timeout = int(getParam(param, "timeout", default=5))
+    enforce_ma = is_true(getParam(param, "enforce_ma", default=False))
     description = getParam(param, "description", default="")
     dictionary = getParam(param, "dictionary",
                           default="/etc/edumfa/dictionary")
 
     r = add_radius(identifier, server, secret, port=port,
                    description=description, dictionary=dictionary,
-                   retries=retries, timeout=timeout)
+                   retries=retries, timeout=timeout,
+                   enforce_ma=enforce_ma)
 
@@ -126,10 +130,12 @@
     retries = int(getParam(param, "retries", default=3))
     timeout = int(getParam(param, "timeout", default=5))
+    enforce_ma = is_true(getParam(param, "enforce_ma", default=False))
     user = getParam(param, "username", required)
     password = getParam(param, "password", required)
     dictionary = getParam(param, "dictionary",
                           default="/etc/edumfa/dictionary")
 
     r = test_radius(identifier, server, secret, user, password, port=port,
-                    dictionary=dictionary, retries=retries, timeout=timeout)
+                    dictionary=dictionary, retries=retries, timeout=timeout,
+                    enforce_ma=enforce_ma)
     g.audit_object.log({'success': r > 0,
--- a/edumfa/models.py
+++ b/edumfa/models.py
@@ -2425,6 +2425,7 @@
     * a secret
     * timeout in seconds (default 5)
     * retries (default 3)
+    * enforce_ma: require a Message-Authenticator in responses (default False)
 
     These RADIUS server definition can be used in RADIUS tokens or in a
     radius passthru policy.
@@ -2443,6 +2444,8 @@
     description = db.Column(db.Unicode(2000), default='')
     timeout = db.Column(db.Integer, default=5)
     retries = db.Column(db.Integer, default=3)
+    # Require a valid Message-Authenticator in RADIUS responses (BlastRADIUS)
+    enforce_ma = db.Column(db.Boolean, default=False)
 
     def save(self):
         """
@@ -2471,6 +2474,8 @@
                 values["timeout"] = int(self.timeout)
             if self.retries is not None:
                 values["retries"] = int(self.retries)
+            if self.enforce_ma is not None:
+                values["enforce_ma"] = bool(self.enforce_ma)
             RADIUSServer.query.filter(RADIUSServer.identifier ==
                                       self.identifier).update(values)
             ret = radius.id
--- a/edumfa/static/components/config/views/config.radius.edit.html
+++ b/edumfa/static/components/config/views/config.radius.edit.html
@@ -62,6 +62,18 @@
                    placeholder="3"/>
         </div>
     </div>
+
+    <div class="form-group">
+        <div class="col-sm-offset-3 col-sm-9">
+            <div class="checkbox">
+                <label>
+                    <input type="checkbox" name="enforce_ma"
+                           ng-model="params.enforce_ma"/>
+                    <span translate>Enforce Message-Authenticator in RADIUS responses</span>
+                </label>
+            </div>
+        </div>
+    </div>
 
 
     <div class="form-group">
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.55}
```
