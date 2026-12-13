## Vulnerability

**Type:** Off-by-one error (CWE-193) that lets a malicious pickle evade the scanner (CWE-693, protection mechanism failure).

**Location:** `_list_globals()` in `src/picklescan/scanner.py`, in the `STACK_GLOBAL` branch.

**Root cause:** For a `STACK_GLOBAL` at index `n`, the scanner walks backwards over earlier opcodes to recover the module and attribute names. The loop is `for offset in range(1, n)`, so it visits `ops[n-1]` down to `ops[1]` and never reads `ops[0]`. The code assumes the first opcode is never an operand, but a leading `PROTO` is optional and an attacker can omit it.

**Exploit:** A pickle whose first opcode is the module string:

```
SHORT_BINUNICODE 'os'        # ops[0], never inspected
SHORT_BINUNICODE 'system'    # ops[1]
STACK_GLOBAL                 # ops[2], n = 2, range(1, 2) visits only ops[1]
SHORT_BINUNICODE 'id'; TUPLE1; REDUCE; STOP
```

- Only one value is collected, so the code raises `ValueError`.
- `scan_pickle_bytes` catches only `GenOpsError`, so the `ValueError` propagates and no dangerous import is reported.
- The `os.system` global is never added to the result, while Python's unpickler loads the file and runs the command.

**Line 269 (the string-opcode list):** this list decides which preceding opcodes have their real value used; everything else is recorded as `"unknown"`. It contains only the unicode opcodes. From my knowledge of the Python 3 unpickler (not visible in the shown files), `STRING`, `BINSTRING` and `SHORT_BINSTRING` also produce `str` under the default encoding and are accepted by `STACK_GLOBAL`. So the same position-0 payload written with those opcodes is equally loadable, and the scanner cannot name its import.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 234, "quote": "for op in pickletools.genops(data):"},
  {"file": "src/picklescan/scanner.py", "line": 253, "quote": "elif op_name == \"STACK_GLOBAL\":"},
  {"file": "src/picklescan/scanner.py", "line": 255, "quote": "for offset in range(1, n):"},
  {"file": "src/picklescan/scanner.py", "line": 265, "quote": "elif ops[n - offset][0].name not in ["},
  {"file": "src/picklescan/scanner.py", "line": 269, "quote": "\"BINUNICODE8\","},
  {"file": "src/picklescan/scanner.py", "line": 274, "quote": "values.append(\"unknown\")"},
  {"file": "src/picklescan/scanner.py", "line": 279, "quote": "if len(values) != 2:"},
  {"file": "src/picklescan/scanner.py", "line": 280, "quote": "raise ValueError("},
  {"file": "src/picklescan/scanner.py", "line": 338, "quote": "except GenOpsError as e:"}
]}
```

## Fix

The patch makes two changes in the `STACK_GLOBAL` branch:

1. **Line 255:** `range(1, n)` becomes `range(1, n + 1)`, so the backward search also reads `ops[0]`. The example above now yields `("os", "system")`, which `_build_scan_result_from_raw_globals` flags as dangerous. This is the security fix.
2. **Line 269:** `STRING`, `BINSTRING` and `SHORT_BINSTRING` are added to the string-opcode list, so their operands are resolved to the real module and name instead of `"unknown"`.

The second change is my inference from the hint, not something I can prove from the shown code. With change 1 alone, a byte-string payload is already flagged as dangerous via `"unknown"`, so change 2 improves attribution but is not needed to close the bypass.

Change 2 has one trade-off: a byte-string global whose module is on neither list is now rated suspicious, where it was previously dangerous via `"unknown"`. That matches how the unicode opcodes are already treated. If you prefer the stricter behaviour, drop the second hunk.

Existing behaviour is otherwise preserved:

- The loop still stops once two values are found, so pickles that already scanned correctly give identical results.
- A non-string opcode at `ops[0]` still falls into the existing `"unknown"` (dangerous) path.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -252,7 +252,7 @@
                 globals.add(tuple(op_value.split(" ", 1)))
             elif op_name == "STACK_GLOBAL":
                 values = []
-                for offset in range(1, n):
+                for offset in range(1, n + 1):
                     if ops[n - offset][0].name in [
                         "MEMOIZE",
                         "PUT",
@@ -266,6 +266,9 @@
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
{"claim": 1, "confidence": 0.75}
```
