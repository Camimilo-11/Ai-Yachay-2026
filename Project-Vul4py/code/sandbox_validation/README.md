# How dataset/meta_overrides was derived (sandbox, 2 vCPU / 7 GiB, Ubuntu 24.04)

Nothing here is needed on EC2: `scripts/build_environment.sh` applies the overrides directly.

- `case_status.csv`: one row per case: final status, the repair level that made it pass, oracle verdict,
  why a case stays invalid.
- `driver.py`: per-case scan worker around Vul4Py's own functions (prepare, `_scan_one_cve`, auto_skip,
  apply_overrides, the oracle control of `eval_harness.env_check`), one JSON per case with every round.
- `doctor.py`: the environment levels: `deps` (test dependencies the benchmark's install commands miss)
  and `era` (the interpreter of the fix's year and every dependency resolved as of the fix date + 30
  days with `uv --exclude-newer`, build backends exempt, setuptools pinned to the date).
- `fixloop6.sh`, `afterloop.sh`, `fixloop7.sh`, `fixloop8.sh`: the order the levels were applied in
  (deps -> pytest-timeout for hanging suites -> era, reverted where it made a case worse
  (`revert_era.py`) -> auto_skip rounds -> oracle control -> oracle_repair -> oracle control again),
  plus cases fixed by hand, each explained by a `[manual]` note in its override.
- `fixloop9.sh`, `fixloop10.sh`, `fixloop11.sh`: the second look at the ten cases first put down to the
  sandbox's network. Nine had environment causes instead (a version mismatch, a helper script or a
  package `__init__.py` in the test list, a test-extra pin the era level ignored, a frontend that a
  source checkout lacks, an old test importing the module the fix deletes); see their `[manual]` notes.
- `rebuild_meta.py`: rewrites a workspace meta as a fresh prepare plus the overrides would (needed when a
  test is restored, since apply_overrides only adds). `consistency.py` checks that this holds for all
  100 cases.
- `vuln_only.py` (in scripts/): functional tests failing only on the vulnerable version, deselected for
  the three cases whose `_note` says `[vuln_only]`.
- `dissect.json`: per-case profile (repository, fix date, files and lines the fix changes, context size);
  `scripts/cost_estimate.py` sizes its prompts with it.

Sandbox-only, never written to the overrides: the proxy blocks download.pytorch.org, so torch came
from PyPI there (same version; the overrides use the CPU index); and exploit tests that failed only for
lack of network access were deselected through `sandbox_deselect.json`, so on EC2 they run. Functional
tests that failed for lack of network were deselected by auto_skip like any other environment noise.
The exploit test of CVE-2024-35195 (requests) asks https://invalid.badssl.com for a 421 over an invalid
certificate; in the sandbox it ran against `badssl_standin.py` (a local TLS server that answers 421,
reached through an /etc/hosts entry), on EC2 it uses the real site.
