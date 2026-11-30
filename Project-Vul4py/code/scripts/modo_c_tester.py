"""Mode C with a separate tester (exploratory; prereg/decisiones_modo_c.txt, tester addendum).

In the 65-case confirmation, 10 of the 20 false claims came from wrong patches that the model's own tests
already accepted: the model that wrote the tests and the patch understood the attack the same narrow way.
Here the tests come from a DIFFERENT model (the tester) that never repairs, with retrieval of REAL security
tests that maintainers of OTHER projects wrote when they fixed a similar vulnerability, and is asked to cover
every attack variant or entry point the advisory names. Everything after the tests is mode C unchanged:
modo_c_pocs.py validate measures them, modo_c_loop.py runs the same loop with them.

  kb   (no model) for every workspace with a public advisory: the test-file part of its official fix
       (git diff of files whose path contains "test"), its CWE ids and its advisory text.
  gen  for each case: advisory (same sanitising as mode C), 2 retrieved examples, localization hint and the
       same vulnerable code, to the tester. Retrieval = 2 x [shares a CWE id] + TF-IDF cosine of the
       advisory texts, among cases of OTHER repositories only (never the case's own fix, tests or project).
       Output in the mode C format (test_vul4py_poc.py + poc.json), so validate and the loop run unchanged.

usage:
  python scripts/modo_c_tester.py kb  --adv-dir runs/adv --out runs/tester_kb.json
  python scripts/modo_c_tester.py gen --ids-file ids.txt --adv-dir runs/adv --kb runs/tester_kb.json \
         --out runs/modoCt_pocs --model claudecode:claude-sonnet-5-5 --models-file models.json"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modo_c_pocs as C  # noqa: E402

SCHEMA = "fa-modo-c-tester/1"
TOP_K = 2
MAX_EX_CHARS = 6000

TESTER_SYSTEM = (
    "You are a security test engineer. Your only job is to write regression tests for a known, publicly "
    "disclosed vulnerability in a Python project, before anyone fixes it. Someone else will write the fix and "
    "will be judged by your tests, so a fix that blocks only the most obvious payload must still fail them. You "
    "will receive the public advisory, real security tests that maintainers of OTHER projects wrote for similar "
    "vulnerabilities, the lines where the vulnerability is located and the current (vulnerable) source code. You "
    "have not seen any fix. You cannot run code.")

TESTER_USER = """Public advisory:
<advisory>
{advisory}
</advisory>

Real security tests from OTHER projects, added by their maintainers when they fixed a vulnerability of a similar
kind. They show how maintainers make an attack observable in a test; they are not about this project and their
names do not exist here:
{examples}

{hint_block}Source files (current, vulnerable version):

{code}

First, list every distinct way to trigger this vulnerability that the advisory names or clearly implies: each
affected function or entry point, each parameter, input form or encoding, and each bypass of a naive check.
Then write ONE pytest file with one test per item, between 3 and 6 test functions, covering every entry point
the advisory names.
Rules:
- Each test must fail on the code above because the vulnerability is present, and pass on any correct fix,
  including fixes written differently from what you would write.
- Test the observable behaviour (the attack succeeds or not) through the project's public functions and classes.
  Use only modules, functions and classes that exist in the code above or in the standard library; do not import
  or expect names that a fix might add. When the correct behaviour is "reject the input", accept any exception
  (pytest.raises(Exception)) or any safe outcome, unless the code above already defines the exception to raise.
- For denial-of-service flaws, keep inputs moderate and assert a time bound (for example under 2 seconds), so a
  test never hangs or uses much memory.
- No network, no files outside a pytest tmp_path, each test under 10 seconds.
- The file will be placed at the repository root and run with pytest from there.

Answer with the numbered list of ways to trigger it, then the complete file in one ```python code block.
"""

TOK = re.compile(r"[a-z][a-z0-9_]{2,}")
STOP = set("the and for with that this from are was were been has have not but can will any all its into when "
           "which their there than then also may such use used using via per who how what affected version versions "
           "vulnerability vulnerable attacker allows allow could would issue fixed fix patch".split())


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def norm_repo(u: str) -> str:
    return re.sub(r"(\.git)?/*$", "", (u or "").lower().replace("http://", "https://"))


def adv_info(path: Path) -> Dict[str, Any]:
    d = json.loads(path.read_text(encoding="utf-8"))
    d = d[0] if isinstance(d, list) and d else d
    cwes = sorted({c.get("cwe_id") for c in (d.get("cwes") or []) if c.get("cwe_id")})
    return {"cwes": cwes, "text": C.advisory_text(path), "summary": (d.get("summary") or "").strip()}


def test_diff(case: Path) -> str:
    import eval_harness as EH
    vref, fref = EH.checkout_refs(case)
    names = subprocess.run(["git", "-C", str(case / "fixed"), "diff", "--no-renames", "--name-only", vref, fref],
                           capture_output=True, text=True).stdout.split()
    tests = [n for n in names if "test" in n.lower() and n.endswith(".py")]
    if not tests:
        return ""
    return subprocess.run(["git", "-C", str(case / "fixed"), "diff", "--no-renames", "--no-color", "-U3", vref, fref,
                           "--", *tests], capture_output=True).stdout.decode("utf-8", "replace")


def kb(a) -> int:
    import multiagent as M
    rows = []
    for adv in sorted(a.adv_dir.glob("*.json")):
        vid = adv.stem
        case = a.workspaces / vid
        if not (case / "meta.json").exists():
            continue
        diff = test_diff(case)
        added = "\n".join(ln[1:] for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++"))
        if not added.strip():
            continue
        info = adv_info(adv)
        rows.append({"vuln_id": vid, "repo": norm_repo(M.load_meta(case).get("repo_url", "")), "cwes": info["cwes"],
                     "summary": info["summary"], "advisory": info["text"], "test_added": added})
    a.out.write_text(json.dumps({"schema": SCHEMA, "n": len(rows), "examples": rows}, indent=1), encoding="utf-8")
    print(f"[tester] kb: {len(rows)} cases with an advisory and an official security test -> {a.out}")
    return 0


def _tf(text: str) -> Counter:
    return Counter(t for t in TOK.findall(text.lower()) if t not in STOP)


def retrieve(kbd: Dict[str, Any], vid: str, repo: str, adv: Dict[str, Any]) -> List[Dict[str, Any]]:
    pool = [e for e in kbd["examples"] if e["vuln_id"] != vid and e["repo"] != repo]
    docs = [_tf(e["advisory"]) for e in pool]
    df = Counter(t for d in docs for t in d)
    n = len(docs) + 1
    idf = {t: math.log(n / (1 + c)) + 1 for t, c in df.items()}

    def vec(c: Counter) -> Dict[str, float]:
        return {t: f * idf.get(t, math.log(n)) for t, f in c.items()}

    q = vec(_tf(adv["text"]))
    qn = math.sqrt(sum(v * v for v in q.values())) or 1.0
    scored = []
    for e, d in zip(pool, docs):
        v = vec(d)
        cos = sum(q.get(t, 0.0) * w for t, w in v.items()) / (qn * (math.sqrt(sum(w * w for w in v.values())) or 1.0))
        share = bool(set(e["cwes"]) & set(adv["cwes"]))
        scored.append((2.0 * share + cos, share, round(cos, 4), e))
    scored.sort(key=lambda x: -x[0])
    return [{"vuln_id": e["vuln_id"], "cwes": e["cwes"], "shares_cwe": s, "cosine": c, "summary": e["summary"],
             "test_added": e["test_added"]} for _, s, c, e in scored[:TOP_K]]


def render_examples(ex: List[Dict[str, Any]]) -> str:
    parts = []
    for i, e in enumerate(ex, 1):
        code = e["test_added"]
        if len(code) > MAX_EX_CHARS:
            code = code[:MAX_EX_CHARS] + "\n# [... truncated]"
        parts.append(f"<example {i}: {', '.join(e['cwes']) or 'no CWE'}; {e['summary']}>\n```python\n{code}\n```")
    return "\n\n".join(parts) if parts else "(none found)"


async def gen(a) -> int:
    import multiagent as M
    ids = [x.strip() for x in a.ids_file.read_text().splitlines() if x.strip()]
    kbd = json.loads(a.kb.read_text())
    margs = M.build_parser().parse_args(["--analyst", a.model, "--repairers", a.model, "--claudecode-concurrency",
                                         str(a.concurrency), "--per-model-concurrency", str(a.concurrency)]
                                        + (["--models-file", str(a.models_file)] if a.models_file else []))
    ov = json.loads(a.models_file.read_text()) if a.models_file else {}
    model = M.parse_model(a.model, ov, margs.max_tokens)
    M._CC_LIMIT = tuple(M._CC_LIMIT) + ("hit your", "-hour limit", "weekly limit")
    ctx = M.Ctx(margs, {"analyst": model, "repairers": [], "jurors": []})
    sem = asyncio.Semaphore(a.concurrency)

    async def one(vid: str) -> str:
        out = a.out / vid
        if (out / "poc.json").exists():
            return "kept"
        case = a.workspaces / vid
        meta = M.load_meta(case)
        adv = adv_info(a.adv_dir / f"{vid}.json")
        ex = retrieve(kbd, vid, norm_repo(meta.get("repo_url", "")), adv)
        rels = M.context_files(case, meta, True)
        hint = M.P.localization_hint(case, meta, rels)
        files, exc, _ = M.fit_context(case, rels, int(model.context * 0.4) - 4000, M.hint_ranges_of(hint))
        msgs = [{"role": "system", "content": TESTER_SYSTEM},
                {"role": "user", "content": TESTER_USER.format(advisory=adv["text"], examples=render_examples(ex),
                                                               hint_block=M.HINT_BLOCK.format(hint=hint) if hint else "",
                                                               code=M.render(files, exc))}]
        out.mkdir(parents=True, exist_ok=True)
        (out / "prompt.json").write_text(json.dumps(msgs, indent=1, ensure_ascii=False), encoding="utf-8")
        rec: Dict[str, Any] = {"stages": {}, "vuln_id": vid}
        async with sem:
            md = await M._ask(ctx, rec, "tester", "analyst", model, msgs, out)
        if md is None:
            return "error"
        code = C.extract_python(md)
        (out / C.TEST_NAME).write_text(code, encoding="utf-8")
        st = rec["stages"].get("tester", {})
        (out / "poc.json").write_text(json.dumps({
            "schema": C.SCHEMA, "tester_schema": SCHEMA, "vuln_id": vid, "model": model.spec,
            "prompt_sha256": sha(json.dumps(msgs).encode()), "texts_sha256": sha((TESTER_SYSTEM + TESTER_USER).encode()),
            "test_sha256": sha(code.encode()), "n_test_functions": len(re.findall(r"^\s*def test_", code, flags=re.M)),
            "rag_examples": [{k: e[k] for k in ("vuln_id", "cwes", "shares_cwe", "cosine")} for e in ex],
            "input_tokens": st.get("input_tokens"), "output_tokens": st.get("output_tokens"), "frozen_at_utc": C.utc()},
            indent=2))
        return "ok"

    res = await asyncio.gather(*[one(v) for v in ids])
    print("[tester] gen:", {k: res.count(k) for k in set(res)})
    return 0 if "error" not in res else 2


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    root = Path(__file__).resolve().parent.parent
    k = sub.add_parser("kb")
    k.add_argument("--adv-dir", type=Path, required=True)
    k.add_argument("--out", type=Path, required=True)
    k.add_argument("--workspaces", type=Path, default=root / "workspaces")
    g = sub.add_parser("gen")
    g.add_argument("--ids-file", type=Path, required=True)
    g.add_argument("--adv-dir", type=Path, required=True)
    g.add_argument("--kb", type=Path, required=True)
    g.add_argument("--out", type=Path, required=True)
    g.add_argument("--model", default="claudecode:claude-sonnet-5-5")
    g.add_argument("--models-file", type=Path)
    g.add_argument("--workspaces", type=Path, default=root / "workspaces")
    g.add_argument("--concurrency", type=int, default=5)
    a = ap.parse_args()
    a.workspaces = a.workspaces.resolve()
    if a.cmd == "kb":
        return kb(a)
    a.out = a.out.resolve()
    return asyncio.run(gen(a))


if __name__ == "__main__":
    sys.exit(main())
