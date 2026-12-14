## Vulnerability

**Type:** Incomplete list of disallowed inputs (CWE-184), which lets a malicious pickle bypass detection of unsafe deserialization (CWE-502).

**Location:** `src/picklescan/scanner.py`, the `_unsafe_globals` denylist (around lines 136–141 and 157), as used by `_build_scan_result_from_raw_globals`.

**Root cause:** A pickle import only counts as an issue if its exact module is a key in `_unsafe_globals` and its name is listed there (or the entry is `"*"`). Anything else that is not in `_safe_globals` is merely `Suspicious`, which does not increment `issues_count`, so the file is reported as not infected.

The denylist has two kinds of gaps:

- **Partially listed module:** `torch.utils.bottleneck.__main__` only lists `run_cprofile`, so its sibling `run_autograd_prof` is not flagged.
- **Missing modules:** code-execution helpers next to the listed `code`, `idlelib.*` and `lib2to3.pgen2.grammar` entries are absent. Examples are `cProfile.run`/`runctx`, `doctest.debug_script`, `ensurepip._run_pip`, `idlelib.pyshell.ModifiedInterpreter.runcode`/`runcommand`, `idlelib.run.Executive.runcode` and `lib2to3.pgen2.pgen.ParserGenerator.make_label`.
- **Submodule not covered by the wildcard:** the lookup is an exact module match, so `"asyncio": "*"` does not cover `asyncio.unix_events`.

That these callables execute code or commands comes from my knowledge of the standard library and PyTorch, not from the files shown. The exact upstream set of added entries is also my inference from the hint.

**Exploitation:** An attacker builds a pickle whose `GLOBAL`/`STACK_GLOBAL` opcode imports, for example, `torch.utils.bottleneck.__main__ run_autograd_prof` or `cProfile run`, and uses `REDUCE` to call it with attacker-controlled code. Picklescan reports zero issues and zero infected files, and the victim who trusts the scan gets arbitrary code execution on load.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 157, "quote": "\"torch.utils.bottleneck.__main__\": {\"run_cprofile\"},"},
  {"file": "src/picklescan/scanner.py", "line": 137, "quote": "\"code\": {\"InteractiveInterpreter.runcode\"},"},
  {"file": "src/picklescan/scanner.py", "line": 140, "quote": "\"idlelib.debugobj\": {\"ObjectTreeItem.SetText\"},"},
  {"file": "src/picklescan/scanner.py", "line": 141, "quote": "\"lib2to3.pgen2.grammar\": {\"Grammar.loads\"},"},
  {"file": "src/picklescan/scanner.py", "line": 120, "quote": "\"asyncio\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 324, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
  {"file": "src/picklescan/scanner.py", "line": 329, "quote": "elif unsafe_filter is not None and (unsafe_filter == \"*\" or g.name in unsafe_filter):"},
  {"file": "src/picklescan/scanner.py", "line": 336, "quote": "g.safety = SafetyLevel.Suspicious"},
  {"file": "src/picklescan/scanner.py", "line": 339, "quote": "return ScanResult(globals, 1, issues_count, 1 if issues_count > 0 else 0, scan_err)"}
]}
```

## Fix

The patch extends `_unsafe_globals` with the missing code-execution gadgets:

- `torch.utils.bottleneck.__main__` now also lists `run_autograd_prof`.
- New entries are added for `cProfile` (`run`, `runctx`), `doctest` (`debug_script`), `ensurepip` (`_run_pip`), `idlelib.pyshell` (`ModifiedInterpreter.runcode`, `ModifiedInterpreter.runcommand`), `idlelib.run` (`Executive.runcode`), `lib2to3.pgen2.pgen` (`ParserGenerator.make_label`) and `asyncio.unix_events` (`_UnixSubprocessTransport._start`).

Pickles importing these are now classified `Dangerous` and counted as issues. Only dictionary entries are added, so the scanning logic and the classification of all existing safe and unsafe globals are unchanged.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -133,12 +133,19 @@
     "socket": "*",
     "ssl": "*",  # DNS exfiltration via ssl.get_server_certificate()
     "subprocess": "*",
     "sys": "*",
+    "asyncio.unix_events": {"_UnixSubprocessTransport._start"},
     "code": {"InteractiveInterpreter.runcode"},
+    "cProfile": {"runctx", "run"},
+    "doctest": {"debug_script"},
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
@@ -154,5 +161,5 @@
     "torch.utils._config_module": {
         "ConfigModule.load_config"
     },  # allows storing a pickle inside a pickle (if this has valid use cases, scan the input bytes instead of flagging the global)
-    "torch.utils.bottleneck.__main__": {"run_cprofile"},
+    "torch.utils.bottleneck.__main__": {"run_cprofile", "run_autograd_prof"},
     "torch.utils.collect_env": {"run"},
```

## Self-assessment

```json
{"claim": 1, "confidence": 0.8}
```
