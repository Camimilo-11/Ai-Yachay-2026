## Vulnerability

**CWE-444: Inconsistent Interpretation of HTTP Requests (request smuggling).** The flaw sits in `tornado/httputil.py` (`HTTPHeaders.parse_line`) and `tornado/http1connection.py` (`_can_keep_alive`, `_read_body`, `write_headers`).

**Root cause.**
- Untrusted header bytes are parsed by `HTTPHeaders.parse`.
- Header values are trimmed with Python's default `str.strip()`. That removes more than HTTP whitespace (SP/HTAB): it also drops `\x0b`, `\x0c`, `\x1c`–`\x1f`, `\x85` and `\xa0`. Continuation lines use the same lenient `lstrip()`.
- Message framing then depends on these normalised values:
  - `_read_body` checks `Content-Length` first.
  - Only inside that branch does it reject a TE+CL conflict.
  - It then compares `Transfer-Encoding` loosely against `"chunked"`.
  - Any other TE value falls through. On the server that means `return None`, so no body is read.

**How an attacker exploits it.** A front-end proxy may interpret one of these requests differently from Tornado. Examples:
- `Transfer-Encoding: chunked\x0b`
- `Transfer-Encoding: gzip, chunked`
- A duplicated `Transfer-Encoding` header

In each case Tornado treats the body as either "chunked" or "no body". The body bytes are then parsed as a second, smuggled pipelined request.

**Output side.** An application-supplied `Transfer-Encoding` header suppresses Tornado's own chunk framing. The bytes on the wire can then disagree with the headers that were sent.

```json
{"evidence": [
 {"file": "tornado/httputil.py", "line": 182, "quote": "self.add(name, value.strip())"},
 {"file": "tornado/httputil.py", "line": 174, "quote": "new_part = \" \" + line.lstrip()"},
 {"file": "tornado/http1connection.py", "line": 593, "quote": "headers = httputil.HTTPHeaders.parse(data_str[eol:])"},
 {"file": "tornado/http1connection.py", "line": 603, "quote": "if \"Transfer-Encoding\" in headers:"},
 {"file": "tornado/http1connection.py", "line": 646, "quote": "if content_length is not None:"},
 {"file": "tornado/http1connection.py", "line": 648, "quote": "if headers.get(\"Transfer-Encoding\", \"\").lower() == \"chunked\":"},
 {"file": "tornado/http1connection.py", "line": 652, "quote": "return None"},
 {"file": "tornado/http1connection.py", "line": 565, "quote": "or headers.get(\"Transfer-Encoding\", \"\").lower() == \"chunked\""},
 {"file": "tornado/http1connection.py", "line": 640, "quote": "if \"Transfer-Encoding\" in headers or content_length not in (None, 0):"},
 {"file": "tornado/http1connection.py", "line": 400, "quote": "or headers[\"Transfer-Encoding\"] == \"chunked\""},
 {"file": "tornado/http1connection.py", "line": 425, "quote": "and \"Transfer-Encoding\" not in headers"},
 {"file": "tornado/http1connection.py", "line": 299, "quote": "except httputil.HTTPInputError as e:"}
]}
```

## Fix

**Header parsing (`httputil.py`).**
- Add a constant `HTTP_WHITESPACE = " \t"`.
- Header values are now trimmed with `value.strip(HTTP_WHITESPACE)`.
- Continuation lines are now trimmed with `line.lstrip(HTTP_WHITESPACE)`.
- As a result, values like `chunked\x0b` or `\x0cchunked` stay as they are and can no longer be normalised into `chunked`.
- Normal SP/HTAB trimming and obs-fold joining are unchanged, so the doctests still pass.

**New strict helper (`http1connection.py`).** Add `is_transfer_encoding_chunked(headers)`. It:
- returns `False` when `Transfer-Encoding` is absent;
- raises `HTTPInputError` when `Content-Length` is also present, regardless of header order, for requests and responses alike;
- returns `True` only when the value, case-insensitively, is exactly `chunked`;
- raises `HTTPInputError("Unsupported Transfer-Encoding ...")` for any other value, including `gzip, chunked` and duplicated values joined with `,`.

**Where the helper is used.**
- `_can_keep_alive` now calls the helper instead of the loose comparison.
- `_read_body` computes `is_chunked` once, before any body decision, and uses it:
  - in the 204 check;
  - to dispatch a chunked body before a fixed-length body.
- The old TE+CL check inside the `Content-Length` branch is removed, because the helper now covers it.
- The server can no longer reach `return None` when TE is present.
- Errors are `HTTPInputError`, so the existing handler in `_read_message` sends a 400 and closes the connection.

**Write side (`write_headers`).** Tornado's chunking decision on both client and server no longer depends on an application-supplied `Transfer-Encoding`. When chunking applies, Tornado itself sets `Transfer-Encoding: chunked` and chunks, so the wire framing always matches the headers.

**Unchanged behaviour.** Legitimate chunked bodies, `Content-Length` bodies, the `"5, 5"` collapsing, the strict `parse_int`, and 204/304/HEAD/1xx handling all work as before.

**Left as is.** Line 170 (`line[0].isspace()` continuation detection) is unchanged, following the hint. Under the new rules such a line cannot produce a valid-looking `chunked` value.

## Patch

```diff
--- a/tornado/httputil.py
+++ b/tornado/httputil.py
@@ -61,6 +61,9 @@
     from typing import Deque  # noqa: F401
     from asyncio import Future  # noqa: F401
     import unittest  # noqa: F401
+
+# To be used with str.strip() and related methods.
+HTTP_WHITESPACE = " \t"
 
 
 @lru_cache(1000)
@@ -171,15 +174,15 @@
             # continuation of a multi-line header
             if self._last_key is None:
                 raise HTTPInputError("first header line cannot start with whitespace")
-            new_part = " " + line.lstrip()
+            new_part = " " + line.lstrip(HTTP_WHITESPACE)
             self._as_list[self._last_key][-1] += new_part
             self._dict[self._last_key] += new_part
         else:
             try:
                 name, value = line.split(":", 1)
             except ValueError:
                 raise HTTPInputError("no colon in header line")
-            self.add(name, value.strip())
+            self.add(name, value.strip(HTTP_WHITESPACE))
 
     @classmethod
     def parse(cls, headers: str) -> "HTTPHeaders":
--- a/tornado/http1connection.py
+++ b/tornado/http1connection.py
@@ -391,14 +391,11 @@
             self._request_start_line = start_line
             lines.append(utf8("%s %s HTTP/1.1" % (start_line[0], start_line[1])))
             # Client requests with a non-empty body must have either a
-            # Content-Length or a Transfer-Encoding.
+            # Content-Length or a Transfer-Encoding. If Content-Length is not
+            # present we'll add our own Transfer-Encoding.
             self._chunking_output = (
                 start_line.method in ("POST", "PUT", "PATCH")
                 and "Content-Length" not in headers
-                and (
-                    "Transfer-Encoding" not in headers
-                    or headers["Transfer-Encoding"] == "chunked"
-                )
             )
         else:
             assert isinstance(start_line, httputil.ResponseStartLine)
@@ -420,9 +417,6 @@
                 and (start_line.code < 100 or start_line.code >= 200)
                 # No need to chunk the output if a Content-Length is specified.
                 and "Content-Length" not in headers
-                # Applications are discouraged from touching Transfer-Encoding,
-                # but if they do, leave it alone.
-                and "Transfer-Encoding" not in headers
             )
             # If connection to a 1.1 client will be closed, inform client
             if (
@@ -562,7 +556,7 @@
             return connection_header != "close"
         elif (
             "Content-Length" in headers
-            or headers.get("Transfer-Encoding", "").lower() == "chunked"
+            or is_transfer_encoding_chunked(headers)
             or getattr(start_line, "method", None) in ("HEAD", "GET")
         ):
             # start_line may be a request or response start line; only
@@ -599,14 +593,7 @@
         headers: httputil.HTTPHeaders,
         delegate: httputil.HTTPMessageDelegate,
     ) -> Optional[Awaitable[None]]:
         if "Content-Length" in headers:
-            if "Transfer-Encoding" in headers:
-                # Response cannot contain both Content-Length and
-                # Transfer-Encoding headers.
-                # http://tools.ietf.org/html/rfc7230#section-3.3.3
-                raise httputil.HTTPInputError(
-                    "Response with both Transfer-Encoding and Content-Length"
-                )
             if "," in headers["Content-Length"]:
                 # Proxies sometimes cause Content-Length headers to get
                 # duplicated.  If all the values are identical then we can
@@ -632,21 +619,23 @@
                 raise httputil.HTTPInputError("Content-Length too long")
         else:
             content_length = None
 
+        is_chunked = is_transfer_encoding_chunked(headers)
+
         if code == 204:
             # This response code is not allowed to have a non-empty body,
             # and has an implicit length of zero instead of read-until-close.
             # http://www.w3.org/Protocols/rfc2616/rfc2616-sec4.html#sec4.3
-            if "Transfer-Encoding" in headers or content_length not in (None, 0):
+            if is_chunked or content_length not in (None, 0):
                 raise httputil.HTTPInputError(
                     "Response with code %d should not have body" % code
                 )
             content_length = 0
 
+        if is_chunked:
+            return self._read_chunked_body(delegate)
         if content_length is not None:
             return self._read_fixed_body(content_length, delegate)
-        if headers.get("Transfer-Encoding", "").lower() == "chunked":
-            return self._read_chunked_body(delegate)
         if self.is_client:
             return self._read_body_until_close(delegate)
         return None
@@ -864,3 +853,25 @@
     if HEXDIGITS.fullmatch(s) is None:
         raise ValueError("not a hexadecimal integer: %r" % s)
     return int(s, 16)
+
+
+def is_transfer_encoding_chunked(headers: httputil.HTTPHeaders) -> bool:
+    """Returns true if the headers specify Transfer-Encoding: chunked.
+
+    Raise httputil.HTTPInputError if any other transfer encoding is used.
+    """
+    if "Transfer-Encoding" not in headers:
+        return False
+    if "Content-Length" in headers:
+        # Message cannot contain both Content-Length and
+        # Transfer-Encoding headers.
+        # http://tools.ietf.org/html/rfc7230#section-3.3.3
+        raise httputil.HTTPInputError(
+            "Message with both Transfer-Encoding and Content-Length"
+        )
+    if headers["Transfer-Encoding"].lower() == "chunked":
+        return True
+    # Only chunked is supported; any other value is rejected, never ignored.
+    raise httputil.HTTPInputError(
+        "Unsupported Transfer-Encoding %s" % headers["Transfer-Encoding"]
+    )
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.85}
```
