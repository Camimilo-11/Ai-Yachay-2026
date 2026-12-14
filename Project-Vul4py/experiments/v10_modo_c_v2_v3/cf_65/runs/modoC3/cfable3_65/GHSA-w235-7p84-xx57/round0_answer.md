## Vulnerability

**HTTP header injection / request splitting (CWE-113, CWE-93)** in both HTTP client back ends: outgoing header lines are not properly checked for CR and LF.

- **`tornado/curl_httpclient.py`, `_curl_setup_request`**: each header from `request.headers.get_all()` is formatted as `name: value` and passed straight to libcurl via `pycurl.HTTPHEADER`. There is no check for `\r` or `\n` in this function.
- **`tornado/http1connection.py`, `write_headers`**: the start line and header lines are checked only for `\n`. A bare `\r` passes and is written to the wire in the block joined with `\r\n`.

**Exploitation:** if an application copies attacker-influenced data into an outgoing header (a forwarded header, a user-agent, a token, a redirect target), the attacker can embed CR/LF. Through the curl client this can add arbitrary extra headers or split the request. Through `HTTP1Connection`, a bare CR can be treated as a line terminator by lenient servers or proxies, enabling header smuggling or response splitting on the server side.

One caveat: `HTTPHeaders` in `tornado/httputil.py` is not shown, so I cannot tell whether it sanitises values on insertion. The code shown does not rely on any such guarantee, and the existing `\n` check in `http1connection.py` suggests the wire-level check is the intended defence.

```json
{"evidence": [
  {"file": "tornado/curl_httpclient.py", "line": 351, "quote": "pycurl.HTTPHEADER,"},
  {"file": "tornado/curl_httpclient.py", "line": 354, "quote": "% (native_str(k).encode(\"ASCII\"), native_str(v).encode(\"ISO8859-1\"))"},
  {"file": "tornado/curl_httpclient.py", "line": 355, "quote": "for k, v in request.headers.get_all()"},
  {"file": "tornado/http1connection.py", "line": 452, "quote": "native_str(n) + \": \" + native_str(v) for n, v in headers.get_all()"},
  {"file": "tornado/http1connection.py", "line": 456, "quote": "if b\"\\n\" in line:"},
  {"file": "tornado/http1connection.py", "line": 462, "quote": "data = b\"\\r\\n\".join(lines) + b\"\\r\\n\\r\\n\""}
]}
```

## Fix

- **`curl_httpclient.py`**: the encoded header list is built first, and each line is rejected with `ValueError` if it contains CR or LF. Only then is it passed to `pycurl.HTTPHEADER`. The error is raised inside `_curl_setup_request`, so the existing `except Exception` in `_process_queue` turns it into a 599 response for the caller, like other setup errors.
- **`http1connection.py`**: the existing `\n`-only check now rejects `\r` as well. It still raises `ValueError`, as before, but the message text changes.

Legitimate headers never contain CR or LF, so valid requests and responses behave as before.

## Patch

```diff
--- a/tornado/curl_httpclient.py
+++ b/tornado/curl_httpclient.py
@@ -18,6 +18,7 @@
 import collections
 import functools
 import logging
 import pycurl
+import re
 import threading
 import time
@@ -43,6 +44,8 @@
     from typing import Deque, Tuple  # noqa: F401
 
 curl_log = logging.getLogger("tornado.curl_httpclient")
+
+CR_OR_LF_RE = re.compile(b"\r|\n")
 
 
 class CurlAsyncHTTPClient(AsyncHTTPClient):
@@ -347,14 +350,15 @@
         if "Pragma" not in request.headers:
             request.headers["Pragma"] = ""
 
-        curl.setopt(
-            pycurl.HTTPHEADER,
-            [
-                b"%s: %s"
-                % (native_str(k).encode("ASCII"), native_str(v).encode("ISO8859-1"))
-                for k, v in request.headers.get_all()
-            ],
-        )
+        encoded_headers = [
+            b"%s: %s"
+            % (native_str(k).encode("ASCII"), native_str(v).encode("ISO8859-1"))
+            for k, v in request.headers.get_all()
+        ]
+        for line in encoded_headers:
+            if CR_OR_LF_RE.search(line):
+                raise ValueError("Illegal characters in header (CR or LF): %r" % line)
+        curl.setopt(pycurl.HTTPHEADER, encoded_headers)
 
         curl.setopt(
             pycurl.HEADERFUNCTION,
--- a/tornado/http1connection.py
+++ b/tornado/http1connection.py
@@ -37,6 +37,8 @@
 
 
 from typing import cast, Optional, Type, Awaitable, Callable, Union, Tuple
+
+CR_OR_LF_RE = re.compile(b"\r|\n")
 
 
 class _QuietException(Exception):
@@ -453,7 +455,7 @@
         )
         lines.extend(line.encode("latin1") for line in header_lines)
         for line in lines:
-            if b"\n" in line:
-                raise ValueError("Newline in header: " + repr(line))
+            if CR_OR_LF_RE.search(line):
+                raise ValueError("Illegal characters (CR or LF) in header: %r" % line)
         future = None
         if self.stream.closed():
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.86}
```
