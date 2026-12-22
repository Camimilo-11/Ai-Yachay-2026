## Vulnerability

**Type:** HTTP request smuggling through inconsistent interpretation of message framing (CWE-444).

**Location:** `HTTP1Connection._read_body` in `tornado/http1connection.py`, with a contributing problem in `HTTPHeaders.parse_line` in `tornado/httputil.py`.

**Root cause:**

1. **Unsupported `Transfer-Encoding` values are ignored.** `_read_body` reads a chunked body only if the value is exactly `chunked` (case-insensitive). On the server side, any other value without a `Content-Length` reaches `return None`, so the request is treated as having no body. Repeated headers are joined with a comma, so two `Transfer-Encoding: chunked` headers become `chunked,chunked` and are also ignored.
2. **Header values are stripped too liberally.** `value.strip()` removes all Unicode whitespace, not only space and tab. The data is decoded as latin1, so characters such as `\x85`, `\xa0`, `\x0b` and `\x0c` at the edges of a value are silently removed. A malformed `\xa0chunked` is therefore accepted as `chunked`, while another HTTP implementation may treat it differently.

**Exploitation:** The attacker needs a front-end proxy that forwards such headers and frames the message differently from Tornado. For example, they send a keep-alive request with two `Transfer-Encoding: chunked` headers, or with `Transfer-Encoding: gzip, chunked`. The proxy forwards the whole chunked body as part of one request. Tornado assumes there is no body and leaves those bytes in the stream, where its server loop parses them as further requests. This may bypass proxy access controls or desynchronise responses on a shared connection.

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
    },
    {
      "file": "tornado/http1connection.py",
      "line": 400,
      "quote": "or headers[\"Transfer-Encoding\"] == \"chunked\""
    },
    {
      "file": "tornado/http1connection.py",
      "line": 424,
      "quote": "# but if they do, leave it alone."
    },
    {
      "file": "tornado/http1connection.py",
      "line": 565,
      "quote": "or headers.get(\"Transfer-Encoding\", \"\").lower() == \"chunked\""
    },
    {
      "file": "tornado/http1connection.py",
      "line": 603,
      "quote": "if \"Transfer-Encoding\" in headers:"
    },
    {
      "file": "tornado/http1connection.py",
      "line": 640,
      "quote": "if \"Transfer-Encoding\" in headers or content_length not in (None, 0):"
    },
    {
      "file": "tornado/httputil.py",
      "line": 179,
      "quote": "name, value = line.split(\":\", 1)"
    }
  ]
}
```

## Fix

- **`_read_body`:** If `Transfer-Encoding` is present, it must be exactly `chunked` (case-insensitive). Otherwise the code raises `HTTPInputError`. The existing handler in `_read_message` catches it, sends a 400 on the server side and closes the connection, so leftover body bytes are never parsed as a new request.
- **`parse_line`:** Only spaces and tabs are stripped from header values and continuation lines. Values padded with other characters no longer normalise to `chunked` or to a valid `Content-Length`, so they are rejected.

I rechecked the other hinted lines and kept the patch unchanged:

- **Lines 394, 398-401 and 423-425 (`write_headers`):** These control outgoing messages, using headers supplied by the local application. They play no part in parsing an incoming request. An application that sets `Transfer-Encoding` itself can still produce badly framed output. However, the server-side comment says to leave such headers alone, and forcing chunking could double-encode bodies the application has already chunked.
- **Line 565 (`_can_keep_alive`):** This only decides whether an HTTP/1.0 connection stays open. Even when it allows keep-alive, `_read_body` now rejects an unsupported encoding and the connection is closed.
- **Lines 603-609:** Messages with both `Content-Length` and `Transfer-Encoding` are already rejected here, before any body is read. The error text says "Response" even for requests, but that is only wording, so I left it.
- **Lines 635 and 640:** A 204 response with any `Transfer-Encoding` is already rejected.
- **Line 867:** This is the end of the file and contains no vulnerable logic. A shared helper could go there, but the inline check is enough.

Ordinary chunked, fixed-length and bodiless messages follow the same paths as before. One client-side behaviour changes intentionally: responses with an unsupported `Transfer-Encoding` and a body to read are now rejected, where previously they were read until close without being decoded.

**Not covered:** `parse_line` does not strip or validate header names, so `Transfer-Encoding : chunked` (space before the colon) is stored under a different name and is not caught by this check. That is a related hardening issue outside the hinted lines, and I have not changed it here.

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
  "confidence": 0.77
}
```
