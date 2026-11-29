"""RAG mode A, step 2 (prereg/decisiones_modo_a.txt): the repairer gets the frozen repair brief of its case.

It runs scripts/multiagent.py unchanged (imported, not edited) with two substitutions:
  - the analyst stage does not call any model: it returns the brief frozen by scripts/modo_a_labels.py for
    that case, after checking its sha256 against labels_manifest.json and that it was written by the model
    given in --analyst. Its quotes are checked against the files as for any analyst (multiagent's code);
  - the block that carries the analysis to the repairer is the one of scripts/modo_a_prompts.py.
Everything else (repairer prompt, hint, code context, coverage check, oracle, records, metrics) is
multiagent.py as frozen in v5. No retrieval section reaches the repairer: only the brief.

usage (from ~/vul4py): the multiagent.py options plus --labels:
    python scripts/modo_a.py --labels runs/modoA_labels --preset c0 --analyst claudecode:claude-opus-5-5 \
        --ids-file runs/preflight/v5_ids.txt --runs runs/modoA --agent asonnet \
        --repairers claudecode:claude-sonnet-5-5 --coverage-check 1 --session v5 \
        --models-file models_v52.json --claudecode-limit-wait 600
Exit codes are those of multiagent.py; 1 also when the briefs do not match their manifest."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import multiagent as M  # noqa: E402
import modo_a_prompts as A  # noqa: E402

SCHEMA = "fa-modo-a/1"


def _take_labels(argv):
    if "--labels" not in argv:
        sys.exit("[modo-a] --labels <folder written by modo_a_labels.py> is required")
    i = argv.index("--labels")
    folder = Path(argv[i + 1]).resolve()
    return folder, argv[:i] + argv[i + 2:]


def _arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def load_briefs(folder: Path, analyst_spec: str):
    man_p = folder / "labels_manifest.json"
    if not man_p.is_file():
        sys.exit(f"[modo-a] {man_p} is missing: run scripts/modo_a_labels.py until it freezes every brief")
    man = json.loads(man_p.read_text(encoding="utf-8"))
    if man["analyst"] != analyst_spec:
        sys.exit(f"[modo-a] the briefs were written by {man['analyst']}, not by --analyst {analyst_spec}")
    if man["texts_sha256"] != A.texts_sha256():
        sys.exit("[modo-a] the briefs were written with other analyst texts than scripts/modo_a_prompts.py")
    if hashlib.sha256(json.dumps(man["briefs"], sort_keys=True).encode()).hexdigest() != man["manifest_sha256"]:
        sys.exit("[modo-a] labels_manifest.json was edited after it was frozen")
    briefs = {}
    for vid, want in man["briefs"].items():
        md = (folder / vid / "brief.md").read_text(encoding="utf-8")
        if hashlib.sha256(md.encode()).hexdigest() != want:
            sys.exit(f"[modo-a] {vid}: brief.md does not match its frozen sha256")
        info = json.loads((folder / vid / "brief.json").read_text(encoding="utf-8"))
        briefs[vid] = (md, info)
    return man, briefs


def main() -> int:
    folder, argv = _take_labels(sys.argv[1:])
    analyst_spec = _arg(argv, "--analyst")
    if not analyst_spec or analyst_spec == "none":
        sys.exit("[modo-a] --analyst must name the model that wrote the briefs")
    man, briefs = load_briefs(folder, analyst_spec)

    ids_file = _arg(argv, "--ids-file")
    if ids_file:
        ids = [x.strip() for x in Path(ids_file).read_text(encoding="utf-8").splitlines() if x.strip()]
        missing = [v for v in ids if v not in briefs]
        if missing:
            sys.exit(f"[modo-a] no frozen brief for {len(missing)} case(s), e.g. {missing[:3]}")

    orig_ask = M._ask

    async def ask(ctx, rec, key, role, model, messages, out_dir):
        if role != "analyst":
            return await orig_ask(ctx, rec, key, role, model, messages, out_dir)
        md, info = briefs[rec["vuln_id"]]
        st = info.get("stage") or {}
        M._write(out_dir / f"{key}.md", md)
        rec["stages"][key] = {"role": "analyst", "model": model.spec, "status": "ok", "frozen_brief": True,
                              "brief_sha256": info["brief_sha256"], "labels_manifest_sha256": man["manifest_sha256"],
                              "latency_ms": st.get("latency_ms"), "input_tokens": st.get("input_tokens"),
                              "output_tokens": st.get("output_tokens"), "model_reported": st.get("model_reported")}
        rec["modo_a"] = {"brief_sha256": info["brief_sha256"], "leak_audit": info.get("leak_audit"),
                         "rag_section_sha256": info.get("rag_section_sha256"), "rag_cwe": info.get("rag_cwe")}
        return md

    M._ask = ask
    # adenda 1 (decisiones_modo_a.txt): Claude Code reports the plan limit as "You've hit your 5-hour limit"
    # (or weekly), which multiagent's list did not recognise, so those calls were frozen as API errors instead
    # of waiting for the reset. Here they are recognised, so the run waits as it was meant to.
    M._CC_LIMIT = tuple(M._CC_LIMIT) + ("hit your", "-hour limit", "weekly limit")
    M.ANALYSIS_BLOCK = A.ANALYSIS_BLOCK_A
    M.WITH_ANALYSIS = A.WITH_ANALYSIS_A

    runs = Path(_arg(argv, "--runs", str(M.ROOT / "runs" / "final"))).resolve()
    agent = _arg(argv, "--agent", "c1")
    runs.mkdir(parents=True, exist_ok=True)
    (runs / f"modo_a_{agent}.json").write_text(json.dumps({
        "schema": SCHEMA, "agent": agent, "labels": str(folder), "labels_manifest_sha256": man["manifest_sha256"],
        "analyst": man["analyst"], "analyst_texts_sha256": man["texts_sha256"],
        "prompt_fingerprint": M.prompt_fingerprint(), "argv": argv}, indent=2) + "\n", encoding="utf-8")
    sys.argv = [str(Path(M.__file__))] + argv
    return M.main()


if __name__ == "__main__":
    sys.exit(main())
