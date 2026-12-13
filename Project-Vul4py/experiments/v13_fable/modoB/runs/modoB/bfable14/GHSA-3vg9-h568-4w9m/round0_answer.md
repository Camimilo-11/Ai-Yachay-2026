## Vulnerability

**Type:** CWE-184 (Incomplete List of Disallowed Inputs), a denylist bypass in the pickle scanner that lets a malicious pickle run code without being flagged.

**Location:** `_unsafe_globals` in `src/picklescan/scanner.py` (the hinted lines 136, 140 and 155 all fall inside this dict), as used by `_build_scan_result_from_raw_globals`.

**Root cause:** A global imported by a pickle is only reported as dangerous if its module is a key of `_unsafe_globals`. Anything in neither the safe nor the unsafe list is only "Suspicious", which does not increment `issues_count` or `infected_files`. The denylist omits several standard-library modules whose callables execute attacker-supplied code or commands. The ones I know of are:

- `cProfile.run` / `cProfile.runctx`, `profile.Profile.run`, `trace.Trace.run` — `exec()` of a string
- `pty.spawn` — spawns a command
- `code.InteractiveInterpreter.runcode`, `doctest.debug_script`, `ensurepip._run_pip`
- `idlelib.pyshell` / `idlelib.run` — `runcode`
- `lib2to3.pgen2` — pickle load / eval
- `ctypes` — native code loading

**Exploit:** An attacker crafts a pickle whose `__reduce__` returns e.g. `(cProfile.run, ("import os; os.system('...')",))`. The scanner reports 0 issues and 0 infected files, and the victim who trusts that result gets code execution on `pickle.load`.

**Uncertainty:** The shown code does not reveal which missing entries the upstream maintainers added. The entries I add are inferred from the three hinted positions and from my knowledge of exec-equivalent stdlib gadgets, not from evidence in the file.

```json
{"evidence": [
  {"file": "src/picklescan/scanner.py", "line": 317, "quote": "unsafe_filter = _unsafe_globals.get(g.module)"},
  {"file": "src/picklescan/scanner.py", "line": 322, "quote": "elif unsafe_filter is not None and (unsafe_filter == \"*\" or g.name in unsafe_filter):"},
  {"file": "src/picklescan/scanner.py", "line": 329, "quote": "g.safety = SafetyLevel.Suspicious"},
  {"file": "src/picklescan/scanner.py", "line": 136, "quote": "\"sys\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 140, "quote": "\"pip\": \"*\","},
  {"file": "src/picklescan/scanner.py", "line": 153, "quote": "\"torch.utils.data.datapipes.utils.decoder\": {"}
]}
```

## Fix

The patch adds the missing code-execution modules to `_unsafe_globals` at the three hinted positions, each with the `"*"` wildcard. The wildcard matters because the imported name differs by opcode: `GLOBAL` yields `run`, while `STACK_GLOBAL` can yield a qualified name such as `Profile.run`.

The classification logic is unchanged, and existing safe and unsafe entries are untouched. The only behaviour change is that pickles importing from the newly listed modules are now reported as dangerous rather than suspicious.

## Patch

```diff
--- a/src/picklescan/scanner.py
+++ b/src/picklescan/scanner.py
@@ -133,11 +133,22 @@
     "socket": "*",
     "ssl": "*",  # DNS exfiltration via ssl.get_server_certificate()
     "subprocess": "*",
     "sys": "*",
+    "cProfile": "*",  # cProfile.run("import os; os.system('echo pwned')") / cProfile.runctx()
+    "code": "*",  # code.InteractiveInterpreter().runcode() / runsource()
+    "ctypes": "*",  # Arbitrary native code loading/execution
+    "doctest": "*",  # doctest.debug_script() executes arbitrary source
+    "ensurepip": "*",  # ensurepip._run_pip() runs arbitrary code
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
@@ -152,7 +163,8 @@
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
{"claim": 1, "confidence": 0.5}
```
