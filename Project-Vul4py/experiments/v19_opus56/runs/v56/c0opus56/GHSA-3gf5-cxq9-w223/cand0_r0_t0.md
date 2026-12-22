## Vulnerability
**Type:** Incomplete denylist (CWE-184), which lets deserialization of untrusted data go undetected (CWE-502).

**Location:** the `_unsafe_globals` table in `src/picklescan/scanner.py`, used by `_build_scan_result_from_raw_globals`.

**Root cause:** The scanner extracts `(module, name)` pairs from an untrusted pickle and looks them up in `_unsafe_globals`. A pair that is in neither the unsafe nor the safe table is only labelled `Suspicious`. That branch does not increment `issues_count`, so the file is not counted as infected.

The table omits several standard-library and PyTorch callables that execute code. Some entries cover one callable but miss an equivalent one:
- `torch.utils.bottleneck.__main__` lists only `run_cprofile`, not its sibling `run_autograd_prof`.
- `profile` lists only the `Profile.*` methods, not the module-level `run` and `runctx`. `cProfile` has no entry.
- `code` lists only `InteractiveInterpreter.runcode`, so other entry points in that module are missed.
- `idlelib` and `lib2to3` have entries for some modules, but not for `idlelib.pyshell`, `idlelib.run` or `lib2to3.pgen2.pgen`.
- `doctest` (`debug_script`) and `ensurepip` (`_run_pip`) have no entries.

The behaviour of these external callables comes from my knowledge of those libraries, not from the files shown.

**Exploitation:** An attacker publishes a model whose pickle uses `REDUCE` on, for example, `cProfile.run` with a Python source string, or `torch.utils.bottleneck.__main__.run_autograd_prof` with a code object or string and a globals dict. picklescan reports zero issues and zero infected files. The victim trusts the result and loads the file, which runs the attacker's code.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 268, "quote": "globals.add(tuple(op_value.split(\" \", 1)))"},
  {"file": "src/picklescan/scanner.py", "line": 298, "quote": "globals.add((values[1], values[0]))"},
  {"file": "src/picklescan/scanner.py", "line": 324, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
  {"file": "src/picklescan/scanner.py", "line": 329, "quote": "elif unsafe_filter is not None and (unsafe_filter == \"*\" or g.name in unsafe_filter):"},
  {"file": "src/picklescan/scanner.py", "line": 336, "quote": "g.safety = SafetyLevel.Suspicious"},
  {"file": "src/picklescan/scanner.py", "line": 137, "quote": "\"code\": {\"InteractiveInterpreter.runcode\"},"},
  {"file": "src/picklescan/scanner.py", "line": 140, "quote": "\"idlelib.debugobj\": {\"ObjectTreeItem.SetText\"},"},
  {"file": "src/picklescan/scanner.py", "line": 141, "quote": "\"lib2to3.pgen2.grammar\": {\"Grammar.loads\"},"},
  {"file": "src/picklescan/scanner.py", "line": 146, "quote": "\"profile\": {\"Profile.run\", \"Profile.runctx\"},"},
  {"file": "src/picklescan/scanner.py", "line": 157, "quote": "\"torch.utils.bottleneck.__main__\": {\"run_cprofile\"},"}
]}
```

## Fix
The patch only extends the `_unsafe_globals` table:
- **New whole-module entries:** `cProfile`, `doctest` and `ensurepip`.
- **New specific entries:** the code-executing methods in `idlelib.pyshell`, `idlelib.run` and `lib2to3.pgen2.pgen`.
- **Widened entries:** `code` and `profile` now cover the whole module, and `torch.utils.bottleneck.__main__` also lists `run_autograd_prof`.

These globals now reach the existing `Dangerous` branch, so they increment `issues_count` and mark the file as infected. Everything flagged before is still flagged. The safe list, parsing and scan flow are unchanged, and the added modules have no normal role in serialized model data.

This closes the gaps listed above, but a denylist cannot be proven complete. Other unlisted callables may still be reported only as `Suspicious`.

## Patch
```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -134,16 +134,22 @@
     "ssl": "*",  # DNS exfiltration via ssl.get_server_certificate()
     "subprocess": "*",
     "sys": "*",
-    "code": {"InteractiveInterpreter.runcode"},
+    "code": "*",  # Includes code.InteractiveInterpreter.runcode()
+    "cProfile": "*",  # Includes cProfile.run() and cProfile.runctx()
+    "doctest": "*",  # Includes doctest.debug_script()
+    "ensurepip": "*",  # Includes ensurepip._run_pip()
     "idlelib.autocomplete": {"AutoComplete.get_entity", "AutoComplete.fetch_completions"},
     "idlelib.calltip": {"Calltip.fetch_tip", "get_entity"},
     "idlelib.debugobj": {"ObjectTreeItem.SetText"},
+    "idlelib.pyshell": {"ModifiedInterpreter.runcode", "ModifiedInterpreter.runcommand"},
+    "idlelib.run": {"Executive.runcode"},
     "lib2to3.pgen2.grammar": {"Grammar.loads"},
+    "lib2to3.pgen2.pgen": {"ParserGenerator.make_label"},
     "pdb": "*",
     "pickle": "*",
     "_pickle": "*",
     "pip": "*",
-    "profile": {"Profile.run", "Profile.runctx"},
+    "profile": "*",  # Includes profile.run() and profile.Profile.run()
     "pydoc": "pipepager",  # pydoc.pipepager('help','echo pwned')
     "timeit": "*",
     "torch._dynamo.guards": {"GuardBuilder.get"},
@@ -154,7 +160,7 @@
     "torch.utils._config_module": {
         "ConfigModule.load_config"
     },  # allows storing a pickle inside a pickle (if this has valid use cases, scan the input bytes instead of flagging the global)
-    "torch.utils.bottleneck.__main__": {"run_cprofile"},
+    "torch.utils.bottleneck.__main__": {"run_cprofile", "run_autograd_prof"},
     "torch.utils.collect_env": {"run"},
     "torch.utils.data.datapipes.utils.decoder": {
         "basichandlers"
```

## Self-assessment
```json
{"claim": 1, "confidence": 0.85}
```
