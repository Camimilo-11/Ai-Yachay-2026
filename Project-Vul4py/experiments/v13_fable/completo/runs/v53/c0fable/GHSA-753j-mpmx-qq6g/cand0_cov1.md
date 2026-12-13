## Vulnerability

**HTTP request smuggling through lenient message framing (CWE-444)**, in `tornado/http1connection.py` (`_read_body`, `_can_keep_alive`, `write_headers`) and `tornado/httputil.py` (`HTTPHeaders.parse_line`).

There are three cooperating root causes; the third is the one the re-check pointed at and my first patch missed.

1. **Unknown `Transfer-Encoding` values are silently ignored on input.** `_read_body` only reads a chunked body when the value is exactly `chunked` (case-insensitive). Any other value, such as `gzip, chunked` or a duplicated header (which `HTTPHeaders.add` joins into `chunked,chunked`), is not rejected. On the server side `_read_body` then returns `None`, so no body is consumed. The connection stays alive, and `_server_request_loop` parses the unread body bytes as the next request.

2. **Header values are stripped of far more than HTTP whitespace.** Header bytes are decoded as latin-1 and values are cleaned with argument-less `str.strip()` / `str.lstrip()`. These remove every Unicode whitespace character (`\x0b`, `\x0c`, `\x1c`–`\x1f`, `\x85`, `\xa0`), not just space and tab. So `Transfer-Encoding: \x0bchunked` or `Content-Length: \x0c10` becomes a valid framing header for Tornado, while a proxy in front treats it as unknown.

3. **On output, an application-supplied `Transfer-Encoding` is passed through unchecked.** In `write_headers`, `_chunking_output` is switched off whenever the headers already contain `Transfer-Encoding` (server side), or contain one that is not exactly `chunked` (client side). The header is then sent as given while `_format_chunk` writes the body raw. A Tornado application that forwards or sets such a header therefore emits a message whose declared transfer coding does not match the bytes on the wire.

**Exploitation:** an attacker sends a request through a front-end proxy that interprets these framing headers differently from Tornado. The two disagree on where the body ends, and the attacker's body bytes become a second, smuggled request on the reused backend connection. That allows bypassing front-end access controls, poisoning caches, or hijacking other users' responses. On the client side an unknown `Transfer-Encoding` falls back to read-until-close, giving the same desync for responses.

```json
{"evidence": [
  {"file": "tornado/http1connection.py", "line": 203, "quote": "start_line_str, headers = self._parse_headers(header_data)"},
  {"file": "tornado/http1connection.py", "line": 589, "quote": "data_str = native_str(data.decode(\"latin1\")).lstrip(\"\\r\\n\")"},
  {"file": "tornado/http1connection.py", "line": 648, "quote": "if headers.get(\"Transfer-Encoding\", \"\").lower() == \"chunked\":"},
  {"file": "tornado/http1connection.py", "line": 650, "quote": "if self.is_client:"},
  {"file": "tornado/http1connection.py", "line": 652, "quote": "return None"},
  {"file": "tornado/http1connection.py", "line": 565, "quote": "or headers.get(\"Transfer-Encoding\", \"\").lower() == \"chunked\""},
  {"file": "tornado/http1connection.py", "line": 827, "quote": "conn = HTTP1Connection(self.stream, False, self.params, self.context)"},
  {"file": "tornado/http1connection.py", "line": 399, "quote": "\"Transfer-Encoding\" not in headers"},
  {"file": "tornado/http1connection.py", "line": 400, "quote": "or headers[\"Transfer-Encoding\"] == \"chunked\""},
  {"file": "tornado/http1connection.py", "line": 425, "quote": "and \"Transfer-Encoding\" not in headers"},
  {"file": "tornado/http1connection.py", "line": 440, "quote": "headers[\"Transfer-Encoding\"] = \"chunked\""},
  {"file": "tornado/http1connection.py", "line": 488, "quote": "return chunk"},
  {"file": "tornado/httputil.py", "line": 141, "quote": "native_str(self[norm_name]) + \",\" + native_str(value)"},
  {"file": "tornado/httputil.py", "line": 174, "quote": "new_part = \" \" + line.lstrip()"},
  {"file": "tornado/httputil.py", "line": 182, "quote": "self.add(name, value.strip())"}
]}
```

## Fix

- **Strict `Transfer-Encoding` check on input.** A new helper `is_transfer_encoding_chunked(headers)` returns `False` when the header is absent and `True` when it is exactly `chunked`. It raises `httputil.HTTPInputError` for any other value, or when `Content-Length` is also present. `_read_body` and `_can_keep_alive` both use it. Both run inside the `try` in `_read_message` that already catches `HTTPInputError`, so a server answers `400 Bad Request` and closes the connection.
- **Only space and tab are stripped.** `tornado/httputil.py` gains `HTTP_WHITESPACE = " \t"`, and `parse_line` strips only those characters. Other control or whitespace characters stay in the value, so `parse_int` or the strict comparison rejects them.
- **Output framing no longer depends on an application-supplied `Transfer-Encoding` (the hinted lines 394, 398-401, 423-425).** The `Transfer-Encoding` conditions are removed from both `_chunking_output` expressions in `write_headers`. Whenever a body is expected and there is no `Content-Length`, Tornado now chunks the body itself, and the existing assignment at line 440 overwrites the header with `chunked`.

Behaviour changes to be aware of:

- The "both `Transfer-Encoding` and `Content-Length`" error message now reads "Message with both…" instead of "Response with both…". A test matching the old log text would need updating.
- A client now gets an error for a response with a non-chunked `Transfer-Encoding` (for example `identity`), where it previously read until close.
- An application that set its own `Transfer-Encoding` without `Content-Length` and did its own framing will now have the header replaced with `chunked` and the body chunked by Tornado.

Well-formed messages are otherwise handled as before: chunked, fixed `Content-Length`, no body, and client read-until-close.

## Patch

```diff
--- a/tornado/http1connection.py
+++ b/tornado/http1connection.py
@@ -391,14 +391,11 @@
             self._request_start_line = start_line
             lines.append(utf8("%s %s HTTP/1.1" % (start_line[0], start_line[1])))
             # Client requests with a non-empty body must have either a
-            # Content-Length or a Transfer-Encoding.
+            # Content-Length or a Transfer-Encoding. If Content-Length is not
+            # present we'll add our Transfer-Encoding below.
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
@@ -600,13 +594,6 @@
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
 
         if content_length is not None:
             return self._read_fixed_body(content_length, delegate)
-        if headers.get("Transfer-Encoding", "").lower() == "chunked":
+        if is_chunked:
             return self._read_chunked_body(delegate)
         if self.is_client:
             return self._read_body_until_close(delegate)
         return None
@@ -865,3 +854,27 @@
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
+    # Be as strict as possible here: if a proxy and this server accept
+    # slightly different things, mismatched framing can lead to request
+    # smuggling.
+    if "Transfer-Encoding" not in headers:
+        return False
+    if "Content-Length" in headers:
+        # Message cannot contain both Content-Length and
+        # Transfer-Encoding headers.
+        # http://tools.ietf.org/html/rfc7230#section-3.3.3
+        raise httputil.HTTPInputError(
+            "Message with both Transfer-Encoding and Content-Length"
+        )
+    if headers["Transfer-Encoding"].lower() != "chunked":
+        raise httputil.HTTPInputError(
+            "Unsupported Transfer-Encoding %s" % headers["Transfer-Encoding"]
+        )
+    return True
--- a/tornado/httputil.py
+++ b/tornado/httputil.py
@@ -61,6 +61,9 @@
     from typing import Deque  # noqa: F401
     from asyncio import Future  # noqa: F401
     import unittest  # noqa: F401
 
+# To be used with str.strip() and related methods.
+HTTP_WHITESPACE = " \t"
+
 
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
```

## Self-assessment

Nothing was run; the patch was written by reading the two files only.

```json
{"claim": 1, "confidence": 0.85}
```
