## Vulnerability

**Type:** CWE-924, improper enforcement of message integrity during transmission. This is the BlastRADIUS class of weakness.

**Location:** `RADIUSServer.request` in `edumfa/lib/radiusserver.py`. RADIUS tokens and passthru use this function, and so does the test endpoint, through `test_radius`.

**Root cause:**
- The Access-Request is built without a Message-Authenticator (attribute 80).
- The UDP reply is trusted on its code alone. The code only compares the reply code to `AccessAccept` before setting `success = True`.
- No layer offers a setting to require a Message-Authenticator in replies. That covers the API, the library, the DB model and the UI.

**Exploitation:** An attacker on the network path can forge the MD5-only Response Authenticator. This turns an Access-Reject into an Access-Accept, and the RADIUS factor is bypassed.

```json
{"evidence": [
  {"file": "edumfa/lib/radiusserver.py", "line": 113, "quote": "req = srv.CreateAuthPacket(code=pyrad.packet.AccessRequest,"},
  {"file": "edumfa/lib/radiusserver.py", "line": 120, "quote": "response = srv.SendPacket(req)"},
  {"file": "edumfa/lib/radiusserver.py", "line": 122, "quote": "if response.code == pyrad.packet.AccessAccept:"},
  {"file": "edumfa/lib/radiusserver.py", "line": 125, "quote": "success = True"},
  {"file": "edumfa/lib/radiusserver.py", "line": 105, "quote": "dict=Dictionary(r_dict))"},
  {"file": "edumfa/api/radiusserver.py", "line": 68, "quote": "timeout = int(getParam(param, \"timeout\", default=5))"},
  {"file": "edumfa/models.py", "line": 2445, "quote": "retries = db.Column(db.Integer, default=3)"}
]}
```

## Fix

**Why the previous patch failed:** pyrad's `add_message_authenticator()` looks up the attribute by its name, `Message-Authenticator`, in the RADIUS dictionary. The dictionary used by the tests does not define it, which caused the `KeyError`. Real deployments with minimal dictionaries would fail in the same way.

**Changes in `RADIUSServer.request`:**
- **Dictionary:** the dictionary is now built first. If it lacks `Message-Authenticator`, the standard definition (`ATTRIBUTE Message-Authenticator 80 octets`, RFC 3579) is added with the public `Dictionary.ReadDictionary` from an in-memory file. Dictionaries that already define it are not touched.
- **Request:** every Access-Request gets a Message-Authenticator via `req.add_message_authenticator()`.
- **Reply check, done before `response.code` is used:**
  - If attribute 80 is present, it is verified with `response.verify_message_authenticator(original_authenticator=req.authenticator)`.
  - A mismatch, or any error during verification, means reject.
  - If `enforce_ma` is set and the attribute is missing, the reply is rejected.
  - Only an Access-Accept that passes these checks sets `success = True`.
- Because the check lives in `request`, every caller gets it.

**The new `enforce_ma` setting, through every layer:**
- **API:** `create` and `test` parse it with `is_true`.
- **Library:** `add_radius` and `test_radius` take it as a keyword argument with default `False`. So existing callers keep working, and so does `add_radius(res_name, **res_data)` when importing old exports.
- **List and export:** `list_radiusservers` returns it, so export includes it.
- **Model:** a new Boolean column with `default=False`. The update branch of `save()` writes it under the existing "not None" rule.
- **UI:** a checkbox for it.
- **Import log:** the message now says "radiusserver" instead of "smtpserver".

**Default behaviour:** enforcement is off by default, so servers that send no Message-Authenticator keep working. Even then, the attribute is always sent, and it is always verified when present. A timeout still returns `False`, and error 2234 is unchanged.

**Assumptions and limits:**
- The patch needs pyrad with Message-Authenticator support. The traceback shows the installed pyrad calls `add_message_authenticator`, so that is in place.
- A DB migration for the new nullable column is still needed. No migration files were shown, so it is not included here.
- I cannot see the controller code behind `saveRadiusServer()` and `testRadiusRequest()`. I assume it sends the whole `params` object, but I could not confirm it.

## Patch

```diff
--- a/edumfa/lib/radiusserver.py
+++ b/edumfa/lib/radiusserver.py
@@ -27,9 +27,10 @@
 import logging
+import io
 from edumfa.lib.log import log_with
 from edumfa.lib.error import ConfigAdminError, eduMFAError
 import pyrad.packet
 from pyrad.client import Client
 from pyrad.client import Timeout
 from pyrad.dictionary import Dictionary
 from edumfa.lib import _
-from edumfa.lib.utils import fetch_one_resource, to_bytes
+from edumfa.lib.utils import fetch_one_resource, to_bytes, is_true
@@ -78,3 +79,4 @@
         * config.retries
         * config.timeout
+        * config.enforce_ma
 
@@ -101,8 +103,17 @@
 
+        radius_dict = Dictionary(r_dict)
+        # Make sure the Message-Authenticator attribute (RFC 3579, type 80)
+        # is known, even if the configured dictionary does not define it.
+        try:
+            radius_dict.attributes["Message-Authenticator"]
+        except KeyError:
+            radius_dict.ReadDictionary(io.StringIO(
+                "ATTRIBUTE\tMessage-Authenticator\t80\toctets\n"))
+
         srv = Client(server=config.server,
                      authport=config.port,
                      secret=to_bytes(decryptPassword(config.secret)),
-                     dict=Dictionary(r_dict))
+                     dict=radius_dict)
 
         # Set retries and timeout of the client
         if config.timeout:
@@ -117,9 +128,40 @@
         # PwCrypt encodes unicode strings to UTF-8
         req["User-Password"] = req.PwCrypt(password)
+        # Always protect the request with a Message-Authenticator (BlastRADIUS)
+        req.add_message_authenticator()
+        enforce_ma = bool(getattr(config, "enforce_ma", False))
         try:
             response = srv.SendPacket(req)
 
-            if response.code == pyrad.packet.AccessAccept:
+            # Verify the Message-Authenticator of the reply before the
+            # response code is trusted.
+            try:
+                ma_present = 80 in response
+            except TypeError:  # pragma: no cover
+                ma_present = False
+            ma_valid = False
+            if ma_present:
+                try:
+                    if not getattr(response, "message_authenticator", None):
+                        response.message_authenticator = True
+                    ma_valid = bool(response.verify_message_authenticator(
+                        original_authenticator=req.authenticator))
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
+                            "Rejecting access for user "
+                            "{1!s}.".format(config.server, user))
+            elif response.code == pyrad.packet.AccessAccept:
                 log.info("Radiusserver %s granted "
                          "access to user %s." % (config.server, user))
                 success = True
@@ -193,5 +235,6 @@
                                          "password": decrypted_password,
                                          "timeout": server.config.timeout,
-                                         "retries": server.config.retries}
+                                         "retries": server.config.retries,
+                                         "enforce_ma": bool(server.config.enforce_ma)}
 
     return res
@@ -200,5 +243,6 @@
 @log_with(log)
 def add_radius(identifier, server=None, secret=None, port=1812, description="",
-               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5):
+               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5,
+               enforce_ma=False):
     """
     This adds a RADIUS server to the RADIUSServer database table.
@@ -220,3 +264,6 @@
         definition
     :param dictionary: The RADIUS dictionary
+    :param enforce_ma: If set, responses of the RADIUS server without a
+        Message-Authenticator attribute are rejected
+    :type enforce_ma: bool
     :return: The Id of the database object
@@ -229,4 +276,5 @@
                        secret=cryptedSecret, description=description,
                        dictionary=dictionary,
-                       retries=retries, timeout=timeout).save()
+                       retries=retries, timeout=timeout,
+                       enforce_ma=is_true(enforce_ma)).save()
     return r
@@ -235,5 +283,6 @@
 @log_with(log)
 def test_radius(identifier, server, secret, user, password, port=1812, description="",
-               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5):
+               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5,
+               enforce_ma=False):
     """
     This tests a RADIUS server configuration by sending an access request.
@@ -252,3 +301,6 @@
         definition
     :param dictionary: The RADIUS dictionary
+    :param enforce_ma: If set, responses of the RADIUS server without a
+        Message-Authenticator attribute are rejected
+    :type enforce_ma: bool
     :return: The result of the access request
@@ -261,4 +313,5 @@
                        secret=cryptedSecret, dictionary=dictionary,
                        retries=retries, timeout=timeout,
+                       enforce_ma=is_true(enforce_ma),
                        description=description)
     return RADIUSServer.request(s, user, password)
@@ -291,4 +344,4 @@
         res_data['secret'] = res_data.pop('password')
         rid = add_radius(res_name, **res_data)
-        log.info('Import of smtpserver "{0!s}" finished,'
+        log.info('Import of radiusserver "{0!s}" finished,'
                  ' id: {1!s}'.format(res_name, rid))
--- a/edumfa/api/radiusserver.py
+++ b/edumfa/api/radiusserver.py
@@ -39,5 +39,6 @@
 import logging
 from edumfa.lib.radiusserver import (add_radius, list_radiusservers,
                                           delete_radius, test_radius)
+from edumfa.lib.utils import is_true
 
 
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
@@ -2426,4 +2426,5 @@
     * timeout in seconds (default 5)
     * retries (default 3)
+    * enforce_ma: require a Message-Authenticator in responses (default False)
 
     These RADIUS server definition can be used in RADIUS tokens or in a
@@ -2444,4 +2445,6 @@
     timeout = db.Column(db.Integer, default=5)
     retries = db.Column(db.Integer, default=3)
+    # Require a valid Message-Authenticator in RADIUS responses (BlastRADIUS)
+    enforce_ma = db.Column(db.Boolean, default=False)
 
     def save(self):
@@ -2472,4 +2475,6 @@
             if self.retries is not None:
                 values["retries"] = int(self.retries)
+            if self.enforce_ma is not None:
+                values["enforce_ma"] = bool(self.enforce_ma)
             RADIUSServer.query.filter(RADIUSServer.identifier ==
                                       self.identifier).update(values)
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
