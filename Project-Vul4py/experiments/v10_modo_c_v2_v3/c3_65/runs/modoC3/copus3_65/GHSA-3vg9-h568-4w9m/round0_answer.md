## Vulnerability

**Type:** CWE-502 (Deserialization of Untrusted Data). The scanner's denylist misses many code-executing globals, so malicious pickles get a clean scan.

**Location:** `src/picklescan/scanner.py`, the `_unsafe_globals` dict (lines 100–158) and how `_build_scan_result_from_raw_globals` uses it.

**Root cause:**
- Every `GLOBAL`/`INST`/`STACK_GLOBAL` import is pulled out of untrusted pickle bytes.
- An import only counts as an issue when its module is in `_unsafe_globals` and its name matches.
- Anything else that is not allowlisted is only marked `Suspicious`. It does not increase `issues_count`, so `infected_files` stays 0.
- The denylist covers `operator` (only `attrgetter`) but not its C alias `_operator`.
- It also misses many standard-library and torch callables that run code passed as arguments, for example:
  - `code.InteractiveInterpreter.runcode`, `cProfile.run`/`runctx`, `profile.Profile.run`, `trace.Trace.run`
  - `doctest.debug_script`, `ensurepip._run_pip`
  - the `idlelib` eval/exec helpers, `lib2to3.pgen2.grammar.Grammar.loads` (a nested pickle load)
  - `torch.utils.bottleneck.__main__.run_autograd_prof`

**Exploit:** An attacker publishes a model file (on Hugging Face, by URL, or locally) whose pickle uses `STACK_GLOBAL` with something like `cProfile`/`runctx` or `_operator`/`attrgetter` to reach `os.system`. picklescan reports 0 issues, the victim loads the file, and the code runs.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 100, "quote": "_unsafe_globals = {"},
  {"file": "src/picklescan/scanner.py", "line": 128, "quote": "\"operator\": \"attrgetter\",  # Ex of code execution: operator.attrgetter(\"system\")(__import__(\"os\"))(\"echo pwned\")"},
  {"file": "src/picklescan/scanner.py", "line": 136, "quote": "\"sys\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 140, "quote": "\"pip\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 261, "quote": "globals.add(tuple(op_value.split(\" \", 1)))"},
  {"file": "src/picklescan/scanner.py", "line": 317, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
  {"file": "src/picklescan/scanner.py", "line": 322, "quote": "elif unsafe_filter is not None and (unsafe_filter == \"*\" or g.name in unsafe_filter):"},
  {"file": "src/picklescan/scanner.py", "line": 329, "quote": "g.safety = SafetyLevel.Suspicious"},
  {"file": "src/picklescan/scanner.py", "line": 332, "quote": "return ScanResult(globals, 1, issues_count, 1 if issues_count > 0 else 0, scan_err)"}
]}
```

## Fix

The patch only adds entries to `_unsafe_globals`, next to the hinted lines:

- **After `sys` (line 136):** `code`, `cProfile`, `doctest`, `ensurepip`, several `idlelib` modules, and `lib2to3.pgen2` modules. These are functions or methods that eval/exec their arguments or load a nested pickle.
- **After `pip` (line 140):** `profile` with `Profile.run`/`Profile.runctx`.
- **`torch.utils.bottleneck.__main__`:** now also lists `run_autograd_prof`.
- **After the decoder entry (line 155):**
  - `trace` with `Trace.run`/`Trace.runctx`.
  - `_operator` with `attrgetter` and `methodcaller`, the C alias of `operator`.

Notes on the entries:
- Every new entry is a set literal. This avoids the substring matching that bare strings get at line 322.
- Class methods use the dotted qualified names that `STACK_GLOBAL` produces. This matches the existing style, for example `"GuardBuilder.get"` at line 143.

Nothing else changes: the scan logic, `_safe_globals`, result fields, log format, and public API are untouched. None of the added modules appear in normal PyTorch or NumPy checkpoints, so clean files still scan clean.

I cannot confirm from the shown files that this exact list matches the upstream advisory. The denylist is also inherently incomplete.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -133,25 +133,39 @@
     "socket": "*",
     "ssl": "*",  # DNS exfiltration via ssl.get_server_certificate()
     "subprocess": "*",
     "sys": "*",
+    "code": {"InteractiveInterpreter.runcode"},  # runs arbitrary code
+    "cProfile": {"runctx", "run"},  # cProfile.run("__import__('os').system('echo pwned')")
+    "doctest": {"debug_script"},  # exec of a source string
+    "ensurepip": {"_run_pip"},  # exec of code
+    "idlelib.autocomplete": {"AutoComplete.get_entity", "AutoComplete.fetch_completions"},  # eval
+    "idlelib.calltip": {"Calltip.fetch_tip", "get_entity"},  # eval
+    "idlelib.debugobj": {"ObjectTreeItem.SetText"},  # eval
+    "idlelib.pyshell": {"ModifiedInterpreter.runcode", "ModifiedInterpreter.runcommand"},  # exec
+    "idlelib.run": {"Executive.runcode"},  # exec
+    "lib2to3.pgen2.grammar": {"Grammar.loads"},  # loads a pickle inside a pickle
+    "lib2to3.pgen2.pgen": {"ParserGenerator.make_label"},  # eval
     "pdb": "*",
     "pickle": "*",
     "_pickle": "*",
     "pip": "*",
+    "profile": {"Profile.run", "Profile.runctx"},  # exec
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
+    "trace": {"Trace.run", "Trace.runctx"},  # exec
+    "_operator": {"attrgetter", "methodcaller"},  # C alias of 'operator'
     "venv": "*",
     "webbrowser": "*",  # Includes webbrowser.open()
 }
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.6}
```
