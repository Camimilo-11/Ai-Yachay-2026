## Vulnerability
**Type:** CRLF injection in HTTP headers (CWE-93 / CWE-113), which can lead to request splitting or smuggling.

**Location:**
- `CurlAsyncHTTPClient._curl_setup_request` in `tornado/curl_httpclient.py` (primary)
- `HTTP1Connection.write_headers` in `tornado/http1connection.py` (incomplete check)

**Root cause:**
- **Curl client:** header names and values from `request.headers` are formatted into `name: value` byte strings and passed straight to `pycurl.HTTPHEADER`. Nothing checks for CR or LF, so a header value containing `\r\n` is handed to libcurl as is.
- **HTTP/1 connection:** the outgoing header check only looks for `\n`. A bare `\r` passes and is written to the stream. Some peers or intermediaries may treat a bare CR as a line terminator.

**Exploitation:** the attacker needs an application that copies untrusted data into an outgoing request header.
- With the curl client, a value such as `x\r\nX-Admin: 1` adds an extra header. A value containing `\r\n\r\n` followed by a request line can end the header block early and smuggle a second request to the backend.
- With `HTTP1Connection`, the same idea applies using a bare `\r`, but only against peers that accept it as a line break.

```json
{"evidence": [
  {"file": "tornado/curl_httpclient.py", "line": 351, "quote": "pycurl.HTTPHEADER,"},
  {"file": "tornado/curl_httpclient.py", "line": 353, "quote": "b\"%s: %s\""},
  {"file": "tornado/curl_httpclient.py", "line": 354, "quote": "% (native_str(k).encode(\"ASCII\"), native_str(v).encode(\"ISO8859-1\"))"},
  {"file": "tornado/curl_httpclient.py", "line": 355, "quote": "for k, v in request.headers.get_all()"},
  {"file": "tornado/http1connection.py", "line": 452, "quote": "native_str(n) + \": \" + native_str(v) for n, v in headers.get_all()"},
  {"file": "tornado/http1connection.py", "line": 456, "quote": "if b\"\\n\" in line:"}
]}
```

## Fix
- **`curl_httpclient.py`:** the encoded header lines are now built first, and each is checked for CR or LF. A match raises `ValueError` before anything reaches libcurl. `_process_queue` already catches setup exceptions, returns the handle to the free list and passes the error to the callback, so the failure is reported normally.
- **`http1connection.py`:** the existing check now rejects `\r` as well as `\n`. It still raises the same `ValueError` with the same message. The check runs on individual lines before they are joined with `\r\n`, so legitimate output is unaffected.

Header encoding, order and the empty `Expect` and `Pragma` values are unchanged. Only headers containing CR or LF are newly rejected.

The patch covers the header list only. `request.user_agent` is passed to curl through a separate option (`pycurl.USERAGENT`) and is not checked here. I cannot tell from these files whether libcurl validates it, so applications should not put untrusted data there without checking it.

```json
{"evidence": [
  {"file": "tornado/curl_httpclient.py", "line": 240, "quote": "except Exception as e:"},
  {"file": "tornado/curl_httpclient.py", "line": 249, "quote": "self._free_list.append(curl)"},
  {"file": "tornado/curl_httpclient.py", "line": 250, "quote": "callback(HTTPResponse(request=request, code=599, error=e))"},
  {"file": "tornado/http1connection.py", "line": 455, "quote": "for line in lines:"},
  {"file": "tornado/http1connection.py", "line": 457, "quote": "raise ValueError(\"Newline in header: \" + repr(line))"}
]}
```

## Patch
```diff
--- a/tornado/curl_httpclient.py
+++ b/tornado/curl_httpclient.py
@@ -19,6 +19,7 @@
 import functools
 import logging
 import pycurl
+import re
 import threading
 import time
 from io import BytesIO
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
+            if CR_OR_LF_RE.search(line):
                 raise ValueError("Newline in header: " + repr(line))
         future = None
         if self.stream.closed():
```

## Self-assessment
```json
{"claim": 1, "confidence": 0.96}
```
