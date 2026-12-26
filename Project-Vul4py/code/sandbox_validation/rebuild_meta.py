#!/usr/bin/env python3
"""rebuild_meta.py -- rewrite ws/<id>/meta.json as a fresh prepare + dataset/meta_overrides would make it.

apply_overrides.py only adds to a workspace meta; when an override loses a drop or a deselect (a test
restored), the workspace must be rebuilt from the pristine meta for the change to take effect.

    python rebuild_meta.py CVE-...,CVE-...
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

B = Path("/home/claude/src/vul4py")
WS = Path("/home/claude/src/full/ws")
sys.path.insert(0, str(B / "scripts"))
import prepare  # noqa: E402
from apply_overrides import apply  # noqa: E402


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def pristine(vid, repo_url, fix):
    fixed = WS / vid / "fixed"
    parent = git(fixed, "rev-parse", f"{fix}^").strip()
    files = git(fixed, "ls-tree", "-r", "--name-only", "-z", parent).split("\0")
    baseline = [f for f in files if f.endswith(".py") and prepare.is_test_path(f)]
    new_tests, new_code = prepare.diff_changed(fixed, parent, fix)
    return {
        "cve_id": vid, "repo_url": repo_url, "fix_commit": fix, "vulnerable_ref": parent, "fixed_ref": fix,
        "versions": {"vulnerable": {"git_ref": parent}, "fixed": {"git_ref": fix}},
        "python_version": "3.11",
        "install_cmds": ["python -m pip install -U pip wheel", "pip install -e ."],
        "functional_test_cmd_base": "pytest -q", "baseline_test_files": baseline,
        "exploit_test_cmd_base": "pytest -q", "new_test_files": new_tests, "new_code_files": new_code,
        "exploit_expectation": {"vulnerable_should_fail": True, "fixed_should_pass": True}, "notes": "",
    }


def main():
    rows = {r["vuln_id"].strip(): r for r in csv.DictReader(open(B / "dataset" / "vul4py.csv", newline=""))}
    for vid in [v for v in sys.argv[1].split(",") if v]:
        r = rows[vid]
        meta = pristine(vid, r["repo_url"].strip(), r["fix_commit"].strip())
        op = B / "dataset" / "meta_overrides" / f"{vid}.json"
        if op.exists():
            meta = apply(meta, json.loads(op.read_text(encoding="utf-8")))
        p = WS / vid / "meta.json"
        old = json.loads(p.read_text(encoding="utf-8"))
        # keep the workspace's own file order where the sets agree (os.walk order at prepare time)
        for k in ("baseline_test_files",):
            keep = [f for f in old.get(k, []) if f in set(meta[k])]
            meta[k] = keep + [f for f in meta[k] if f not in set(keep)]
        p.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        added = sorted(set(meta["baseline_test_files"]) - set(old.get("baseline_test_files", [])))
        print(f"[ok] {vid}: baseline {len(old.get('baseline_test_files', []))} -> {len(meta['baseline_test_files'])}"
              f"{' +' + str(added[:5]) if added else ''}")


if __name__ == "__main__":
    main()
