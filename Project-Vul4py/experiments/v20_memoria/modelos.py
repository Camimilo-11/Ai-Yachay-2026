"""¿La ventaja de Fable 5.2 sobre Opus 5.6 (Modo C v3, 95 casos) aguanta sin los casos con senal de memoria? Analisis posterior
(prereg/decisiones_memoria.txt, adenda 4). Senal: la de alcance.py. uso: V52=... POCS=... python modelos.py"""
import contextlib, io, statistics, sys
from math import comb
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
with contextlib.redirect_stdout(io.StringIO()): import alcance as A
M = A.M; T = list(M.CASOS); F, O = M.MC["fable"], M.MC["opus56"]; sf, so = A.SE["fable"], A.SE["opus56"]; ex = set(M.ex)
def mcn(b, c):
    n = b+c; return 1.0 if n == 0 else min(1.0, 2*sum(comb(n, i) for i in range(min(b, c)+1))/2**n)
def fila(nom, vs):
    b = [v for v in vs if F[v][1] and not O[v][1]]; c = [v for v in vs if O[v][1] and not F[v][1]]
    fa = lambda d: f"{sum(d[v][0] and not d[v][1] for v in vs)}/{sum(d[v][0] for v in vs)}"
    L.append(f"| {nom} | {len(vs)} | {sum(F[v][1] for v in vs)} | {sum(O[v][1] for v in vs)} | {len(b)} | {len(c)} | {mcn(len(b), len(c)):.3f} | {fa(F)} | {fa(O)} |")
    return b
L = ["# Fable 5.2 contra Opus 5.6 (Modo C v3), segun la senal de memoria\n",
     "| Casos | n | Verifica Fable | Verifica Opus 5.6 | Solo Fable | Solo Opus 5.6 | p (McNemar) | Falsas de Fable | Falsas de Opus 5.6 |", "|---|---|---|---|---|---|---|---|---|"]
b = fila("Todos", T)
fila("Sin senal en Fable", [v for v in T if v not in sf]); fila("Sin senal en ninguno de los dos", [v for v in T if v not in sf | so])
fila("Con senal en alguno", [v for v in T if v in sf | so])
fila("Sin los casos en que el juez exige un nombre que no se mostro", [v for v in T if v not in ex]); fila("Casos cuyo fix no inventa nombres", [v for v in T if not M.HU.get(v)])
la = {v: len(A.mas(A.dif(v), True)) for v in T}
L += ["", f"- De los {len(b)} casos que solo verifica Fable, {sum(v in sf for v in b)} tienen senal en Fable y {sum(v in so for v in b)} tambien en Opus 5.6. Sin senal: {', '.join(v for v in b if v not in sf)}",
      f"- Lineas nuevas del fix oficial (mediana): {statistics.median(la[v] for v in T if v in sf):.0f} en los casos con senal en Fable y {statistics.median(la[v] for v in T if v not in sf):.0f} en los demas",
      "- Los filtros por senal dependen de la respuesta del modelo; los dos ultimos, solo del caso."]
t = "\n".join(L) + "\n"; (H/"modelos.md").write_text(t, encoding="utf-8"); print(t)
