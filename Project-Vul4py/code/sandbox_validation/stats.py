#!/usr/bin/env python3
"""stats.py -- the figures the report quotes, from case_status.csv, the overrides and the workspaces.

Deselections are counted against the benchmark's own overrides (git HEAD of the Vul4Py checkout), so
they are what the environment repairs added.
"""
import csv
import json
import re
import shlex
import subprocess
import sys
from collections import Counter
from pathlib import Path

FULL = Path(__file__).resolve().parent
B = Path("/home/claude/src/vul4py")
sys.path.insert(0, str(B / "scripts"))
sys.path.insert(0, str(FULL))
from apply_overrides import apply  # noqa: E402
from rebuild_meta import pristine  # noqa: E402


def flags(cmd):
    toks = shlex.split(cmd or "")
    out = {"deselect": set(), "ignore": set()}
    i = 0
    while i < len(toks):
        t = toks[i]
        for k in ("deselect", "ignore"):
            if t == f"--{k}" and i + 1 < len(toks):
                out[k].add(toks[i + 1])
                i += 1
            elif t.startswith(f"--{k}="):
                out[k].add(t.split("=", 1)[1])
        i += 1
    return out


def pfes(s, k):
    m = re.search(k + r"=(\d+)/(\d+)/(\d+)/(\d+)", s)
    return tuple(map(int, m.groups())) if m else None


def main():
    rows = list(csv.DictReader(open(FULL / "case_status.csv")))
    src = {r["vuln_id"]: r for r in csv.DictReader(open(B / "dataset" / "vul4py.csv"))}
    valid = [r for r in rows if r["final"] == "valid"]
    print("final:", dict(Counter(r["final"] for r in rows)))
    lv = Counter()
    for r in valid:
        for x in r["levels"].split("+"):
            lv[x] += 1
    print("valid per level:", dict(lv))
    print("valid with deps or era:", sum(1 for r in valid if {"deps", "era"} & set(r["levels"].split("+"))))
    print("valid as is:", sum(1 for r in valid if r["levels"] == "benchmark"))
    print("python:", dict(Counter(r["python"] for r in valid)))
    tot = Counter()
    for r in valid:
        v = r["vuln_id"]
        pm = pristine(v, src[v]["repo_url"].strip(), src[v]["fix_commit"].strip())
        up = subprocess.run(["git", "-C", str(B), "show", f"HEAD:dataset/meta_overrides/{v}.json"],
                            capture_output=True, text=True)
        upm = apply(json.loads(json.dumps(pm)), json.loads(up.stdout)) if up.returncode == 0 else pm
        got = json.loads((FULL / "ws" / v / "meta.json").read_text())
        for key, p in (("functional_test_cmd_base", "f"), ("exploit_test_cmd_base", "e")):
            a, b = flags(upm.get(key)), flags(got.get(key))
            tot[p + "_deselect"] += len(b["deselect"] - a["deselect"])
            tot[p + "_ignore"] += len(b["ignore"] - a["ignore"])
        tot["baseline_dropped"] += len(set(upm["baseline_test_files"]) - set(got["baseline_test_files"]))
        ff, ef = pfes(r["scan"], "ff"), pfes(r["scan"], "ef")
        tot["functional_passing_fixed"] += ff[0] if ff else 0
        tot["exploit_passing_fixed"] += ef[0] if ef else 0
    print("vs upstream overrides:", dict(tot))
    f = tot["f_deselect"]
    print(f"functional deselected share: {f / (f + tot['functional_passing_fixed']):.2%}")
    print("valid without era (deps at build time):", sum(1 for r in valid if "era" not in r["levels"].split("+")))


if __name__ == "__main__":
    main()
