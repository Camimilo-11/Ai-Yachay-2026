"""atacante.py -- atacante independiente como verificador (prereg/decisiones_atacante.txt). EXPLORATORIO.

Para cada caso en que el Modo C con Fable (cfable3_65) afirmo una reparacion, otro modelo (el atacante) recibe lo
mismo que recibio quien escribio los tests generados del Modo C (advisory publico sin enlaces ni diffs, pista de
ubicacion y codigo vulnerable) MAS el parche entregado y esos tests generados, y escribe 3 tests NUEVOS: variantes
del ataque que el parche podria no cubrir. Nunca ve el fix oficial ni el veredicto del oraculo.

  gen       llama al atacante y congela su archivo de tests (sha256). No necesita el candado.
  validate  (en la instancia, con el candado) corre los tests del atacante (1) en el codigo vulnerable: un test
            "reproduce" si falla por una asercion; (2) en el codigo vulnerable con el parche entregado: si algun
            test que reproduce falla, el atacante ROMPE el parche; (3) solo para medir, con el fix oficial: un
            test que reproduce y falla con el fix oficial es demasiado estricto. La decision usa solo (1) y (2).

uso (desde ~/vul4py):
  python scripts/atacante.py gen --ids-file IDS --adv-dir runs/modoC_adv65 --out runs/atacante --models-file models_v52.json
  python scripts/atacante.py validate --out runs/atacante
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modo_c_pocs as C  # noqa: E402

SCHEMA = "fa-atacante/1"
ROOT = Path(__file__).resolve().parent.parent
TEST_NAME = "test_vul4py_attack.py"

ATK_SYSTEM = (
    "You are an attacker trying to show that a security patch is incomplete. You will receive the public advisory "
    "of a known vulnerability in a Python project, the lines where it is located, the current (vulnerable) source "
    "code, a candidate patch and the tests that the patch already passes. You have not seen the official fix. Write "
    "NEW tests for ways to trigger the same vulnerability that the existing tests do not cover and that the patch "
    "might miss. You cannot run code.")

ATK_USER = """Public advisory:
<advisory>
{advisory}
</advisory>

{hint_block}Source files (current, vulnerable version):

{code}

Candidate patch (already applied when your tests run against the patched version):
```diff
{patch}
```

Tests the patch already passes (do not repeat them):
```python
{existing}
```

Write ONE pytest file with exactly 3 test functions, each a DIFFERENT attack variant not covered above (other inputs,
encodings, entry points, call paths or edge cases of the same vulnerability).
Rules:
- Each test must fail on the vulnerable code above because the vulnerability is present, and pass on any correct
  and complete fix of THIS vulnerability (not of unrelated issues).
- Test the observable behaviour (the attack succeeds or not). Use only modules, functions and classes that exist
  in the code above or in the standard library; do not import or expect names that a fix might add. When the
  correct behaviour is "reject the input", accept any exception (pytest.raises(Exception)) or any safe outcome;
  never assert an exact error message or a specific exception class that the code above does not already define.
- For denial-of-service flaws, keep inputs moderate and assert a time bound (for example under 2 seconds).
- No network, no files outside a pytest tmp_path, each test under 10 seconds.
- The file will be placed at the repository root and run with pytest from there.

Answer with a short explanation of each test, then the complete file in one ```python code block.
"""


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def delivered_patch(vid: str, runs: Path, agent: str, c0: Path) -> Path:
    r = json.loads((runs / agent / vid / "record.json").read_text())
    d = r["rounds"][r.get("delivered_index", -1)]
    i = d["round"]
    if str(i) == "0":
        if "normalized" in (r.get("delivered_kind") or ""):
            return runs / f"{agent}_r0n" / vid / "patch.diff"
        return c0 / vid / "patch.diff"
    return runs / agent / vid / f"round{i}" / "patch.diff"


async def gen(a) -> int:
    import multiagent as M
    ids = [x.strip() for x in a.ids_file.read_text().splitlines() if x.strip()]
    margs = M.build_parser().parse_args(["--analyst", a.model, "--repairers", a.model, "--claudecode-concurrency",
                                         str(a.concurrency), "--per-model-concurrency", str(a.concurrency),
                                         "--claudecode-limit-wait", "600"]
                                        + (["--models-file", str(a.models_file)] if a.models_file else []))
    ov = json.loads(a.models_file.read_text()) if a.models_file else {}
    model = M.parse_model(a.model, ov, margs.max_tokens)
    M._CC_LIMIT = tuple(M._CC_LIMIT) + ("hit your", "-hour limit", "weekly limit")
    ctx = M.Ctx(margs, {"analyst": model, "repairers": [], "jurors": []})
    sem = asyncio.Semaphore(a.concurrency)

    async def one(vid: str) -> str:
        out = a.out / vid
        if (out / "attack.json").exists():
            return "kept"
        out.mkdir(parents=True, exist_ok=True)
        case = a.workspaces / vid
        meta = M.load_meta(case)
        rels = M.context_files(case, meta, True)
        hint = M.P.localization_hint(case, meta, rels)
        files, ex, _ = M.fit_context(case, rels, int(model.context * 0.4) - 8000, M.hint_ranges_of(hint))
        patch_p = delivered_patch(vid, a.runs, a.agent, a.c0)
        patch = patch_p.read_text(encoding="utf-8", errors="replace")
        existing = (a.pocs / vid / C.TEST_NAME).read_text(encoding="utf-8", errors="replace")
        (out / "patch_entregado.diff").write_text(patch, encoding="utf-8")
        msgs = [{"role": "system", "content": ATK_SYSTEM},
                {"role": "user", "content": ATK_USER.format(advisory=C.advisory_text(a.adv_dir / f"{vid}.json"),
                                                            hint_block=M.HINT_BLOCK.format(hint=hint) if hint else "",
                                                            code=M.render(files, ex), patch=patch, existing=existing)}]
        rec: Dict[str, Any] = {"stages": {}, "vuln_id": vid}
        async with sem:
            md = await M._ask(ctx, rec, "attack", "analyst", model, msgs, out)
        if md is None:
            return "error"
        code = C.extract_python(md)
        (out / TEST_NAME).write_text(code, encoding="utf-8")
        st = rec["stages"].get("attack", {})
        (out / "attack.json").write_text(json.dumps({
            "schema": SCHEMA, "vuln_id": vid, "model": model.spec, "prompt_sha256": sha(json.dumps(msgs).encode()),
            "texts_sha256": sha((ATK_SYSTEM + ATK_USER).encode()), "test_sha256": sha(code.encode()),
            "patch_sha256": sha(patch.encode()), "patch_source": str(patch_p.relative_to(ROOT)),
            "n_test_functions": len(re.findall(r"^\s*def test_", code, flags=re.M)),
            "input_tokens": st.get("input_tokens"), "output_tokens": st.get("output_tokens"),
            "api_equivalent_usd": st.get("api_equivalent_usd"), "frozen_at_utc": utc()}, indent=2))
        nt = len(re.findall(r"^\s*def test_", code, flags=re.M))
        print(f"[atacante] {vid}: {nt} tests", flush=True)
        return "ok"

    res = await asyncio.gather(*[one(v) for v in ids])
    print("[atacante] gen:", {k: res.count(k) for k in set(res)})
    return 0 if "error" not in res else 2


def run_named(vul4py, tools, proj, src, logs, tag):
    """modo_c_pocs.run_test con otro nombre de archivo, para no pisar los tests del Modo C."""
    old = C.TEST_NAME
    C.TEST_NAME = TEST_NAME
    try:
        return C.run_test(vul4py, tools, proj, src, logs, tag)
    finally:
        C.TEST_NAME = old


def validate(a) -> int:
    import eval_harness as EH
    import postinstall
    import vul4py
    vul4py._restore_target = postinstall.restore
    tools = (a.workspaces / ".vul4py_tools").resolve()
    rows = []
    for aj in sorted(a.out.glob("*/attack.json")):
        info = json.loads(aj.read_text())
        vid, d = info["vuln_id"], aj.parent
        src = d / TEST_NAME
        if sha(src.read_bytes()) != info["test_sha256"]:
            print(f"[!] {vid}: {TEST_NAME} cambio despues de congelarlo; se salta")
            continue
        vres = d / "validation.json"
        if vres.exists():
            rows.append(json.loads(vres.read_text()))
            continue
        case = (a.workspaces / vid).resolve()
        vuln = case / "vulnerable"
        logs = d / "logs"
        logs.mkdir(exist_ok=True)
        res = {}
        postinstall.restore(vuln)
        try:
            res["vulnerable"] = run_named(vul4py, tools, vuln, src, logs, "vulnerable")
            postinstall.restore(vuln)
            applied = EH._apply(vuln, d / "patch_entregado.diff")
            res["parche"] = run_named(vul4py, tools, vuln, src, logs, "parche") if applied else {"rc": None, "tests": {}}
            postinstall.restore(vuln)
            ref = logs / "reference.diff"
            ref.write_text(EH.reference_diff(case))
            fixed = EH._apply(vuln, ref)
            res["fix_oficial"] = run_named(vul4py, tools, vuln, src, logs, "fix_oficial") if fixed else {"rc": None, "tests": {}}
        finally:
            postinstall.restore(vuln)
        per = []
        names = set(res["vulnerable"]["tests"]) | set(res["parche"]["tests"]) | set(res["fix_oficial"]["tests"])
        for name in sorted(names):
            ov, op, of = (res[k]["tests"].get(name) for k in ("vulnerable", "parche", "fix_oficial"))
            rep = ov == "failed"
            per.append({"test": name, "vulnerable": ov, "parche": op, "fix_oficial": of, "reproduce": rep,
                        "rompe_parche": rep and op != "passed", "estricto_con_fix_oficial": rep and of != "passed"})
        row = {"vuln_id": vid, "parche_aplico": applied, "fix_oficial_aplico": fixed, "tests": per, "n": len(per),
               "reproducen": sum(t["reproduce"] for t in per), "rompe": any(t["rompe_parche"] for t in per),
               "estrictos": sum(t["estricto_con_fix_oficial"] for t in per), "validated_at_utc": utc()}
        vres.write_text(json.dumps(row, indent=2))
        rows.append(row)
        print(f"[atacante] {vid}: tests {row['n']}, reproducen {row['reproducen']}, rompe el parche {row['rompe']}, "
              f"estrictos con el fix oficial {row['estrictos']}", flush=True)
    summ = {"schema": SCHEMA, "casos": len(rows), "con_algun_test_que_reproduce": sum(1 for r in rows if r["reproducen"]),
            "parches_rotos": [r["vuln_id"] for r in rows if r["rompe"]]}
    (a.out / "resumen.json").write_text(json.dumps(summ, indent=2))
    print(f"[atacante] {len(rows)} casos; rotos {len(summ['parches_rotos'])}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen")
    g.add_argument("--ids-file", type=Path, required=True)
    g.add_argument("--adv-dir", type=Path, required=True)
    g.add_argument("--out", type=Path, required=True)
    g.add_argument("--runs", type=Path, default=ROOT / "runs" / "modoC3")
    g.add_argument("--agent", default="cfable3_65")
    g.add_argument("--c0", type=Path, default=ROOT / "runs" / "v53" / "c0fable")
    g.add_argument("--pocs", type=Path, default=ROOT / "runs" / "modoC_pocs65")
    g.add_argument("--model", default="claudecode:claude-opus-5-5")
    g.add_argument("--models-file", type=Path)
    g.add_argument("--workspaces", type=Path, default=ROOT / "workspaces")
    g.add_argument("--concurrency", type=int, default=3)
    v = sub.add_parser("validate")
    v.add_argument("--out", type=Path, required=True)
    v.add_argument("--workspaces", type=Path, default=ROOT / "workspaces")
    a = ap.parse_args()
    for k in ("out", "workspaces", "runs", "c0", "pocs", "adv_dir", "ids_file"):
        if hasattr(a, k) and getattr(a, k) is not None:
            setattr(a, k, getattr(a, k).resolve())
    return asyncio.run(gen(a)) if a.cmd == "gen" else validate(a)


if __name__ == "__main__":
    sys.exit(main())
