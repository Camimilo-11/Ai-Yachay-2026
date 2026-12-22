"""Control 2 (prereg/decisiones_memoria.txt): la misma medida en los casos nuevos, posteriores al corte de Fable.
Escrito antes de correr ningun modelo en los casos nuevos.
1) huellas_extraer.py con nuevos_lote1.csv y nuevos_lote2.csv, --ids nuevos30_ids.txt y fable=<ruta>/c0fable/{id}/patch.diff
2) python huellas_nuevos.py <carpeta con los JSON nuevos> [modelo=fable]      (python huellas_nuevos.py --prueba para probarlo)"""
import json, sys
from math import comb
from pathlib import Path
sys.dont_write_bytecode = True
import contextlib, io
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
with contextlib.redirect_stdout(io.StringIO()): import huellas_medir as M
def fisher(a, b, c, d):
    n, r, k = a+b+c+d, a+b, a+c; p = lambda x: comb(r, x)*comb(n-r, k-x)/comb(n, k); p0 = p(a)
    return min(1.0, sum(p(x) for x in range(max(0, k-(n-r)), min(r, k)+1) if p(x) <= p0*(1+1e-9)))
def cuenta(casos, m):
    out = {}
    for lab, S in (("Huella estricta (principal)", lambda f: M.estricta(f["definidos"])), ("Huella amplia", lambda f: set(f["definidos"]))):
        q = [(S(j["fix_oficial"]), set((j["modelos"].get(m) or M.vac)["identificadores"])) for j in casos]; q = [x for x in q if x[0]]
        out[lab + ", casos"] = (sum(bool(a & b) for a, b in q), len(q)); out[lab + ", nombres"] = (sum(len(a & b) for a, b in q), sum(len(a) for a, _ in q))
    q = [(set(j["fix_oficial"]["frases"]), set((j["modelos"].get(m) or M.vac)["frases"])) for j in casos]; q = [x for x in q if x[0]]
    out["Frases copiadas, casos"] = (sum(bool(a & b) for a, b in q), len(q)); return out
m = "fable"; viejos = list(M.CASOS.values())
nuevos = viejos[::3] if "--prueba" in sys.argv else [json.loads(f.read_text()) for f in sorted(Path(sys.argv[1]).glob("*.json"))]
V, N = cuenta(viejos, m), cuenta(nuevos, m)
L = [f"# Control con casos posteriores al corte ({len(nuevos)} casos nuevos, C0 de Fable 5.2)\n", "| Medida | 95 casos viejos | Casos nuevos | Fisher exacto, dos colas |", "|---|---|---|---|"]
for k in V:
    (a, n), (c, r) = V[k], N[k]
    L.append(f"| {k} | {M.pc(a, n)} | {M.pc(c, r)} | {f'p = {fisher(a, n-a, c, r-c):.4f}' if k.endswith('casos') and r else 'no se prueba: los nombres de un caso no son independientes'} |")
t = "\n".join(L) + "\n"; print(t)
if "--prueba" not in sys.argv: (H/"resultados_nuevos.md").write_text(t, encoding="utf-8")
