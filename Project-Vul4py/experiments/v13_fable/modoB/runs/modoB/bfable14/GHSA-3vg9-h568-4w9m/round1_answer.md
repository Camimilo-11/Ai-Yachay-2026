## Vulnerability

**Type:** CWE-184 (Incomplete List of Disallowed Inputs), a denylist bypass in the pickle scanner that lets a malicious pickle run code without being flagged.

**Location:** `_unsafe_globals` in `src/picklescan/scanner.py`, as used by `_build_scan_result_from_raw_globals`.

**Root cause:** A global is only reported as dangerous if its exact module name is a key of `_unsafe_globals`. Anything else that is not on the safe list is only "Suspicious", which does not increment `issues_count` or `infected_files`. The denylist has no entries for the `idlelib` modules, whose callables evaluate attacker-supplied strings.

The failing test shows the concrete gadget: `idlelib.debugobj` / `ObjectTreeItem.SetText` was classified as suspicious with 0 issues. My previous patch missed it because it listed only `idlelib.pyshell` and `idlelib.run`, and the lookup is an exact match on the module name.

**Exploit:** An attacker crafts a pickle that imports `idlelib.debugobj.ObjectTreeItem.SetText` via `STACK_GLOBAL` and calls it with a malicious expression string. The scanner reports 0 issues and 0 infected files, and a victim who trusts that result gets code execution on `pickle.load`.

**Uncertainty:** The test output confirms only the `idlelib.debugobj` entry. The other entries I add are inferred from my knowledge of exec-equivalent standard-library gadgets, not from the shown code or the test.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 317, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
  {"file": "src/picklescan/scanner.py", "line": 322, "quote": "elif unsafe_filter is not None and (unsafe_filter == \"*\" or g.name in unsafe_filter):"},
  {"file": "src/picklescan/scanner.py", "line": 329, "quote": "g.safety = SafetyLevel.Suspicious"},
  {"file": "src/picklescan/scanner.py", "line": 136, "quote": "\"sys\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 140, "quote": "\"pip\": \"*\","}
]}
```

## Fix

The patch adds the missing code-execution modules to `_unsafe_globals`, each with the `"*"` wildcard:

- **Confirmed by the failing test:** `idlelib.debugobj` (`ObjectTreeItem.SetText`).
- **Sibling `idlelib` gadgets:** `idlelib.autocomplete` (`AutoComplete.get_entity`), `idlelib.calltip` (`Calltip.fetch_tip`), `idlelib.pyshell` and `idlelib.run` (`runcode`).
- **Other stdlib gadgets kept from the previous patch:** `cProfile`, `profile`, `trace`, `code`, `doctest`, `ensurepip`, `pty`, `ctypes`, `lib2to3.pgen2.grammar` and `lib2to3.pgen2.pgen`.

The wildcard means both plain names (`GLOBAL`) and qualified names such as `ObjectTreeItem.SetText` (`STACK_GLOBAL`) are flagged. The classification logic and all existing entries are unchanged, so the only behaviour change is that pickles importing from these modules are now reported as dangerous instead of suspicious.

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
+    "idlelib.autocomplete": "*",  # AutoComplete.get_entity() calls eval()
+    "idlelib.calltip": "*",  # Calltip.fetch_tip() calls eval()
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
{"claim": 1, "confidence": 0.75}
```
