"""Mode C pilot, step 1 (prereg/decisiones_modo_c.txt): can a model write, BEFORE any repair and without the
official fix, a security test that reproduces the vulnerability? This is the evidence mode B got from the
official tests; here it comes only from the public advisory and the vulnerable code.

  gen       (no environment needed) for each case the model receives the public GitHub advisory (summary
            and description, with links and any diff blocks removed), the localization hint and the same
            vulnerable code the repairer sees, and writes one pytest file with 3 tests, each a different
            attack variant, meant to FAIL on the vulnerable code and PASS once it is fixed. Frozen (sha256).
  validate  (on the instance, nothing else running) runs each file on the vulnerable checkout, then on the
            vulnerable checkout with the official fix applied, and classifies every test:
              reproduces     fails on the vulnerable code by an assertion (not by an import/name error)
              discriminates  reproduces AND passes with the official fix
            The official fix is used ONLY to measure the tests, never shown to the model.

usage:
  python modo_c_pocs.py gen --ids-file ids.txt --adv-dir adv --out runs/modoC_pocs --models-file models.json
  python modo_c_pocs.py validate --out runs/modoC_pocs            (from ~/vul4py, with the case venvs)"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCHEMA = "fa-modo-c-pocs/1"
TEST_NAME = "test_vul4py_poc.py"
BROKEN = ("ImportError", "ModuleNotFoundError", "NameError", "AttributeError", "SyntaxError", "TypeError",
          "fixture", "IndentationError")

POC_SYSTEM = (
    "You are a security engineer writing a regression test for a known, publicly disclosed vulnerability in a "
    "Python project, before anyone fixes it. You will receive the public advisory, the lines where the "
    "vulnerability is located and the current (vulnerable) source code. You have not seen any fix. Write tests "
    "that FAIL on the current code because the vulnerability is present, and that will PASS on any correct fix. "
    "You cannot run code.")

POC_USER = """Public advisory:
<advisory>
{advisory}
</advisory>

{hint_block}Source files (current, vulnerable version):

{code}

Write ONE pytest file with exactly 3 test functions, each checking a DIFFERENT way to trigger the vulnerability.
Rules:
- Each test must fail on the code above because the vulnerability is present, and pass on any correct fix.
- Test the observable behaviour (the attack succeeds or not). Use only modules, functions and classes that exist
  in the code above or in the standard library; do not import or expect names that a fix might add. When the
  correct behaviour is "reject the input", accept any exception (pytest.raises(Exception)) or any safe outcome,
  unless the code above already defines the exception to raise.
- For denial-of-service flaws, keep inputs moderate and assert a time bound (for example under 2 seconds), so a
  test never hangs or uses much memory.
- No network, no files outside a pytest tmp_path, each test under 10 seconds.
- The file will be placed at the repository root and run with pytest from there.

Answer with a short explanation of each test, then the complete file in one ```python code block.
"""


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def advisory_text(path: Path) -> str:
    d = json.loads(path.read_text(encoding="utf-8"))
    d = d[0] if isinstance(d, list) and d else d
    txt = (d.get("summary") or "") + "\n\n" + (d.get("description") or "")
    txt = re.sub(r"```diff.*?```", "[diff removed]", txt, flags=re.S)
    txt = re.sub(r"https?://\S+", "[link removed]", txt)
    return txt.strip()


def extract_python(md: str) -> str:
    blocks = re.findall(r"```python\s*\n(.*?)```", md or "", flags=re.S)
    return max(blocks, key=len) if blocks else ""


# ------------------------------------------------------------------ gen
async def gen(a) -> int:
    import multiagent as M
    ids = [x.strip() for x in a.ids_file.read_text().splitlines() if x.strip()]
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
        rels = M.context_files(case, meta, True)
        hint = M.P.localization_hint(case, meta, rels)
        files, ex, _ = M.fit_context(case, rels, int(model.context * 0.4) - 4000, M.hint_ranges_of(hint))
        msgs = [{"role": "system", "content": POC_SYSTEM},
                {"role": "user", "content": POC_USER.format(advisory=advisory_text(a.adv_dir / f"{vid}.json"),
                                                            hint_block=M.HINT_BLOCK.format(hint=hint) if hint else "",
                                                            code=M.render(files, ex))}]
        rec: Dict[str, Any] = {"stages": {}, "vuln_id": vid}
        async with sem:
            md = await M._ask(ctx, rec, "poc", "analyst", model, msgs, out)
        if md is None:
            return "error"
        code = extract_python(md)
        (out / TEST_NAME).write_text(code, encoding="utf-8")
        st = rec["stages"].get("poc", {})
        (out / "poc.json").write_text(json.dumps({
            "schema": SCHEMA, "vuln_id": vid, "model": model.spec, "prompt_sha256": sha(json.dumps(msgs).encode()),
            "texts_sha256": sha((POC_SYSTEM + POC_USER).encode()), "test_sha256": sha(code.encode()),
            "n_test_functions": len(re.findall(r"^\s*def test_", code, flags=re.M)), "input_tokens": st.get("input_tokens"),
            "output_tokens": st.get("output_tokens"), "frozen_at_utc": utc()}, indent=2))
        return "ok"

    res = await asyncio.gather(*[one(v) for v in ids])
    print("[modo-c] gen:", {k: res.count(k) for k in set(res)})
    return 0 if "error" not in res else 2


# ------------------------------------------------------------------ validate
def outcomes(junit: Path) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if not junit.exists():
        return out
    try:
        root = ET.parse(junit).getroot()
    except ET.ParseError:
        return out
    for s in ([root] if root.tag == "testsuite" else root.findall("testsuite")):
        for c in s.findall("testcase"):
            name = c.get("name", "")
            f, e, k = c.find("failure"), c.find("error"), c.find("skipped")
            if e is not None:
                out[name] = "error"
            elif f is not None:
                msg = (f.get("message") or "") + " " + (f.text or "")[-400:]
                out[name] = "broken" if any(b in msg.split("\n")[0] or msg.strip().startswith(b) for b in BROKEN) \
                    or re.search(r"\b(ImportError|ModuleNotFoundError|NameError|AttributeError)\b", (f.get("message") or "")) \
                    else "failed"
            elif k is not None:
                out[name] = "skipped"
            else:
                out[name] = "passed"
    return out


def run_test(vul4py, tools_root: Path, proj: Path, src: Path, logs: Path, tag: str) -> Dict[str, Any]:
    dst = proj / TEST_NAME
    shutil.copy(src, dst)
    junit = logs / f"poc_{tag}.junit.xml"
    if junit.exists():
        junit.unlink()
    cmd = (f"ulimit -v 6000000; python -m pytest -q -p no:cacheprovider -p no:randomly --junitxml={junit} {TEST_NAME}")
    try:
        cp = vul4py.run_in_venv(tools_root, cmd, proj, logs / f"poc_{tag}.log", check=False, timeout=240)
        rc = cp.returncode
    finally:
        dst.unlink(missing_ok=True)
    return {"rc": rc, "tests": outcomes(junit)}


def validate(a) -> int:
    import eval_harness as EH
    import postinstall
    import vul4py
    vul4py._restore_target = postinstall.restore
    tools = (a.workspaces / ".vul4py_tools").resolve()
    rows = []
    for pj in sorted(a.out.glob("*/poc.json")):
        info = json.loads(pj.read_text())
        vid, d = info["vuln_id"], pj.parent
        src = d / TEST_NAME
        if sha(src.read_bytes()) != info["test_sha256"]:
            print(f"[!] {vid}: {TEST_NAME} changed after the freeze; skipped")
            continue
        vres = d / "validation.json"
        if vres.exists():
            rows.append(json.loads(vres.read_text()))
            continue
        case = (a.workspaces / vid).resolve()
        vuln = case / "vulnerable"
        logs = d / "logs"
        logs.mkdir(exist_ok=True)
        postinstall.restore(vuln)
        try:
            rv = run_test(vul4py, tools, vuln, src, logs, "vulnerable")
            ref = logs / "reference.diff"
            ref.write_text(EH.reference_diff(case))
            applied = EH._apply(vuln, ref)
            rf = run_test(vul4py, tools, vuln, src, logs, "fixed") if applied else {"rc": None, "tests": {}}
        finally:
            postinstall.restore(vuln)
        per = []
        for name in sorted(set(rv["tests"]) | set(rf["tests"])):
            ov, of = rv["tests"].get(name), rf["tests"].get(name)
            per.append({"test": name, "vulnerable": ov, "fixed": of, "reproduces": ov == "failed",
                        "discriminates": ov == "failed" and of == "passed"})
        row = {"vuln_id": vid, "rc_vulnerable": rv["rc"], "rc_fixed": rf["rc"], "fix_applied": applied,
               "tests": per, "n": len(per), "reproduces": sum(t["reproduces"] for t in per),
               "discriminates": sum(t["discriminates"] for t in per), "validated_at_utc": utc()}
        vres.write_text(json.dumps(row, indent=2))
        rows.append(row)
        print(f"[poc] {vid}: tests {row['n']}, reproduce {row['reproduces']}, discriminate {row['discriminates']} "
              f"(rc vuln {rv['rc']}, rc fixed {rf['rc']})", flush=True)
    n = len(rows)
    with_disc = [r["vuln_id"] for r in rows if r["discriminates"] > 0]
    summ = {"schema": SCHEMA, "cases": n, "tests": sum(r["n"] for r in rows),
            "tests_reproduce": sum(r["reproduces"] for r in rows), "tests_discriminate": sum(r["discriminates"] for r in rows),
            "cases_with_a_discriminating_test": len(with_disc), "cases": with_disc,
            "cases_with_no_test_collected": [r["vuln_id"] for r in rows if r["n"] == 0]}
    (a.out / "poc_summary.json").write_text(json.dumps(summ, indent=2))
    print(f"[poc] {n} cases: {summ['tests']} tests, {summ['tests_reproduce']} reproduce, "
          f"{summ['tests_discriminate']} discriminate; cases with at least one discriminating test: {len(with_disc)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen")
    g.add_argument("--ids-file", type=Path, required=True)
    g.add_argument("--adv-dir", type=Path, required=True)
    g.add_argument("--out", type=Path, required=True)
    g.add_argument("--model", default="claudecode:claude-opus-5-5")
    g.add_argument("--models-file", type=Path)
    g.add_argument("--workspaces", type=Path, default=Path(__file__).resolve().parent.parent / "workspaces")
    g.add_argument("--concurrency", type=int, default=5)
    v = sub.add_parser("validate")
    v.add_argument("--out", type=Path, required=True)
    v.add_argument("--workspaces", type=Path, default=Path(__file__).resolve().parent.parent / "workspaces")
    a = ap.parse_args()
    a.out = a.out.resolve()
    a.workspaces = a.workspaces.resolve()
    return asyncio.run(gen(a)) if a.cmd == "gen" else validate(a)


if __name__ == "__main__":
    sys.exit(main())
