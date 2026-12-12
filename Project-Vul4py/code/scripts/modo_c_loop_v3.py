"""Mode C v3 loop (prereg/decisiones_modo_c_v3.txt). EXPLORATORY: designed from the ten-case review in
experiments/v9_casos_modo_c, on cases already used.

Same judge, feedback text, model and prompts as modo_c_loop.py (imported, not modified). Two changes only:

1. Robust patch application. Every patch the model writes (and the frozen mode A patch of round 0 when it did not
   apply) goes through patch_fix.normalize() before it is frozen and evaluated: hunk counts and line numbers are
   ignored, the old lines are located in the real file (exact, then whitespace-insensitive, then a very similar
   window that contains every removed line), and a clean diff that keeps the file's line endings is written. The
   model's raw diff is kept next to it (patch_raw.diff). The evaluation harness and the oracle are unchanged.
2. Best patch, not last patch. If no round passes the loop's judge, the system delivers (without a claim) the patch
   that applied and passed the project's functional tests with the fewest failing generated tests, earliest round
   on ties; only if none did, the last one. A round that passes the judge is delivered with a claim, as before.

usage (from ~/vul4py, VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2, nothing else running):
    python scripts/modo_c_loop_v3.py --ids-file runs/preflight/confirm65_ids.txt --pocs runs/modoC_pocs65 \
        --runs runs/modoC3 --agent copus3 --model claudecode:claude-opus-5-5 --models-file models_v52.json"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modo_c_loop as L  # noqa: E402
import patch_fix  # noqa: E402

L.SCHEMA = "fa-modo-c-loop/3"
M, B, sha, utc = L.M, L.B, L.sha, L.utc


def _vuln(a, vid: str) -> Path:
    return (a.workspaces / vid / "vulnerable").resolve()


def normalize_into(a, vid: str, raw: str, pdir: Path) -> Dict[str, Any]:
    """Write pdir/patch_raw.diff and pdir/patch.diff (normalized when possible). Returns the report."""
    import postinstall
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "patch_raw.diff").write_text(raw, encoding="utf-8", errors="surrogateescape")
    vuln = _vuln(a, vid)
    postinstall.restore(vuln)
    try:
        fixed, rep = patch_fix.normalize(vuln, raw) if raw.strip() else (None, {"ok": False, "files": []})
    except Exception as e:  # never let the repair step lose the model's patch
        fixed, rep = None, {"ok": False, "error": repr(e)}
    (pdir / "patch.diff").write_text(fixed if fixed is not None else raw, encoding="utf-8", errors="surrogateescape",
                                     newline="")
    rep["used"] = "normalized" if fixed is not None else "raw"
    (pdir / "normalize.json").write_text(json.dumps(rep, indent=2))
    return rep


async def evaluate(a, vid: str, pdir: Path, label: str, tag: str, repro) -> Dict[str, Any]:
    loop = asyncio.get_running_loop()
    ev = await loop.run_in_executor(None, M.eval_worker, str(a.workspaces / vid), str(a.runs), label,
                                    str(a.workspaces / ".vul4py_tools"), a.session, str(pdir / "patch.diff"))
    g = await loop.run_in_executor(None, L.gen_tests_on_patch, a, vid, pdir / "patch.diff", tag) if repro else {}
    return {**B.verdict(ev), "generated": g, **L.judge(ev, g, repro), "eval_dir": str(a.runs / label / vid),
            "gen_junit": str(a.runs / a.agent / vid / "logs" / f"poc_{tag}.junit.xml"), "evaluated_at_utc": utc()}


def choose(rounds) -> Dict[str, Any]:
    done = [r for r in rounds if r.get("status") == "complete"]
    passing = [r for r in done if r.get("evidence_pass")]
    if passing:
        return passing[-1]
    good = [r for r in done if r.get("applied") and r.get("functional_ok")]
    if good:
        return min(good, key=lambda r: (len(r.get("generated_failing") or []), rounds.index(r)))
    return rounds[-1]


async def one_case(ctx, a, model, vid: str) -> Dict[str, Any]:
    out = a.runs / a.agent / vid
    rec_p = out / "record.json"
    rec = json.loads(rec_p.read_text()) if rec_p.exists() else None
    src = a.from_runs / a.from_agent / vid
    repro = L.reproducing(a.pocs, vid)
    if rec is None:
        out.mkdir(parents=True, exist_ok=True)
        r0 = json.loads((src / "llm_response.json").read_text())
        ev0 = json.loads((src / "eval.json").read_text()) if (src / "eval.json").exists() else {}
        key = r0["candidates"][0]["versions"][-1]["key"] if r0.get("candidates") else None
        md0 = (src / f"{key}.md").read_text(encoding="utf-8") if key else ""
        (out / "round0_answer.md").write_text(md0, encoding="utf-8")
        g0 = L.gen_tests_on_patch(a, vid, src / "patch.diff", "round0") if repro else {}
        rec = {"schema": L.SCHEMA, "vuln_id": vid, "agent": a.agent, "model": model.spec, "from": a.from_agent,
               "reproducing_generated_tests": repro, "max_fix": a.max_fix, "feedback_sha256": L.FEEDBACK_SHA256,
               "rounds": [{"round": 0, "kind": f"{a.from_agent} (frozen mode A)", "answer_md": "round0_answer.md",
                           "self_claim": (r0.get("generator") or {}).get("claim"), **B.verdict(ev0), "generated": g0,
                           **L.judge(ev0, g0, repro), "eval_dir": str(src),
                           "gen_junit": str(out / "logs" / "poc_round0.junit.xml")}],
               "started_at_utc": utc()}
        if not ev0.get("apply_ok") and (src / "patch.diff").exists():
            pdir = out / "round0n"
            rep = normalize_into(a, vid, (src / "patch.diff").read_text(encoding="utf-8", errors="surrogateescape"), pdir)
            if rep["used"] == "normalized":
                e = await evaluate(a, vid, pdir, f"{a.agent}_r0n", "round0n", repro)
                rec["rounds"].append({"round": 0, "kind": "mode A patch, normalized", "answer_md": "round0_answer.md",
                                      "self_claim": rec["rounds"][0]["self_claim"], "normalize": rep, **e})
                M.log(f"[eval] {a.agent}_r0n/{vid}: normalized mode A patch, applied {e['applied']}, "
                      f"judge {'PASS' if e['evidence_pass'] else 'fail'}")
        rec_p.write_text(json.dumps(rec, indent=2))
    while True:
        last = rec["rounds"][-1]
        n_fix = sum(1 for r in rec["rounds"] if r["round"] > 0)
        if not repro or last.get("evidence_pass") or n_fix >= a.max_fix or last.get("status") != "complete":
            break
        i = n_fix + 1
        prev_md = (out / last["answer_md"]).read_text(encoding="utf-8")
        ev_prev = json.loads((Path(last["eval_dir"]) / "eval.json").read_text())
        fb = L.feedback(ev_prev, Path(last["gen_junit"]), last["generated_failing"], Path(last["eval_dir"]) / "logs")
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
        rep = normalize_into(a, vid, diff, pdir)
        e = await evaluate(a, vid, pdir, f"{a.agent}_r{i}", f"round{i}", repro)
        rec["rounds"].append({"round": i, "kind": "correction", "answer_md": f"round{i}_answer.md",
                              "answer_sha256": sha(md.encode()), "patch_sha256": sha((pdir / "patch.diff").read_bytes()),
                              "feedback_sha256": sha(fb.encode()), "self_claim": sa.get("claim"), "normalize": rep,
                              "input_tokens": r.get("input_tokens"), "output_tokens": r.get("output_tokens"), **e})
        rec_p.write_text(json.dumps(rec, indent=2))
        j = rec["rounds"][-1]
        M.log(f"[eval] {a.agent}_r{i}/{vid}: patch {rep['used']}, applied {j['applied']}, loop judge "
              f"{'PASS' if j['evidence_pass'] else 'fail'} (generated failing {len(j['generated_failing'])}/{len(repro)}, "
              f"functional {j['functional_ok']})")
    ch = choose(rec["rounds"])
    idx = rec["rounds"].index(ch)
    rec.update(delivered_index=idx, delivered_round=ch["round"], delivered_kind=ch.get("kind"),
               final_round=ch["round"], final_V=ch.get("V"), final_status=ch.get("status"),
               system_claim=int(bool(ch.get("evidence_pass"))), last_V=rec["rounds"][-1].get("V"),
               finished_at_utc=utc())
    rec_p.write_text(json.dumps(rec, indent=2))
    return rec


L.one_case = one_case

if __name__ == "__main__":
    sys.exit(L.main())
