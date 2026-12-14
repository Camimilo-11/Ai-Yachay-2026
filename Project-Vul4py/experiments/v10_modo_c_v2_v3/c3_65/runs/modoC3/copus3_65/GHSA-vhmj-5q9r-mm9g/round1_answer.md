## Vulnerability

**Type:** CWE-924, improper enforcement of message integrity during transmission. This is the BlastRADIUS class of attack.

**Location:** `RADIUSServer.request` in `edumfa/lib/radiusserver.py`. RADIUS tokens, passthru policies and the `/radiusserver/test_request` endpoint (through `test_radius`) all go through this function.

**Root cause:**
- The Access-Request is built without a Message-Authenticator (attribute 80).
- The reply received from the network is trusted on its `code` alone. Nothing checks its integrity before `success = True` is set.
- No layer (API, library, DB model or UI) offers a setting to require a Message-Authenticator on replies.

**Exploitation:** An attacker on the network path between eduMFA and the RADIUS server can forge the MD5-only Response Authenticator. That lets them turn an Access-Reject into an Access-Accept. eduMFA then accepts the RADIUS factor, which bypasses that part of authentication.

```json
{"evidence": [
  {"file": "edumfa/lib/radiusserver.py", "line": 113, "quote": "req = srv.CreateAuthPacket(code=pyrad.packet.AccessRequest,"},
  {"file": "edumfa/lib/radiusserver.py", "line": 120, "quote": "response = srv.SendPacket(req)"},
  {"file": "edumfa/lib/radiusserver.py", "line": 122, "quote": "if response.code == pyrad.packet.AccessAccept:"},
  {"file": "edumfa/lib/radiusserver.py", "line": 125, "quote": "success = True"},
  {"file": "edumfa/api/radiusserver.py", "line": 68, "quote": "timeout = int(getParam(param, \"timeout\", default=5))"},
  {"file": "edumfa/models.py", "line": 2445, "quote": "retries = db.Column(db.Integer, default=3)"}
]}
```

## Fix

**Why the first patch failed.** It called pyrad's `req.add_message_authenticator()`, which writes the attribute by its name `'Message-Authenticator'`. That requires the attribute to exist in the RADIUS dictionary. The dictionary used in the tests does not define it, so pyrad raised `KeyError`.

**What changed.** The revised patch no longer depends on the dictionary or on the pyrad version. It handles attribute 80 by its numeric type and computes the HMAC-MD5 itself, using only `hmac`, `hashlib` and `struct`.

**New helper `_add_message_authenticator(req)`**
- It runs after `User-Password` has been set, so the request authenticator and id are already fixed.
- It sets `req[80]` to 16 zero bytes and encodes the packet with pyrad's own `_PktEncodeAttributes()`.
- It then replaces the zeros with HMAC-MD5(secret, header + attributes).
- If this fails unexpectedly, it logs a warning and removes attribute 80, so a broken attribute is never sent.

**New helper `_verify_message_authenticator(response, req)`** (RFC 3579 §3.2)
- It prefers the raw reply bytes (`raw_packet`). It parses the attributes and rejects malformed packets, a wrong attribute length or more than one Message-Authenticator.
- It sets the Message-Authenticator to zeros and puts the request authenticator into the header.
- It computes the HMAC and compares it with `hmac.compare_digest`.
- If raw bytes are not available, it falls back to re-encoding the decoded packet.

**Changes in `request`, all before `response.code` is used:**
- If the reply contains attribute 80, it must verify. If it is invalid, or verification raises an error, access is rejected. This holds whether or not enforcement is on.
- If `enforce_ma` is set for the server and the reply has no attribute 80, access is rejected.
- Only an Access-Accept that passes these checks sets `success = True`.

**The `enforce_ma` setting**
- **API:** `create` and `test` read the parameter with `is_true`.
- **Library:** `add_radius` and `test_radius` take it as a keyword argument with default `False`. Existing callers and `add_radius(res_name, **res_data)` keep working, including imports of old exports that lack the key.
- **Listing and export:** `list_radiusservers` returns the field, so export includes it.
- **Model:** a new nullable Boolean column with `default=False`. The `save()` update branch writes it whenever it is not None.
- **UI:** the form has a new checkbox bound to `params.enforce_ma`.

**Other changes:** the import log message is corrected from "smtpserver" to "radiusserver".

**Default.** Enforcement is off by default, so RADIUS servers that never send a Message-Authenticator keep working. Even with enforcement off, requests always carry a Message-Authenticator, and any Message-Authenticator in a reply is always verified.

**Behaviour that stays the same:**
- `request` still returns `True` or `False`.
- A timeout still yields `False`.
- The error with id 2234 is unchanged.

**Caveats**
- A DB migration for the new column is still needed. No migration files were shown, so it is not part of this patch.
- I cannot see the frontend controller code, so I cannot confirm that `params.enforce_ma` is actually sent to the API.

## Patch

```diff
--- a/edumfa/lib/radiusserver.py
+++ b/edumfa/lib/radiusserver.py
@@ -26,5 +26,8 @@
 from edumfa.lib.config import get_from_config
 import logging
+import hmac
+import hashlib
+import struct
 from edumfa.lib.log import log_with
 from edumfa.lib.error import ConfigAdminError, eduMFAError
 import pyrad.packet
@@ -34,3 +37,3 @@
 from edumfa.lib import _
-from edumfa.lib.utils import fetch_one_resource, to_bytes
+from edumfa.lib.utils import fetch_one_resource, to_bytes, is_true
 from edumfa.lib.utils.export import (register_import, register_export)
@@ -47,4 +50,87 @@
 log = logging.getLogger(__name__)
 
+# RADIUS attribute type of the Message-Authenticator (RFC 2869, RFC 3579)
+MESSAGE_AUTHENTICATOR = 80
+
+
+def _add_message_authenticator(req):
+    """
+    Add a Message-Authenticator attribute (HMAC-MD5 over the whole packet)
+    to the given RADIUS request. The attribute is set by its numerical type,
+    so that this works independently of the used RADIUS dictionary.
+    This has to be called after all other attributes (including the
+    User-Password) have been added to the request.
+
+    :param req: The RADIUS request
+    :type req: pyrad.packet.AuthPacket
+    """
+    if req.authenticator is None:
+        req.authenticator = req.CreateAuthenticator()
+    if req.id is None:
+        req.id = req.CreateID()
+    req[MESSAGE_AUTHENTICATOR] = [16 * b"\x00"]
+    attr = req._PktEncodeAttributes()
+    header = struct.pack("!BBH16s", req.code, req.id, 20 + len(attr),
+                         req.authenticator)
+    digest = hmac.new(to_bytes(req.secret), header + attr,
+                      hashlib.md5).digest()
+    req[MESSAGE_AUTHENTICATOR] = [digest]
+
+
+def _verify_message_authenticator(response, req):
+    """
+    Verify the Message-Authenticator attribute of a RADIUS response
+    (RFC 3579, section 3.2). The HMAC-MD5 is calculated over the response
+    with the Message-Authenticator set to zeros and the authenticator
+    of the request instead of the response authenticator.
+
+    :param response: The RADIUS response
+    :param req: The RADIUS request, the response belongs to
+    :return: True, if the response contains exactly one valid
+        Message-Authenticator, otherwise False
+    """
+    secret = to_bytes(req.secret)
+    raw = getattr(response, "raw_packet", None)
+    if raw:
+        raw = bytes(raw)
+        if len(raw) < 20:
+            return False
+        length = struct.unpack("!H", raw[2:4])[0]
+        if length < 20 or length > len(raw):
+            return False
+        attrs = bytearray(raw[20:length])
+        received = None
+        pos = 0
+        while pos < len(attrs):
+            if pos + 2 > len(attrs):
+                return False
+            a_type = attrs[pos]
+            a_len = attrs[pos + 1]
+            if a_len < 2 or pos + a_len > len(attrs):
+                return False
+            if a_type == MESSAGE_AUTHENTICATOR:
+                if a_len != 18 or received is not None:
+                    return False
+                received = bytes(attrs[pos + 2:pos + 18])
+                attrs[pos + 2:pos + 18] = 16 * b"\x00"
+            pos += a_len
+        if received is None:
+            return False
+        data = raw[0:4] + req.authenticator + bytes(attrs)
+    else:
+        values = dict.get(response, MESSAGE_AUTHENTICATOR)
+        if not values or len(values) != 1 or len(values[0]) != 16:
+            return False
+        received = bytes(values[0])
+        dict.__setitem__(response, MESSAGE_AUTHENTICATOR, [16 * b"\x00"])
+        try:
+            attr = response._PktEncodeAttributes()
+        finally:
+            dict.__setitem__(response, MESSAGE_AUTHENTICATOR, values)
+        data = struct.pack("!BBH16s", response.code, response.id,
+                           20 + len(attr), req.authenticator) + attr
+    expected = hmac.new(secret, data, hashlib.md5).digest()
+    return hmac.compare_digest(expected, received)
+
 
 class RADIUSServer:
@@ -78,3 +164,4 @@
         * config.retries
         * config.timeout
+        * config.enforce_ma
 
@@ -117,9 +204,44 @@
         # PwCrypt encodes unicode strings to UTF-8
         req["User-Password"] = req.PwCrypt(password)
+        # Always protect the request with a Message-Authenticator. This has
+        # to be done after all other attributes have been added.
+        try:
+            _add_message_authenticator(req)
+        except Exception as e:  # pragma: no cover
+            log.warning("Could not add a Message-Authenticator to the RADIUS "
+                        "request: {0!s}".format(e))
+            if MESSAGE_AUTHENTICATOR in req:
+                del req[MESSAGE_AUTHENTICATOR]
+        enforce_ma = is_true(getattr(config, "enforce_ma", False))
         try:
             response = srv.SendPacket(req)
 
-            if response.code == pyrad.packet.AccessAccept:
+            # Check the integrity of the response before its code is trusted.
+            try:
+                ma_present = MESSAGE_AUTHENTICATOR in response
+            except Exception:  # pragma: no cover
+                ma_present = False
+            ma_valid = False
+            if ma_present:
+                try:
+                    ma_valid = _verify_message_authenticator(response, req)
+                except Exception as e:  # pragma: no cover
+                    log.warning("Could not verify the Message-Authenticator "
+                                "of the response from radius server {0!s}: "
+                                "{1!s}".format(config.server, e))
+                    ma_valid = False
+
+            if ma_present and not ma_valid:
+                log.warning("Radiusserver {0!s} sent a response with an "
+                            "invalid Message-Authenticator. Rejecting "
+                            "access for user {1!s}.".format(config.server,
+                                                            user))
+            elif enforce_ma and not ma_present:
+                log.warning("Radiusserver {0!s} sent a response without a "
+                            "Message-Authenticator, which is enforced. "
+                            "Rejecting access for user "
+                            "{1!s}.".format(config.server, user))
+            elif response.code == pyrad.packet.AccessAccept:
                 log.info("Radiusserver %s granted "
                          "access to user %s." % (config.server, user))
                 success = True
@@ -194,4 +316,5 @@
                                          "timeout": server.config.timeout,
-                                         "retries": server.config.retries}
+                                         "retries": server.config.retries,
+                                         "enforce_ma": bool(server.config.enforce_ma)}
 
     return res
@@ -201,3 +324,4 @@
 def add_radius(identifier, server=None, secret=None, port=1812, description="",
-               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5):
+               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5,
+               enforce_ma=False):
     """
@@ -221,2 +345,5 @@
     :param dictionary: The RADIUS dictionary
+    :param enforce_ma: If set, responses of the RADIUS server without a
+        Message-Authenticator attribute are rejected
+    :type enforce_ma: bool
     :return: The Id of the database object
@@ -230,3 +357,4 @@
                        dictionary=dictionary,
-                       retries=retries, timeout=timeout).save()
+                       retries=retries, timeout=timeout,
+                       enforce_ma=is_true(enforce_ma)).save()
     return r
@@ -236,3 +364,4 @@
 def test_radius(identifier, server, secret, user, password, port=1812, description="",
-               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5):
+               dictionary='/etc/edumfa/dictionary', retries=3, timeout=5,
+               enforce_ma=False):
     """
@@ -253,2 +382,5 @@
     :param dictionary: The RADIUS dictionary
+    :param enforce_ma: If set, responses of the RADIUS server without a
+        Message-Authenticator attribute are rejected
+    :type enforce_ma: bool
     :return: The result of the access request
@@ -262,2 +394,3 @@
                        retries=retries, timeout=timeout,
+                       enforce_ma=is_true(enforce_ma),
                        description=description)
@@ -292,3 +425,3 @@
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
