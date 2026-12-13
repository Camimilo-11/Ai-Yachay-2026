## Vulnerability

**Type:** CWE-184 (Incomplete List of Disallowed Inputs), a scanner bypass in the dangerous-globals denylist `_unsafe_globals` in `src/picklescan/scanner.py`.

**Root cause.** A global only counts as an issue if its module is in `_unsafe_globals` and its name matches that entry's filter. Anything else that is not allow-listed is marked `Suspicious`, which does not increment `issues_count`. The CLI exit code depends only on `issues_count`, so a file containing only "suspicious" imports is reported as clean (0 infected files, exit code 0).

**The gap.** The denylist has only two `torch` entries: `torch._inductor.codecache.compile_file` and `torch.serialization.load`. Most of the other hinted line ranges look like multi-line statements that a formatter would collapse, so I take the denylist entries at lines 142-144 to be the substantive change.

**Uncertainty.** The shown files do not reveal which `torch` callable upstream added. The gadgets I name below come from my recollection of later picklescan releases and advisories, not from the code shown, and I could not test them here.

**Exploitation.** An attacker builds a pickle or PyTorch checkpoint whose `REDUCE` target is a PyTorch callable that executes code or commands and is not on the list. An example is `torch.jit.unsupported_tensor_ops.execWrapper`, which wraps `exec`. picklescan reports no dangerous globals, and the victim who trusts that result gets arbitrary code execution on `torch.load()` or `pickle.load()`.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 143, "quote": "\"torch._inductor.codecache\": \"compile_file\",  # compile_file('', '', ['sh', '-c','$(echo pwned)'])"},
  {"file": "src/picklescan/scanner.py", "line": 144, "quote": "\"torch.serialization\": \"load\",  # pickle could be used to load a different file"},
  {"file": "src/picklescan/scanner.py", "line": 312, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
  {"file": "src/picklescan/scanner.py", "line": 319, "quote": "elif unsafe_filter is not None and ("},
  {"file": "src/picklescan/scanner.py", "line": 320, "quote": "unsafe_filter == \"*\" or g.name in unsafe_filter"},
  {"file": "src/picklescan/scanner.py", "line": 330, "quote": "g.safety = SafetyLevel.Suspicious"},
  {"file": "src/picklescan/scanner.py", "line": 333, "quote": "return ScanResult(globals, 1, issues_count, 1 if issues_count > 0 else 0, scan_err)"},
  {"file": "src/picklescan/cli.py", "line": 86, "quote": "return 0 if scan_result.issues_count == 0 else 1"}
]}
```

## Fix

The patch adds seven PyTorch code-execution gadgets to `_unsafe_globals`:

- `torch._dynamo.guards.GuardBuilder.get`
- `torch.fx.experimental.symbolic_shapes.ShapeEnv.evaluate_guards_expression`
- `torch.jit.unsupported_tensor_ops.execWrapper`
- `torch.utils._config_module.ConfigModule.load_config`
- `torch.utils.bottleneck.__main__.run_cprofile` and `run_autograd_prof`
- `torch.utils.collect_env.run`
- `torch.utils.data.datapipes.utils.decoder.basichandlers`

Pickles importing these are now classified `Dangerous`, counted in `issues_count`, and produce a non-zero exit code.

The new entries are sets, so names match exactly rather than by substring. That matters for `run`, which as a plain string filter would also match any name that is a substring of it.

Existing behaviour is otherwise unchanged. The allow-list still classifies legitimate checkpoint globals such as `torch._utils._rebuild_tensor_v2` and the storage types as innocuous. I left out the formatting-only changes, including all of `cli.py`, to keep the diff minimal.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -140,8 +140,15 @@
     "pip": "*",
     "pydoc": "pipepager",  # pydoc.pipepager('help','echo pwned')
     "timeit": "*",
+    "torch._dynamo.guards": {"GuardBuilder.get"},
     "torch._inductor.codecache": "compile_file",  # compile_file('', '', ['sh', '-c','$(echo pwned)'])
+    "torch.fx.experimental.symbolic_shapes": {"ShapeEnv.evaluate_guards_expression"},
+    "torch.jit.unsupported_tensor_ops": {"execWrapper"},
     "torch.serialization": "load",  # pickle could be used to load a different file
+    "torch.utils._config_module": {"ConfigModule.load_config"},
+    "torch.utils.bottleneck.__main__": {"run_cprofile", "run_autograd_prof"},
+    "torch.utils.collect_env": {"run"},
+    "torch.utils.data.datapipes.utils.decoder": {"basichandlers"},
     "venv": "*",
     "webbrowser": "*",  # Includes webbrowser.open()
 }
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.6}
```
