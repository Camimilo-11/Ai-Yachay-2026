## Vulnerability

**Type:** CWE-502, Deserialization of Untrusted Data, through an incomplete denylist. picklescan's verdict decides whether a user goes on to load the file with `pickle` or `torch.load`.

**Location:** the `_unsafe_globals` denylist in `src/picklescan/scanner.py` (stdlib block lines 136–141, torch entry line 157), as used by `_build_scan_result_from_raw_globals`.

**Root cause:**
- Each global imported by a pickle is looked up by module in `_unsafe_globals`.
- Only denylist matches, or names containing "unknown", count as issues.
- Every other global is only marked `Suspicious`, and `infected_files` depends solely on `issues_count`.
- Several stdlib and torch callables that execute arbitrary code are missing from the denylist:
  - `cProfile.run` / `cProfile.runctx`: their siblings `profile.Profile.run` / `Profile.runctx` are listed, these are not.
  - `doctest.debug_script` / `doctest.debug_src`.
  - `ensurepip._run_pip`.
  - `idlelib.pyshell.ModifiedInterpreter.runcode` / `ModifiedInterpreter.runcommand`.
  - `idlelib.run.Executive.runcode`.
  - `lib2to3.pgen2.pgen.ParserGenerator.make_label`. To my understanding it calls `eval` on its label argument; I cannot verify this from the shown files.
  - `torch.utils.bottleneck.__main__.run_autograd_prof`. Only `run_cprofile` is listed.

**Exploit:**
1. An attacker publishes a pickle, a PyTorch checkpoint, or a zip/npy file that uses one of these callables, for example `cProfile.run("import os; os.system('...')")`.
2. The file can arrive through a URL, a Hugging Face repo, or a local path.
3. picklescan reports 0 infected files.
4. The victim trusts the result, loads the file, and the attacker's code runs.

```json
{"evidence": [
 {"file": "src/picklescan/scanner.py", "line": 280, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
 {"file": "src/picklescan/scanner.py", "line": 285, "quote": "elif unsafe_filter is not None and (unsafe_filter == \"*\" or g.name in unsafe_filter):"},
 {"file": "src/picklescan/scanner.py", "line": 292, "quote": "g.safety = SafetyLevel.Suspicious"},
 {"file": "src/picklescan/scanner.py", "line": 295, "quote": "return ScanResult(globals, 1, issues_count, 1 if issues_count > 0 else 0, scan_err)"},
 {"file": "src/picklescan/scanner.py", "line": 137, "quote": "\"code\": {\"InteractiveInterpreter.runcode\"},"},
 {"file": "src/picklescan/scanner.py", "line": 146, "quote": "\"profile\": {\"Profile.run\", \"Profile.runctx\"},"},
 {"file": "src/picklescan/scanner.py", "line": 157, "quote": "\"torch.utils.bottleneck.__main__\": {\"run_cprofile\"},"},
 {"file": "src/picklescan/scanner.py", "line": 466, "quote": "return scan_bytes(io.BytesIO(_http_get(url)), url)"}
]}
```

## Fix

The patch only adds data to the `_unsafe_globals` dictionary, in both hinted regions.

**Stdlib entries added (lines 136–141 region):**
- `cProfile`: `run`, `runctx`
- `doctest`: `debug_script`, `debug_src`
- `ensurepip`: `_run_pip`
- `idlelib.pyshell`: `ModifiedInterpreter.runcode`, `ModifiedInterpreter.runcommand`
- `idlelib.run`: `Executive.runcode`
- `lib2to3.pgen2.pgen`: `ParserGenerator.make_label`

**Torch entry widened (line 157):**
- `torch.utils.bottleneck.__main__` now also lists `run_autograd_prof`.

**Why this works and keeps existing behaviour:**
- All new entries are sets, so matching is exact membership rather than a substring test.
- Dotted method names match because `g.name` is the qualified name taken from `GLOBAL`, `INST` or `STACK_GLOBAL`.
- These globals are now classified `Dangerous` and increment `issues_count` / `infected_files` on every entry point. All entry points reach this classifier through `scan_pickle_bytes`.
- No module-wide wildcards were added for `torch` or `numpy`, so the `_safe_globals` entries stay `Innocuous` (e.g. `torch._utils._rebuild_tensor_v2`, `collections.OrderedDict`).
- Public functions, types, the classification order and the log format are unchanged.

**Limitation:** a denylist is inherently incomplete. This patch closes the gadgets identified here, not every possible one.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -133,12 +133,18 @@
     "socket": "*",
     "ssl": "*",  # DNS exfiltration via ssl.get_server_certificate()
     "subprocess": "*",
     "sys": "*",
     "code": {"InteractiveInterpreter.runcode"},
+    "cProfile": {"run", "runctx"},
+    "doctest": {"debug_script", "debug_src"},
+    "ensurepip": {"_run_pip"},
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
{"claim": 1, "confidence": 0.72}
```
