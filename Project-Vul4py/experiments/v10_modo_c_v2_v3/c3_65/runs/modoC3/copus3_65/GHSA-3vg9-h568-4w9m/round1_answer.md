## Vulnerability

**Type:** CWE-502 (Deserialization of Untrusted Data). The scanner's denylist misses code-executing globals, so a malicious pickle gets a clean scan.

**Location:** `src/picklescan/scanner.py`, in the `_unsafe_globals` denylist and in the way `_build_scan_result_from_raw_globals` checks it.

**Root cause:**
- Every `GLOBAL`/`INST`/`STACK_GLOBAL` reference is extracted from untrusted bytes.
- A reference only counts as an issue if its module is in `_unsafe_globals` and its name matches. When the value is a set, the match is exact membership.
- Anything else that is not allowlisted is only `Suspicious`, and `infected_files` depends only on `issues_count`.

The failing tests reference `idlelib.debugobj` with name `ObjectTreeItem`, which is the class whose `SetText` method calls `eval`. My previous patch listed only `{"ObjectTreeItem.SetText"}` as a set. Set membership is exact, so the bare class name `ObjectTreeItem` still fell through to `Suspicious`. The original code has no entry for it at all.

The same gap exists for other modules: `_operator` (the C alias of `operator`), `cProfile`, `code`, `profile`, `trace`, `lib2to3.pgen2`, and other `idlelib` helpers.

**Exploit:**
1. An attacker publishes a pickle or model file that imports, for example, `idlelib.debugobj ObjectTreeItem`, `cProfile runctx` or `_operator attrgetter`, and uses it to reach `eval`/`exec`/`os.system`.
2. picklescan reports 0 issues, through any entry point (`scan_file_path`, `scan_bytes`, zip, and so on).
3. The victim trusts the scan, loads the file, and the attacker's code runs.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 100, "quote": "_unsafe_globals = {"},
  {"file": "src/picklescan/scanner.py", "line": 128, "quote": "\"operator\": \"attrgetter\",  # Ex of code execution: operator.attrgetter(\"system\")(__import__(\"os\"))(\"echo pwned\")"},
  {"file": "src/picklescan/scanner.py", "line": 136, "quote": "\"sys\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 261, "quote": "globals.add(tuple(op_value.split(\" \", 1)))"},
  {"file": "src/picklescan/scanner.py", "line": 293, "quote": "globals.add((values[1], values[0]))"},
  {"file": "src/picklescan/scanner.py", "line": 317, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
  {"file": "src/picklescan/scanner.py", "line": 322, "quote": "elif unsafe_filter is not None and (unsafe_filter == \"*\" or g.name in unsafe_filter):"},
  {"file": "src/picklescan/scanner.py", "line": 329, "quote": "g.safety = SafetyLevel.Suspicious"},
  {"file": "src/picklescan/scanner.py", "line": 332, "quote": "return ScanResult(globals, 1, issues_count, 1 if issues_count > 0 else 0, scan_err)"}
]}
```

## Fix

The patch only adds data to `_unsafe_globals`. The scan logic is unchanged.

- **`idlelib` modules (`autocomplete`, `calltip`, `debugobj`, `pyshell`, `run`):** set to `"*"`.
  - These are IDE modules whose classes and functions eval or exec text, for example `ObjectTreeItem.SetText`.
  - They have no legitimate use in model files.
  - Flagging the whole module catches both the bare class reference (`ObjectTreeItem`, which the tests use) and dotted method references.
- **Other entries, as sets that list both the class and its dotted executing methods:**
  - `code`: `InteractiveInterpreter`, `InteractiveConsole` and their `runcode`/`runsource`/`push`.
  - `cProfile`: `run`/`runctx`.
  - `doctest`: `debug_script`.
  - `ensurepip`: `_run_pip`.
  - `lib2to3.pgen2.grammar`: `Grammar`, `Grammar.loads`, which loads a nested pickle.
  - `lib2to3.pgen2.pgen`: `ParserGenerator`.
  - `profile`: `Profile`, `run`/`runctx`.
  - `trace`: `Trace`, `Trace.run`/`Trace.runctx`.
  - `_operator`: `attrgetter`, `methodcaller`.
  - `run_autograd_prof` is added to `torch.utils.bottleneck.__main__`.
- **Why sets:** sets avoid the substring matching that bare strings get at line 322.

**Preserved behaviour:**
- `_safe_globals`, `ScanResult`, `SafetyLevel`, `Global`, the log format and the public API are untouched.
- None of the added modules appear in legitimate PyTorch or NumPy checkpoints, so those still scan with 0 issues.

**Caveat:** I cannot confirm from the shown code that this list matches the upstream advisory exactly. The denylist approach stays inherently incomplete.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -133,26 +133,40 @@
     "socket": "*",
     "ssl": "*",  # DNS exfiltration via ssl.get_server_certificate()
     "subprocess": "*",
     "sys": "*",
+    "code": {
+        "InteractiveInterpreter",
+        "InteractiveInterpreter.runcode",
+        "InteractiveInterpreter.runsource",
+        "InteractiveConsole",
+        "InteractiveConsole.push",
+    },  # runs arbitrary code
+    "cProfile": {"runctx", "run"},  # cProfile.run("__import__('os').system('echo pwned')")
+    "doctest": {"debug_script"},  # exec of a source string
+    "ensurepip": {"_run_pip"},  # exec of code
+    "idlelib.autocomplete": "*",  # eval of attacker-controlled text
+    "idlelib.calltip": "*",  # eval of attacker-controlled text
+    "idlelib.debugobj": "*",  # ObjectTreeItem.SetText() evals text
+    "idlelib.pyshell": "*",  # exec of code
+    "idlelib.run": "*",  # exec of code
+    "lib2to3.pgen2.grammar": {"Grammar", "Grammar.loads"},  # loads a pickle inside a pickle
+    "lib2to3.pgen2.pgen": {"ParserGenerator", "ParserGenerator.make_label"},  # eval
     "pdb": "*",
     "pickle": "*",
     "_pickle": "*",
     "pip": "*",
+    "profile": {"Profile", "Profile.run", "Profile.runctx", "run", "runctx"},  # exec
     "pydoc": "pipepager",  # pydoc.pipepager('help','echo pwned')
     "timeit": "*",
     "torch._dynamo.guards": {"GuardBuilder.get"},
     "torch._inductor.codecache": "compile_file",  # compile_file('', '', ['sh', '-c','$(echo pwned)'])
     "torch.fx.experimental.symbolic_shapes": {"ShapeEnv.evaluate_guards_expression"},
     "torch.jit.unsupported_tensor_ops": {"execWrapper"},
     "torch.serialization": "load",  # pickle could be used to load a different file
     "torch.utils._config_module": {
         "ConfigModule.load_config"
     },  # allows storing a pickle inside a pickle (if this has valid use cases, scan the input bytes instead of flagging the global)
-    "torch.utils.bottleneck.__main__": {"run_cprofile"},
+    "torch.utils.bottleneck.__main__": {"run_cprofile", "run_autograd_prof"},
     "torch.utils.collect_env": {"run"},
     "torch.utils.data.datapipes.utils.decoder": {
         "basichandlers"
     },  # allows storing a pickle inside a pickle (if this has valid use cases, scan the input bytes instead of flagging the global)
+    "trace": {"Trace", "Trace.run", "Trace.runctx"},  # exec
+    "_operator": {"attrgetter", "methodcaller"},  # C alias of 'operator'
     "venv": "*",
     "webbrowser": "*",  # Includes webbrowser.open()
 }
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.8}
```
