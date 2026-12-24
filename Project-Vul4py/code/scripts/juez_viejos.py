#!/usr/bin/env python3
"""juez_viejos.py -- el juez independiente en los casos viejos de Vul4Py, sobre los parches del primer paper
(prereg/decisiones_juez_viejos.txt).

  pruebas, congelar   los de scripts/juez.py, sin cambios, con dos arreglos para estos casos: el disfraz no renombra lo que el arreglo
                      importa de fuera del proyecto (disfraz_viejos.py), y si el arreglo oficial toca codigo compilado se recompila
                      despues de ponerlo, como hace eval_harness.py
  medir               ejecuta las pruebas congeladas sobre los parches de parches95.json, de uno en uno:
                        control  primero con el arreglo oficial. Una prueba que ahi falle 3 veces no cuenta en ese caso
                        parche   todas las pruebas una vez. De las que fallan se repite una de ataque y una de uso, dos veces mas; si
                                 alguna vez pasa, se sigue con la siguiente. Una prueba falla si falla en las 3 ejecuciones
                      Con una prueba de ataque confirmada el ataque sigue; con una de uso, el uso normal esta roto.

uso (desde ~/vul4py): ver scripts/run_juez95.sh"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import disfraz_viejos  # noqa: E402,F401  (agrega su regla a disfraz.analizar)
import disfraz as D  # noqa: E402
import juez as J  # noqa: E402

RAIZ = HERE.parent
VECES = J.REPETIR


def recompilar(tools: Path, case: Path, logs: Path) -> bool:
    import eval_harness as EH
    import vul4py
    logs.mkdir(parents=True, exist_ok=True)
    cmd = vul4py.load_meta(case).get("rebuild_cmd") or EH.DEFAULT_REBUILD
    return vul4py.run_in_venv(tools, cmd, case / "vulnerable", logs / "rebuild.log", check=False).returncode == 0


_poner_oficial = D.poner_oficial


def poner_oficial(case: Path, logs: Path) -> bool:
    import eval_harness as EH
    if not _poner_oficial(case, logs):
        return False
    if EH.touches_compiled((logs / "oficial.diff").read_text(encoding="utf-8", errors="replace")):
        return recompilar(case.parent / ".vul4py_tools", case, logs)
    return True


D.poner_oficial = poner_oficial


# ------------------------------------------------------------------ medir
def ejecutar(a, case: Path, v: str, pruebas: List[str], logs: Path, etiqueta: str) -> Dict[str, Dict[str, str]]:
    """Ejecuta solo esas pruebas del archivo congelado, tal como este vulnerable/ en este momento."""
    import shutil
    import vul4py
    vuln, junit = case / "vulnerable", logs / f"{etiqueta}.junit.xml"
    logs.mkdir(parents=True, exist_ok=True)
    junit.unlink(missing_ok=True)
    puestos = [vuln / J.PRUEBA, vuln / J.UTIL]
    shutil.copyfile(a.congelado / f"{v}.py", puestos[0])
    shutil.copyfile(a.congelado / J.UTIL, puestos[1])
    cmd = ("ulimit -v 6000000; python -m pytest -q -p no:cacheprovider -p no:randomly -o python_functions='test_*' "
           f"--junitxml={junit} " + " ".join(f"{J.PRUEBA}::{t}" for t in pruebas))
    try:
        vul4py.run_in_venv(a.tools, cmd, vuln, logs / f"{etiqueta}.log", check=False, timeout=900)
    finally:
        for p in puestos:
            p.unlink(missing_ok=True)
    x = D.estados(junit)
    return {t: x.get(t, {"estado": "no corrio", "motivo": ""}) for t in pruebas}


def confirmar(a, case: Path, v: str, fallan: List[str], logs: Path) -> Optional[str]:
    """La primera de estas pruebas que falla tambien en las otras dos ejecuciones, o None si todas pasaron alguna vez."""
    for t in fallan:
        for k in range(2, VECES + 1):
            if ejecutar(a, case, v, [t], logs, f"{t}_vez{k}")[t]["estado"] == "passed":
                break
        else:
            return t
    return None


def control(a, case: Path, v: str, c: Dict[str, Any]) -> Dict[str, Any]:
    """Las pruebas congeladas otra vez con el arreglo oficial, justo antes de medir los parches del caso."""
    f, logs = a.out / "medicion" / v / "control.json", a.out / "medicion" / "logs" / v / "control"
    if f.exists():
        return json.loads(f.read_text())
    logs.mkdir(parents=True, exist_ok=True)
    try:
        J.restaurar(case)
        if not D.poner_oficial(case, logs):
            raise RuntimeError("el arreglo oficial no aplica o no compila")
        x = ejecutar(a, case, v, c["ataque"] + c["uso"], logs, "vez1")
        fuera = [t for t in x if x[t]["estado"] != "passed" and confirmar(a, case, v, [t], logs)]
    finally:
        J.restaurar(case)
    r = {"caso": v, "medido": J.utc(), "primera": {t: q["estado"] for t, q in x.items()}, "fuera": fuera,
         "ataque": [t for t in c["ataque"] if t not in fuera], "uso": [t for t in c["uso"] if t not in fuera]}
    f.parent.mkdir(parents=True, exist_ok=True)
    J.guardar(f, r)
    return r


def un_parche(a, case: Path, v: str, p: Dict[str, str], ctl: Dict[str, Any]) -> Dict[str, Any]:
    import eval_harness as EH
    logs = a.out / "medicion" / "logs" / v / p["sha256"][:16]
    archivo = a.entrada / p["archivo"] if "archivo" in p else RAIZ / p["instancia"]
    if hashlib.sha256(archivo.read_bytes()).hexdigest() != p["sha256"]:
        raise RuntimeError(f"{archivo} no es el parche registrado")
    r: Dict[str, Any] = {"caso": v, "sha256": p["sha256"], "medido": J.utc()}
    t0 = time.time()
    try:
        J.restaurar(case)
        if not EH._apply(case / "vulnerable", archivo):
            return {**r, "estado": "no aplica"}
        D.sin_pyc(case / "vulnerable")
        if EH.touches_compiled(archivo.read_text(encoding="utf-8", errors="replace")) and not recompilar(a.tools, case, logs):
            return {**r, "estado": "no compila"}
        x = ejecutar(a, case, v, ctl["ataque"] + ctl["uso"], logs, "vez1")
        mal = {q: [t for t in ctl[q] if x[t]["estado"] != "passed"] for q in ("ataque", "uso")}
        c = {q: confirmar(a, case, v, mal[q], logs) for q in ("ataque", "uso")}
    finally:
        J.restaurar(case)
    return {**r, "estado": "medido", "primera": {t: q["estado"] for t, q in x.items()}, "confirmada": c,
            "motivos": {t: " ".join(x[t]["motivo"].split())[:300] for q in mal.values() for t in q},
            "ataque_ok": c["ataque"] is None, "uso_ok": c["uso"] is None, "segundos": round(time.time() - t0, 1)}


def medir(a) -> int:
    J.preparar()
    m = json.loads((a.congelado / "congelado.json").read_text())
    if a.sha_congelado and J.sha((a.congelado / "congelado.json").read_bytes()) != a.sha_congelado:
        print("[!] congelado.json no es el que esta en GitHub")
        return 1
    if J.sha((a.congelado / J.UTIL).read_bytes()) != m["util_sha256"] or any(
            c["sha256"] and J.sha((a.congelado / f"{v}.py").read_bytes()) != c["sha256"] for v, c in m["casos"].items()):
        print("[!] las pruebas no son las congeladas")
        return 1
    parches = json.loads((a.entrada / "parches95.json").read_text(encoding="utf-8"))["parches"]
    por_caso: Dict[str, List[Dict[str, str]]] = {}
    for p in parches:
        if m["casos"].get(p["caso"], {}).get("medible"):
            por_caso.setdefault(p["caso"], []).append(p)
    print(f"[juez] {sum(map(len, por_caso.values()))} parches en {len(por_caso)} casos medibles", flush=True)
    mal = 0
    for v, ps in por_caso.items():
        case = (a.workspaces / v).resolve()
        falta = [p for p in ps if not (a.out / "medicion" / v / f"{p['sha256'][:16]}.json").exists()]
        if not falta:
            continue
        try:
            ctl = control(a, case, v, m["casos"][v])
        except Exception as e:  # noqa: BLE001
            print(f"[!] {v} control: {e!r}", flush=True)
            mal += len(falta)
            continue
        if ctl["fuera"]:
            print(f"[juez] {v}: con el arreglo oficial fallan ahora {ctl['fuera']}; no cuentan", flush=True)
        if not ctl["ataque"]:
            continue
        for p in falta:
            try:
                r = un_parche(a, case, v, p, ctl)
            except Exception as e:  # noqa: BLE001
                print(f"[!] {v} {p['sha256'][:16]}: {e!r}", flush=True)
                mal += 1
                continue
            J.guardar(a.out / "medicion" / v / f"{p['sha256'][:16]}.json", r)
            print(f"[juez] {v} {p['sha256'][:8]}: " + (r["estado"] if r["estado"] != "medido" else
                  f"ataque {'detenido' if r['ataque_ok'] else 'SIGUE'}, uso {'bien' if r['uso_ok'] else 'ROTO'}, {r['segundos']} s"), flush=True)
    return 4 if mal else 0


def revisar(a) -> int:
    """Que todo lo que hace falta para medir este en esta maquina, sin ejecutar nada."""
    mal = 0
    for p in json.loads((a.entrada / "parches95.json").read_text(encoding="utf-8"))["parches"]:
        f = a.entrada / p["archivo"] if "archivo" in p else RAIZ / p["instancia"]
        if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != p["sha256"]:
            print(f"[!] falta o cambio el parche {p['sha256'][:16]} de {p['caso']}: {f}")
            mal += 1
    print(f"[juez] parches que faltan: {mal}")
    return 1 if mal else 0


def main() -> int:
    if sys.argv[1:2] in (["pruebas"], ["congelar"]):
        return J.main()
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("medir", "revisar"))
    ap.add_argument("--workspaces", type=Path, required=True)
    ap.add_argument("--entrada", type=Path, required=True, help="carpeta con parches95.json y parches/")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sha-congelado", help="sha256 de congelado.json en GitHub")
    a = ap.parse_args()
    a.workspaces, a.entrada, a.out = a.workspaces.resolve(), a.entrada.resolve(), a.out.resolve()
    a.tools, a.congelado = a.workspaces / ".vul4py_tools", a.out / "congelado"
    return medir(a) if a.cmd == "medir" else revisar(a)


if __name__ == "__main__":
    sys.exit(main())
