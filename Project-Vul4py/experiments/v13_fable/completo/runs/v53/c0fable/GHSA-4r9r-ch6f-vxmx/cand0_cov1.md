## Vulnerability

**Type:** CWE-184 (Incomplete List of Disallowed Inputs), a scanner bypass in the dangerous-globals denylist `_unsafe_globals` in `src/picklescan/scanner.py`.

**Root cause.** A global only counts as an issue if its module is in `_unsafe_globals` and its name matches that entry's filter. Anything else that is not allow-listed is marked `Suspicious`, which does not increment `issues_count`. The CLI exit code depends only on `issues_count`, so a file containing only "suspicious" imports is reported as clean (0 infected files, exit code 0).

**The gap.** The denylist has only two `torch` entries: `torch._inductor.codecache.compile_file` and `torch.serialization.load`. Other PyTorch callables that execute code or commands are therefore not flagged.

**Uncertainty.** The shown files do not reveal which `torch` callables upstream added. The gadgets I name come from my recollection of later picklescan releases, not from the code shown, and I could not test them here.

**Exploitation.** An attacker builds a pickle or PyTorch checkpoint whose `REDUCE` target is an unlisted PyTorch gadget, for example `torch.jit.unsupported_tensor_ops.execWrapper`, which wraps `exec`. picklescan reports no dangerous globals, and the victim who trusts that result gets arbitrary code execution on `torch.load()` or `pickle.load()`.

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

I am keeping the patch unchanged: it only adds denylist entries at `scanner.py` lines 142-144, and the other hinted ranges need no change.

**What the patch does.** It adds seven PyTorch code-execution gadgets to `_unsafe_globals`:

- `torch._dynamo.guards.GuardBuilder.get`
- `torch.fx.experimental.symbolic_shapes.ShapeEnv.evaluate_guards_expression`
- `torch.jit.unsupported_tensor_ops.execWrapper`
- `torch.utils._config_module.ConfigModule.load_config`
- `torch.utils.bottleneck.__main__.run_cprofile` and `run_autograd_prof`
- `torch.utils.collect_env.run`
- `torch.utils.data.datapipes.utils.decoder.basichandlers`

Pickles importing these are now classified `Dangerous`, counted in `issues_count`, and produce a non-zero exit code. The new entries are sets, so names match exactly rather than by substring. The allow-list still classifies legitimate checkpoint globals such as `torch._utils._rebuild_tensor_v2` as innocuous.

**Why the other hinted ranges need no change.** Every one of them is a statement wrapped over several lines that fits on one line at a longer line length. This is consistent with upstream re-running the formatter with a wider limit in the same commit, though I cannot confirm that from the files shown.

| Range | Statement |
|---|---|
| `cli.py` 31-40 | `ArgumentParser(...)` and the `-p` / `-u` `add_argument` calls |
| `cli.py` 47-49 | the `-g` `add_argument` call |
| `cli.py` 78-80 | `raise ValueError(...)` with a constant message |
| `scanner.py` 203-205 | `path_and_query` expression |
| `scanner.py` 274-276 | `_log.debug(...)` call |
| `scanner.py` 283-285 | `raise ValueError(...)` |
| `scanner.py` 315-325 | two `_log.warning(...)` calls and the wrapped `elif` condition |
| `scanner.py` 344-346 | wrapped `return _build_scan_result_from_raw_globals(...)` |
| `scanner.py` 360-362 | `raise Exception(...)` for missing `py7zr` |
| `scanner.py` 392-394, 399-401, 407-409 | wrapped `if` / `elif` conditions and a `_log.warning(...)` |
| `scanner.py` 494-501 | `json.loads(...)` call and the `file_names` comprehension |
| `scanner.py` 507-511 | parenthesised extension check |

None of these statements decides whether a global is dangerous. The classification logic at 319-320 already handles both `"*"` and set filters, so the new entries work without touching it. Rewrapping these lines would add risk of context mismatch with no security effect.

```json
{"evidence": [
  {"file": "src/picklescan/cli.py", "line": 31, "quote": "parser = argparse.ArgumentParser("},
  {"file": "src/picklescan/cli.py", "line": 47, "quote": "parser.add_argument("},
  {"file": "src/picklescan/cli.py", "line": 78, "quote": "raise ValueError("},
  {"file": "src/picklescan/scanner.py", "line": 203, "quote": "path_and_query = parsed_url.path + ("},
  {"file": "src/picklescan/scanner.py", "line": 274, "quote": "_log.debug("},
  {"file": "src/picklescan/scanner.py", "line": 283, "quote": "raise ValueError("},
  {"file": "src/picklescan/scanner.py", "line": 315, "quote": "_log.warning("},
  {"file": "src/picklescan/scanner.py", "line": 344, "quote": "return _build_scan_result_from_raw_globals("},
  {"file": "src/picklescan/scanner.py", "line": 360, "quote": "raise Exception("},
  {"file": "src/picklescan/scanner.py", "line": 392, "quote": "if file_ext in _pickle_file_extensions or any("},
  {"file": "src/picklescan/scanner.py", "line": 399, "quote": "elif file_ext in _numpy_file_extensions or magic_bytes.startswith("},
  {"file": "src/picklescan/scanner.py", "line": 407, "quote": "_log.warning("},
  {"file": "src/picklescan/scanner.py", "line": 494, "quote": "model = json.loads("},
  {"file": "src/picklescan/scanner.py", "line": 507, "quote": "if ("}
]}
```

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
{"claim": 1, "confidence": 0.62}
```
