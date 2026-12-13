"""tokens_por_llamada.py -- tokens y costo de cada llamada a un modelo, a partir de los registros congelados.

No llama a ningun modelo. Recorre <runs>/<agente>/<caso>/llm_response.json y saca cada llamada registrada
(un diccionario con role, model, input_tokens y output_tokens). Escribe una fila por llamada y un resumen por
agente y modelo. Dos costos:
  costo_api_claude_code  el que Claude Code informa por llamada (total_cost_usd: precio de API, con cache)
  costo_lista            input_tokens * precio_in + output_tokens * precio_out (USD por millon, --precios);
                         input_tokens suma entrada, escritura y lectura de cache al mismo precio: es una aproximacion;
                         el costo de referencia es el de Claude Code

uso:  python scripts/tokens_por_llamada.py --runs runs/v53 --agentes c0fable \
          --precios claude-fable-5-2=8:40 --salida runs/v53/tokens_c0fable
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def calls(obj, path=""):
    if isinstance(obj, dict):
        if {"role", "model", "input_tokens", "output_tokens"} <= set(obj):
            yield path, obj
        for k, v in obj.items():
            yield from calls(v, f"{path}/{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from calls(v, f"{path}[{i}]")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--agentes", required=True)
    ap.add_argument("--precios", default="", help="modelo=in:out separados por coma, USD por millon de tokens")
    ap.add_argument("--salida", type=Path, required=True, help="prefijo: escribe <salida>.csv y <salida>_resumen.csv")
    a = ap.parse_args()
    prices = {}
    for item in filter(None, a.precios.split(",")):
        name, _, p = item.partition("=")
        pin, _, pout = p.partition(":")
        prices[name.strip()] = (float(pin), float(pout))
    rows = []
    for agent in [x.strip() for x in a.agentes.split(",") if x.strip()]:
        for f in sorted((a.runs / agent).glob("*/llm_response.json")):
            js = json.loads(f.read_text())
            seen = set()
            for where, c in calls(js):
                key = (c.get("response_id"), c.get("request_sent_at_utc"), c.get("role"))
                if key in seen:
                    continue
                seen.add(key)
                name = str(c.get("model", "")).split(":")[-1]
                tin, tout = c.get("input_tokens") or 0, c.get("output_tokens") or 0
                pin, pout = prices.get(name, (None, None))
                rows.append({"agente": agent, "caso": f.parent.name, "rol": c.get("role"), "modelo": c.get("model"),
                             "modelo_que_respondio": c.get("model_reported"), "estado": c.get("status"),
                             "input_tokens": tin, "output_tokens": tout, "thinking_tokens": c.get("thinking_tokens"),
                             "latencia_ms": c.get("latency_ms"),
                             "costo_api_claude_code": c.get("api_equivalent_usd"),
                             "costo_lista": round(tin / 1e6 * pin + tout / 1e6 * pout, 6) if pin is not None else None,
                             "donde": where})
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    cols = list(rows[0]) if rows else ["agente"]
    with open(f"{a.salida}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    summ = {}
    for r in rows:
        s = summ.setdefault((r["agente"], r["modelo"]), {"agente": r["agente"], "modelo": r["modelo"], "llamadas": 0,
                                                         "casos": set(), "input_tokens": 0, "output_tokens": 0,
                                                         "costo_api_claude_code": 0.0, "costo_lista": 0.0})
        s["llamadas"] += 1
        s["casos"].add(r["caso"])
        s["input_tokens"] += r["input_tokens"]
        s["output_tokens"] += r["output_tokens"]
        s["costo_api_claude_code"] += r["costo_api_claude_code"] or 0
        s["costo_lista"] += r["costo_lista"] or 0
    out = []
    for s in summ.values():
        s["casos"] = len(s["casos"])
        s["costo_api_claude_code"] = round(s["costo_api_claude_code"], 2)
        s["costo_lista"] = round(s["costo_lista"], 2)
        out.append(s)
    with open(f"{a.salida}_resumen.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["agente", "modelo", "llamadas", "casos", "input_tokens", "output_tokens",
                                           "costo_api_claude_code", "costo_lista"])
        w.writeheader()
        w.writerows(out)
    for s in out:
        print(s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
