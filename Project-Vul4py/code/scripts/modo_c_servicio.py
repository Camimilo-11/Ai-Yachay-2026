"""Mode C as a service, one case at a time: the steps the n8n workflow calls, each as its own command.

Nothing here changes the method measured in the paper: every step calls the same frozen scripts (modo_a_labels.py,
modo_c_pocs.py, modo_a.py, modo_c_loop.py) with the same models and settings, for ONE case, in its own folder
runs/servicio/<CASE>/. Steps print one JSON line, so n8n can read the result of each node.

    advisory  download the public advisory of the case (GitHub Advisory API) -> adv/<CASE>.json
    rag       the retrieval section of the case (fixes of other projects with the same CWE + MITRE mitigations),
              as frozen in v5.1 -> rag_section.md
    brief     the analyst (Claude Opus 5.5) writes the repair brief from the code, the hint and the retrieval
    tests     the model writes exploit tests from the advisory, before any repair
    validate  run the tests on the vulnerable code; keep those that fail (they reproduce the attack)
    repair    the repairer (Claude Opus 5.5) writes a patch with the brief (Mode A, round 0)
    loop      Mode C: claim "fixed" only if the project's tests and the reproducing tests pass; up to 2 revisions
    report    report.md and report.json: patch, tests, rounds, the system's claim (and the oracle's score)
    all       every step in order
    status    which steps are done

Steps that run tests take a lock (runs/servicio/.lock), because evaluations patch the case's checkout in place and
two of them must never run at once.

One run per case at a time: every step carries --run-id (n8n passes its execution id). The advisory step starts the
run: it moves any earlier outputs of the case to runs/servicio/_previous/ (nothing is deleted) and writes
.run.json; every later step refuses to work unless its --run-id matches, so two executions of the workflow can never
mix their tests, patches or records. A run still marked "running" and younger than 6 hours blocks a new one.

usage (from ~/vul4py, with .venv):  python scripts/modo_c_servicio.py all --case CVE-2025-1944
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import shutil
import time
import subprocess
import sys
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
MODEL = "claudecode:claude-opus-5-5"
MODELS = "models_v52.json"
STEPS = ["advisory", "rag", "brief", "tests", "validate", "repair", "loop", "report"]
ENV = dict(os.environ, VUL4PY_CLEAN_ENV="1", VUL4PY_FLAKE_RERUN="2")


def utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def out(case: str, **kw) -> int:
    print(json.dumps({"case": case, "at": utc(), **kw}, ensure_ascii=False), flush=True)
    return 0 if kw.get("ok", True) else 1


def d(case: str) -> Path:
    p = ROOT / "runs" / "servicio" / case
    p.mkdir(parents=True, exist_ok=True)
    return p


def ids_file(case: str) -> Path:
    f = d(case) / "ids.txt"
    f.write_text(case + "\n")
    return f


@contextmanager
def lock():
    lp = ROOT / "runs" / "servicio" / ".lock"
    lp.parent.mkdir(parents=True, exist_ok=True)
    with open(lp, "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def run(cmd: list, log: Path) -> int:
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(f"\n[{utc()}] $ {' '.join(map(str, cmd))}\n")
        fh.flush()
        return subprocess.run(cmd, cwd=ROOT, env=ENV, stdout=fh, stderr=subprocess.STDOUT).returncode


RUN_MAX_AGE_S = 6 * 3600


def run_file(case: str) -> Path:
    return ROOT / "runs" / "servicio" / case / ".run.json"


def start_run(case: str, run_id: str, force: bool = False):
    """Begin a fresh run of the case; returns an error text, or None."""
    p = ROOT / "runs" / "servicio" / case
    rf = run_file(case)
    if rf.exists():
        r = json.loads(rf.read_text())
        age = time.time() - rf.stat().st_mtime
        if not force and r.get("state") == "running" and r.get("run_id") != run_id and age < RUN_MAX_AGE_S:
            return (f"run {r.get('run_id')} of this case is still in progress (started {r.get('started')}); "
                    "if it died, start again with --force")
    if p.exists() and any(p.iterdir()):
        dest = ROOT / "runs" / "servicio" / "_previous" / f"{case}_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), str(dest))
    p.mkdir(parents=True, exist_ok=True)
    rf.write_text(json.dumps({"run_id": run_id, "started": utc(), "state": "running"}))
    return None


def check_run(case: str, run_id: str):
    rf = run_file(case)
    if not rf.exists():
        return "no run started for this case: run the advisory step first"
    r = json.loads(rf.read_text())
    if r.get("run_id") != run_id:
        return f"this case belongs to run {r.get('run_id')}, not {run_id}"
    rf.touch()
    return None


def finish_run(case: str) -> None:
    rf = run_file(case)
    r = json.loads(rf.read_text())
    r.update(state="finished", finished=utc())
    rf.write_text(json.dumps(r))


def step_advisory(case: str) -> int:
    a = d(case) / "adv"
    a.mkdir(exist_ok=True)
    url = (f"https://api.github.com/advisories?cve_id={case}" if case.startswith("CVE-")
           else f"https://api.github.com/advisories/{case}")
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "vul4py-modo-c"})
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    if isinstance(data, list) and not data:
        return out(case, step="advisory", ok=False, error="no public advisory found")
    (a / f"{case}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    adv = data[0] if isinstance(data, list) else data
    return out(case, step="advisory", ok=True, summary=adv.get("summary"),
               cwes=[c.get("cwe_id") for c in adv.get("cwes") or []])


def step_rag(case: str) -> int:
    src = ROOT / "runs" / "v51" / "c0mr51" / case / "rag_section.md"
    if not src.exists():
        return out(case, step="rag", ok=False, error="no retrieval section for this case (only the 95 Vul4Py cases)")
    text = src.read_text(encoding="utf-8")
    (d(case) / "rag_section.md").write_text(text, encoding="utf-8")
    return out(case, step="rag", ok=True, chars=len(text), preview=text[:300])


def step_brief(case: str) -> int:
    rc = run([PY, "scripts/modo_a_labels.py", "--ids-file", ids_file(case), "--out", d(case) / "labels",
              "--analyst", MODEL, "--models-file", MODELS], d(case) / "servicio.log")
    b = d(case) / "labels" / case / "brief.md"
    return out(case, step="brief", ok=rc == 0 and b.exists(),
               preview=b.read_text(encoding="utf-8")[:400] if b.exists() else None)


def step_tests(case: str) -> int:
    rc = run([PY, "scripts/modo_c_pocs.py", "gen", "--ids-file", ids_file(case), "--adv-dir", d(case) / "adv",
              "--out", d(case) / "pocs", "--model", MODEL, "--models-file", MODELS, "--concurrency", "1"],
             d(case) / "servicio.log")
    pj = d(case) / "pocs" / case / "poc.json"
    n = json.loads(pj.read_text()).get("n_test_functions") if pj.exists() else 0
    return out(case, step="tests", ok=rc == 0 and pj.exists(), tests=n)


def step_validate(case: str) -> int:
    with lock():
        rc = run([PY, "scripts/modo_c_pocs.py", "validate", "--out", d(case) / "pocs"], d(case) / "servicio.log")
    vj = d(case) / "pocs" / case / "validation.json"
    v = json.loads(vj.read_text()) if vj.exists() else {}
    return out(case, step="validate", ok=rc == 0 and bool(v), tests=v.get("n"), reproduce=v.get("reproduces"),
               note="no reproducing test: the system will not claim a fix" if v and not v.get("reproduces") else None)


def step_repair(case: str) -> int:
    runs = d(case) / "modoA"
    base = ROOT / "runs" / "v5" / "_baseline" / case
    (runs / "_baseline").mkdir(parents=True, exist_ok=True)
    if base.exists() and not (runs / "_baseline" / case).exists():
        subprocess.run(["cp", "-r", str(base), str(runs / "_baseline" / case)])
    with lock():
        rc = run([PY, "scripts/modo_a.py", "--labels", d(case) / "labels", "--preset", "c0", "--analyst", MODEL,
                  "--ids-file", ids_file(case), "--runs", runs, "--agent", "aopus", "--repairers", MODEL,
                  "--coverage-check", "1", "--session", "v5", "--models-file", MODELS, "--claudecode-limit-wait", "600"],
                 d(case) / "servicio.log")
    ev = runs / "aopus" / case / "eval.json"
    return out(case, step="repair", ok=rc == 0 and (runs / "aopus" / case / "patch.diff").exists(),
               patch_applies=json.loads(ev.read_text()).get("apply_ok") if ev.exists() else None)


def step_loop(case: str) -> int:
    with lock():
        rc = run([PY, "scripts/modo_c_loop.py", "--ids-file", ids_file(case), "--pocs", d(case) / "pocs",
                  "--from-runs", d(case) / "modoA", "--from-agent", "aopus", "--runs", d(case) / "modoC",
                  "--agent", "copus", "--model", MODEL, "--models-file", MODELS], d(case) / "servicio.log")
    rp = d(case) / "modoC" / "copus" / case / "record.json"
    r = json.loads(rp.read_text()) if rp.exists() else {}
    return out(case, step="loop", ok=rc == 0 and bool(r), rounds=len(r.get("rounds", [])) - 1 if r else None,
               system_claim=r.get("system_claim"))


def step_report(case: str) -> int:
    rp = d(case) / "modoC" / "copus" / case / "record.json"
    if not rp.exists():
        return out(case, step="report", ok=False, error="the loop has not run")
    r = json.loads(rp.read_text())
    fr = r["final_round"]
    patch = (d(case) / "modoA" / "aopus" / case / "patch.diff") if fr == 0 else (d(case) / "modoC" / "copus" / case / f"round{fr}" / "patch.diff")
    tests = d(case) / "pocs" / case / "test_vul4py_poc.py"
    advj = json.loads((d(case) / "adv" / f"{case}.json").read_text())
    adv = advj[0] if isinstance(advj, list) else advj
    claim = "FIXED, backed by executed tests" if r.get("system_claim") else "NO CLAIM: the evidence did not pass"
    lines = [f"# Mode C report: {case}", "", f"**Advisory:** {adv.get('summary', '')}", "",
             f"**System claim:** {claim}", "",
             f"Reproducing tests written from the advisory: {len(r.get('reproducing_generated_tests', []))}. "
             f"Revisions used: {fr} of {r.get('max_fix', 2)}.", "", "## Rounds", "",
             "| Round | Patch applies | Project tests | Generated tests failing | Claim backed by evidence |",
             "|---|---|---|---|---|"]
    for x in r["rounds"]:
        lines.append(f"| {x['round']} | {x.get('A')} | {x.get('functional_ok')} | {len(x.get('generated_failing') or [])} | "
                     f"{bool(x.get('evidence_pass'))} |")
    lines += ["", "## Final patch", "", "```diff", patch.read_text(errors="replace") if patch.exists() else "", "```",
              "", "## Tests written from the advisory", "", "```python",
              tests.read_text(errors="replace") if tests.exists() else "", "```", "",
              "## Research only: the benchmark's oracle", "",
              f"Official exploit and functional tests on the final patch: verified = {r.get('final_V')}. "
              "This score uses the official fix's tests and is never shown to the model; outside the benchmark it "
              "does not exist."]
    (d(case) / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (d(case) / "report.json").write_text(json.dumps({"case": case, "system_claim": r.get("system_claim"),
                                                     "final_round": fr, "oracle_verified": r.get("final_V")}, indent=2))
    finish_run(case)
    return out(case, step="report", ok=True, system_claim=r.get("system_claim"), report=str(d(case) / "report.md"))


def step_status(case: str) -> int:
    p = d(case)
    done = {"advisory": (p / "adv" / f"{case}.json").exists(), "rag": (p / "rag_section.md").exists(),
            "brief": (p / "labels" / case / "brief.md").exists(), "tests": (p / "pocs" / case / "poc.json").exists(),
            "validate": (p / "pocs" / case / "validation.json").exists(),
            "repair": (p / "modoA" / "aopus" / case / "patch.diff").exists(),
            "loop": (p / "modoC" / "copus" / case / "record.json").exists(), "report": (p / "report.md").exists()}
    return out(case, step="status", ok=True, done=done)


FUN = {"advisory": step_advisory, "rag": step_rag, "brief": step_brief, "tests": step_tests,
       "validate": step_validate, "repair": step_repair, "loop": step_loop, "report": step_report, "status": step_status}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=STEPS + ["all", "status"])
    ap.add_argument("--case", required=True)
    ap.add_argument("--force", action="store_true", help="advisory/all: start a new run even if one is marked running")
    ap.add_argument("--run-id", default="manual", help="one id per workflow execution (n8n: its execution id)")
    a = ap.parse_args()
    case = a.case.strip()
    case = case.upper() if case.upper().startswith("CVE-") else "GHSA-" + case[5:].lower()
    if not re.fullmatch(r"(CVE-\d{4}-\d{4,}|GHSA(-[0-9a-z]{4}){3})", case):
        return out(case, step=a.step, ok=False, error="not a CVE or GHSA identifier")
    if not (ROOT / "workspaces" / case).exists():
        return out(case, step=a.step, ok=False, error="this case has no prepared environment (Vul4Py cases only)")
    run_id = str(a.run_id).strip() or "manual"
    if a.step != "status":
        err = start_run(case, run_id, a.force) if a.step in ("advisory", "all") else check_run(case, run_id)
        if err:
            return out(case, step=a.step, ok=False, run_id=run_id, error=err)
    if a.step != "all":
        return FUN[a.step](case)
    for s in STEPS:
        if s != "advisory":
            err = check_run(case, run_id)
            if err:
                return out(case, step=s, ok=False, run_id=run_id, error=err)
        rc = FUN[s](case)
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
