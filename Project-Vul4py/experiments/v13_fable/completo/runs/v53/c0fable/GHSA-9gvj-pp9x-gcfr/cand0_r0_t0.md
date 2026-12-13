## Vulnerability

**Type:** Off-by-one error (CWE-193) that lets a malicious pickle evade detection (CWE-693, protection mechanism failure).

**Location:** `_list_globals()` in `src/picklescan/scanner.py`, in the `STACK_GLOBAL` handling.

**Root cause:** When the scanner meets a `STACK_GLOBAL` opcode at index `n`, it walks backwards over the preceding opcodes to recover the module and name strings. The loop is `for offset in range(1, n)`, so it visits `ops[n-1]` down to `ops[1]` and never looks at `ops[0]`. The code implicitly assumes the first opcode is always something uninteresting such as `PROTO`. That opcode is optional, so an attacker can omit it.

**Exploit:** A pickle whose very first opcode is the module string, for example:

```
SHORT_BINUNICODE 'os'        # ops[0], never inspected
SHORT_BINUNICODE 'system'    # ops[1]
STACK_GLOBAL                 # ops[2], n = 2, range(1, 2) visits only ops[1]
SHORT_BINUNICODE 'id'; TUPLE1; REDUCE; STOP
```

- Only one value is collected, so the code raises `ValueError`.
- `scan_pickle_bytes` only catches `GenOpsError`, so the `ValueError` propagates and the scan aborts.
- The `os.system` import is therefore never recorded or reported as dangerous, while Python's unpickler would load the file and run the command.
- The same happens with `MEMOIZE` opcodes interleaved (`'os' MEMOIZE 'system' MEMOIZE STACK_GLOBAL`), because the memo ops are skipped and `ops[0]` is still out of reach.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 234, "quote": "for op in pickletools.genops(data):"},
  {"file": "src/picklescan/scanner.py", "line": 253, "quote": "elif op_name == \"STACK_GLOBAL\":"},
  {"file": "src/picklescan/scanner.py", "line": 255, "quote": "for offset in range(1, n):"},
  {"file": "src/picklescan/scanner.py", "line": 279, "quote": "if len(values) != 2:"},
  {"file": "src/picklescan/scanner.py", "line": 280, "quote": "raise ValueError("},
  {"file": "src/picklescan/scanner.py", "line": 338, "quote": "except GenOpsError as e:"}
]}
```

## Fix

The patch changes the backward search to `range(1, n + 1)` so that it also inspects `ops[0]`. With this, the example above yields the two values `system` and `os`, the global `("os", "system")` is recorded, and `_build_scan_result_from_raw_globals` flags it as dangerous.

Existing behaviour is otherwise unchanged:

- The loop still stops as soon as two values are found, so pickles that already scanned correctly, such as those starting with `PROTO`, give identical results.
- If `ops[0]` is not a string opcode it is classified as `"unknown"` (dangerous) by the existing logic, which is the conservative outcome.

The hint also points at line 269, which by my count falls in the string-opcode list; I could not identify a second defect there from the code shown, so the patch touches only line 255.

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
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.8}
```
