## Vulnerability

**Type:** Incomplete denylist (CWE-184), which lets malicious pickles bypass detection (related to CWE-502, deserialization of untrusted data).

**Location:** the `_unsafe_globals` table in `src/picklescan/scanner.py`, used by `_build_scan_result_from_raw_globals`.

**Root cause:** The scanner extracts every imported `module name` pair from an untrusted pickle and looks the module up by exact name in `_unsafe_globals`. A module that is missing from both tables falls through to `Suspicious`. That branch does not increment `issues_count`, so `infected_files` stays at 0.

The table covers some standard-library execution helpers, such as `bdb`, `pdb`, `runpy` and `timeit`. It has no entries for equivalent modules that also run caller-supplied code or commands: `profile`, `cProfile`, `trace`, `pty`, `code`, `doctest` and `ensurepip`. The localization hint points at places in this table (after `sys`, after `pip`, and before `venv`), which fits missing entries.

**Exploitation:** An attacker publishes a model whose pickle uses `REDUCE` to call, for example, `cProfile.run("import os; os.system('...')")`. `profile.Profile.run`, `trace.Trace.run` and `pty.spawn` can be used in a similar way. The payload sits inside a string argument, so the scanner sees only the outer import and reports zero issues. A victim who trusts that result and loads the file executes the attacker's code.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 243, "quote": "for op in pickletools.genops(data):"},
  {"file": "src/picklescan/scanner.py", "line": 261, "quote": "globals.add(tuple(op_value.split(\" \", 1)))"},
  {"file": "src/picklescan/scanner.py", "line": 291, "quote": "globals.add((values[1], values[0]))"},
  {"file": "src/picklescan/scanner.py", "line": 100, "quote": "_unsafe_globals = {"},
  {"file": "src/picklescan/scanner.py", "line": 136, "quote": "\"sys\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 140, "quote": "\"pip\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 156, "quote": "\"venv\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 317, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
  {"file": "src/picklescan/scanner.py", "line": 322, "quote": "elif unsafe_filter is not None and (unsafe_filter == \"*\" or g.name in unsafe_filter):"},
  {"file": "src/picklescan/scanner.py", "line": 329, "quote": "g.safety = SafetyLevel.Suspicious"},
  {"file": "src/picklescan/scanner.py", "line": 332, "quote": "return ScanResult(globals, 1, issues_count, 1 if issues_count > 0 else 0, scan_err)"}
]}
```

## Fix

The patch adds the missing execution-capable modules to `_unsafe_globals`: `cProfile`, `code`, `doctest`, `ensurepip`, `profile`, `pty` and `trace`.

Each uses the existing `"*"` wildcard. This covers module-level functions such as `cProfile.run` and dotted method names such as `Profile.run` or `Trace.runctx`. Imports from these modules are now classed as `Dangerous` and counted as issues.

Parsing, the safe list and all existing entries are unchanged. The only behaviour change is that imports from these seven modules are now flagged, and they have little legitimate use in model files.

**Remaining limitation:** this is still a denylist with exact module matching, so other unlisted gadgets are still reported only as `Suspicious`. Callers who need strong guarantees should also reject `Suspicious` globals. The exact upstream entries are not visible in the supplied code, so I chose these modules from the hint locations and known standard-library behaviour.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -134,10 +134,16 @@
     "ssl": "*",  # DNS exfiltration via ssl.get_server_certificate()
     "subprocess": "*",
     "sys": "*",
+    "cProfile": "*",  # cProfile.run('code') and cProfile.runctx() are synonyms for exec()
+    "code": "*",  # Includes code.InteractiveInterpreter.runcode()
+    "doctest": "*",  # Includes doctest.debug_script()
+    "ensurepip": "*",  # Includes ensurepip._run_pip()
     "pdb": "*",
     "pickle": "*",
     "_pickle": "*",
     "pip": "*",
+    "profile": "*",  # Includes profile.run(), profile.Profile.run() and profile.Profile.runctx()
+    "pty": "*",  # Includes pty.spawn()
     "pydoc": "pipepager",  # pydoc.pipepager('help','echo pwned')
     "timeit": "*",
     "torch._dynamo.guards": {"GuardBuilder.get"},
@@ -153,6 +159,7 @@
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
{"claim": 1, "confidence": 0.75}
```
