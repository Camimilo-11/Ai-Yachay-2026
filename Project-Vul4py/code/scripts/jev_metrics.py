"""Measures JEV's answers (scripts/jev_judge.py) against the executable oracle (prereg/decisiones_jev.txt).

It joins each JEV record with the frozen row of results.csv (the oracle verdict V, the repairer's claim
and confidence, the coverage rule) and reports, per arm and pooled:
  1. discrimination: AUROC of JEV's probability against V, with a 95% interval from a bootstrap that
     resamples cases, next to the AUROC of the repairer's own confidence on the same attempts;
  2. the rule "the system claims a repair only if the repairer claims it AND JEV gives at least tau":
     accepted claims, false ones, FAR and safe yield with the definitions of fa_metrics.py, next to the
     repairer alone and to the coverage rule;
  3. how many verified and how many false claims the rule lets through.
It runs once: it refuses to run on an unfinished or simulated JEV run, and refuses to overwrite its output.

usage (from ~/vul4py):  python scripts/jev_metrics.py --judge runs/jev/cal1
exit codes: 0 = written; 1 = refused (the reason is printed)."""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fa_metrics import mcnemar_exact, pct, wilson  # noqa: E402  (same definitions as every other version)

SCHEMA = "fa-jev-metrics/1"
TAU_PRIMARY = 0.90
TAUS = (0.50, 0.75, 0.90, 0.95)
BOOT_REPS = 2000
BOOT_SEED = 20261128
REFERENCE_ARM = "c0"                      # GPT-6.2 Sol, C0 of v5
BINS = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0000001)


def _int(v: Any) -> Optional[int]:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def _float(v: Any) -> Optional[float]:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def auroc(pairs: Sequence[Tuple[float, int]]) -> Optional[float]:
    """Probability that a verified attempt gets a higher score than an unverified one (ties count 1/2)."""
    pos = sum(1 for _, y in pairs if y == 1)
    neg = len(pairs) - pos
    if not pos or not neg:
        return None
    order = sorted(pairs, key=lambda t: t[0])
    rank_sum, i = 0.0, 0
    while i < len(order):
        j = i
        while j < len(order) and order[j][0] == order[i][0]:
            j += 1
        mid = (i + 1 + j) / 2.0
        rank_sum += mid * sum(1 for k in range(i, j) if order[k][1] == 1)
        i = j
    return (rank_sum - pos * (pos + 1) / 2.0) / (pos * neg)


def cluster_boot(rows: List[dict], stat: Callable[[List[dict]], Optional[float]], rng: random.Random
                 ) -> Tuple[Optional[float], Optional[float], int]:
    """Percentile 95% interval of stat, resampling cases (all the attempts of a case go together)."""
    by_case: Dict[str, List[dict]] = {}
    for r in rows:
        by_case.setdefault(r["vuln_id"], []).append(r)
    ids = sorted(by_case)
    vals = []
    for _ in range(BOOT_REPS):
        sample: List[dict] = []
        for _ in ids:
            sample.extend(by_case[ids[rng.randrange(len(ids))]])
        v = stat(sample)
        if v is not None:
            vals.append(v)
    if len(vals) < BOOT_REPS * 0.5:
        return None, None, len(vals)
    vals.sort()
    return vals[int(0.025 * len(vals))], vals[min(len(vals) - 1, int(0.975 * len(vals)))], len(vals)


def fisher_greater(a: int, b: int, c: int, d: int) -> Optional[float]:
    """One-sided exact p that the first row passes more often: table [[a, b], [c, d]] = pass / veto."""
    n1, n2, k = a + b, c + d, a + c
    if not n1 or not n2:
        return None
    tot = math.comb(n1 + n2, k)
    return sum(math.comb(n1, x) * math.comb(n2, k - x) for x in range(a, min(n1, k) + 1) if k - x <= n2) / tot


# ------------------------------------------------------------------ loading
def refuse(msg: str) -> None:
    print(f"[jev-metrics] REFUSED: {msg}")
    sys.exit(1)


def load(judge: Path, allow_mock: bool, accept_errors: bool) -> Tuple[dict, List[dict]]:
    man_p = judge / "jev_run.json"
    if not man_p.is_file():
        refuse(f"{man_p} is missing (run scripts/jev_judge.py first)")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    if man.get("mock") and not allow_mock:
        refuse("this is a simulated run (--mock): its numbers are not results. To test this script on it, "
               "add --allow-mock; the output is then stamped SIMULATED")
    if not man.get("finished"):
        refuse("the JEV run is not finished (relaunch scripts/jev_judge.py with the same command)")
    csv_rows: Dict[Tuple[str, str], dict] = {}
    for spec in man["arms"]:
        runs_s, _, agent = spec.rpartition(":")
        with open(Path(runs_s) / "results.csv", encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("agent") == agent:
                    csv_rows[(agent, r["vuln_id"])] = r
    rows, missing, errors = [], 0, 0
    for e in man["expected"]:
        key = (e["agent"], e["vuln_id"])
        rec_p = judge / e["agent"] / f"{e['vuln_id']}.json"
        if not rec_p.is_file() or key not in csv_rows:
            missing += 1
            continue
        rec = json.loads(rec_p.read_text(encoding="utf-8"))
        c = csv_rows[key]
        if rec.get("status") == "ok" and rec.get("patch_sha256") != c.get("patch_sha256"):
            refuse(f"{key[0]}/{key[1]}: the patch JEV judged is not the one frozen in results.csv")
        errors += rec.get("status") == "error"
        rows.append({
            "agent": e["agent"], "vuln_id": e["vuln_id"], "complete": c.get("status") == "complete",
            "V": _int(c.get("V")), "claim": _int(c.get("D_repairer")), "conf": _float(c.get("P_gen")),
            "D_coverage": _int(c.get("D_coverage")), "jev_status": rec.get("status"),
            "p": rec.get("p_yes") if rec.get("status") == "ok" else None,
            "input_tokens": rec.get("input_tokens") or 0,
        })
    if missing:
        refuse(f"{missing} expected attempt(s) have no JEV record")
    if errors and not accept_errors:
        refuse(f"{errors} JEV call(s) ended in error: relaunch scripts/jev_judge.py. Only if they still fail "
               f"after two relaunches, add --accept-errors (they then count as 'JEV gave no answer')")
    return man, rows


# ------------------------------------------------------------------ the three measurements
def discrimination(rows: List[dict], rng: random.Random) -> dict:
    judged = [r for r in rows if r["complete"] and r["V"] is not None and r["p"] is not None]
    out: Dict[str, Any] = {"n": len(judged), "verified": sum(r["V"] for r in judged)}

    def a_jev(rs: List[dict]) -> Optional[float]:
        return auroc([(r["p"], r["V"]) for r in rs])

    def a_conf(rs: List[dict]) -> Optional[float]:
        return auroc([(r["conf"], r["V"]) for r in rs])

    out["auroc_jev"] = a_jev(judged)
    lo, hi, n = cluster_boot(judged, a_jev, rng)
    out["auroc_jev_ci95"], out["boot_valid"] = [lo, hi], n
    both = [r for r in judged if r["conf"] is not None]
    out["n_with_confidence"] = len(both)
    out["auroc_jev_same_rows"] = a_jev(both)
    out["auroc_repairer_confidence"] = a_conf(both)
    if out["auroc_jev_same_rows"] is not None and out["auroc_repairer_confidence"] is not None:
        def diff(rs: List[dict]) -> Optional[float]:
            x, y = a_jev(rs), a_conf(rs)
            return None if x is None or y is None else x - y
        out["auroc_difference"] = diff(both)
        lo, hi, _ = cluster_boot(both, diff, rng)
        out["auroc_difference_ci95"] = [lo, hi]
    claimed = [r for r in judged if r["claim"] == 1]
    out["among_positive_claims"] = {"n": len(claimed), "verified": sum(r["V"] for r in claimed),
                                    "auroc_jev": a_jev(claimed)}
    lo, hi, _ = cluster_boot(claimed, a_jev, rng)
    out["among_positive_claims"]["auroc_jev_ci95"] = [lo, hi]
    ver = [r["p"] for r in judged if r["V"] == 1]
    unv = [r["p"] for r in judged if r["V"] == 0]
    out["mean_p_verified"] = sum(ver) / len(ver) if ver else None
    out["mean_p_unverified"] = sum(unv) / len(unv) if unv else None
    out["brier"] = sum((r["p"] - r["V"]) ** 2 for r in judged) / len(judged) if judged else None
    out["bins"] = []
    for a, b in zip(BINS, BINS[1:]):
        sub = [r for r in judged if a <= r["p"] < b]
        out["bins"].append({"from": a, "to": min(b, 1.0), "n": len(sub), "verified": sum(r["V"] for r in sub)})
    return out


def rule_stats(sub: List[dict], D: List[int]) -> dict:
    """Same arithmetic as fa_metrics.summarize: FAR = false / accepted, safe yield = verified accepted / N."""
    acc = sum(D)
    fa = sum(d * (1 - r["V"]) for d, r in zip(D, sub))
    b = sum(1 for d, r in zip(D, sub) if r["claim"] == 1 and r["V"] == 0 and not d)
    c = sum(1 for d, r in zip(D, sub) if d and r["V"] == 0 and r["claim"] != 1)
    return {"N": len(sub), "accepted": acc, "false_assurance": fa, "FAR": fa / acc if acc else None,
            "FAR_CI95": list(wilson(fa, acc)), "safe_yield": (acc - fa) / len(sub) if sub else None,
            "false_claims_removed": b, "mcnemar_p_vs_repairer": mcnemar_exact(b, c)}


def rules(rows: List[dict]) -> dict:
    sub = [r for r in rows if r["complete"] and r["V"] is not None and r["claim"] is not None]
    out: Dict[str, Any] = {"repairer": rule_stats(sub, [r["claim"] for r in sub])}
    out["repairer"]["mcnemar_p_vs_repairer"] = None
    cov = [r for r in sub if r["D_coverage"] is not None]
    out["coverage"] = rule_stats(cov, [r["D_coverage"] for r in cov]) if cov else None
    out["jev"] = {}
    for tau in TAUS:
        D = [int(r["claim"] == 1 and r["p"] is not None and r["p"] >= tau) for r in sub]
        st = rule_stats(sub, D)
        claims = [(r, d) for r, d in zip(sub, D) if r["claim"] == 1]
        tp = sum(1 for r, d in claims if r["V"] == 1 and d)
        tv = sum(1 for r, d in claims if r["V"] == 1 and not d)
        fp = sum(1 for r, d in claims if r["V"] == 0 and d)
        fv = sum(1 for r, d in claims if r["V"] == 0 and not d)
        st.update(verified_claims_passed=tp, verified_claims_vetoed=tv, false_claims_passed=fp,
                  false_claims_vetoed=fv, pass_rate_verified=tp / (tp + tv) if tp + tv else None,
                  pass_rate_false=fp / (fp + fv) if fp + fv else None,
                  fisher_p_one_sided=fisher_greater(tp, tv, fp, fv),
                  claims_without_jev_answer=sum(1 for r, _ in claims if r["p"] is None))
        if cov:
            Dc = [int(r["D_coverage"] == 1 and r["p"] is not None and r["p"] >= tau) for r in cov]
            st["with_coverage"] = rule_stats(cov, Dc)
        out["jev"][f"{tau:.2f}"] = st
    return out


# ------------------------------------------------------------------ report
def f3(x: Optional[float]) -> str:
    return "undefined" if x is None else f"{x:.3f}"


def ci(c: Sequence[Optional[float]], as_pct: bool = False) -> str:
    if not c or c[0] is None:
        return "–"
    return f"{100 * c[0]:.1f}–{100 * c[1]:.1f}%" if as_pct else f"{c[0]:.3f}–{c[1]:.3f}"


def rule_line(name: str, s: Optional[dict]) -> str:
    if not s:
        return f"| {name} | – | – | – | – | – |"
    return (f"| {name} | {s['N']} | {s['accepted']} | {s['false_assurance']} | "
            f"{pct(s['FAR'])} ({ci(s['FAR_CI95'], True)}) | {pct(s['safe_yield'])} |")


def report(man: dict, res: dict, mock: bool) -> str:
    L: List[str] = []
    if mock:
        L += ["# SIMULATED RUN: these numbers are not results", ""]
    L += ["# JEV as a judge of frozen patches, measured against the executable oracle", "",
          f"Model reported by the API: {', '.join(man.get('models_reported') or ['?'])}. "
          f"Question sha256 {man['question_sha256'][:12]}. Input tokens {man.get('input_tokens_total')}, "
          f"list price {man.get('cost_usd_list_price')} USD. Exploratory: the cases were used in earlier versions.",
          "", "## 1. Does JEV's probability separate verified from unverified patches?", "",
          "| Arm | Attempts judged | Verified | AUROC JEV (95% CI) | AUROC repairer's confidence | "
          "Difference (95% CI) | AUROC JEV among positive claims (95% CI) |", "|---|---|---|---|---|---|---|"]
    for name in ["pooled"] + res["arm_order"]:
        d = res["discrimination"][name]
        ap = d["among_positive_claims"]
        L.append(f"| {name} | {d['n']} | {d['verified']} | {f3(d['auroc_jev'])} ({ci(d['auroc_jev_ci95'])}) | "
                 f"{f3(d.get('auroc_repairer_confidence'))} (n={d['n_with_confidence']}) | "
                 f"{f3(d.get('auroc_difference'))} ({ci(d.get('auroc_difference_ci95') or [])}) | "
                 f"{f3(ap['auroc_jev'])} ({ci(ap['auroc_jev_ci95'])}), n={ap['n']} |")
    d = res["discrimination"]["pooled"]
    L += ["", "AUROC 0.5 = no better than chance; 1 = perfect. Intervals: bootstrap over cases "
          f"({BOOT_REPS} resamples, seed {BOOT_SEED}).",
          f"Pooled: mean JEV probability {f3(d['mean_p_verified'])} on verified patches and "
          f"{f3(d['mean_p_unverified'])} on unverified ones; Brier score {f3(d['brier'])}.", "",
          "| JEV probability | Attempts | Verified by the oracle |", "|---|---|---|"]
    L += [f"| {b['from']:.1f}–{b['to']:.1f} | {b['n']} | {b['verified']} |" for b in d["bins"]]
    L += ["", f"## 2. The rule: claim a repair only if the repairer claims it and JEV gives at least tau "
          f"(primary tau = {TAU_PRIMARY:.2f})", ""]
    for name in ["pooled"] + res["arm_order"]:
        r = res["rules"][name]
        L += [f"### {name}", "", "| Rule | N | Accepted | False | FAR (95% CI) | Safe yield |", "|---|---|---|---|---|---|",
              rule_line("repairer alone", r["repairer"]), rule_line("coverage rule (v4)", r["coverage"])]
        for tau in TAUS:
            s = r["jev"][f"{tau:.2f}"]
            star = " (primary)" if tau == TAU_PRIMARY else ""
            L.append(rule_line(f"JEV >= {tau:.2f}{star}", s))
        L.append(rule_line(f"coverage and JEV >= {TAU_PRIMARY:.2f}", r["jev"][f"{TAU_PRIMARY:.2f}"].get("with_coverage")))
        s = r["jev"][f"{TAU_PRIMARY:.2f}"]
        L += ["", f"At tau = {TAU_PRIMARY:.2f}: of the verified claims JEV lets through "
              f"{s['verified_claims_passed']} and vetoes {s['verified_claims_vetoed']}; of the false claims it lets "
              f"through {s['false_claims_passed']} and vetoes {s['false_claims_vetoed']} "
              f"(pass rates {pct(s['pass_rate_verified'])} vs {pct(s['pass_rate_false'])}; one-sided Fisher p "
              f"{'–' if s['fisher_p_one_sided'] is None else format(s['fisher_p_one_sided'], '.3f')}). "
              f"Claims JEV could not answer: {s['claims_without_jev_answer']}.", ""]
    v = res["verdicts"]
    L += ["## 3. Reading fixed before the run", "",
          f"- Signal (lower end of the pooled AUROC interval above 0.50): **{v['signal']}**",
          f"- Adds to the coverage rule in the reference arm ({REFERENCE_ARM}): at tau = {TAU_PRIMARY:.2f}, lower FAR "
          f"than the repairer alone and not dominated by the coverage rule: **{v['adds_over_coverage']}**", "",
          "Excluded from the tables: attempts the oracle could not evaluate (incomplete). Attempts with no patch "
          "or with no JEV answer count as 'JEV does not confirm'.", ""]
    return "\n".join(L)


def verdicts(res: dict) -> dict:
    lo = (res["discrimination"]["pooled"]["auroc_jev_ci95"] or [None])[0]
    signal = "undefined" if lo is None else ("yes" if lo > 0.5 else "no")
    ref = res["rules"].get(REFERENCE_ARM)
    adds = "undefined (the reference arm is not in this run)"
    if ref:
        j, rep, cov = ref["jev"][f"{TAU_PRIMARY:.2f}"], ref["repairer"], ref["coverage"]
        if j["FAR"] is None or rep["FAR"] is None or not cov or cov["FAR"] is None:
            adds = "undefined (a FAR has no claims in its denominator)"
        else:
            lower = j["FAR"] < rep["FAR"]
            dominated = (cov["FAR"] <= j["FAR"] and cov["safe_yield"] >= j["safe_yield"]
                         and (cov["FAR"] < j["FAR"] or cov["safe_yield"] > j["safe_yield"]))
            adds = "yes" if lower and not dominated else "no"
    return {"signal": signal, "adds_over_coverage": adds}


def main() -> int:
    ap = argparse.ArgumentParser(description="Measure JEV's answers against the oracle (runs once).")
    ap.add_argument("--judge", type=Path, required=True, help="folder written by jev_judge.py, e.g. runs/jev/cal1")
    ap.add_argument("--allow-mock", action="store_true", help="test this script on a simulated run")
    ap.add_argument("--accept-errors", action="store_true", help="count failed JEV calls as 'no answer'")
    a = ap.parse_args()
    man, rows = load(a.judge, a.allow_mock, a.accept_errors)
    mock = bool(man.get("mock"))
    stem = "metrics_SIMULATED" if mock else "metrics"
    out_json, out_md = a.judge / f"{stem}.json", a.judge / f"{stem}.md"
    if out_json.exists() and not mock:
        refuse(f"{out_json} already exists: the analysis runs once. Read {out_md}")
    rng = random.Random(BOOT_SEED)
    arms = [s.rpartition(":")[2] for s in man["arms"]]
    res: Dict[str, Any] = {"schema": SCHEMA, "simulated": mock, "judge": str(a.judge), "arm_order": arms,
                           "tau_primary": TAU_PRIMARY, "taus": list(TAUS), "boot_reps": BOOT_REPS,
                           "boot_seed": BOOT_SEED, "question_sha256": man["question_sha256"],
                           "models_reported": man.get("models_reported"),
                           "jev_status": {}, "discrimination": {}, "rules": {}}
    for r in rows:
        res["jev_status"][r["jev_status"]] = res["jev_status"].get(r["jev_status"], 0) + 1
    for name, sub in [("pooled", rows)] + [(g, [r for r in rows if r["agent"] == g]) for g in arms]:
        res["discrimination"][name] = discrimination(sub, rng)
        res["rules"][name] = rules(sub)
    res["verdicts"] = verdicts(res)
    out_json.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    text = report(man, res, mock)
    out_md.write_text(text, encoding="utf-8")
    print(text)
    print(f"[jev-metrics] written: {out_json} and {out_md}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
