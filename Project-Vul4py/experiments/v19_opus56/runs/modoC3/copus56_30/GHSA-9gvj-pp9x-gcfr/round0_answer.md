## Vulnerability

**Type:** Off-by-one error in security-relevant parsing, leading to a scanner bypass (CWE-193, resulting in CWE-693 Protection Mechanism Failure / CWE-502 exposure).

**Location:** `_list_globals()` in `src/picklescan/scanner.py`, in the `STACK_GLOBAL` handling.

**Root cause:** To resolve the module and name used by `STACK_GLOBAL`, the scanner walks backwards through the opcodes with `range(1, n)`. The largest offset is `n - 1`, so the earliest opcode examined is `ops[1]`. `ops[0]` is never examined.

Pickle streams do not have to start with a `PROTO` opcode, so an attacker can put the module string at position 0. The scanner then collects only one value and raises `ValueError`. `scan_pickle_bytes` only catches `GenOpsError`, so the exception aborts the scan and no dangerous global is reported.

**Exploitation:** An attacker supplies a pickle with this opcode sequence:

`UNICODE 'os'`, `UNICODE 'system'`, `STACK_GLOBAL`, `MARK`, `UNICODE '<command>'`, `TUPLE`, `REDUCE`, `STOP`

Python's unpickler resolves and calls `os.system`. The scanner fails with "Found 1 values for STACK_GLOBAL" instead of flagging `os system` as dangerous. Any workflow that does not treat a scanner crash as a detection can go on to load the file. Globals already found, and any files still to be scanned, are also lost from the report.

**Related weakness:** The string opcode allowlist omits `STRING`, `BINSTRING` and `SHORT_BINSTRING`, which can also supply strings to `STACK_GLOBAL`. These are currently reported as `unknown`, so they are still flagged, but the real import is hidden.

```json
{
  "evidence": [
    {
      "file": "src/picklescan/scanner.py",
      "line": 234,
      "quote": "for op in pickletools.genops(data):"
    },
    {
      "file": "src/picklescan/scanner.py",
      "line": 253,
      "quote": "elif op_name == \"STACK_GLOBAL\":"
    },
    {
      "file": "src/picklescan/scanner.py",
      "line": 255,
      "quote": "for offset in range(1, n):"
    },
    {
      "file": "src/picklescan/scanner.py",
      "line": 269,
      "quote": "\"BINUNICODE8\","
    },
    {
      "file": "src/picklescan/scanner.py",
      "line": 274,
      "quote": "values.append(\"unknown\")"
    },
    {
      "file": "src/picklescan/scanner.py",
      "line": 279,
      "quote": "if len(values) != 2:"
    },
    {
      "file": "src/picklescan/scanner.py",
      "line": 280,
      "quote": "raise ValueError("
    },
    {
      "file": "src/picklescan/scanner.py",
      "line": 338,
      "quote": "except GenOpsError as e:"
    }
  ]
}
```

## Fix

1. **Loop bound:** `range(1, n)` becomes `range(1, n + 1)`, so the backward walk includes `ops[0]`. A module string at the start of the stream is now resolved, and `os system` is matched against the unsafe list.
2. **String opcodes:** `STRING`, `BINSTRING` and `SHORT_BINSTRING` are added to the recognised string opcodes. The real module and name are now reported and classified instead of `unknown`.

Existing behaviour is preserved because the loop still stops once two values are found. Pickles whose two operands were already found after position 0 resolve as before. The one intended reporting change is for `STACK_GLOBAL` operands pushed by the three legacy string opcodes: they are now classified by their actual names, so a harmless import is no longer automatically marked dangerous.

I have not run the patch or any tests.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -252,21 +252,24 @@
                 globals.add(tuple(op_value.split(" ", 1)))
             elif op_name == "STACK_GLOBAL":
                 values = []
-                for offset in range(1, n):
+                for offset in range(1, n + 1):
                     if ops[n - offset][0].name in [
                         "MEMOIZE",
                         "PUT",
                         "BINPUT",
                         "LONG_BINPUT",
                     ]:
                         continue
                     if ops[n - offset][0].name in ["GET", "BINGET", "LONG_BINGET"]:
                         values.append(memo[int(ops[n - offset][1])])
                     elif ops[n - offset][0].name not in [
                         "SHORT_BINUNICODE",
                         "UNICODE",
                         "BINUNICODE",
                         "BINUNICODE8",
+                        "STRING",
+                        "BINSTRING",
+                        "SHORT_BINSTRING",
                     ]:
                         _log.debug(
                             "Presence of non-string opcode, categorizing as an unknown dangerous import"
```

## Self-assessment

```json
{
  "claim": 1,
  "confidence": 0.88
}
```
