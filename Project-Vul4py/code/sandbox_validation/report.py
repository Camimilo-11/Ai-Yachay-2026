#!/usr/bin/env python3
"""report.py -- per-case outcome of the environment repair in the sandbox (report + package).

Writes case_status.csv (one row per case) and prints the counts used in the report.
Levels are cumulative; a case lists every level whose override it carries.
"""
from __future__ import annotations

import csv
import glob
import json
import re
import sys
from collections import Counter
from pathlib import Path

FULL = Path(__file__).resolve().parent
OVR = Path("/home/claude/src/vul4py/dataset/meta_overrides")
WS = FULL / "ws"

NET = re.compile(r"agent proxy|Tunnel connection failed: 403|Name or service not known|Temporary failure in name "
                 r"resolution|gaierror|Network is unreachable|URLError|ConnectionError|ProxyError")


def levels(note: str, vid: str, ov: dict = None) -> list:
    out = ["benchmark"]
    if "[doctor:deps]" in note:
        out.append("deps")
    # the era plan is recognised by its dated installs too (some notes lost the tag when rewritten)
    era_cmds = "--exclude-newer" in " ".join((ov or {}).get("set", {}).get("install_cmds", []))
    if ("[doctor:era]" in note or era_cmds) and not (FULL / "era_reverted" / vid).exists():
        out.append("era")
    if "[timeouts]" in note:
        out.append("timeouts")
    if "[auto_skip" in note:
        out.append("auto_skip")
    if "[oracle_repair" in note:
        out.append("oracle_repair")
    if "[vuln_only" in note:
        out.append("vuln_only")
    if "[manual]" in note:
        out.append("manual")
    return out


def level_counts(rows) -> dict:
    """How many valid cases needed each level (a case counts once per level it carries)."""
    c = {}
    for r in rows:
        if r["final"] == "valid":
            for lv in r["levels"].split("+"):
                c[lv] = c.get(lv, 0) + 1
    return c


def deselected(note: str) -> int:
    n = sum(int(x) for x in re.findall(r"\[auto_skip:\w+=(\d+)\]", note))
    m = re.search(r"\[auto_skip: (\d+) env-noise", note)
    n += int(m.group(1)) if m else 0
    m = re.search(r"\[oracle_repair: (\d+)", note)
    return n + (int(m.group(1)) if m else 0)


def network_noise(vid: str) -> bool:
    for f in ("exploit_fixed.log", "exploit_vulnerable.log", "functional_fixed.log", "functional_vulnerable.log"):
        p = WS / vid / "logs" / f
        if p.exists() and NET.search(p.read_text(errors="replace")):
            return True
    return False


def main() -> None:
    prof = {r["vuln_id"]: r for r in json.loads((FULL / "dissect.json").read_text())}
    rows = []
    for p in sorted(glob.glob(str(FULL / "results" / "*.json"))):
        rec = json.loads(Path(p).read_text())
        vid = rec["vuln_id"]
        rounds = rec.get("rounds", [])
        last = rounds[-1] if rounds else {}
        first_ok = next((r["round"] for r in rounds if r.get("status") == "OK"), "")
        orc = rec.get("oracle", [])
        o = orc[-1] if orc else {}
        ov = json.loads((OVR / f"{vid}.json").read_text()) if (OVR / f"{vid}.json").exists() else {}
        note = ov.get("_note", "")
        meta = json.loads((WS / vid / "meta.json").read_text())
        ok = last.get("status") == "OK"
        valid = bool(ok and o.get("healthy"))
        fresh = bool(o) and o.get("scan_round_finished", "") == last.get("finished_utc", "")
        final = ("valid" if valid and fresh else "oracle pending" if ok and not fresh
                 else "oracle invalid" if ok else last.get("status", "?"))
        rows.append({
            "vuln_id": vid, "repo": prof.get(vid, {}).get("repo", ""), "fix_date": prof.get(vid, {}).get("fix_date", ""),
            "python": meta.get("python_version") or "3.11", "final": final,
            "levels": "+".join(levels(note, vid, ov)), "first_ok_round": first_ok,
            "tests_deselected": deselected(note),
            "oracle_functional_unpatched": o.get("functional_unpatched", ""),
            "oracle_exploit_unpatched": o.get("exploit_unpatched", ""),
            "oracle_reference": f"{o.get('functional_reference', '')} | {o.get('exploit_reference', '')}" if o else "",
            "oracle_reason": o.get("reason", ""),
            "network_noise_here": network_noise(vid),
            "scan": f"fv={last.get('fv_pfes')} ff={last.get('ff_pfes')} ev={last.get('ev_pfes')} ef={last.get('ef_pfes')}",
            "rounds": " > ".join(f"{r['round']}:{r.get('status')}" for r in rounds),
            "note": note[:600],
        })
    out = FULL / "case_status.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    c = Counter(r["final"] for r in rows)
    print("final:", dict(c))
    print("valid by levels:", dict(Counter(r["levels"] for r in rows if r["final"] == "valid")))
    print("valid needing more than the benchmark as is:", sum(1 for r in rows if r["final"] == "valid" and r["levels"] != "benchmark"))
    print("valid cases per level:", level_counts(rows))
    print("tests deselected in valid cases:", sum(r["tests_deselected"] for r in rows if r["final"] == "valid"))
    print("python of valid cases:", dict(Counter(r["python"] for r in rows if r["final"] == "valid")))
    if "-v" in sys.argv:
        for r in rows:
            if r["final"] != "valid":
                print(f"{r['vuln_id']:<22} {r['final']:<15} net={str(r['network_noise_here'])[0]} {r['repo'][:30]:<30} "
                      f"{r['scan']:<52} {r['rounds'][-60:]}")


if __name__ == "__main__":
    main()
