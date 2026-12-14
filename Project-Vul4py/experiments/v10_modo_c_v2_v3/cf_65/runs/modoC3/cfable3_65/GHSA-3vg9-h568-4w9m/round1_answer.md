## Vulnerability

**Type:** CWE-184 (Incomplete List of Disallowed Inputs), a denylist bypass in the pickle scanner.

**Location:** the `_unsafe_globals` dict in `src/picklescan/scanner.py`, as consulted by `_build_scan_result_from_raw_globals`.

**Root cause:** An imported global is reported as `Dangerous` only if its module is a key of `_unsafe_globals`. Any module in neither list falls through to `Suspicious`, which does not increase `issues_count` or `infected_files`. The denylist has no entry for the `idlelib` family, so the failing tests see `idlelib.debugobj` / `ObjectTreeItem` classified as `Suspicious`.

**Exploit:** An attacker ships a pickle that imports `idlelib.debugobj.ObjectTreeItem`. From my knowledge of IDLE (that module is not among the shown files), its `SetText` method passes a string to `eval()`, which gives code execution on unpickling. The scanner reports 0 issues and 0 infected files, so a victim who trusts the scan loads the file.

**Uncertainty:** The shown code does not reveal exactly which entries upstream added at the three hinted lines. Only `idlelib.debugobj` is confirmed by the failing tests; the other entries are code-execution gadgets I know of from the standard library.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 100, "quote": "_unsafe_globals = {"},
  {"file": "src/picklescan/scanner.py", "line": 317, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
  {"file": "src/picklescan/scanner.py", "line": 322, "quote": "elif unsafe_filter is not None and (unsafe_filter == \"*\" or g.name in unsafe_filter):"},
  {"file": "src/picklescan/scanner.py", "line": 329, "quote": "g.safety = SafetyLevel.Suspicious"},
  {"file": "src/picklescan/scanner.py", "line": 136, "quote": "\"sys\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 140, "quote": "\"pip\": \"*\","}
]}
```

## Fix

The patch adds the missing modules to `_unsafe_globals`, each with the `"*"` wildcard:

- **Confirmed by the tests:** `idlelib.debugobj`. The wildcard matters because the tests import the name `ObjectTreeItem`, while the dangerous method is `ObjectTreeItem.SetText`; `"*"` flags any name from the module.
- **Other `idlelib` gadgets:** `idlelib.autocomplete`, `idlelib.calltip`, `idlelib.pyshell`, `idlelib.run`.
- **Other exec/spawn gadgets (kept from my first patch):** `cProfile`, `profile`, `trace`, `code`, `doctest`, `ensurepip`, `pty`, `ctypes`, `lib2to3.pgen2.grammar`, `lib2to3.pgen2.pgen`.

The classification logic and all existing entries are unchanged. The only behaviour change is that pickles importing from these modules are now reported as dangerous instead of suspicious.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -133,11 +133,25 @@
     "socket": "*",
     "ssl": "*",  # DNS exfiltration via ssl.get_server_certificate()
     "subprocess": "*",
     "sys": "*",
+    "cProfile": "*",  # cProfile.run("import os; os.system('echo pwned')") / cProfile.runctx()
+    "code": "*",  # code.InteractiveInterpreter().runcode() / runsource()
+    "ctypes": "*",  # Arbitrary native code loading/execution
+    "doctest": "*",  # doctest.debug_script() executes arbitrary source
+    "ensurepip": "*",  # ensurepip._run_pip() runs arbitrary code
+    "idlelib.autocomplete": "*",  # AutoComplete.get_entity() / fetch_completions() call eval()
+    "idlelib.calltip": "*",  # Calltip.get_entity() / fetch_tip() call eval()
+    "idlelib.debugobj": "*",  # ObjectTreeItem.SetText() calls eval()
+    "idlelib.pyshell": "*",  # ModifiedInterpreter.runcode() / runcommand()
+    "idlelib.run": "*",  # Executive.runcode()
+    "lib2to3.pgen2.grammar": "*",  # Grammar.loads() / load() unpickle arbitrary data
+    "lib2to3.pgen2.pgen": "*",  # ParserGenerator.make_label() calls eval()
     "pdb": "*",
     "pickle": "*",
     "_pickle": "*",
     "pip": "*",
+    "profile": "*",  # profile.run() / profile.Profile().run() / runctx() exec arbitrary code
+    "pty": "*",  # pty.spawn("sh")
     "pydoc": "pipepager",  # pydoc.pipepager('help','echo pwned')
     "timeit": "*",
     "torch._dynamo.guards": {"GuardBuilder.get"},
@@ -152,7 +166,8 @@
     "torch.utils.collect_env": {"run"},
     "torch.utils.data.datapipes.utils.decoder": {
         "basichandlers"
     },  # allows storing a pickle inside a pickle (if this has valid use cases, scan the input bytes instead of flagging the global)
+    "trace": "*",  # trace.Trace().run() / runctx() exec arbitrary code
     "venv": "*",
     "webbrowser": "*",  # Includes webbrowser.open()
 }
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.86}
```
