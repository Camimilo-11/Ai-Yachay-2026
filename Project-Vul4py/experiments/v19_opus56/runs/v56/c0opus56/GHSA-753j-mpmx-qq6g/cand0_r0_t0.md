## Vulnerability

**Type:** HTTP request smuggling through inconsistent interpretation of message framing (CWE-444).

**Location:** `HTTP1Connection._read_body` in `tornado/http1connection.py`, with a contributing problem in `HTTPHeaders.parse_line` in `tornado/httputil.py`.

**Root cause:**

1. **Unsupported `Transfer-Encoding` values are ignored.** `_read_body` reads a chunked body only if the header value is exactly `chunked` (case-insensitive). Any other value falls through. On the server side the function then returns `None`, so the request is treated as having no body. Repeated headers are joined with a comma, so two `Transfer-Encoding: chunked` headers become `chunked,chunked` and are also ignored.
2. **Header values are stripped too liberally.** `value.strip()` with no arguments removes all Unicode whitespace, not only the space and tab that HTTP allows. The data is decoded as latin1, so bytes such as `\x85`, `\xa0`, `\x0b` and `\x0c` are silently removed. A malformed value such as `\xa0chunked` is therefore accepted as `chunked`, while another HTTP implementation may treat it as something else.

**Exploitation:** The attacker needs a front-end proxy that forwards such headers and frames the message differently from Tornado. For example, the attacker sends a keep-alive request with two `Transfer-Encoding: chunked` headers, or with `Transfer-Encoding: gzip, chunked`. The proxy forwards the whole chunked body as one request. Tornado assumes there is no body, leaves those bytes in the stream, and its server loop parses them as further requests. Attacker-controlled body bytes can thus become a smuggled request, which may bypass proxy access controls or desynchronise responses on a shared connection.

```json
{
  "evidence": [
    {
      "file": "tornado/http1connection.py",
      "line": 593,
      "quote": "headers = httputil.HTTPHeaders.parse(data_str[eol:])"
    },
    {
      "file": "tornado/http1connection.py",
      "line": 648,
      "quote": "if headers.get(\"Transfer-Encoding\", \"\").lower() == \"chunked\":"
    },
    {
      "file": "tornado/http1connection.py",
      "line": 652,
      "quote": "return None"
    },
    {
      "file": "tornado/httputil.py",
      "line": 141,
      "quote": "native_str(self[norm_name]) + \",\" + native_str(value)"
    },
    {
      "file": "tornado/httputil.py",
      "line": 174,
      "quote": "new_part = \" \" + line.lstrip()"
    },
    {
      "file": "tornado/httputil.py",
      "line": 182,
      "quote": "self.add(name, value.strip())"
    }
  ]
}
```

## Fix

- **`_read_body`:** If `Transfer-Encoding` is present, it must be exactly `chunked` (case-insensitive). Otherwise the code raises `HTTPInputError`. The existing handler in `_read_message` catches that error, sends a 400 response on the server side, and closes the connection. Leftover body bytes can no longer be parsed as a new request.
- **`parse_line`:** Only spaces and tabs are stripped from header values and continuation lines. Values padded with other characters no longer normalise to `chunked` or to a valid `Content-Length`, so they are rejected.

Ordinary chunked, fixed-length and bodiless messages follow the same paths as before. The existing checks for `Transfer-Encoding` combined with `Content-Length`, and for 204 responses, are unchanged, including their error messages.

One intentional behaviour change affects the client side. Responses with an unsupported `Transfer-Encoding` that have a body to read are now rejected, where previously they were read until close without being decoded.

## Patch

```diff
--- a/tornado/http1connection.py
+++ b/tornado/http1connection.py
@@ -645,7 +645,15 @@
 
         if content_length is not None:
             return self._read_fixed_body(content_length, delegate)
-        if headers.get("Transfer-Encoding", "").lower() == "chunked":
+        if "Transfer-Encoding" in headers:
+            # Be strict here: ignoring a transfer-encoding we don't understand
+            # would leave the body in the stream to be parsed as the next
+            # request, which permits request smuggling when a proxy interprets
+            # the header differently. Only a single "chunked" is supported.
+            if headers["Transfer-Encoding"].lower() != "chunked":
+                raise httputil.HTTPInputError(
+                    "Unsupported Transfer-Encoding %s" % headers["Transfer-Encoding"]
+                )
             return self._read_chunked_body(delegate)
         if self.is_client:
             return self._read_body_until_close(delegate)
--- a/tornado/httputil.py
+++ b/tornado/httputil.py
@@ -62,6 +62,10 @@
     from asyncio import Future  # noqa: F401
     import unittest  # noqa: F401
 
+# The only characters HTTP allows as optional whitespace around header values.
+# To be used as an argument to str.strip() and related methods.
+HTTP_WHITESPACE = " \t"
+
 
 @lru_cache(1000)
 def _normalize_header(name: str) -> str:
@@ -171,15 +175,15 @@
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

```json
{
  "claim": 1,
  "confidence": 0.87
}
```
