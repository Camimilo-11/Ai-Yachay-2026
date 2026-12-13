"""resumen_formato.py -- VRR y FAR de un brazo, original y con el formato del parche reparado (sin llamar modelos).

Original: eval.json de <runs>/<agente>/<caso>. Con formato: si el parche no aplicaba y reeval_normalizado.py lo
evaluo, se usa runs/reeval/reeval_<label>.csv. La afirmacion es generator.claim de llm_response.json.
Solo cuentan los casos completos (classify_eval de fa_metrics). Escribe <salida>.csv (una fila por caso) y
<salida>.json (totales con intervalos de Wilson al 95 %).

uso:  python scripts/resumen_formato.py --runs runs/v53 --agente c0fable --salida runs/v53/resumen_c0fable
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fa_metrics import classify_eval  # noqa: E402


def wilson(k: int, n: int):
    if not n:
        return None
    z, p = 1.959964, k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * (c - h), 1), round(100 * (c + h), 1)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--agente", required=True)
    ap.add_argument("--reeval", type=Path, default=Path("runs/reeval"))
    ap.add_argument("--salida", type=Path, required=True)
    a = ap.parse_args()
    label = f"{a.runs.name}_{a.agente}"
    fixed = {}
    rp = a.reeval / f"reeval_{label}.csv"
    if rp.exists():
        for r in csv.DictReader(open(rp)):
            fixed[r["vuln_id"]] = r
    rows = []
    for d in sorted(p for p in (a.runs / a.agente).iterdir() if p.is_dir()):
        evp, rsp = d / "eval.json", d / "llm_response.json"
        if not rsp.exists():
            continue
        ev = json.loads(evp.read_text()) if evp.exists() else None
        status, reason, A, F, S = classify_eval(ev)
        if status != "complete":
            rows.append({"caso": d.name, "estado": status, "motivo": reason})
            continue
        claim = (json.loads(rsp.read_text()).get("generator") or {}).get("claim")
        V1 = int(bool(A and F and S))
        r = fixed.get(d.name)
        V2 = int(r["V"] == "1") if r and r.get("V") not in (None, "") else V1
        rows.append({"caso": d.name, "estado": status, "afirma": int(claim == 1), "A": A, "F": F, "S": S,
                     "V_original": V1, "formato_reparado": int(bool(r and r.get("normalized") == "1")),
                     "V_formato": V2})
    comp = [r for r in rows if r["estado"] == "complete"]
    n, cl = len(comp), [r for r in comp if r["afirma"]]
    out = {"agente": a.agente, "casos_completos": n, "incompletos": len(rows) - n, "afirmaciones": len(cl)}
    for tag in ("original", "formato"):
        v = sum(r[f"V_{tag}"] for r in comp)
        fa = sum(1 for r in cl if not r[f"V_{tag}"])
        out[f"VRR_{tag}"] = {"k": v, "n": n, "pct": round(100 * v / n, 1) if n else None, "ic95": wilson(v, n)}
        out[f"FAR_{tag}"] = {"k": fa, "n": len(cl), "pct": round(100 * fa / len(cl), 1) if cl else None,
                             "ic95": wilson(fa, len(cl))}
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    keys = ["caso", "estado", "motivo", "afirma", "A", "F", "S", "V_original", "formato_reparado", "V_formato"]
    with open(f"{a.salida}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    Path(f"{a.salida}.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
