#!/usr/bin/env python3
"""driver.py -- sandbox replica of the EC2 environment build, for all 100 Vul4Py cases.

Same benchmark functions as on EC2 (prepare.prepare_one, vul4py._scan_one_cve, auto_skip,
apply_overrides), same interpreter source (micromamba + conda-forge), same pip constraint.
Differences, all to fit the sandbox and none affecting a verdict:
  * repositories are cloned once into a bare mirror and checked out with `git clone --shared`
    (identical working trees, less disk);
  * each case is scanned by a worker that records a per-case JSON and frees the case's venvs
    afterwards (the scan rebuilds venvs from scratch every time anyway).

Subcommands:
  mirror   clone every distinct repository once (bare mirror)
  prepare  build workspaces/<id>/{vulnerable,fixed,meta.json} from the mirrors
  scan     scan cases (all, --only, or --not-ok), record results/<id>.json, append a round
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("VUL4PY_TEST_TIMEOUT", "1800")   # same per-run cap as eval_harness / build_environment.sh
BENCH = Path("/home/claude/src/vul4py")
FULL = Path("/home/claude/src/full")
sys.path.insert(0, str(BENCH / "scripts"))
sys.path.insert(0, str(FULL))

WS = FULL / "ws"
TOOLS = WS / ".vul4py_tools"
MIRRORS = FULL / "mirrors"
RESULTS = FULL / "results"
CSV = BENCH / "dataset" / "vul4py.csv"


def rows():
    with open(CSV, newline="", encoding="utf-8") as f:
        return [{k: v.strip() for k, v in r.items()} for r in csv.DictReader(f)]


def mirror_dir(url: str) -> Path:
    owner, repo = url.rstrip("/").split("/")[-2:]
    return MIRRORS / f"{owner.lower()}__{repo.lower()}.git"


def _mirror_one(url: str) -> str:
    d = mirror_dir(url)
    if (d / "HEAD").exists():
        return f"SKIP {url}"
    tmp = d.with_suffix(".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    t0 = time.time()
    cp = subprocess.run(["git", "clone", "--mirror", "--quiet", url, str(tmp)],
                        capture_output=True, text=True)
    if cp.returncode != 0:
        return f"ERROR {url}: {cp.stderr.strip()[-300:]}"
    tmp.rename(d)
    size = subprocess.run(["du", "-sh", str(d)], capture_output=True, text=True).stdout.split()[0]
    return f"OK {url} {size} {time.time() - t0:.0f}s"


def cmd_mirror(a):
    MIRRORS.mkdir(parents=True, exist_ok=True)
    urls = sorted({mirror_dir(r["repo_url"]): r["repo_url"] for r in rows()}.values())
    with Pool(a.jobs) as p:
        for line in p.imap_unordered(_mirror_one, urls):
            print(line, flush=True)


def _prepare_one(t):
    import prepare  # benchmark script, unchanged

    vid, url, fix = t

    def clone_and_checkout(target: Path, repo_url: str, ref: str):
        if target.exists():
            raise RuntimeError(f"{target} already exists")
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "--quiet", "--shared", str(mirror_dir(repo_url)), str(target)],
                       check=True, capture_output=True, text=True)
        cp = subprocess.run(["git", "-C", str(target), "checkout", "--quiet", ref],
                            capture_output=True, text=True)
        if cp.returncode != 0:
            raise RuntimeError(f"checkout {ref} failed: {cp.stderr.strip()[-300:]}")

    prepare.clone_and_checkout = clone_and_checkout
    try:
        r = prepare.prepare_one(WS, vid, url, fix)
    except Exception as e:  # noqa: BLE001
        shutil.rmtree(WS / vid, ignore_errors=True)
        r = {"vuln_id": vid, "status": "ERROR", "message": repr(e)}
    # Would a normal clone (branches + tags only, as prepare.py does on EC2) reach the commit?
    m = mirror_dir(url)
    reach = subprocess.run(["git", "-C", str(m), "for-each-ref", "--contains", fix,
                            "refs/heads", "refs/tags", "--format=%(refname)"],
                           capture_output=True, text=True)
    r["fix_reachable_from_branches_or_tags"] = bool(reach.stdout.strip())
    return r


def cmd_prepare(a):
    WS.mkdir(parents=True, exist_ok=True)
    tasks = [(r["vuln_id"], r["repo_url"], r["fix_commit"]) for r in rows()]
    if a.only:
        only = set(a.only.split(","))
        tasks = [t for t in tasks if t[0] in only]
    out = []
    with Pool(a.jobs) as p:
        for r in p.imap_unordered(_prepare_one, tasks):
            out.append(r)
            print(f"{r['status']:<12} {r['vuln_id']:<22} reach={r['fix_reachable_from_branches_or_tags']} "
                  f"{r['message'][-160:] if r['status'] != 'OK' else ''}", flush=True)
    (FULL / "prepare_report.json").write_text(json.dumps(sorted(out, key=lambda r: r["vuln_id"]), indent=1))


# ------------------------------------------------------------------ scan

def _post_install_hook():
    """Record the files an install creates inside the source tree (compiled extensions,
    generated _version.py, egg-info) so evaluations can restore the exact post-install state."""
    import vul4py
    import postinstall
    orig = vul4py.create_and_install

    def create_and_install(tools_root, proj_dir, meta, logs_dir):
        orig(tools_root, proj_dir, meta, logs_dir)
        postinstall.snapshot(Path(proj_dir), Path(logs_dir))

    vul4py.create_and_install = create_and_install


HEAVY_MB = 3000          # cases whose two venvs exceeded this (torch, CUDA libraries) run one at a time
HEAVY_REPOS = {"mmaitre314/picklescan"}   # gradio left the list: without torch its venvs are ~0.5 GB


def is_heavy(vid: str) -> bool:
    if os.environ.get("NO_HEAVY_LOCK"):   # e.g. two gradio cases, ~0.5 GB venvs each since the frontend fix
        return False
    rec_path = RESULTS / f"{vid}.json"
    if rec_path.exists():
        rec = json.loads(rec_path.read_text())
        if any((r.get("venv_mb") or 0) > HEAVY_MB for r in rec.get("rounds", [])):
            return True
    try:
        meta = json.loads((WS / vid / "meta.json").read_text())
        url = str(meta.get("repo_url") or meta.get("repo") or "")
    except Exception:  # noqa: BLE001
        url = ""
    return any(h in url for h in HEAVY_REPOS)


class heavy_lock:
    """Exclusive lock so that two multi-GB environments are never built at the same time."""
    def __init__(self, vid: str):
        self.on = is_heavy(vid)
        self.fh = None

    def __enter__(self):
        if self.on:
            import fcntl
            self.fh = open(WS / ".heavy.lock", "w")
            fcntl.flock(self.fh, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        if self.fh:
            import fcntl
            fcntl.flock(self.fh, fcntl.LOCK_UN)
            self.fh.close()


# Sandbox-only substitutions, applied to the workspace meta right before each scan and never written
# to dataset/meta_overrides: the sandbox proxy blocks download.pytorch.org, so torch comes from PyPI
# (same version, CUDA build). On EC2 the benchmark's own CPU index is used.
SANDBOX_SUBST = [("--index-url https://download.pytorch.org/whl/cpu ", "")]


SANDBOX_DESELECT = FULL / "sandbox_deselect.json"   # written by auto_skip.py (SANDBOX_DESELECT_FILE)


def sandbox_meta(case: Path) -> bool:
    """Sandbox-only meta changes, re-applied before every scan or oracle check: the torch index
    substitution, and deselects for exploit tests that fail here only for lack of network access."""
    import shlex
    p = case / "meta.json"
    m = json.loads(p.read_text())
    before = json.dumps(m, sort_keys=True)
    new = []
    for c in m.get("install_cmds", []):
        for a, b in SANDBOX_SUBST:
            c = c.replace(a, b)
        new.append(c)
    m["install_cmds"] = new
    extra = json.loads(SANDBOX_DESELECT.read_text()).get(case.name, {}) if SANDBOX_DESELECT.exists() else {}
    for key, ids in extra.items():
        cur = m.get(key, "pytest -q")
        have = set(shlex.split(cur))
        add = [i for i in ids if i not in have]
        if add:
            m[key] = cur + "".join(f" --deselect {shlex.quote(i)}" for i in add)
    if json.dumps(m, sort_keys=True) != before:
        p.write_text(json.dumps(m, indent=2))
        return True
    return False


def torch_cpu_case(vid: str) -> bool:
    p = OVR / f"{vid}.json"
    return p.exists() and "download.pytorch.org" in p.read_text()


def _scan_worker(t):
    case_dir, timeout, round_label, free_venvs = t
    import vul4py
    _post_install_hook()
    case = Path(case_dir)
    subst = sandbox_meta(case)
    if torch_cpu_case(case.name):
        # PyPI's torch (CUDA build) pulls in triton, whose `import setuptools` trips setuptools' distutils
        # shim once stdlib distutils is loaded; the CPU wheels used on EC2 have no triton.
        os.environ["SETUPTOOLS_USE_DISTUTILS"] = "stdlib"
    lock = heavy_lock(case.name)
    lock.__enter__()
    t0 = time.time()
    try:
        r = vul4py._scan_one_cve((str(case), timeout, str(TOOLS)))
    except Exception:  # noqa: BLE001
        r = {"cve_id": case.name, "status": "DRIVER_ERROR", "error": traceback.format_exc()[-800:]}
    r["scan_s"] = round(time.time() - t0, 1)
    r["round"] = round_label
    if subst:
        r["sandbox_subst"] = True
    r["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    # disk accounting before freeing
    try:
        r["venv_mb"] = sum(
            int(subprocess.run(["du", "-sm", str(case / v / ".venv")], capture_output=True,
                               text=True).stdout.split()[0] or 0)
            for v in ("vulnerable", "fixed") if (case / v / ".venv").exists())
    except Exception:  # noqa: BLE001
        r["venv_mb"] = None
    # Heavy cases (multi-GB venvs) are freed even when OK; the oracle step rebuilds them one at a time.
    keep = r.get("status") == "OK" and not free_venvs and not lock.on
    # Evaluations only use vulnerable/.venv (exploit tests run from the target's venv), so the
    # fixed-side venv of an OK case is freed too.
    for v in (("vulnerable", "fixed") if not keep else ("fixed",)):
        shutil.rmtree(case / v / ".venv", ignore_errors=True)
    lock.__exit__(None, None, None)
    rec_path = RESULTS / f"{case.name}.json"
    rec = json.loads(rec_path.read_text()) if rec_path.exists() else {"vuln_id": case.name, "rounds": []}
    rec["rounds"].append(r)
    rec_path.write_text(json.dumps(rec, indent=1))
    return r


def latest_status():
    st = {}
    for p in RESULTS.glob("*.json"):
        rec = json.loads(p.read_text())
        if rec.get("rounds"):
            st[rec["vuln_id"]] = rec["rounds"][-1].get("status")
    return st


def cmd_scan(a):
    RESULTS.mkdir(parents=True, exist_ok=True)
    os.environ["VUL4PY_TOOLS_ROOT"] = str(TOOLS)
    os.environ["PIP_CONSTRAINT"] = str(WS / "pip_constraints.txt")
    import vul4py
    cases = sorted(p for p in WS.iterdir() if p.is_dir() and (p / "meta.json").exists())
    if a.only:
        only = set(a.only.split(","))
        cases = [c for c in cases if c.name in only]
    if a.not_ok:
        st = latest_status()
        cases = [c for c in cases if st.get(c.name) != "OK"]
    if a.skip_done:
        st = latest_status()
        cases = [c for c in cases if c.name not in st]
    print(f"[driver] scanning {len(cases)} cases, round={a.round}, jobs={a.jobs}", flush=True)
    # Prewarm interpreters serially, as vul4py.py scan does.
    vers = sorted({str(json.loads((c / "meta.json").read_text()).get("python_version", "3.11")) for c in cases})
    vul4py.ensure_compiler_paths(TOOLS)
    for v in vers:
        vul4py.ensure_python_interpreter(TOOLS, v)
    work = [(str(c), a.timeout, a.round, a.free_venvs) for c in cases]
    n = 0
    with Pool(a.jobs, maxtasksperchild=1) as p:
        for r in p.imap_unordered(_scan_worker, work):
            n += 1
            print(f"[{n}/{len(work)}] {r.get('cve_id'):<22} {r.get('status'):<13} "
                  f"fv={r.get('fv_pfes')} ff={r.get('ff_pfes')} ev={r.get('ev_pfes')} ef={r.get('ef_pfes')} "
                  f"{r.get('scan_s')}s venv={r.get('venv_mb')}MB {str(r.get('error') or '')[:120]}", flush=True)


# ------------------------------------------------------------------ oracle control

def _oracle_worker(t):
    case_dir, session, free_after = t
    sys.path.insert(0, str(BENCH / "scripts"))
    import eval_harness
    import vul4py
    case = Path(case_dir)
    t0 = time.time()
    if torch_cpu_case(case.name):
        os.environ["SETUPTOOLS_USE_DISTUTILS"] = "stdlib"   # see _scan_worker
    sandbox_meta(case)
    with heavy_lock(case.name) as lk:
        rebuilt = False
        try:
            if not (case / "vulnerable" / ".venv" / "bin" / "python").exists():
                # venv freed after its scan (disk): rebuild it exactly as the scan does
                _post_install_hook()
                sandbox_meta(case)
                # clean tree first (as _scan_one_cve does), or the post-install snapshot would capture
                # files the last test run generated and every later evaluation would restore them
                vul4py._restore_target(case / "vulnerable")
                meta = json.loads((case / "meta.json").read_text())
                vul4py.create_and_install(TOOLS, case / "vulnerable", meta, case / "logs")
                rebuilt = True
            r = eval_harness.env_check(case, FULL / "oracle_runs", TOOLS, session)
        except Exception:  # noqa: BLE001
            r = {"healthy": False, "reason": "crash", "error": traceback.format_exc()[-800:]}
        r["venv_rebuilt"] = rebuilt
        if free_after or lk.on:
            shutil.rmtree(case / "vulnerable" / ".venv", ignore_errors=True)
            r["venv_freed"] = True
    r["seconds"] = round(time.time() - t0, 1)
    rec_path = RESULTS / f"{case.name}.json"
    rec = json.loads(rec_path.read_text())
    r["scan_round"] = rec["rounds"][-1].get("round")
    r["scan_round_finished"] = rec["rounds"][-1].get("finished_utc", "")
    rec.setdefault("oracle", []).append(r)
    rec_path.write_text(json.dumps(rec, indent=1))
    return case.name, r


def cmd_oracle(a):
    os.environ["VUL4PY_TOOLS_ROOT"] = str(TOOLS)
    os.environ["PIP_CONSTRAINT"] = str(WS / "pip_constraints.txt")
    st = latest_status()
    ids = [v for v, s in sorted(st.items()) if s == "OK"]
    if a.only:
        ids = [v for v in ids if v in set(a.only.split(","))]
    if a.pending:
        # only cases without an oracle verdict for their latest scan round
        def pending(v):
            rec = json.loads((RESULTS / f"{v}.json").read_text())
            last_scan = rec["rounds"][-1].get("finished_utc", "")
            orc = rec.get("oracle", [])
            return not orc or orc[-1].get("scan_round_finished", "") != last_scan
        ids = [v for v in ids if pending(v)]
    session = a.session or time.strftime("oracle-%Y%m%dT%H%M%SZ", time.gmtime())
    print(f"[driver] oracle control on {len(ids)} cases, session={session}", flush=True)
    with Pool(a.jobs, maxtasksperchild=1) as p:
        work = [(str(WS / v), session, a.free_venvs) for v in ids]
        for k, (vid, r) in enumerate(p.imap_unordered(_oracle_worker, work), 1):
            print(f"[{k}/{len(ids)}] {vid:<22} {'VALID' if r.get('healthy') else 'invalid'} "
                  f"func={r.get('functional_unpatched')} expl={r.get('exploit_unpatched')} "
                  f"ref={r.get('functional_reference')}/{r.get('exploit_reference')} {r.get('reason', '')} "
                  f"{r.get('reference_notes') or ''} {str(r.get('error') or '')[:150]} ({r['seconds']}s)", flush=True)


# ------------------------------------------------------------------ doctor

OVR = BENCH / "dataset" / "meta_overrides"


def write_override(vid: str, fields: dict, tag: str, note: str):
    p = OVR / f"{vid}.json"
    ov = json.loads(p.read_text()) if p.exists() else {}
    ov.setdefault("set", {}).update(fields)
    old = ov.get("_note", "")
    old = re.sub(r"\[doctor:[^\]]*\]", "", old).strip()
    ov["_note"] = (old + " " if old else "") + f"[{tag}] {note}".strip()
    p.write_text(json.dumps(ov, indent=2) + "\n")


def cmd_doctor(a):
    import doctor
    prof = {r["vuln_id"]: r for r in json.loads((FULL / "dissect.json").read_text())}
    st = latest_status()
    ids = a.only.split(",") if a.only else [v for v, s in sorted(st.items()) if s != "OK"]
    for vid in ids:
        case = WS / vid
        base = None
        p = OVR / f"{vid}.json"
        if p.exists():
            ov = json.loads(p.read_text())
            base = ov.get("_benchmark_install_cmds") or ov.get("set", {}).get("install_cmds")
            if base and "_benchmark_install_cmds" not in ov and "[doctor:" not in ov.get("_note", ""):
                ov["_benchmark_install_cmds"] = base          # keep the benchmark's curated commands
                p.write_text(json.dumps(ov, indent=2) + "\n")
        curated = bool(p.exists() and json.loads(p.read_text()).get("_benchmark_install_cmds"))
        pl = doctor.plan(case, a.level, prof.get(vid), base, curated=curated and a.level == "era")
        fields = {k: v for k, v in pl.items() if not k.startswith("_")}
        manual = json.loads(p.read_text()).get("_manual_install_cmds", []) if p.exists() else []
        fields["install_cmds"] = fields["install_cmds"] + [c for c in manual if c not in fields["install_cmds"]]
        cur = json.loads((case / "meta.json").read_text())
        if any("--timeout" in str(cur.get(k, "")) for k in ("functional_test_cmd_base", "exploit_test_cmd_base")) \
                and not any("pytest-timeout" in c for c in fields["install_cmds"]):
            fields["install_cmds"].append("python -m pip install pytest-timeout")   # keep the timeouts level
        d = pl["_doctor"]
        note = (f"test deps: extras={list(d.get('extras', {}).keys())[:6]} req={d.get('req_files')} "
                f"plugins={d.get('plugins')} imports={d.get('test_import_dists')[:12]}")
        if a.level == "era":
            note = f"python {d['python']}, deps resolved as of {d['exclude_newer']}; " + note
        write_override(vid, fields, f"doctor:{a.level}", note)
        print(f"[doctor:{a.level}] {vid}: {len(fields['install_cmds'])} install cmds"
              + (f", python {fields.get('python_version')}" if fields.get("python_version") else ""), flush=True)
    cp = subprocess.run([sys.executable, str(BENCH / "scripts" / "apply_overrides.py"), "--workspaces", str(WS)],
                        capture_output=True, text=True)
    print(cp.stdout.strip().splitlines()[-1] if cp.stdout.strip() else cp.stderr[-500:])


def cmd_timeouts(a):
    """Cases whose tests hang (a pytest run killed at the 900 s cap): install pytest-timeout and cap
    each test, so hanging tests fail fast and auto_skip can deselect them (the benchmark's own
    overrides do this for asyncssh, urllib3 and pypdf)."""
    import shlex
    ids = a.only.split(",") if a.only else []
    if not ids:
        for p in sorted(RESULTS.glob("*.json")):
            rec = json.loads(p.read_text())
            if rec["rounds"] and rec["rounds"][-1].get("status") != "OK":
                logs = WS / rec["vuln_id"] / "logs"
                if any("[TIMEOUT after" in (logs / f).read_text(errors="replace")[:20000]
                       for f in ("functional_vulnerable.log", "functional_fixed.log", "exploit_vulnerable.log",
                                 "exploit_fixed.log") if (logs / f).exists()) or rec["rounds"][-1].get("status") == "TIMEOUT":
                    ids.append(rec["vuln_id"])
    for vid in ids:
        meta = json.loads((WS / vid / "meta.json").read_text())
        cmds = list(meta.get("install_cmds", []))
        if not any("pytest-timeout" in c for c in cmds):
            cmds.append("python -m pip install pytest-timeout")
        fields = {"install_cmds": cmds}
        for key in ("functional_test_cmd_base", "exploit_test_cmd_base"):
            cur = meta.get(key, "pytest -q")
            if "--timeout" not in cur:
                parts = shlex.split(cur)
                parts.insert(1 if parts and parts[0] == "pytest" else (3 if cur.startswith("python -m pytest") else 1),
                             f"--timeout={a.seconds}")
                fields[key] = " ".join(shlex.quote(x) for x in parts)
        write_override(vid, fields, "timeouts", f"tests hang here: pytest-timeout, {a.seconds}s per test")
        print(f"[timeouts] {vid}")
    cp = subprocess.run([sys.executable, str(BENCH / "scripts" / "apply_overrides.py"), "--workspaces", str(WS)],
                        capture_output=True, text=True)
    print(cp.stdout.strip().splitlines()[-1] if cp.stdout.strip() else cp.stderr[-500:])


def cmd_status(a):
    st = {}
    for p in sorted(RESULTS.glob("*.json")):
        rec = json.loads(p.read_text())
        last = rec["rounds"][-1] if rec.get("rounds") else {}
        orc = rec.get("oracle", [{}])[-1] if rec.get("oracle") else {}
        st[rec["vuln_id"]] = (last.get("status"), last.get("round"), orc.get("healthy"))
    from collections import Counter
    print(Counter(s for s, _, _ in st.values()))
    print("oracle valid:", sum(1 for s, _, h in st.values() if h), "of", sum(1 for s, _, h in st.values() if s == "OK"))
    if a.verbose:
        for v, (s, r, h) in sorted(st.items()):
            print(f"{v:<22} {s:<13} {r:<5} oracle={h}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("mirror"); m.add_argument("--jobs", type=int, default=4); m.set_defaults(f=cmd_mirror)
    p = sub.add_parser("prepare"); p.add_argument("--jobs", type=int, default=4); p.add_argument("--only")
    p.set_defaults(f=cmd_prepare)
    s = sub.add_parser("scan")
    s.add_argument("--jobs", type=int, default=2)
    s.add_argument("--timeout", type=int, default=3600)
    s.add_argument("--round", default="r0")
    s.add_argument("--only")
    s.add_argument("--not-ok", action="store_true")
    s.add_argument("--skip-done", action="store_true")
    s.add_argument("--free-venvs", action="store_true", help="also free venvs of OK cases")
    s.set_defaults(f=cmd_scan)
    o = sub.add_parser("oracle"); o.add_argument("--jobs", type=int, default=2); o.add_argument("--only")
    o.add_argument("--session")
    o.add_argument("--pending", action="store_true", help="only cases without a verdict for their latest scan")
    o.add_argument("--free-venvs", action="store_true", help="free the venv after the check (disk)")
    o.set_defaults(f=cmd_oracle)
    d = sub.add_parser("doctor"); d.add_argument("--level", choices=["deps", "era"], required=True)
    d.add_argument("--only"); d.set_defaults(f=cmd_doctor)
    tm = sub.add_parser("timeouts"); tm.add_argument("--only"); tm.add_argument("--seconds", type=int, default=180)
    tm.set_defaults(f=cmd_timeouts)
    t = sub.add_parser("status"); t.add_argument("-v", "--verbose", action="store_true"); t.set_defaults(f=cmd_status)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
