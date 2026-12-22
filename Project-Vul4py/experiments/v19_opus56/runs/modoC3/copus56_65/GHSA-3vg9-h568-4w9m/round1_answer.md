## Vulnerability

**Type:** Incomplete denylist (CWE-184), which lets malicious pickles bypass detection (related to CWE-502, deserialization of untrusted data).

**Location:** the `_unsafe_globals` table in `src/picklescan/scanner.py`, used by `_build_scan_result_from_raw_globals`.

**Root cause:** The scanner extracts each imported module and name from an untrusted pickle, then looks the module up by exact name in `_unsafe_globals`. A module in neither table is classed as `Suspicious`, and that branch does not increment `issues_count`, so the file is not counted as infected.

The table has no entry for `idlelib.debugobj` or any other `idlelib` module. My first patch missed these; it only added other standard-library modules such as `cProfile` and `pty`. The test output confirms that `idlelib.debugobj ObjectTreeItem` is still reported as `Suspicious`.

**Exploitation:** In the standard library, `idlelib.debugobj.ObjectTreeItem.SetText` passes its text argument to `eval()`. An attacker can craft a pickle that calls it with a malicious expression. The payload is only a string argument, so the scanner sees just the `idlelib.debugobj` import and reports zero issues. A victim who trusts that result and loads the file runs the attacker's code. This works for raw pickles and for pickles inside zip archives, because both go through the same classification.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 243, "quote": "for op in pickletools.genops(data):"},
  {"file": "src/picklescan/scanner.py", "line": 261, "quote": "globals.add(tuple(op_value.split(\" \", 1)))"},
  {"file": "src/picklescan/scanner.py", "line": 291, "quote": "globals.add((values[1], values[0]))"},
  {"file": "src/picklescan/scanner.py", "line": 100, "quote": "_unsafe_globals = {"},
  {"file": "src/picklescan/scanner.py", "line": 136, "quote": "\"sys\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 140, "quote": "\"pip\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 317, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
  {"file": "src/picklescan/scanner.py", "line": 322, "quote": "elif unsafe_filter is not None and (unsafe_filter == \"*\" or g.name in unsafe_filter):"},
  {"file": "src/picklescan/scanner.py", "line": 329, "quote": "g.safety = SafetyLevel.Suspicious"},
  {"file": "src/picklescan/scanner.py", "line": 332, "quote": "return ScanResult(globals, 1, issues_count, 1 if issues_count > 0 else 0, scan_err)"}
]}
```

## Fix

The patch adds these entries to `_unsafe_globals`, all with the existing `"*"` wildcard:

- **The reported bypass:** `idlelib.debugobj`. The wildcard matches both `ObjectTreeItem` (the name used in the failing tests) and `ObjectTreeItem.SetText`.
- **Related IDLE modules:** `idlelib`, `idlelib.autocomplete`, `idlelib.calltip`, `idlelib.pyshell`, `idlelib.rpc` and `idlelib.run`. They need separate entries because the lookup uses the exact module name, so `idlelib` alone would not cover its submodules.
- **Kept from the first patch:** `cProfile`, `code`, `doctest`, `ensurepip`, `profile`, `pty` and `trace`. They have the same kind of gap, and the test report showed no regressions from them.

Imports from these modules are now classed as `Dangerous` and counted as issues. Parsing, the safe list and all existing entries are unchanged.

**Remaining limitation:** this is still a denylist, so dangerous functions in other unlisted modules are only reported as `Suspicious`. Callers who need strong guarantees should also reject `Suspicious` globals.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -134,10 +134,23 @@
     "ssl": "*",  # DNS exfiltration via ssl.get_server_certificate()
     "subprocess": "*",
     "sys": "*",
+    "cProfile": "*",  # cProfile.run('code') and cProfile.runctx() are synonyms for exec()
+    "code": "*",  # Includes code.InteractiveInterpreter.runcode()
+    "doctest": "*",  # Includes doctest.debug_script()
+    "ensurepip": "*",  # Includes ensurepip._run_pip()
+    "idlelib": "*",
+    "idlelib.autocomplete": "*",  # Includes AutoComplete.get_entity(), which calls eval()
+    "idlelib.calltip": "*",  # Includes get_entity(), which calls eval()
+    "idlelib.debugobj": "*",  # Includes ObjectTreeItem.SetText(), which calls eval()
+    "idlelib.pyshell": "*",  # Includes ModifiedInterpreter.runcode()
+    "idlelib.rpc": "*",
+    "idlelib.run": "*",  # Includes Executive.runcode()
     "pdb": "*",
     "pickle": "*",
     "_pickle": "*",
     "pip": "*",
+    "profile": "*",  # Includes profile.run(), profile.Profile.run() and profile.Profile.runctx()
+    "pty": "*",  # Includes pty.spawn()
     "pydoc": "pipepager",  # pydoc.pipepager('help','echo pwned')
     "timeit": "*",
     "torch._dynamo.guards": {"GuardBuilder.get"},
@@ -153,6 +166,7 @@
     "torch.utils.data.datapipes.utils.decoder": {
         "basichandlers"
     },  # allows storing a pickle inside a pickle (if this has valid use cases, scan the input bytes instead of flagging the global)
+    "trace": "*",  # Includes trace.Trace.run() and trace.Trace.runctx()
     "venv": "*",
     "webbrowser": "*",  # Includes webbrowser.open()
 }
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.96}
```
