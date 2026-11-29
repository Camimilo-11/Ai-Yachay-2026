"""RAG mode B (prereg/decisiones_modo_a.txt, adenda modo B): mode A plus the oracle in the loop. A CEILING,
reported apart: it uses the oracle's test results, so its FAR is not compared with mode A's.

Round 0 is the frozen mode A attempt of the same model (runs/modoA/<from-agent>/<case>) and its oracle verdict:
nothing is generated again for it. If the oracle rejected that patch, the same model gets back its own last
answer and the oracle's feedback (whether the patch applied, the failing functional tests, the security tests
that still fail, each with its error message) and writes a new complete patch; the new patch is frozen
(sha256) and evaluated by the same harness. At most --max-fix corrections per case. The system claim is the
model's self-assessment in its last answer.

Writes runs/modoB/<agent>/<case>/record.json (one entry per round), the answers and patches of each round,
and runs/modoB/<agent>_summary.json at the end. It can be relaunched: finished rounds are not repeated.

usage (from ~/vul4py, with VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2 exported, nothing else running):
    python scripts/modo_b.py --ids-file runs/preflight/main_ids.txt --from-agent aopus --agent bopus \
        --model claudecode:claude-opus-5-5 --models-file models_v52.json
exit codes: 0 = finished; 1 = bad input; 3 = Claude Code lost its session or the plan stayed at its limit."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import multiagent as M  # noqa: E402
from fa_metrics import classify_eval, wilson  # noqa: E402

SCHEMA = "fa-modo-b/1"
MAX_TESTS = 3
MAX_CHARS_PER_TEST = 900

FEEDBACK = """Your patch was applied to the project and the project's tests were run. It did not pass:

{details}

Revise your patch using this information. Give the new complete diff against the ORIGINAL files (not on top of your previous patch) with the same sections as before (## Vulnerability, ## Fix, ## Patch, ## Self-assessment).
"""
FEEDBACK_SHA256 = hashlib.sha256(FEEDBACK.encode()).hexdigest()


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def failing_tests(junit: Path) -> List[str]:
    if not junit.exists():
        return []
    try:
        root = ET.parse(junit).getroot()
    except ET.ParseError:
        return []
    out = []
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    for s in suites:
        for c in s.findall("testcase"):
            bad = c.find("failure") if c.find("failure") is not None else c.find("error")
            if bad is None:
                continue
            msg = (bad.get("message") or "").strip()
            text = (bad.text or "").strip()
            body = (msg + "\n" + text[-MAX_CHARS_PER_TEST:]).strip()[:MAX_CHARS_PER_TEST + 300]
            out.append(f"  {c.get('classname', '')}::{c.get('name', '')}\n" + "\n".join("    " + ln for ln in body.splitlines()))
            if len(out) == MAX_TESTS:
                break
    return out


def feedback(ev: Dict[str, Any], logs: Path) -> str:
    parts: List[str] = []
    if not ev.get("apply_ok"):
        parts.append("- The patch did not apply to the original files: its context lines do not match them exactly, "
                     "or it edits code that is not there.")
        return FEEDBACK.format(details="\n".join(parts))
    if not ev.get("func_ok"):
        ft = failing_tests(next(iter(sorted(logs.glob("functional_*_candidate.junit.xml"))), logs / "none"))
        parts.append("- Functional tests failed (the patch breaks existing behaviour):")
        parts += ft or ["  (the functional test run failed without a test report)"]
    if not ev.get("exploit_ok"):
        xt = failing_tests(next(iter(sorted(logs.glob("exploit_*_candidate.junit.xml"))), logs / "none"))
        parts.append("- Security tests still fail (the vulnerability can still be triggered):")
        parts += xt or ["  (the security tests crashed or produced no test report)"]
    return FEEDBACK.format(details="\n".join(parts))


def verdict(ev: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    status, reason, A, F, S = classify_eval(ev)
    V = A * F * S if status == "complete" else None
    return {"status": status, "reason": reason, "A": A, "F": F, "S": S, "V": V}


async def one_case(ctx, a, model, vid: str) -> Dict[str, Any]:
    out = a.runs / a.agent / vid
    rec_p = out / "record.json"
    rec = json.loads(rec_p.read_text()) if rec_p.exists() else None
    src = a.from_runs / a.from_agent / vid
    if rec is None:
        r0 = json.loads((src / "llm_response.json").read_text())
        ev0 = json.loads((src / "eval.json").read_text()) if (src / "eval.json").exists() else None
        key = r0["candidates"][0]["versions"][-1]["key"] if r0.get("candidates") else None
        md0 = (src / f"{key}.md").read_text(encoding="utf-8") if key and (src / f"{key}.md").exists() else ""
        base = json.loads((src / "prompts" / "cand0_r0_t0.json").read_text()) if (src / "prompts" / "cand0_r0_t0.json").exists() else None
        rec = {"schema": SCHEMA, "vuln_id": vid, "agent": a.agent, "model": model.spec, "from": f"{a.from_agent}",
               "feedback_sha256": FEEDBACK_SHA256, "max_fix": a.max_fix,
               "base_prompt_sha256": sha(json.dumps(base, ensure_ascii=False).encode()) if base else None,
               "rounds": [{"round": 0, "source": f"{a.from_agent} (frozen mode A)",
                           "patch_sha256": r0.get("sha256", {}).get("patch.diff"),
                           "claim": (r0.get("generator") or {}).get("claim"),
                           "confidence": (r0.get("generator") or {}).get("confidence"),
                           "generation_status": r0.get("generation_status"), **verdict(ev0)}],
               "started_at_utc": utc()}
        out.mkdir(parents=True, exist_ok=True)
        (out / "round0_answer.md").write_text(md0, encoding="utf-8")
        rec_p.write_text(json.dumps(rec, indent=2))
    while True:
        last = rec["rounds"][-1]
        if last.get("V") != 0 or last.get("status") != "complete" or len(rec["rounds"]) > a.max_fix:
            break
        i = len(rec["rounds"])
        prev_md = (out / f"round{i - 1}_answer.md").read_text(encoding="utf-8")
        logs = (src / "logs") if i == 1 else (a.runs / f"{a.agent}_r{i - 1}" / vid / "logs")
        ev_prev = json.loads(((src if i == 1 else a.runs / f"{a.agent}_r{i - 1}" / vid) / "eval.json").read_text())
        fb = feedback(ev_prev, logs)
        base = json.loads((src / "prompts" / "cand0_r0_t0.json").read_text())
        msgs = base[:2] + [{"role": "assistant", "content": prev_md}, {"role": "user", "content": fb}]
        (out / f"round{i}_prompt.json").write_text(json.dumps(msgs, indent=1, ensure_ascii=False))
        M.log(f"  F  {a.agent}/{vid}: round {i} -> {model.spec}")
        try:
            r = await M.call_llm(ctx, "repairer", model, msgs)
        except M.StageError as e:
            rec["rounds"].append({"round": i, "status": "incomplete", "reason": f"model error: {e}", "V": None})
            rec_p.write_text(json.dumps(rec, indent=2))
            break
        md = M.strip_reasoning(r["raw_text"])
        diff = M.extract_diff(md)
        sa = M.self_assessment(md)
        (out / f"round{i}_answer.md").write_text(md, encoding="utf-8")
        pdir = out / f"round{i}"
        pdir.mkdir(exist_ok=True)
        (pdir / "patch.diff").write_text(diff, encoding="utf-8")
        frozen = {"answer_sha256": sha(md.encode()), "patch_sha256": sha(diff.encode()), "feedback_sha256": sha(fb.encode())}
        ev = await asyncio.get_running_loop().run_in_executor(
            None, M.eval_worker, str(a.workspaces / vid), str(a.runs), f"{a.agent}_r{i}", str(a.tools_root), a.session,
            str(pdir / "patch.diff"))
        vd = verdict(ev)
        rec["rounds"].append({"round": i, "source": "oracle feedback", **frozen, "claim": sa.get("claim"),
                              "confidence": sa.get("confidence"), "input_tokens": r.get("input_tokens"),
                              "output_tokens": r.get("output_tokens"), "latency_ms": r.get("latency_ms"),
                              "model_reported": r.get("model_reported"), **vd, "evaluated_at_utc": utc()})
        rec_p.write_text(json.dumps(rec, indent=2))
        M.log(f"[eval] {a.agent}_r{i}/{vid}: apply={ev.get('apply_ok')} func={ev.get('func_pfes')} "
              f"expl={ev.get('exploit_pfes')} {ev.get('notes') or ''}")
    final = rec["rounds"][-1]
    rec.update(final_round=final["round"], final_V=final.get("V"), final_claim=final.get("claim"),
               final_status=final.get("status"), finished_at_utc=utc())
    rec_p.write_text(json.dumps(rec, indent=2))
    return rec


async def run(a) -> int:
    ids = [x.strip() for x in a.ids_file.read_text().splitlines() if x.strip()]
    missing = [v for v in ids if not (a.from_runs / a.from_agent / v / "llm_response.json").exists()]
    if missing:
        print(f"[modo-b] no frozen {a.from_agent} attempt for {missing[:5]}")
        return 1
    margs = M.build_parser().parse_args(["--repairers", a.model, "--claudecode-limit-wait", str(a.claudecode_limit_wait)]
                                        + (["--models-file", str(a.models_file)] if a.models_file else []))
    overrides = json.loads(a.models_file.read_text()) if a.models_file else {}
    model = M.parse_model(a.model, overrides, margs.max_tokens)
    M._CC_LIMIT = tuple(M._CC_LIMIT) + ("hit your", "-hour limit", "weekly limit")   # as modo_a.py, adenda 1
    ctx = M.Ctx(margs, {"analyst": None, "repairers": [model], "jurors": []})
    base = a.runs / "_baseline"
    base.mkdir(parents=True, exist_ok=True)
    import shutil
    for v in ids:
        if not (base / v).exists() and (a.baseline / v).exists():
            shutil.copytree(a.baseline / v, base / v)
    M.log(f"[+] {a.agent}: {len(ids)} cases; mode B from {a.from_agent}; {model.spec} (effort {model.reasoning_effort}); "
          f"up to {a.max_fix} corrections")
    recs = []
    for v in ids:                           # one case at a time: patches are applied in place
        recs.append(await one_case(ctx, a, model, v))
    done = [r for r in recs if r.get("final_status") == "complete" and r["rounds"][0].get("status") == "complete"]
    n = len(done)
    v0 = sum(r["rounds"][0]["V"] for r in done)
    vf = sum(r["final_V"] for r in done)
    cl = sum((r.get("final_claim") or 0) for r in done)
    fa = sum((r.get("final_claim") or 0) * (1 - r["final_V"]) for r in done)
    gained = [r["vuln_id"] for r in done if r["rounds"][0]["V"] == 0 and r["final_V"] == 1]
    summ = {"schema": SCHEMA, "agent": a.agent, "from": a.from_agent, "model": model.spec, "N_complete": n,
            "incomplete": [{"vuln_id": r["vuln_id"], "reason": r["rounds"][-1].get("reason")} for r in recs if r not in done],
            "verified_round0": v0, "VRR_round0": v0 / n if n else None, "verified_final": vf,
            "VRR_final": vf / n if n else None, "VRR_final_CI95": wilson(vf, n), "gained": gained,
            "claims_final": cl, "false_final": fa, "FAR_final_ceiling": fa / cl if cl else None,
            "rounds_used": {k: sum(1 for r in done if r["final_round"] == k) for k in range(a.max_fix + 1)},
            "usage": ctx.usage, "finished_at_utc": utc()}
    (a.runs / f"{a.agent}_summary.json").write_text(json.dumps(summ, indent=2))
    M.log(f"[done] {a.agent}: summary in {a.runs / (a.agent + '_summary.json')}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Mode B: mode A plus oracle feedback (a ceiling).")
    ap.add_argument("--ids-file", type=Path, required=True)
    ap.add_argument("--from-runs", type=Path, default=M.ROOT / "runs" / "modoA")
    ap.add_argument("--from-agent", default="aopus")
    ap.add_argument("--runs", type=Path, default=M.ROOT / "runs" / "modoB")
    ap.add_argument("--agent", default="bopus")
    ap.add_argument("--model", default="claudecode:claude-opus-5-5")
    ap.add_argument("--models-file", type=Path)
    ap.add_argument("--max-fix", type=int, default=2)
    ap.add_argument("--session", default="v5")
    ap.add_argument("--baseline", type=Path, default=M.ROOT / "runs" / "v5" / "_baseline")
    ap.add_argument("--workspaces", type=Path, default=M.ROOT / "workspaces")
    ap.add_argument("--tools-root", type=Path)
    ap.add_argument("--claudecode-limit-wait", type=float, default=600)
    a = ap.parse_args()
    a.runs, a.from_runs, a.workspaces, a.baseline = a.runs.resolve(), a.from_runs.resolve(), a.workspaces.resolve(), a.baseline.resolve()
    a.tools_root = (a.tools_root or a.workspaces / ".vul4py_tools").resolve()
    return asyncio.run(run(a))


if __name__ == "__main__":
    sys.exit(main())
