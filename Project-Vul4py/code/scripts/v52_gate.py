"""v5.2: technical gate between the pilot (Part A, C0) and the 95-case run (Part B).

prereg/decisiones_v5_2.txt, puerta_tecnica: Part B starts only if, for each pilot arm given, all the
expected records exist, at most one failed to generate (API error or unparseable claim), at most one is a
refusal and at least two carry a patch. It looks at whether the models answer in the expected format, never
at how many repairs are verified or claimed, and it prints nothing else.

usage: python scripts/v52_gate.py --runs runs/v52_hard --expect 5 a0sonnet a0opus
exit code: 0 = every arm passes; 1 = some arm does not pass (or results.csv is missing)."""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

MAX_GENERATION_FAILURES = 1
MAX_REFUSALS = 1
MIN_WITH_PATCH = 2


# incomplete_reason values that multiagent.py writes when the generation itself failed; every other reason
# of an incomplete attempt comes from the evaluation (fa_metrics.classify_eval) and is not a model problem
GENERATION_REASONS = ("every repairer failed", "repairer gave no parseable claim", "analyst API error",
                      "no context files", "RAG lookup failed", "generation")


def generation_failed(row: dict) -> bool:
    """An attempt that never produced a usable answer (as opposed to one the oracle could not finish)."""
    if row.get("status") == "complete":
        return False
    return (row.get("incomplete_reason") or "").startswith(GENERATION_REASONS)


def check(rows: list, agent: str, expect: int) -> tuple:
    sub = [r for r in rows if r.get("agent") == agent]
    failed = sum(1 for r in sub if generation_failed(r))
    refused = sum(1 for r in sub if (r.get("refused") or "0") not in ("0", "", "0.0"))
    with_patch = sum(1 for r in sub if r.get("diff_extracted") == "True")
    ok = (len(sub) == expect and failed <= MAX_GENERATION_FAILURES and refused <= MAX_REFUSALS
          and with_patch >= MIN_WITH_PATCH)
    line = (f"{agent}: records {len(sub)}/{expect}, generation failures {failed} (max {MAX_GENERATION_FAILURES}), "
            f"refusals {refused} (max {MAX_REFUSALS}), answers with a patch {with_patch} (min {MIN_WITH_PATCH}) "
            f"-> {'PASS' if ok else 'STOP'}")
    return ok, line


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--expect", type=int, default=5)
    ap.add_argument("agents", nargs="+")
    a = ap.parse_args()
    path = a.runs / "results.csv"
    if not path.exists():
        print(f"v52_gate: {path} is missing -> STOP")
        return 1
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    all_ok = True
    for agent in a.agents:
        ok, line = check(rows, agent, a.expect)
        print("v52_gate: " + line)
        all_ok = all_ok and ok
    print("v52_gate: " + ("PASS, Part B may start" if all_ok else "STOP, Part B does not start"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
