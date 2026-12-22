## Vulnerability

**Type:** Incomplete denylist (CWE-184), which lets malicious pickles through the scanner (CWE-502, deserialization of untrusted data).

**Location:** the `_unsafe_globals` table in `src/picklescan/scanner.py`, used by `_build_scan_result_from_raw_globals`.

**Root cause:** The scanner extracts `(module, name)` imports from an untrusted pickle and looks up the exact module name in `_unsafe_globals`. An import found in neither table is only labelled `Suspicious`. That branch logs no warning and does not increment `issues_count`, and the CLI exits with 0 when `issues_count` is 0 and there was no scan error.

For PyTorch, the table lists only `torch._inductor.codecache.compile_file` and `torch.serialization.load`. From my general knowledge of PyTorch (its source is not among the files shown), other importable callables can also execute code or commands, or load further pickles:

- `torch.utils.collect_env.run`
- `torch.jit.unsupported_tensor_ops.execWrapper`
- `torch._dynamo.guard.GuardBuilder.get`
- `torch.fx.experimental.symbolic_shapes.ShapeEnv.evaluate_guards_expression`
- `torch.utils.bottleneck.__main__.run_cprofile`
- `torch.utils._config_module.ConfigModule.load_config`
- `torch.utils.data.datapipes.utils.decoder.basichandlers`
- `torch.hub.load`
- `torch.load`, the public alias of the already blocked `torch.serialization.load`

**Exploitation:** An attacker publishes a model whose pickle uses `__reduce__` to call, for example, `torch.utils.collect_env.run` with a shell command. picklescan reports zero dangerous globals and exits with 0. The victim trusts the result, loads the model with PyTorch installed, and the command runs.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 252, "quote": "globals.add(tuple(op_value.split(\" \", 1)))"},
  {"file": "src/picklescan/scanner.py", "line": 286, "quote": "globals.add((values[1], values[0]))"},
  {"file": "src/picklescan/scanner.py", "line": 143, "quote": "\"torch._inductor.codecache\": \"compile_file\",  # compile_file('', '', ['sh', '-c','$(echo pwned)'])"},
  {"file": "src/picklescan/scanner.py", "line": 144, "quote": "\"torch.serialization\": \"load\",  # pickle could be used to load a different file"},
  {"file": "src/picklescan/scanner.py", "line": 312, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
  {"file": "src/picklescan/scanner.py", "line": 330, "quote": "g.safety = SafetyLevel.Suspicious"},
  {"file": "src/picklescan/scanner.py", "line": 508, "quote": "file_ext not in _zip_file_extensions"},
  {"file": "src/picklescan/scanner.py", "line": 528, "quote": "file_ext not in _zip_file_extensions"},
  {"file": "src/picklescan/cli.py", "line": 86, "quote": "return 0 if scan_result.issues_count == 0 else 1"}
]}
```

## Fix

The patch adds the missing PyTorch callables to `_unsafe_globals`. Pickles that import them are now classified as `Dangerous`, logged and counted in `issues_count`, so the CLI returns 1 (or 2 if there was also a scan error).

**Change from my previous patch:** methods on classes are now listed under both spellings, such as `torch._dynamo.guard` with `GuardBuilder.get`, and `torch._dynamo.guard.GuardBuilder` with `get`. The lookup uses the exact module string, so one spelling does not cover the other. The first is the form I expect to be exploitable. The second is defence in depth, since a class path is not normally importable as a module.

**The other hinted ranges need no security change.** I rechecked each one:

- **`cli.py` 31-40, 47-49, 78-80:** argument parser definitions and an error message.
- **`scanner.py` 203-205:** building the request path and query.
- **`scanner.py` 274-276, 283-285, 407-409:** a debug message, a `ValueError` and a warning.
- **`scanner.py` 315-325:** the warnings for dangerous imports, which already count the issue.
- **`scanner.py` 344-346, 360-362:** returning globals found before a parse error, and the missing `py7zr` error.
- **`scanner.py` 392-394, 399-401:** file type checks inside zip archives.
- **`scanner.py` 494-501, 507-511:** listing and filtering Hugging Face files.

Each is a statement wrapped over several lines that would fit on one line with a longer limit, so I infer the maintainers reformatted them. The extension filter supports this. It is hinted at lines 507-511, but the same filter in `scan_directory_path` is not. Joined, the first is about 137 characters and the more deeply indented second about 141, which fits a 140-character limit. A security change to the filter would probably have touched both. I cannot see the upstream commit, so this remains an inference. I left those lines alone to keep the patch minimal.

**Existing behaviour is preserved:**

- No scanning logic changes, and all existing entries stay as they are.
- The new `"torch"` entry contains only `load`, so safe names such as `torch.FloatStorage` remain `Innocuous`.
- `torch._utils._rebuild_tensor_v2` is unaffected, because modules are looked up by exact name.
- Whole-module wildcards are used only for modules I would not expect ordinary model weights to reference.

This remains a denylist, so dangerous callables not listed would still be reported only as `Suspicious`.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -140,8 +140,20 @@
     "pip": "*",
     "pydoc": "pipepager",  # pydoc.pipepager('help','echo pwned')
     "timeit": "*",
+    "torch": {"load"},  # Public alias of torch.serialization.load
+    "torch._dynamo.guard": {"GuardBuilder.get"},  # Evaluates its argument
+    "torch._dynamo.guard.GuardBuilder": {"get"},
     "torch._inductor.codecache": "compile_file",  # compile_file('', '', ['sh', '-c','$(echo pwned)'])
+    "torch.fx.experimental.symbolic_shapes": {"ShapeEnv.evaluate_guards_expression"},
+    "torch.fx.experimental.symbolic_shapes.ShapeEnv": {"evaluate_guards_expression"},
+    "torch.hub": "*",  # Downloads and runs code from remote repositories
+    "torch.jit.unsupported_tensor_ops": "*",  # Includes execWrapper(), a wrapper for exec()
     "torch.serialization": "load",  # pickle could be used to load a different file
+    "torch.utils._config_module": {"ConfigModule.load_config", "load_config"},
+    "torch.utils._config_module.ConfigModule": {"load_config"},
+    "torch.utils.bottleneck.__main__": "*",  # Includes run_cprofile() and run_autograd_prof()
+    "torch.utils.collect_env": "*",  # Includes run(), which executes shell commands
+    "torch.utils.data.datapipes.utils.decoder": {"basichandlers"},  # Can unpickle data
     "venv": "*",
     "webbrowser": "*",  # Includes webbrowser.open()
 }
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.77}
```
