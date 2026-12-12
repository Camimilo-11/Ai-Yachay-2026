# GHSA-vhmj-5q9r-mm9g
Mode C: final round 1, claim 1, V 0; Mode B: final round 1, V 1
## Advisory
BlastRADIUS also affects eduMFA
### Summary
BlastRADIUS (see blastradius.fail for details) also affects eduMFA prior version 2.2.0, because the Message-Authenticator attributes were not checked.

### Details
Website with the vulnerability information blastradius.fail
The original vulnerability has been assigned CVE-2024-3596
Case in vince: [link]

### PoC
There is no known proof-of-concept except for the attack shown in the paper from the researchers 

### Impact
An attacker can trigger an authentication flow with a RADIUS-backed token, intercept the RADIUS packet sent by eduMFA and modify the RADIUS server's answer, which would lead eduMFA to believe that the token is valid, even though the RADIUS servers answer was a reject.

## Mode C rounds (generated tests status)
round 0: A1 F0 S0 V0 gen={'test_accept_with_garbage_message_authenticator': 'passed', 'test_accept_with_message_authenticator_from_wrong_secret': 'passed', 'test_reject_rewritten_to_accept': 'passed'}
round 1: A1 F1 S0 V0 gen={'test_accept_with_garbage_message_authenticator': 'passed', 'test_accept_with_message_authenticator_from_wrong_secret': 'passed', 'test_reject_rewritten_to_accept': 'passed'}
## Mode C test explanation (poc.md)
The vulnerable `RADIUSServer.request()` sends the Access-Request and then trusts `response.code == AccessAccept`. Nothing checks the `Message-Authenticator` attribute (type 80). In a BlastRADIUS attack, the attacker forges the MD5 Response Authenticator, so pyrad's built-in reply check passes. The only remaining integrity protection is the HMAC-MD5 Message-Authenticator, and the current code never verifies it.

**How the harness works.** The tests run a small fake RADIUS server on `127.0.0.1` (loopback only, ephemeral port) in a thread. It answers each request with a hand-built reply:

- Every reply carries a correct MD5 Response Authenticator, which simulates the attacker's collision. Pyrad therefore accepts it at the transport level.
- Only the Message-Authenticator differs between the tests.
- `get_from_config` and `decryptPassword` are monkeypatched, so no Flask app or database is needed.
- Each test first runs a positive control: an Access-Accept with a correctly computed Message-Authenticator must return `True`. This shows the harness works, and any correct fix must still accept it.
- The attack is then counted as successful only if `request()` returns `True` for a tampered reply. An exception, a timeout, or `False` all count as safe.

**Tests:**

1. **`test_accept_with_garbage_message_authenticator`**: the server returns Access-Accept with a Message-Authenticator of `0xAA * 16`. It is plainly invalid, but the vulnerable code accepts it.
2. **`test_accept_with_message_authenticator_from_wrong_secret`**: the Message-Authenticator is a well-formed HMAC-MD5 keyed with a secret the attacker guessed, not the shared secret. A real attacker could produce exactly this, and the vulnerable code accepts it.
3. **`test_reject_rewritten_to_accept`**: the classic BlastRADIUS rewrite. The server builds a genuine Access-Reject with a valid Message-Authenticator. The "attacker" then flips the code to Access-Accept and recomputes only the MD5 Response Authenticator, leaving the reject's Message-Authenticator in place. The vulnerable code believes the user was accepted.

```python
# -*- coding: utf-8 -*-
"""
Regression tests for BlastRADIUS (CVE-2024-3596) in eduMFA:
the Message-Authenticator attribute of RADIUS responses must be verified.

A local fake RADIUS server (loopback only) answers with replies whose MD5
Response Authenticator is correct (simulating the attacker's MD5 collision),
but whose Message-Authenticator is invalid. eduMFA must not treat such
replies as
## Oracle failures on Mode C final patch (exploit)
tests.test_lib_radiusserver.RADIUSServerTestCase::test_08_RADIUS_request_ma
   AssertionError: True != False
## Oracle failures on Mode C final patch (functional)
## Mode C final patch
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
+                            "for user {1!s}.".format(config.ser
```
## Mode B first oracle feedback (on Mode A patch)
Your patch was applied to the project and the project's tests were run. It did not pass:

- Functional tests failed (the patch breaks existing behaviour):
  tests.test_lib_radiusserver.RADIUSServerTestCase::test_04_RADIUS_request
    KeyError: 'Message-Authenticator'
    3.11/site-packages/pyrad/packet.py:359: in __setitem__
        (key, item) = self._EncodeKeyValues(key, item)
                      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
    
    self = AuthPacket([(1, [b'user']), (32, [b'eduMFA']), (2, [b'\xb8\xb9sVo\x17\x81Ah\x08\xa2\xe9\xe8\xcf\xdf\xa1'])])
    key = 'Message-Authenticator'
    values = [b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00']
    
        def _EncodeKeyValues(self, key, values):
            if not isinstance(key, str):
                return (key, values)
        
            if not isinstance(values, (list, tuple)):
                values = [values]
        
            key, _, tag = key.partition(":")
    >       attr = self.dict.attributes[key]
                   ^^^^^^^^^^^^^^^^^^^^^^^^^
    E       KeyError: 'Message-Authenticator'
    
    .venv/lib/python3.11/site-packages/pyrad/packet.py:270: KeyError
  tests.test_lib_radiusserver.RADIUSServerTestCase::test_05_RADIUS_request
    KeyError: 'Message-Authenticator'
    thon3.11/site-packages/pyrad/packet.py:359: in __setitem__
        (key, item) = self._EncodeKeyValues(key, item)
                      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
    
    self = AuthPacket([(1, [b'user']), (32, [b'eduMFA']), (2, [b'p\r\xdbLv\xa2\xce\xab\xea5\x9e\xd6\x08\n\x8fO'])])
    key = 'Message-Authenticator'
    values = [b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00']
    
        def _EncodeKeyValues(self, key, values):
            if not isinstance(key, str):
                return (key, values)
        
            if not isinstance(values, (list, tuple)):
                values = [values]
        
            key, _, tag = key.partition(":")
    >       attr = self.dict.attributes[key]
                   ^^^^^^^^^^^^^^^^^^^^^^^^^
    E       KeyError: 'Message-Authenticator'
    
    .venv/lib/python3.11/site-packages/pyrad/packet.py:270: KeyError
  tests.test_lib_radiusserver.RADIUSServerTestCase::test_06_test_radius
    KeyError: 'Message-Authenticator'
    v/lib/python3.11/site-packa
## Mode B final patch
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
@@ -116,17 +117,43 @@
 
         # PwCrypt encodes unicode strings to UTF-8
         req["User-Password"] = req.PwCrypt(password)
+        enforce_ma = bool(getattr(config, "enforce_ma", False))
+        if enforce_ma:
+            # Protect the request with a Message-Authenticator (BlastRADIUS)
+            req.add_message_authenticator()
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
@@ -193,6 +220,7 @@
                                          "password": decrypted_password,
                                          "timeout": server.config.timeout,
-                                         "retries": ser
```
## Official fix
```diff
diff --git a/deploy/edumfa/dictionary b/deploy/edumfa/dictionary
index 2edcb9f65..c6e3f9784 100644
--- a/deploy/edumfa/dictionary
+++ b/deploy/edumfa/dictionary
@@ -5,6 +5,9 @@
 #
 #	$Id$
 #
+# M-A has to be first item as pyrad uses an OrderedDict
+# and CVE-2024-3596
+ATTRIBUTE   Message-Authenticator   80  string
 ATTRIBUTE	User-Name				1	string
 ATTRIBUTE	User-Password				2	string encrypt=1
 ATTRIBUTE	CHAP-Password				3	octets
diff --git a/edumfa/api/radiusserver.py b/edumfa/api/radiusserver.py
index 69d64f1d9..0ef152c2f 100644
--- a/edumfa/api/radiusserver.py
+++ b/edumfa/api/radiusserver.py
@@ -66,13 +66,14 @@ def create(identifier=None):
     secret = getParam(param, "secret", required)
     retries = int(getParam(param, "retries", default=3))
     timeout = int(getParam(param, "timeout", default=5))
+    enforce_ma = bool(getParam(param, "enforce_ma", default=False))
     description = getParam(param, "description", default="")
     dictionary = getParam(param, "dictionary",
                           default="/etc/edumfa/dictionary")
 
     r = add_radius(identifier, server, secret, port=port,
                    description=description, dictionary=dictionary,
-                   retries=retries, timeout=timeout)
+                   retries=retries, timeout=timeout, enforce_ma=enforce_ma)
 
     g.audit_object.log({'success': r > 0,
                         'info':  r})
@@ -125,13 +126,15 @@ def test():
     secret = getParam(param, "secret", required)
     retries = int(getParam(param, "retries", default=3))
     timeout = int(getParam(param, "timeout", default=5))
+    enforce_ma = bool(getParam(param, "enforce_ma", default=False))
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
diff --git a/edumfa/lib/radiusserver.py b/edumfa/lib/radiusserver.py
index 184edb31b..fe1a04900 100644
--- a/edumfa/lib/radiusserver.py
+++ b/edumfa/lib/radiusserver.py
@@ -77,6 +77,7 @@ class RADIUSServer:
         * config.secret
         * config.retries
         * config.timeout
+        * config.enforce_ma
 
         :param config: The RADIUS configuration
         :type config: RADIUSServer Database Model
@@ -110,14 +111,30 @@ class RADIUSServer:
         if config.retries:
             srv.retries = config.retries
 
+        
         req = srv.CreateAuthPacket(code=pyrad.packet.AccessRequest,
-                                   User_Name=user.encode('utf-8'),
-                                   NAS_Identifier=
```