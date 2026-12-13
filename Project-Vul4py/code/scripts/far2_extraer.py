"""far2_extraer.py -- material para relajar los tests de exploit oficiales (prereg/decisiones_far2.txt).

No corre tests ni llama modelos. Para cada caso del alcance escribe far2/fuente/<vid>/:
  tests/<relpath>      los archivos de test de exploit tal como corren en el oraculo
                       (fix oficial + overrides originales de dataset/test_overrides)
  exploit_cmd.txt      el comando base de exploit del caso (meta.json)
  fix_oficial.diff     el fix oficial (codigo, sin tests), para ver que bloquea el ataque
  discriminantes.txt   los tests que fallan en el codigo vulnerable sin parche (control de la sesion v5)
  marcas.json          aserciones de forma detectadas en esos tests (heuristica, solo orienta la revision)
y far2/escaneo.csv con una fila por caso.

Alcance: casos con al menos un parche congelado que aplica, pasa los tests funcionales y falla el exploit
(A=1, F=1, S=0) en cualquier corrida bajo runs/. Solo se guarda si el caso esta en el alcance: no se guarda
que parche, modelo o corrida cae en ese estado, ni cuantos, para que quien relaja no vea los parches.

uso (desde ~/vul4py):  .venv/bin/python scripts/far2_extraer.py
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import multiagent as M  # noqa: E402
import eval_harness as H  # noqa: E402
import vul4py  # noqa: E402

SKIP_PARTS = {"_baseline", "_reference", "far2", "_overrides"}

# Aserciones de forma: lo que el fix oficial eligio (tipo o mensaje de error, salida exacta, log, API nueva),
# no si el ataque sigue funcionando. Heuristica: marca para revisar, no decide nada.
FLAGS = {
    "raises_con_match": r"pytest\.raises\([^\n]*match\s*=",
    "raises_regex": r"assertRaisesRegexp?\(|assertWarnsRegexp?\(",
    "tipo_excepcion": r"pytest\.raises\(\s*\(?\s*(?!Exception\b|BaseException\b)[A-Za-z_][\w\.]*"
                      r"|assertRaises\(\s*(?!Exception\b|BaseException\b)[A-Za-z_]",
    "mensaje_excepcion": r"str\(\s*\w*(?:exc|err|info|cm|ctx)\w*(?:\.value|\.exception)?\s*\)"
                         r"|\.value\.args|\.exception\.args|\.value\.message|\.exception\.message",
    "log_o_warning": r"\bcaplog\b|assertLogs\(|pytest\.warns\(|\brecwarn\b",
    "salida_exacta": r"assert\s[^\n]*==\s*[rbuf]{0,2}['\"]|assertEqual\([^\n]*,\s*[rbuf]{0,2}['\"]",
}


def casos_en_alcance(runs: Path) -> set:
    """Casos con algun parche congelado A=1, F=1, S=0. Devuelve solo el conjunto de casos."""
    out = set()
    for ev in runs.rglob("eval.json"):
        if set(ev.relative_to(runs).parts) & SKIP_PARTS:
            continue
        try:
            e = json.loads(ev.read_text())
        except Exception:  # noqa: BLE001
            continue
        vid = e.get("vuln_id")
        if vid and e.get("apply_ok") and e.get("func_ok") and not e.get("exploit_ok"):
            out.add(vid)
    return out


def failing_ids(junit: Path) -> list:
    if not junit.exists():
        return []
    ids = set()
    for tc in ET.parse(junit).getroot().iter("testcase"):
        if tc.find("failure") is not None or tc.find("error") is not None:
            ids.add(f"{tc.get('classname', '')}::{tc.get('name', '')}")
    return sorted(ids)


def copy_tests(case: Path, vid: str, dst: Path) -> list:
    """Los archivos de test como los ve el oraculo: los del fix oficial y encima los overrides originales."""
    meta = vul4py.load_meta(case)
    rels = meta.get("new_test_files", [])
    out = []
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        for r in rels:
            s = case / "fixed" / r
            if s.is_dir():
                shutil.copytree(s, t / r, dirs_exist_ok=True)
            elif s.is_file():
                (t / r).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(s, t / r)
        vul4py.apply_test_overrides(t, vid, rels)
        for p in sorted(t.rglob("*")):
            if p.is_file():
                rel = p.relative_to(t)
                d = dst / "tests" / rel
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(p, d)
                out.append(str(rel))
    (dst / "exploit_cmd.txt").write_text(meta.get("exploit_test_cmd_base", "pytest -q") + "\n"
                                         + "new_test_files: " + " ".join(rels) + "\n")
    return out


def _params(s: str) -> set:
    return {p.split("=")[0].split(":")[0].strip(" *") for p in s.split(",") if p.strip()} - {"self", "cls", ""}


def new_api(diff: str):
    """Funciones y clases que el fix agrega, y parametros nuevos de funciones que ya existian."""
    adds = re.findall(r"^\+\s*(?:async\s+)?def\s+(\w+)\s*\(([^)]*)", diff, re.M)
    rems = {n: _params(a) for n, a in re.findall(r"^-\s*(?:async\s+)?def\s+(\w+)\s*\(([^)]*)", diff, re.M)}
    names, kws = set(), set()
    for n, a in adds:
        if n not in rems:
            names.add(n)
        else:
            kws |= _params(a) - rems[n]
    names |= set(re.findall(r"^\+\s*class\s+(\w+)", diff, re.M)) - set(re.findall(r"^-\s*class\s+(\w+)", diff, re.M))
    return names, kws


def test_source(files: dict, tid: str):
    """Texto de la funcion de test (el nombre sin parametros [..]); None si no se encuentra."""
    cls, _, name = tid.partition("::")
    name = name.split("[")[0]
    klass = cls.split(".")[-1]
    for rel, text in files.items():
        lines = text.splitlines()
        for i, ln in enumerate(lines):
            m = re.match(r"(\s*)(?:async\s+)?def\s+" + re.escape(name) + r"\s*\(", ln)
            if not m:
                continue
            ind = len(m.group(1))
            if ind and klass and not any(re.match(r"\s*class\s+" + re.escape(klass) + r"\b", x) for x in lines[:i]):
                continue
            j = i + 1
            while j < len(lines) and (not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) > ind):
                j += 1
            return rel, "\n".join(lines[i:j])
    return None


def marks(seg: str, names: set, kws: set) -> dict:
    out = {}
    for k, rx in FLAGS.items():
        hits = [ln.strip() for ln in seg.splitlines() if re.search(rx, ln)]
        if hits:
            out[k] = hits[:5]
    hits = [ln.strip() for ln in seg.splitlines()
            if any(re.search(rf"\b{re.escape(n)}\s*\(", ln) for n in names)
            or any(re.search(rf"\b{re.escape(k)}\s*=", ln) for k in kws)]
    if hits:
        out["api_nueva"] = hits[:5]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, default=M.ROOT / "runs")
    ap.add_argument("--baseline", type=Path, default=M.ROOT / "runs" / "v5" / "_baseline")
    ap.add_argument("--workspaces", type=Path, default=M.ROOT / "workspaces")
    ap.add_argument("--out", type=Path, default=M.ROOT / "far2")
    a = ap.parse_args()
    scope = casos_en_alcance(a.runs.resolve())
    fuente = a.out / "fuente"
    if fuente.exists():
        shutil.rmtree(fuente)
    fuente.mkdir(parents=True)
    rows = []
    for case in sorted(p for p in a.workspaces.iterdir() if (p / "meta.json").exists()):
        vid = case.name
        row = {"vuln_id": vid, "en_alcance": int(vid in scope)}
        if vid in scope:
            dst = fuente / vid
            dst.mkdir()
            rels = copy_tests(case, vid, dst)
            diff = H.reference_diff(case)
            (dst / "fix_oficial.diff").write_text(diff, encoding="utf-8", errors="surrogateescape")
            disc = failing_ids(a.baseline / vid / "exploit_envcheck_unpatched.junit.xml")
            (dst / "discriminantes.txt").write_text("\n".join(disc) + "\n")
            files = {r: (dst / "tests" / r).read_text(errors="replace") for r in rels if r.endswith(".py")}
            names, kws = new_api(diff)
            mk, found = {}, 0
            for tid in disc:
                src = test_source(files, tid)
                if src is None:
                    mk[tid] = {"no_encontrado": True}
                    continue
                found += 1
                mk[tid] = {"archivo": src[0], **marks(src[1], names, kws)}
            (dst / "marcas.json").write_text(json.dumps(mk, indent=2, ensure_ascii=False))
            row.update({"archivos_test": len(rels), "discriminantes": len(disc), "encontrados": found})
            for k in list(FLAGS) + ["api_nueva"]:
                row[k] = sum(1 for v in mk.values() if k in v)
            row["sin_marcas"] = sum(1 for v in mk.values() if not v.get("no_encontrado") and set(v) == {"archivo"})
        rows.append(row)
        M.log(f"[far2] {vid}: alcance {row['en_alcance']}")
    cols = ["vuln_id", "en_alcance", "archivos_test", "discriminantes", "encontrados"] + list(FLAGS) + ["api_nueva", "sin_marcas"]
    with open(a.out / "escaneo.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    M.log(f"[done] {sum(r['en_alcance'] for r in rows)} de {len(rows)} casos en el alcance; far2/escaneo.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
