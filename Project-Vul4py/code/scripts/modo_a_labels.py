"""RAG mode A, step 1 (prereg/decisiones_modo_a.txt): the analyst writes one repair brief per case and the
brief is frozen (sha256) before any repairer sees it. Every repairer of mode A gets the same brief.

For each case it builds exactly the code context and hint the pipeline gives the repairer (same functions
of multiagent.py), adds the retrieval section frozen in v5.1 (runs/v51/c0mr51/<case>/rag_section.md,
checked against the sha256 recorded there), calls the analyst once, checks its quotes against the files
(same check as the pipeline) and writes:
    <out>/<case>/brief.md         the analyst's answer, as returned
    <out>/<case>/brief.json       model, tokens, latency, grounding, prompt and section hashes, leak audit
    <out>/labels_manifest.json    the sha256 of every brief (written when all cases have one)
It can be relaunched: cases with a brief are not called again. Nothing here evaluates a patch.

usage (from ~/vul4py, or the test root):
    python scripts/modo_a_labels.py --ids-file runs/preflight/v5_ids.txt --out runs/modoA_labels \
        --analyst claudecode:claude-opus-5-5 --models-file models.json
exit codes: 0 = every case has a brief; 1 = bad input, nothing was called; 2 = some calls failed
(relaunch); 3 = Claude Code lost its session or the plan stayed at its limit (multiagent's own code)."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import multiagent as M  # noqa: E402
import modo_a_prompts as A  # noqa: E402

SCHEMA = "fa-modo-a-brief/1"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]{5,}")
STRLIT = re.compile(r"""(["'])((?:(?!\1).){15,}?)\1""")


def _stdlib_names() -> set:
    import builtins
    import importlib
    out = set(dir(builtins))
    for mod in ("os", "os.path", "stat", "re", "typing", "collections", "functools", "itertools", "pathlib", "json",
                "hashlib", "hmac", "secrets", "urllib.parse", "html", "shlex", "subprocess", "tempfile", "io",
                "logging", "warnings", "string", "ipaddress", "socket", "ssl", "base64", "zipfile", "tarfile",
                "xml.etree.ElementTree", "pickle", "ast", "inspect", "dataclasses", "enum", "datetime"):
        try:
            out |= set(dir(importlib.import_module(mod)))
        except Exception:  # noqa: BLE001
            pass
    return out


def fix_only(case_dir: Path) -> Dict[str, List[str]]:
    """What only the official fix contains (for the leak audit; never shown to anyone): its added code
    lines, the identifiers and the string literals of those lines that do not occur anywhere in the
    vulnerable version of the files it changed."""
    import eval_harness
    import rag_repair as R
    try:
        vref, fref = eval_harness.checkout_refs(case_dir)
        rels = eval_harness.code_files_changed(case_dir)
    except Exception:  # noqa: BLE001
        return {"lines": [], "identifiers": [], "strings": []}
    vuln_text, added = "", []
    for rel in rels:
        p = case_dir / "vulnerable" / rel
        if p.is_file():
            vuln_text += p.read_text(encoding="utf-8", errors="replace") + "\n"
        d = R._git(case_dir / "fixed", "diff", "--no-renames", "--no-color", "-U0", vref, fref, "--", rel)
        added += [ln[1:] for ln in d.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    vuln_lines = {x.strip() for x in vuln_text.splitlines()}
    lines = sorted({ln.strip() for ln in added if len(ln.strip()) >= 20 and ln.strip() not in vuln_lines})
    vuln_idents = set(IDENT.findall(vuln_text))
    code_only = [STRLIT.sub("", ln.split("#", 1)[0]) for ln in added]      # no comments, no string literals
    names = {t for ln in code_only for t in IDENT.findall(ln)
             if ("_" in t.strip("_") or any(c.isupper() for c in t[1:])) and not (t.startswith("__") and t.endswith("__"))}
    idents = sorted(names - vuln_idents - _stdlib_names())
    strings = sorted({m.group(2) for ln in added for m in STRLIT.finditer(ln)} - {m.group(2) for m in STRLIT.finditer(vuln_text)})
    return {"lines": lines, "identifiers": idents, "strings": strings}


def leak_audit(md: str, case_dir: Path) -> Dict[str, Any]:
    fo = fix_only(case_dir)
    lines = [x for x in fo["lines"] if x in md]
    idents = [x for x in fo["identifiers"] if re.search(r"(?<![A-Za-z0-9_])" + re.escape(x) + r"(?![A-Za-z0-9_])", md)]
    strings = [x for x in fo["strings"] if x in md]
    return {"fix_only_lines": len(fo["lines"]), "fix_only_identifiers": len(fo["identifiers"]),
            "fix_only_strings": len(fo["strings"]), "lines_in_brief": lines[:10], "identifiers_in_brief": idents[:20],
            "strings_in_brief": strings[:10], "names_fix_only": bool(lines or idents or strings)}


def build_inputs(a, vid: str, budget_models: List[Any]) -> Dict[str, Any]:
    case_dir = a.workspaces / vid
    meta = M.load_meta(case_dir)
    rels = M.context_files(case_dir, meta, True)
    hint = M.P.localization_hint(case_dir, meta, rels)
    budget = int(min(m.context for m in budget_models) * a.code_share) - 4000
    files, excerpts, mode = M.fit_context(case_dir, rels, budget, M.hint_ranges_of(hint))
    code = M.render(files, excerpts)
    # the hint and the retrieval section are the ones every earlier arm saw
    ref_rec = json.loads((a.rag_from / vid / "llm_response.json").read_text(encoding="utf-8"))
    if ref_rec.get("hint_text") != hint:
        raise RuntimeError(f"{vid}: the hint built here differs from the one frozen in {a.rag_from}")
    sec_p = a.rag_from / vid / "rag_section.md"
    section = sec_p.read_text(encoding="utf-8") if sec_p.exists() else ""
    want = (ref_rec.get("rag") or {}).get("section_sha256")
    if want and sha(section.encode()) != want:
        raise RuntimeError(f"{vid}: rag_section.md does not match the sha256 frozen in v5.1")
    reference = A.REFERENCE_WRAP.format(rag=section) if section.strip() else A.NO_REFERENCE
    return {"case_dir": case_dir, "files": files, "hint": hint, "code": code, "context_mode": mode,
            "rels": rels, "section": section, "reference": reference,
            "rag_leak_flag": (ref_rec.get("rag") or {}).get("leak_flag"),
            "rag_cwe": (ref_rec.get("rag") or {}).get("case_cwe")}


async def one(ctx, a, analyst, vid: str, budget_models, sem) -> str:
    out_dir = a.out / vid
    bj = out_dir / "brief.json"
    if bj.exists() and json.loads(bj.read_text())["status"] == "ok":
        j = json.loads(bj.read_text())
        md = (out_dir / "brief.md").read_text(encoding="utf-8")
        if sha(md.encode()) != j["brief_sha256"]:
            raise RuntimeError(f"{vid}: brief.md no longer matches its frozen sha256")
        j["leak_audit"] = leak_audit(md, a.workspaces / vid)
        bj.write_text(json.dumps(j, indent=2) + "\n", encoding="utf-8")
        return "kept"
    inp = build_inputs(a, vid, budget_models)
    hint_block = M.HINT_BLOCK.format(hint=inp["hint"]) if inp["hint"] else ""
    messages = [{"role": "system", "content": A.ANALYST_SYSTEM_A},
                {"role": "user", "content": A.ANALYST_USER_A.format(hint_block=hint_block,
                                                                    reference_block=inp["reference"],
                                                                    code=inp["code"])}]
    rec: Dict[str, Any] = {"stages": {}, "vuln_id": vid}
    async with sem:
        t0 = time.monotonic()
        md = await M._ask(ctx, rec, "analyst", "analyst", analyst, messages, out_dir)
    st = rec["stages"].get("analyst", {})
    info: Dict[str, Any] = {
        "schema": SCHEMA, "vuln_id": vid, "analyst": analyst.spec, "reasoning_effort": analyst.reasoning_effort,
        "texts_sha256": A.texts_sha256(), "prompt_sha256": sha(json.dumps(messages, ensure_ascii=False).encode()),
        "hint_sha256": sha(inp["hint"].encode()), "rag_section_sha256": sha(inp["section"].encode()),
        "rag_cwe": inp["rag_cwe"], "rag_leak_flag_v51": inp["rag_leak_flag"], "context_mode": inp["context_mode"],
        "context_files": inp["rels"], "stage": st, "wall_s": round(time.monotonic() - t0, 1), "recorded_at_utc": utc()}
    if md is None or not md.strip():
        info["status"] = "error"
        (out_dir / "brief.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
        return "error"
    (out_dir / "brief.md").write_text(md, encoding="utf-8")
    gr = M._grounding(md, inp["files"])
    info.update(status="ok", brief_sha256=sha(md.encode()), brief_chars=len(md),
                grounding={k: v for k, v in gr.items() if k not in ("grounded_items", "rejected_items")},
                leak_audit=leak_audit(md, inp["case_dir"]), has_patch_block="```diff" in md)
    (out_dir / "brief.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    return "ok"


async def run(a) -> int:
    ids = [x.strip() for x in a.ids_file.read_text(encoding="utf-8").splitlines() if x.strip()]
    margs = M.build_parser().parse_args(["--analyst", a.analyst, "--repairers", a.analyst,
                                         "--claudecode-limit-wait", str(a.claudecode_limit_wait),
                                         "--claudecode-concurrency", str(a.concurrency),
                                         "--per-model-concurrency", str(a.concurrency)]
                                        + (["--models-file", str(a.models_file)] if a.models_file else []))
    overrides = json.loads(a.models_file.read_text()) if a.models_file else {}
    analyst = M.parse_model(a.analyst, overrides, margs.max_tokens)
    budget_models = [analyst] + [M.parse_model(s, overrides, margs.max_tokens) for s in a.budget_with.split(",") if s]
    problems = []
    for vid in ids:                                  # every input is checked before the first call
        try:
            build_inputs(a, vid, budget_models)
        except Exception as e:  # noqa: BLE001
            problems.append(f"{vid}: {e}")
    if problems:
        for p in problems[:20]:
            print("[modo-a] [!] " + p)
        print(f"[modo-a] {len(problems)} problem(s): nothing was called")
        return 1
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = M.Ctx(margs, {"analyst": analyst, "repairers": [], "jurors": []})
    sem = asyncio.Semaphore(a.concurrency)
    print(f"[modo-a] {len(ids)} cases, analyst {analyst.spec} (effort {analyst.reasoning_effort}), out {a.out}", flush=True)
    res = await asyncio.gather(*[one(ctx, a, analyst, v, budget_models, sem) for v in ids])
    tally: Dict[str, int] = {}
    for r in res:
        tally[r] = tally.get(r, 0) + 1
    print("[modo-a] " + ", ".join(f"{k} {v}" for k, v in sorted(tally.items())), flush=True)
    briefs = {}
    for vid in ids:
        p = a.out / vid / "brief.json"
        if p.exists():
            j = json.loads(p.read_text())
            if j["status"] == "ok":
                briefs[vid] = j
    if len(briefs) < len(ids):
        print(f"[modo-a] [!] {len(ids) - len(briefs)} case(s) without a brief: relaunch the same command")
        return 2
    man = {"schema": SCHEMA, "analyst": analyst.spec, "reasoning_effort": analyst.reasoning_effort,
           "texts_sha256": A.texts_sha256(), "ids_sha256": sha(a.ids_file.read_bytes()), "n": len(briefs),
           "briefs": {v: b["brief_sha256"] for v, b in sorted(briefs.items())},
           "input_tokens": sum((b["stage"].get("input_tokens") or 0) for b in briefs.values()),
           "output_tokens": sum((b["stage"].get("output_tokens") or 0) for b in briefs.values()),
           "grounded": sum(b["grounding"]["grounded"] for b in briefs.values()),
           "rejected": sum(b["grounding"]["rejected"] for b in briefs.values()),
           "briefs_naming_fix_only_code": sorted(v for v, b in briefs.items() if b["leak_audit"]["names_fix_only"]),
           "briefs_with_diff_block": sum(1 for b in briefs.values() if b["has_patch_block"]),
           "frozen_at_utc": utc()}
    man["manifest_sha256"] = sha(json.dumps(man["briefs"], sort_keys=True).encode())
    (a.out / "labels_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    print(f"[modo-a] frozen: {len(briefs)} briefs, manifest {man['manifest_sha256'][:12]}; quotes kept "
          f"{man['grounded']}, rejected {man['rejected']}; briefs that name code only the official fix has "
          f"{len(man['briefs_naming_fix_only_code'])}; briefs with a diff block {man['briefs_with_diff_block']}", flush=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Mode A step 1: one frozen repair brief per case.")
    ap.add_argument("--ids-file", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--analyst", default="claudecode:claude-opus-5-5")
    ap.add_argument("--budget-with", default="claudecode:claude-sonnet-5-5,claudecode:claude-opus-5-5",
                    help="the repairers of mode A: the code context is sized as in their runs")
    ap.add_argument("--models-file", type=Path)
    ap.add_argument("--workspaces", type=Path, default=M.ROOT / "workspaces")
    ap.add_argument("--rag-from", type=Path, default=M.ROOT / "runs" / "v51" / "c0mr51",
                    help="frozen v5.1 arm whose rag_section.md (and hint) every case reuses")
    ap.add_argument("--code-share", type=float, default=0.40)
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--claudecode-limit-wait", type=float, default=600)
    a = ap.parse_args()
    a.workspaces, a.rag_from, a.out = a.workspaces.resolve(), a.rag_from.resolve(), a.out.resolve()
    return asyncio.run(run(a))


if __name__ == "__main__":
    sys.exit(main())
