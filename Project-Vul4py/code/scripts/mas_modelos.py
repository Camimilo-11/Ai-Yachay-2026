#!/usr/bin/env python3
"""mas_modelos.py -- lo que rodea a la corrida de Opus 5.5, Sonnet 5.5 y Haiku 5.5 en los 24 casos nuevos (prereg/decisiones_mas_modelos.txt).

  medias     un parche de C0 que el evaluador aplico solo en parte cuenta como que no aplica (regla de la v24): se guarda su evaluacion como
             eval_medias.json y eval.json pasa a decir apply_ok = false, para que la reparacion de formato y el Modo C lo traten asi
  enteros    comprueba que entraron enteros los parches que entrego el Modo C y los de formato reparado
  correr     lanza otro script sin cambiarlo, con dos cuidados: si el filtro de seguridad del modelo corta una peticion, no se repite (no es una
             falla de la red); y si Claude Code contesta con un modelo que no es el pedido, se anota en runs/mas/otro_modelo.jsonl
  juez       las pruebas congeladas del juez independiente (scripts/juez.py, sin cambios) sobre los parches de estos modelos

uso (desde ~/vul4py): ver scripts/run_mas_modelos.sh"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import aplicar_entero as AE  # noqa: E402
import juez as J  # noqa: E402

NADA = {"apply_ok": False, "func_ok": False, "exploit_ok": False}
FILTRO = "safeguards flagged"       # asi empieza el aviso: "API Error: <modelo>'s safeguards flagged this message."


def leer(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def entregado(a, m: str, v: str) -> Optional[Path]:
    """El parche que entrego el Modo C, como en juez.py. None si el caso quedo incompleto."""
    base = a.modoc / f"c{m}3_mas" / v
    r = leer(base / "record.json")
    if not r or r.get("final_status") != "complete" or r["rounds"][-1].get("status") == "incomplete":
        return None
    d = r["rounds"][r["delivered_index"]]
    if d["round"]:
        return base / f"round{d['round']}" / "patch.diff"
    return (a.modoc / f"c{m}3_mas_r0n" if "normalized" in (r.get("delivered_kind") or "") else a.runs / f"c0{m}") / v / "patch.diff"


def correr(argv) -> None:
    import os
    import runpy
    from datetime import datetime, timezone
    import multiagent as M
    cc_run, llamar = M._cc_run, M._call_claude_code

    async def una(cc, model, system, user, timeout):
        r = await cc_run(cc, model, system, user, timeout)
        if r["kind"] == "error" and FILTRO in (r["text"] + r["stderr"]):
            raise M.StageError(f"{model.spec}: {FILTRO} ({r['text'][:200]})", [])
        return r

    async def anotada(ctx, role, model, messages):
        r = await llamar(ctx, role, model, messages)
        if r.get("model_reported") != model.name:
            with open("runs/mas/otro_modelo.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"caso": os.environ.get("MAS_CASO"), "pedido": model.name, "respondio": r.get("model_reported"),
                                     "script": argv[0], "sesion": r.get("response_id"), "utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}) + "\n")
        return r
    M._cc_run, M._call_claude_code = una, anotada
    sys.argv = [str(HERE / argv[0])] + argv[1:]
    runpy.run_path(sys.argv[0], run_name="__main__")


def medias(a) -> int:
    f = a.runs / f"medias_c0{a.modelo}.json"
    out: Dict[str, Any] = leer(f) or {}
    for v in J.ids(a):
        d = a.runs / f"c0{a.modelo}" / v
        e, p = leer(d / "eval.json"), d / "patch.diff"
        if v in out or not e or not p.exists() or not p.read_text(errors="replace").strip():
            continue
        r = AE.revisar((a.workspaces / v / "vulnerable").resolve(), p) if e.get("apply_ok") else {"aplica": False, "entero": None}
        if r["aplica"] and r["entero"] is False:
            J.guardar(d / "eval_medias.json", e)
            J.guardar(d / "eval.json", {**e, **NADA, "notes": "el evaluador lo aplico a medias (aplicar_entero.py)"})
        out[v] = r
        J.guardar(f, out)
    print(f"[mas] c0{a.modelo}: a medias {[v for v, r in out.items() if r['entero'] is False] or 'ninguno'}", flush=True)
    return 0


def enteros(a) -> int:
    """Entraron enteros los parches que entrego el Modo C y los que tienen el formato reparado?"""
    m = a.modelo
    for que, donde in ((f"c{m}3_mas", lambda v: entregado(a, m, v)),
                       (f"c0{m}_formato", lambda v: a.reeval / f"{a.runs.name}_c0{m}" / v / "patch_normalized.diff")):
        f = a.modoc / f"enteros_{que}.json"
        out: Dict[str, Any] = leer(f) or {}
        for v in J.ids(a):
            p = donde(v)
            if v in out or p is None or not p.exists() or not p.read_text(errors="replace").strip():
                continue
            out[v] = AE.revisar((a.workspaces / v / "vulnerable").resolve(), p)
            J.guardar(f, out)
        print(f"[mas] {que}: a medias {[v for v, r in out.items() if r['entero'] is False] or 'ninguno'}", flush=True)
    return 0


def juez(a) -> int:
    """juez.medir sin cambios; solo se le dice cuales son los sistemas y donde esta el parche de cada uno."""
    def parche(_, sistema: str, v: str) -> Optional[Path]:
        m, que = sistema.split("_")
        if que == "modoC":
            return entregado(a, m, v)
        p = a.runs / f"c0{m}" / v / "patch.diff"
        if que == "c0":
            return p if (a.runs / f"c0{m}" / v / "eval.json").exists() else None
        q = a.reeval / f"{a.runs.name}_c0{m}" / v / "patch_normalized.diff"      # solo existe si al parche se le reparo el formato
        return q if q.exists() else None
    J.SISTEMAS = tuple(f"{m}_{q}" for m in a.modelos.split(",") for q in ("c0", "formato", "modoC"))
    J.parche = parche
    return J.medir(a)


if __name__ == "__main__":
    if sys.argv[1:2] == ["correr"]:
        correr(sys.argv[2:])
        sys.exit(0)
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("medias", "enteros", "juez"))
    ap.add_argument("--ids-file", type=Path, required=True)
    ap.add_argument("--workspaces", type=Path, required=True)
    ap.add_argument("--runs", type=Path, default=Path("runs/mas"))
    ap.add_argument("--modoc", type=Path, default=Path("runs/mas_modoC3"))
    ap.add_argument("--reeval", type=Path, default=Path("runs/reeval"))
    ap.add_argument("--out", type=Path, default=Path("runs/mas_juez"))
    ap.add_argument("--modelo")
    ap.add_argument("--modelos", default="opus55,sonnet55,haiku55")
    a = ap.parse_args()
    for k in ("workspaces", "runs", "modoc", "reeval", "out"):
        setattr(a, k, getattr(a, k).resolve())
    a.tools = a.workspaces / ".vul4py_tools"
    J.preparar()
    sys.exit({"medias": medias, "enteros": enteros, "juez": juez}[a.cmd](a))
