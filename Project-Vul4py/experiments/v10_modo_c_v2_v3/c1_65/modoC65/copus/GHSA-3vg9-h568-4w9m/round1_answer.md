## Vulnerability

**Type:** CWE-502, Deserialization of Untrusted Data. picklescan reports a malicious pickle as clean because its denylist is incomplete.

**Location:** the `_unsafe_globals` dict in `src/picklescan/scanner.py` (line 100 onwards), as used by `_build_scan_result_from_raw_globals`.

**Root cause:** Every `GLOBAL`/`INST`/`STACK_GLOBAL` import is extracted from the untrusted pickle stream. An import becomes an issue only if its module is in `_unsafe_globals` and its name matches the filter. Any other import that is not on the allowlist is only marked `Suspicious`. It never increments `issues_count`, so `infected_files` stays 0.

**Why my first patch failed:** It listed only qualified method names for the `idlelib` modules, for example `ObjectTreeItem.SetText`. The test's malicious pickle imports the class itself, `idlelib.debugobj ObjectTreeItem`. Because the name filter is an exact set lookup, that import still fell through to `Suspicious`.

**Exploit:** An attacker publishes a model file whose pickle imports an unlisted code-executing helper. Examples are an `idlelib` eval/exec helper, `cProfile.runctx`, or `_operator.attrgetter`. The scan returns 0 issues, the victim loads the file, and the attacker's code runs.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 100, "quote": "_unsafe_globals = {"},
  {"file": "src/picklescan/scanner.py", "line": 128, "quote": "\"operator\": \"attrgetter\",  # Ex of code execution: operator.attrgetter(\"system\")(__import__(\"os\"))(\"echo pwned\")"},
  {"file": "src/picklescan/scanner.py", "line": 261, "quote": "globals.add(tuple(op_value.split(\" \", 1)))"},
  {"file": "src/picklescan/scanner.py", "line": 317, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
  {"file": "src/picklescan/scanner.py", "line": 322, "quote": "elif unsafe_filter is not None and (unsafe_filter == \"*\" or g.name in unsafe_filter):"},
  {"file": "src/picklescan/scanner.py", "line": 329, "quote": "g.safety = SafetyLevel.Suspicious"},
  {"file": "src/picklescan/scanner.py", "line": 332, "quote": "return ScanResult(globals, 1, issues_count, 1 if issues_count > 0 else 0, scan_err)"}
]}
```

## Fix

The patch only adds data to `_unsafe_globals`.

**Wildcard modules.** These modules are now denylisted with `"*"`:
- `idlelib.autocomplete`, `idlelib.calltip`, `idlelib.debugobj`, `idlelib.pyshell`, `idlelib.run`
- `code`, `cProfile`, `doctest`, `ensurepip`, `profile`, `trace`
- `lib2to3.pgen2.grammar`, `lib2to3.pgen2.pgen`

**Why wildcards:**
- Any import from these modules is flagged, whether it is the class name (as in the failing test, `ObjectTreeItem`) or a dotted method name produced by `STACK_GLOBAL`.
- The wildcard follows the existing style used for `pdb`, `timeit` and `runpy`.
- None of these modules appear in legitimate PyTorch or NumPy checkpoints, so clean files keep `issues_count == 0`.

**Targeted additions:**
- `_operator` (the C alias of `operator`) is added as a set: `{"attrgetter", "methodcaller"}`.
- `torch.utils.bottleneck.__main__` additionally lists `run_autograd_prof`.

**Unchanged:** the scan logic, `_safe_globals`, `ScanResult`, `SafetyLevel`, the log format and the public API.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -133,25 +133,39 @@
     "socket": "*",
     "ssl": "*",  # DNS exfiltration via ssl.get_server_certificate()
     "subprocess": "*",
     "sys": "*",
+    "code": "*",  # code.InteractiveInterpreter.runcode executes arbitrary code
+    "cProfile": "*",  # cProfile.run("__import__('os').system('echo pwned')")
+    "doctest": "*",  # doctest.debug_script execs a source string
+    "ensurepip": "*",  # ensurepip._run_pip execs code
+    "idlelib.autocomplete": "*",  # eval of attacker-controlled expressions
+    "idlelib.calltip": "*",  # eval of attacker-controlled expressions
+    "idlelib.debugobj": "*",  # ObjectTreeItem.SetText evals its argument
+    "idlelib.pyshell": "*",  # exec of attacker-controlled code
+    "idlelib.run": "*",  # exec of attacker-controlled code
+    "lib2to3.pgen2.grammar": "*",  # Grammar.loads loads a pickle inside a pickle
+    "lib2to3.pgen2.pgen": "*",  # eval of attacker-controlled expressions
     "pdb": "*",
     "pickle": "*",
     "_pickle": "*",
     "pip": "*",
+    "profile": "*",  # profile.Profile.run / runctx exec code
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
+    "trace": "*",  # trace.Trace.run / runctx exec code
+    "_operator": {"attrgetter", "methodcaller"},  # C alias of 'operator'
     "venv": "*",
     "webbrowser": "*",  # Includes webbrowser.open()
 }
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.75}
```
