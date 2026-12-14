## Vulnerability

**Type:** CWE-93, Improper Neutralization of CRLF Sequences (HTTP header injection, request/response splitting).

**Locations:**
- `tornado/curl_httpclient.py`, `_curl_setup_request`
- `tornado/http1connection.py`, `HTTP1Connection.write_headers`

**Root cause, curl client:** each header from `request.headers.get_all()` is encoded and formatted as `name: value`. The resulting list goes straight to libcurl through `pycurl.HTTPHEADER`. Nothing checks it for CR or LF. A header value taken from untrusted input, such as `"x\r\nInjected: 1"` or a full `"\r\n\r\nGET /admin ..."`, can therefore:
- end the current header line and add extra headers; or
- smuggle a second request onto the connection.

**Root cause, HTTP/1 path:** `write_headers` is used by the simple HTTP client and by the server when writing responses. It rejects a line only if it contains `b"\n"`. A bare `\r` still passes. The lines are then joined with `\r\n` and written to the stream. A peer or intermediary that treats a lone CR as a line break will see injected headers or a split response. On the server side, this lets an attacker who controls a value the application reflects into a response header cause response splitting.

```json
{"evidence": [
  {"file": "tornado/curl_httpclient.py", "line": 351, "quote": "pycurl.HTTPHEADER,"},
  {"file": "tornado/curl_httpclient.py", "line": 353, "quote": "b\"%s: %s\""},
  {"file": "tornado/curl_httpclient.py", "line": 354, "quote": "% (native_str(k).encode(\"ASCII\"), native_str(v).encode(\"ISO8859-1\"))"},
  {"file": "tornado/curl_httpclient.py", "line": 355, "quote": "for k, v in request.headers.get_all()"},
  {"file": "tornado/http1connection.py", "line": 454, "quote": "lines.extend(line.encode(\"latin1\") for line in header_lines)"},
  {"file": "tornado/http1connection.py", "line": 456, "quote": "if b\"\\n\" in line:"},
  {"file": "tornado/http1connection.py", "line": 457, "quote": "raise ValueError(\"Newline in header: \" + repr(line))"},
  {"file": "tornado/http1connection.py", "line": 465, "quote": "data = b\"\\r\\n\".join(lines) + b\"\\r\\n\\r\\n\""}
]}
```

## Fix

**`tornado/curl_httpclient.py`:**
- Add `import re` and a module-level `CR_OR_LF_RE = re.compile(b"\r|\n")`.
- In `_curl_setup_request`, build the encoded header lines first and check each one against the pattern.
- If any line matches, raise `ValueError("Newline in header: ...")` before `curl.setopt(pycurl.HTTPHEADER, ...)` is called.
- The check runs after the `Expect` and `Pragma` defaults are inserted (for example `request.headers["Expect"] = ""` at line 344), so those headers are covered too.
- The exception is raised inside `_curl_setup_request`. The existing handler in `_process_queue` therefore still returns the handle to the free list and delivers a 599 response (`callback(HTTPResponse(request=request, code=599, error=e))`, line 250).

**`tornado/http1connection.py`:**
- Add the same module-level `CR_OR_LF_RE`; `re` is already imported (line 23, `import re`).
- Replace the LF-only test with `CR_OR_LF_RE.search(line)`.
- The loop also covers the start line, and it runs before anything is written to the stream.
- The `ValueError` type and the `"Newline in header: "` message prefix are unchanged.

**What is preserved:**
- Validation runs on the final encoded bytes.
- Empty header values and latin1 characters are still accepted.
- Header names, values and order are unchanged.
- No public signatures change.

## Patch

```diff
--- a/tornado/curl_httpclient.py
+++ b/tornado/curl_httpclient.py
@@ -18,6 +18,7 @@
 import collections
 import functools
 import logging
+import re
 import pycurl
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
+                raise ValueError("Newline in header: " + repr(line))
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
{"claim": 1, "confidence": 0.88}
```
