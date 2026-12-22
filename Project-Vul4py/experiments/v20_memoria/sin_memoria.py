"""¿Que conclusiones aguantan sin los casos con senal de memoria? Analisis posterior (prereg/decisiones_memoria.txt, adenda 3).
Senal: la de alcance.py para Fable en C0, o la misma medida en el parche del agente. uso: V52=... POCS=... python sin_memoria.py"""
import contextlib, glob, io, json, re, sys
from math import comb
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; E = H.parent; sys.path.insert(0, str(H))
with contextlib.redirect_stdout(io.StringIO()): import alcance as A
M, pc = A.M, A.pc
def mcn(b, c):
    n = b+c; return 1.0 if n == 0 else min(1.0, 2*sum(comb(n, i) for i in range(min(b, c)+1))/2**n)
I65 = [x.strip() for x in (E.parent/"prereg/confirm65_ids.txt").read_text().splitlines() if x.strip()]
ag, sa = {}, set()
for f in glob.glob(str(E/"v17_agente_cc/runs/agente/ccfable/*/agent.json")):
    g = json.load(open(f)); d = Path(f).parent; v = g["vuln_id"]; ev = json.load(open(d/"eval.json")) if (d/"eval.json").exists() else {}
    ag[v] = (g["self_claim"] == 1, bool(ev.get("apply_ok") and ev.get("func_ok") and ev.get("exploit_ok")))
    add = A.mas((d/"patch.diff").read_text(errors="replace")) if (d/"patch.diff").exists() else []
    if len(A.FL[v] & set(add)) >= 3 or M.HU[v] & set(re.findall(r"[A-Za-z_]\w*", "\n".join(add))): sa.add(v)
sf = A.SE["fable"]; c0 = {v: (M.C["fable"][v], M.V["fable"][v]) for v in M.V["fable"]}; mc = M.MC["fable"]
L = ["# Que aguanta sin los casos con senal de memoria (Fable 5.2)\n", f"Casos con senal en los 65: en C0 {len(sf & set(I65))}, en el parche del agente {len(sa)}, en cualquiera {len((sf | sa) & set(I65))}\n"]
f_ = lambda x: x[0] and not x[1]
for tit, sis, I in (("Pipeline contra agente, 65 casos", (("Agente", ag), ("Pipeline", mc)), I65), ("Pipeline contra C0 con formato reparado, 95 casos", (("C0", c0), ("Pipeline", mc)), list(M.CASOS))):
    S = sf | sa if sis[0][0] == "Agente" else sf
    L += [f"\n## {tit}\n", "| Casos | Sistema | VRR | FAR | Falsas solo de ese sistema | p |", "|---|---|---|---|---|---|"]
    for lab, q in (("Todos", I), ("Sin senal", [v for v in I if v not in S]), ("Con senal", [v for v in I if v in S])):
        a, b = sis[0][1], sis[1][1]; x = sum(f_(a[v]) and not f_(b[v]) for v in q); y = sum(f_(b[v]) and not f_(a[v]) for v in q)
        for (n, d), k in zip(sis, (x, y)):
            cl = [v for v in q if d[v][0]]; L.append(f"| {lab} ({len(q)}) | {n} | {pc(sum(d[v][1] for v in q), len(q))} | {pc(sum(not d[v][1] for v in cl), len(cl))} | {k} | {mcn(x, y):.3f} |")
t = "\n".join(L) + "\n"; (H/"sin_memoria.md").write_text(t, encoding="utf-8"); print(t)
