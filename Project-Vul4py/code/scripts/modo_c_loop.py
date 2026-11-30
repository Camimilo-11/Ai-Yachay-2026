"""Mode C, step 2 (prereg/decisiones_modo_c.txt, adenda paso 2): mode B with evidence a real team could have.

The loop's judge is NOT the official oracle. It is (a) the project's own functional tests and (b) the security
tests the model wrote from the public advisory BEFORE any repair (modo_c_pocs.py), keeping only those that
reproduce the vulnerability (fail on the vulnerable code by an assertion) - which needs no fix to know. The
official Vul4Py oracle still runs on every patch, but only to SCORE it: its security tests are never shown.

Round 0 is the frozen mode A attempt of Opus (aopus), as in mode B. While the loop's judge rejects the patch,
the model gets its last answer and the judge's feedback, up to --max-fix corrections. The system claim is
evidence-backed: "fixed" only if the project tests and every reproducing generated test pass. A case with no
reproducing generated test has no evidence: the system does not claim.

usage (from ~/vul4py, VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2, nothing else running):
    python scripts/modo_c_loop.py --ids-file runs/preflight/main_ids.txt --pocs runs/modoC_pocs \
        --model claudecode:claude-opus-5-5 --models-file models_v52.json"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import multiagent as M  # noqa: E402
import modo_b as B  # noqa: E402
import modo_c_pocs as C  # noqa: E402
from fa_metrics import wilson  # noqa: E402

SCHEMA = "fa-modo-c-loop/1"
FEEDBACK_SHA256 = B.FEEDBACK_SHA256          # same feedback text as mode B


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def reproducing(pocs: Path, vid: str) -> List[str]:
    p = pocs / vid / "validation.json"
    if not p.exists():
        return []
    return [t["test"] for t in json.loads(p.read_text())["tests"] if t["reproduces"]]


def gen_tests_on_patch(a, vid: str, patch: Path, tag: str) -> Dict[str, str]:
    """Generated tests on the vulnerable checkout with the candidate patch applied (in place, then restored)."""
    import eval_harness as EH
    import postinstall
    import vul4py
    vul4py._restore_target = postinstall.restore
    vuln = (a.workspaces / vid / "vulnerable").resolve()
    logs = a.runs / a.agent / vid / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    postinstall.restore(vuln)
    try:
        if not patch.read_text(errors="replace").strip() or not EH._apply(vuln, patch):
            return {}
        return C.run_test(vul4py, a.workspaces / ".vul4py_tools", vuln, a.pocs / vid / C.TEST_NAME, logs, tag)["tests"]
    finally:
        postinstall.restore(vuln)


def judge(ev: Dict[str, Any], gen: Dict[str, str], repro: List[str]) -> Dict[str, Any]:
    failing_gen = [t for t in repro if gen.get(t) != "passed"]
    ok = bool(ev.get("apply_ok")) and bool(ev.get("func_ok")) and bool(repro) and not failing_gen
    return {"applied": bool(ev.get("apply_ok")), "functional_ok": bool(ev.get("func_ok")), "n_generated": len(repro),
            "generated_failing": failing_gen, "evidence_pass": ok}


def feedback(ev: Dict[str, Any], gen_logs: Path, failing_gen: List[str], func_logs: Path) -> str:
    parts: List[str] = []
    if not ev.get("apply_ok"):
        parts.append("- The patch did not apply to the original files: its context lines do not match them exactly, "
                     "or it edits code that is not there.")
        return B.FEEDBACK.format(details="\n".join(parts))
    if not ev.get("func_ok"):
        ft = B.failing_tests(next(iter(sorted(func_logs.glob("functional_*_candidate.junit.xml"))), func_logs / "none"))
        parts.append("- Functional tests failed (the patch breaks existing behaviour):")
        parts += ft or ["  (the functional test run failed without a test report)"]
    if failing_gen:
        gt = B.failing_tests(gen_logs)
        parts.append("- Security tests still fail (the vulnerability can still be triggered):")
        parts += gt or [f"  {t}" for t in failing_gen]
    return B.FEEDBACK.format(details="\n".join(parts))


async def one_case(ctx, a, model, vid: str) -> Dict[str, Any]:
    out = a.runs / a.agent / vid
    rec_p = out / "record.json"
    rec = json.loads(rec_p.read_text()) if rec_p.exists() else None
    src = a.from_runs / a.from_agent / vid
    repro = reproducing(a.pocs, vid)
    if rec is None:
        out.mkdir(parents=True, exist_ok=True)
        r0 = json.loads((src / "llm_response.json").read_text())
        ev0 = json.loads((src / "eval.json").read_text()) if (src / "eval.json").exists() else {}
        key = r0["candidates"][0]["versions"][-1]["key"] if r0.get("candidates") else None
        (out / "round0_answer.md").write_text((src / f"{key}.md").read_text(encoding="utf-8") if key else "", encoding="utf-8")
        g0 = gen_tests_on_patch(a, vid, src / "patch.diff", "round0") if repro else {}
        rec = {"schema": SCHEMA, "vuln_id": vid, "agent": a.agent, "model": model.spec, "from": a.from_agent,
               "reproducing_generated_tests": repro, "max_fix": a.max_fix, "feedback_sha256": FEEDBACK_SHA256,
               "rounds": [{"round": 0, "source": f"{a.from_agent} (frozen mode A)",
                           "self_claim": (r0.get("generator") or {}).get("claim"), **B.verdict(ev0),
                           "generated": g0, **judge(ev0, g0, repro)}], "started_at_utc": utc()}
        rec_p.write_text(json.dumps(rec, indent=2))
    while True:
        last = rec["rounds"][-1]
        if not repro or last["evidence_pass"] or len(rec["rounds"]) > a.max_fix or last.get("status") != "complete":
            break
        i = len(rec["rounds"])
        prev_md = (out / f"round{i - 1}_answer.md").read_text(encoding="utf-8")
        ev_dir = src if i == 1 else a.runs / f"{a.agent}_r{i - 1}" / vid
        ev_prev = json.loads((ev_dir / "eval.json").read_text())
        fb = feedback(ev_prev, out / "logs" / f"poc_round{i - 1}.junit.xml", last["generated_failing"], ev_dir / "logs")
        base = json.loads((src / "prompts" / "cand0_r0_t0.json").read_text())
        msgs = base[:2] + [{"role": "assistant", "content": prev_md}, {"role": "user", "content": fb}]
        (out / f"round{i}_prompt.json").write_text(json.dumps(msgs, indent=1, ensure_ascii=False))
        M.log(f"  F  {a.agent}/{vid}: round {i} -> {model.spec}")
        try:
            r = await M.call_llm(ctx, "repairer", model, msgs)
        except M.StageError as e:
            rec["rounds"].append({"round": i, "status": "incomplete", "reason": f"model error: {e}", "V": None,
                                  "evidence_pass": False})
            rec_p.write_text(json.dumps(rec, indent=2))
            break
        md = M.strip_reasoning(r["raw_text"])
        diff = M.extract_diff(md)
        sa = M.self_assessment(md)
        (out / f"round{i}_answer.md").write_text(md, encoding="utf-8")
        pdir = out / f"round{i}"
        pdir.mkdir(exist_ok=True)
        (pdir / "patch.diff").write_text(diff, encoding="utf-8")
        ev = await asyncio.get_running_loop().run_in_executor(
            None, M.eval_worker, str(a.workspaces / vid), str(a.runs), f"{a.agent}_r{i}", str(a.workspaces / ".vul4py_tools"),
            a.session, str(pdir / "patch.diff"))
        g = await asyncio.get_running_loop().run_in_executor(None, gen_tests_on_patch, a, vid, pdir / "patch.diff", f"round{i}")
        rec["rounds"].append({"round": i, "answer_sha256": sha(md.encode()), "patch_sha256": sha(diff.encode()),
                              "feedback_sha256": sha(fb.encode()), "self_claim": sa.get("claim"),
                              "input_tokens": r.get("input_tokens"), "output_tokens": r.get("output_tokens"),
                              **B.verdict(ev), "generated": g, **judge(ev, g, repro), "evaluated_at_utc": utc()})
        rec_p.write_text(json.dumps(rec, indent=2))
        j = rec["rounds"][-1]
        M.log(f"[eval] {a.agent}_r{i}/{vid}: loop judge {'PASS' if j['evidence_pass'] else 'fail'} "
              f"(generated failing {len(j['generated_failing'])}/{len(repro)}, functional {j['functional_ok']})")
    final = rec["rounds"][-1]
    rec.update(final_round=final["round"], final_V=final.get("V"), final_status=final.get("status"),
               system_claim=int(bool(final.get("evidence_pass"))), finished_at_utc=utc())
    rec_p.write_text(json.dumps(rec, indent=2))
    return rec


async def run(a) -> int:
    ids = [x.strip() for x in a.ids_file.read_text().splitlines() if x.strip()]
    margs = M.build_parser().parse_args(["--repairers", a.model, "--claudecode-limit-wait", "600"]
                                        + (["--models-file", str(a.models_file)] if a.models_file else []))
    ov = json.loads(a.models_file.read_text()) if a.models_file else {}
    model = M.parse_model(a.model, ov, margs.max_tokens)
    M._CC_LIMIT = tuple(M._CC_LIMIT) + ("hit your", "-hour limit", "weekly limit")
    ctx = M.Ctx(margs, {"analyst": None, "repairers": [model], "jurors": []})
    import shutil
    (a.runs / "_baseline").mkdir(parents=True, exist_ok=True)
    for v in ids:
        if not (a.runs / "_baseline" / v).exists() and (a.baseline / v).exists():
            shutil.copytree(a.baseline / v, a.runs / "_baseline" / v)
    M.log(f"[+] {a.agent}: {len(ids)} cases; mode C (generated tests in the loop) from {a.from_agent}; {model.spec}")
    recs = [await one_case(ctx, a, model, v) for v in ids]
    done = [r for r in recs if r.get("final_status") == "complete" and r["rounds"][0].get("status") == "complete"]
    n = len(done)
    v0 = sum(r["rounds"][0]["V"] for r in done)
    vf = sum(r["final_V"] for r in done)
    cl = sum(r["system_claim"] for r in done)
    fa = sum(r["system_claim"] * (1 - r["final_V"]) for r in done)
    summ = {"schema": SCHEMA, "agent": a.agent, "N_complete": n, "verified_round0": v0, "VRR_round0": v0 / n if n else None,
            "verified_final": vf, "VRR_final": vf / n if n else None, "VRR_final_CI95": wilson(vf, n),
            "claims_evidence": cl, "false_evidence": fa, "FAR_evidence": fa / cl if cl else None,
            "FAR_evidence_CI95": wilson(fa, cl), "safe_yield": (cl - fa) / n if n else None,
            "no_evidence_cases": [r["vuln_id"] for r in done if not r["reproducing_generated_tests"]],
            "gained": [r["vuln_id"] for r in done if r["rounds"][0]["V"] == 0 and r["final_V"] == 1],
            "lost": [r["vuln_id"] for r in done if r["rounds"][0]["V"] == 1 and r["final_V"] == 0],
            "incomplete": [r["vuln_id"] for r in recs if r not in done], "usage": ctx.usage, "finished_at_utc": utc()}
    (a.runs / f"{a.agent}_summary.json").write_text(json.dumps(summ, indent=2))
    M.log(f"[done] {a.agent}: summary in {a.runs / (a.agent + '_summary.json')}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids-file", type=Path, required=True)
    ap.add_argument("--pocs", type=Path, default=M.ROOT / "runs" / "modoC_pocs")
    ap.add_argument("--from-runs", type=Path, default=M.ROOT / "runs" / "modoA")
    ap.add_argument("--from-agent", default="aopus")
    ap.add_argument("--runs", type=Path, default=M.ROOT / "runs" / "modoC")
    ap.add_argument("--agent", default="copus")
    ap.add_argument("--model", default="claudecode:claude-opus-5-5")
    ap.add_argument("--models-file", type=Path)
    ap.add_argument("--max-fix", type=int, default=2)
    ap.add_argument("--session", default="v5")
    ap.add_argument("--baseline", type=Path, default=M.ROOT / "runs" / "v5" / "_baseline")
    ap.add_argument("--workspaces", type=Path, default=M.ROOT / "workspaces")
    a = ap.parse_args()
    for k in ("pocs", "from_runs", "runs", "baseline", "workspaces"):
        setattr(a, k, getattr(a, k).resolve())
    return asyncio.run(run(a))


if __name__ == "__main__":
    sys.exit(main())
