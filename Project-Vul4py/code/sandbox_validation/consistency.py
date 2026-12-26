#!/usr/bin/env python3
"""Does a fresh prepare + the shipped overrides reproduce the meta.json validated in the sandbox?

For each case: rebuild the meta prepare.py would write on a fresh clone (baseline = tracked .py test
files of fix^, new tests/code = diff fix^..fix), apply dataset/meta_overrides/<id>.json with
apply_overrides.apply, and compare with ws/<id>/meta.json field by field (lists as sets, plus order).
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
    meta = {
        "cve_id": vid, "repo_url": repo_url, "fix_commit": fix, "vulnerable_ref": parent, "fixed_ref": fix,
        "versions": {"vulnerable": {"git_ref": parent}, "fixed": {"git_ref": fix}},
        "python_version": "3.11",
        "install_cmds": ["python -m pip install -U pip wheel", "pip install -e ."],
        "functional_test_cmd_base": "pytest -q", "baseline_test_files": baseline,
        "exploit_test_cmd_base": "pytest -q", "new_test_files": new_tests, "new_code_files": new_code,
        "exploit_expectation": {"vulnerable_should_fail": True, "fixed_should_pass": True}, "notes": "",
    }
    return meta


def main():
    rows = list(csv.DictReader(open(B / "dataset" / "vul4py.csv", newline="", encoding="utf-8")))
    bad = 0
    for row in rows:
        vid, url, fix = row["vuln_id"].strip(), row["repo_url"].strip(), row["fix_commit"].strip()
        try:
            exp = pristine(vid, url, fix)
        except subprocess.CalledProcessError as e:
            print(f"[git?] {vid}: {e.stderr.strip()[:200]}")
            bad += 1
            continue
        op = B / "dataset" / "meta_overrides" / f"{vid}.json"
        if op.exists():
            exp = apply(exp, json.loads(op.read_text(encoding="utf-8")))
        got = json.loads((WS / vid / "meta.json").read_text(encoding="utf-8"))
        diffs = []
        for k in sorted(set(exp) | set(got)):
            a, b = exp.get(k, "<absent>"), got.get(k, "<absent>")
            if a == b:
                continue
            if isinstance(a, list) and isinstance(b, list):
                sa, sb = set(map(json.dumps, a)), set(map(json.dumps, b))
                if sa == sb:
                    diffs.append(f"{k}: same items, different order")
                    continue
                diffs.append(f"{k}: only-expected={sorted(sa - sb)[:4]} (+{max(0, len(sa - sb) - 4)}) "
                             f"only-validated={sorted(sb - sa)[:4]} (+{max(0, len(sb - sa) - 4)})")
            else:
                diffs.append(f"{k}: expected={json.dumps(a)[:300]} validated={json.dumps(b)[:300]}")
        real = [d for d in diffs if "different order" not in d]
        if real:
            bad += 1
            print(f"[DIFF] {vid}")
            for d in diffs:
                print("    " + d)
        elif diffs:
            print(f"[order] {vid}: {'; '.join(diffs)}")
    print(f"cases with a real difference: {bad} of {len(rows)}")


if __name__ == "__main__":
    main()
