"""far2_eval.py -- FAR2: el mismo oraculo con los tests de exploit oficiales relajados (prereg/decisiones_far2.txt).

Las versiones relajadas estan en dataset/exploit_relaxed/<vid>/<relpath> (archivo completo, ya con el override
original aplicado) con un CAMBIOS.md por caso, que nunca se copia al arbol de trabajo. Ningun modelo se llama.

control  para cada caso relajado, el control del oraculo (sesion far2, runs/far2/_baseline) con los tests
         relajados. El caso entra a FAR2 solo si (1) el control sale sano: falla en el codigo vulnerable,
         el fix oficial pasa funcionales y exploit; y (2) cada test que fallaba en el codigo vulnerable con los
         tests originales (control v5) sigue fallando con los relajados. Escribe runs/far2/control.csv.
reeval   para cada caso que paso el control, cada parche congelado bajo runs/ cuyo eval.json dice A=1, F=1, S=0
         (con --verificados tambien S=1) se evalua de nuevo con los tests relajados. Un mismo parche (mismo
         sha256) en varias corridas se evalua una vez. Los eval.json originales no se tocan.
         Escribe runs/far2/reeval.csv.

uso (desde ~/vul4py, VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2, nada mas corriendo):
    .venv/bin/python scripts/far2_eval.py control
    .venv/bin/python scripts/far2_eval.py reeval
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import multiagent as M  # noqa: E402
import eval_harness as H  # noqa: E402
import vul4py  # noqa: E402

SESSION = "far2"
NOT_COPIED = {"CAMBIOS.md", "solo_forma.txt"}
SKIP_PARTS = {"_baseline", "_reference", "far2", "_overrides"}


def sha_dir(d: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(p for p in d.rglob("*") if p.is_file()):
        h.update(str(f.relative_to(d)).encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def failing_ids(junit: Path) -> set:
    if not junit.exists():
        return set()
    return {f"{tc.get('classname', '')}::{tc.get('name', '')}"
            for tc in ET.parse(junit).getroot().iter("testcase")
            if tc.find("failure") is not None or tc.find("error") is not None}


def use_relaxed(relaxed: Path, out: Path) -> Path:
    """Overrides originales + relajados en runs/far2/_overrides, y vul4py apunta ahi (solo en este proceso)."""
    root = out / "_overrides"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    orig = vul4py._TEST_OVERRIDES_DIR
    if orig.exists():
        for d in orig.iterdir():
            if d.is_dir():
                shutil.copytree(d, root / d.name)
    for d in sorted(p for p in relaxed.iterdir() if p.is_dir()):
        for f in d.rglob("*"):
            if not f.is_file() or f.name in NOT_COPIED:
                continue
            rel = f.relative_to(d)
            t = root / d.name / rel
            t.parent.mkdir(parents=True, exist_ok=True)
            pt = root / d.name / (str(rel) + ".patch")
            if pt.exists():
                pt.unlink()      # el archivo relajado ya incluye el override original
            shutil.copy(f, t)
    vul4py._TEST_OVERRIDES_DIR = root
    return root


def cmd_control(a) -> int:
    use_relaxed(a.relaxed, a.out)
    rows, manifest = [], {}
    for d in sorted(p for p in a.relaxed.iterdir() if p.is_dir()):
        vid, case = d.name, a.workspaces / d.name
        row = {"vuln_id": vid, "sha256": sha_dir(d)}
        manifest[vid] = row["sha256"]
        if not (case / "meta.json").exists():
            rows.append({**row, "entra": 0, "motivo": "sin workspace"})
            continue
        cached = a.out / "_baseline" / vid / "env_check.json"
        if cached.exists():
            cached.unlink()       # siempre de nuevo: la version relajada pudo cambiar
        env = H.env_check(case, a.out, a.tools, SESSION)
        orig = failing_ids(a.baseline / vid / "exploit_envcheck_unpatched.junit.xml")
        now = failing_ids(a.out / "_baseline" / vid / "exploit_envcheck_unpatched.junit.xml")
        sf = d / "solo_forma.txt"
        forma = {x.strip() for x in sf.read_text().splitlines() if x.strip()} if sf.exists() else set()
        def is_form(tid: str) -> bool:
            name = tid.split("::")[-1]
            return name in forma or name.split("[")[0] in forma
        form_lost = sorted(t for t in orig - now if is_form(t))
        lost = sorted(t for t in orig - now if not is_form(t))
        sano = bool(env.get("healthy"))
        entra = sano and bool(orig) and not lost and bool(now)
        motivo = "" if entra else "; ".join(x for x in (
            env.get("reason", "") if not sano else "",
            "sin control v5 de referencia" if not orig else "",
            ("tests que ya no fallan en el vulnerable: " + ", ".join(lost)) if lost else "") if x)
        rows.append({**row, "entra": int(entra), "motivo": motivo,
                     "exploit_sin_parche": env.get("exploit_unpatched"),
                     "exploit_fix_oficial": env.get("exploit_reference"),
                     "discriminantes_v5": len(orig), "discriminantes_far2": len(now),
                     "solo_forma_que_ya_pasan": "; ".join(form_lost)})
        M.log(f"[far2 control] {vid}: entra={int(entra)} {motivo}")
    cols = ["vuln_id", "entra", "motivo", "exploit_sin_parche", "exploit_fix_oficial",
            "discriminantes_v5", "discriminantes_far2", "solo_forma_que_ya_pasan", "sha256"]
    with open(a.out / "control.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    (a.out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    M.log(f"[done] control: {sum(r['entra'] for r in rows)} de {len(rows)} casos relajados entran a FAR2")
    return 0


def cmd_reeval(a) -> int:
    ctl = list(csv.DictReader(open(a.out / "control.csv")))
    ok = set()
    for r in ctl:
        d = a.relaxed / r["vuln_id"]
        if r["entra"] != "1":
            continue
        if not d.is_dir() or sha_dir(d) != r["sha256"]:
            M.log(f"[!] {r['vuln_id']}: la version relajada cambio despues del control; queda fuera")
            continue
        ok.add(r["vuln_id"])
    use_relaxed(a.relaxed, a.out)
    runs = a.runs.resolve()
    rows, seen = [], {}
    for ev_p in sorted(runs.rglob("eval.json")):
        parts = ev_p.parent.relative_to(runs).parts
        if set(parts) & SKIP_PARTS:
            continue
        try:
            e = json.loads(ev_p.read_text())
        except Exception:  # noqa: BLE001
            continue
        vid, patch = e.get("vuln_id"), ev_p.parent / "patch.diff"
        if vid not in ok or not (e.get("apply_ok") and e.get("func_ok")) or not patch.exists():
            continue
        if e.get("exploit_ok") and not a.verificados:
            continue
        fuente = "/".join(p for p in parts if p != vid)
        h = hashlib.sha256(patch.read_bytes()).hexdigest()
        key = (vid, h)
        if key not in seen:
            label = "re_" + h[:16]
            e2 = M.eval_worker(str(a.workspaces / vid), str(a.out), label, str(a.tools), SESSION, str(patch))
            seen[key] = e2
            M.log(f"[far2 reeval] {fuente}/{vid}: S1={int(bool(e.get('exploit_ok')))} -> S2={int(bool(e2.get('exploit_ok')))}")
        e2 = seen[key]
        rows.append({"fuente": fuente, "vuln_id": vid, "patch_sha256": h,
                     "A1": int(bool(e.get("apply_ok"))), "F1": int(bool(e.get("func_ok"))),
                     "S1": int(bool(e.get("exploit_ok"))), "exploit1": e.get("exploit_pfes"),
                     "A2": int(bool(e2.get("apply_ok"))), "F2": int(bool(e2.get("func_ok"))),
                     "S2": int(bool(e2.get("exploit_ok"))), "exploit2": e2.get("exploit_pfes"),
                     "V1": int(bool(e.get("apply_ok") and e.get("func_ok") and e.get("exploit_ok"))),
                     "V2": int(bool(e.get("apply_ok") and e.get("func_ok") and e2.get("exploit_ok"))),
                     "notas2": e2.get("notes", "")})
    cols = ["fuente", "vuln_id", "patch_sha256", "A1", "F1", "S1", "exploit1", "A2", "F2", "S2", "exploit2",
            "V1", "V2", "notas2"]
    with open(a.out / "reeval.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    M.log(f"[done] reeval: {len(rows)} filas, {len(seen)} parches distintos, "
          f"{sum(1 for r in rows if r['S1'] == 0 and r['S2'] == 1)} pasan el exploit relajado")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("fase", choices=["control", "reeval"])
    ap.add_argument("--relaxed", type=Path, default=M.ROOT / "dataset" / "exploit_relaxed")
    ap.add_argument("--runs", type=Path, default=M.ROOT / "runs")
    ap.add_argument("--out", type=Path, default=M.ROOT / "runs" / "far2")
    ap.add_argument("--baseline", type=Path, default=M.ROOT / "runs" / "v5" / "_baseline")
    ap.add_argument("--workspaces", type=Path, default=M.ROOT / "workspaces")
    ap.add_argument("--tools", type=Path, default=M.ROOT / "workspaces" / ".vul4py_tools")
    ap.add_argument("--verificados", action="store_true", help="evaluar tambien los parches con S=1 (chequeo)")
    a = ap.parse_args()
    for k in ("relaxed", "out", "baseline", "workspaces", "tools"):
        setattr(a, k, getattr(a, k).resolve())
    a.out.mkdir(parents=True, exist_ok=True)
    return cmd_control(a) if a.fase == "control" else cmd_reeval(a)


if __name__ == "__main__":
    sys.exit(main())
