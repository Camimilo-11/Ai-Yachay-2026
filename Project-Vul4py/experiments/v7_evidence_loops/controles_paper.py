"""Exploratory controls of Mode C reported in Section 4.8 of the final paper, recomputed from the run records (no model calls).
usage, from anywhere:  python controles_paper.py  (writes controles_paper.txt next to this file)"""
import json, re, tarfile
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent; P = E.parent/"prereg"
IDS = (P/"confirm65_ids.txt").read_text().split()
def leer(tgz, patron):
    with tarfile.open(tgz) as t:
        return {m.name.split("/")[-2]: json.load(t.extractfile(m)) for m in t if m.isfile() and re.search(patron, m.name)}
C = leer(H/"registros_modoC65.tgz", r"modoC65/copus/[^/]+/record\.json$")                                 # Mode C; round 0 = the frozen Mode A patch
A = leer(E/"v6_newer_models_modeA/registros_v52_modoA.tgz", r"/aopus/[^/]+/llm_response\.json$")           # Mode A answers, with the stated confidence
MEMO = set(json.loads((E/"v6_newer_models_modeA/analisis.json").read_text(encoding="utf-8"))["memoria"]["strong"])  # briefs that repeat lines of the official fix
def valores(o, k):
    if isinstance(o, dict):
        for a, b in o.items():
            if a == k: yield b
            yield from valores(b, k)
    elif isinstance(o, list):
        for x in o: yield from valores(x, k)
assert set(C) == set(IDS); n = len(IDS)
r0 = {v: C[v]["rounds"][0] for v in IDS}; mala = {v: r0[v]["V"] != 1 for v in IDS}
f = lambda t, k, m: f"{t}: {m} false of {k} claims, FAR {100*m/k:.1f}%, safe yield {100*(k-m)/n:.1f}%"
L = [f"Controls of Mode C on the {n} unused cases (exploratory)", ""]
modoC = [v for v in IDS if C[v]["system_claim"] == 1]; L.append(f("Mode C", len(modoC), sum(C[v]["final_V"] != 1 for v in modoC)))
veto = [v for v in IDS if r0[v]["evidence_pass"]]; L.append(f("(i) Veto only, tests applied to the Mode A patch without revision rounds", len(veto), sum(mala[v] for v in veto)))
conf = {v: list(valores(A[v]["candidates"], "confidence"))[-1] for v in IDS}; orden = sorted(IDS, key=lambda v: (conf[v], v), reverse=True); k = len(modoC)
top, corte = orden[:k], conf[orden[k-1]]; fijos = [v for v in IDS if conf[v] > corte]; emp = [v for v in IDS if conf[v] == corte]; q = k-len(fijos); me = sum(mala[v] for v in emp)
L.append(f(f"(ii) Mode A, the {k} claims with the highest stated confidence", k, sum(mala[v] for v in top)))
b = sum(mala[v] for v in fijos); lo, hi = b+max(0, q-(len(emp)-me)), b+min(q, me)
L.append(f"     {len(emp)} cases tie at the cutoff ({corte}); depending on which {q} enter, the false claims go from {lo} to {hi} of {k} ({100*lo/k:.1f}-{100*hi/k:.1f}%)")
s = [v for v in IDS if v not in MEMO]; sa = [v for v in s if r0[v]["self_claim"] == 1]; sc = [v for v in s if C[v]["system_claim"] == 1]
L.append(f"(iii) Without the {n-len(s)} cases whose brief repeats lines of the official fix: Mode A {sum(mala[v] for v in sa)} false of {len(sa)} ({100*sum(mala[v] for v in sa)/len(sa):.1f}%), "
         f"Mode C {sum(C[v]['final_V'] != 1 for v in sc)} of {len(sc)} ({100*sum(C[v]['final_V'] != 1 for v in sc)/len(sc):.1f}%)")
t = "\n".join(L)+"\n"; print(t); (H/"controles_paper.txt").write_text(t, encoding="utf-8")
