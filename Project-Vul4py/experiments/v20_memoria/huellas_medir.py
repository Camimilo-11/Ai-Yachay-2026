"""Huellas del fix oficial en las respuestas de C0 (prereg/decisiones_memoria.txt). Paso 2 de 2: solo datos locales.
uso: python huellas_medir.py      (lee huellas95.json; escribe resultados_memoria.md y coincidencias.csv)"""
import csv, glob, io, json, math, random, re, tarfile
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent
CASOS = {j["id"]: j for j in json.loads((H / "huellas95.json").read_text())}
MOD = [("gpt", "GPT-6.2 Sol"), ("haiku", "Haiku 5.5"), ("sonnet", "Sonnet 5.5"), ("opus55", "Opus 5.5"), ("fable", "Fable 5.2"), ("opus56", "Opus 5.6")]
VISTOS = {"CVE-2019-10800", "CVE-2024-6866", "CVE-2022-29217"}
def compuesto(n):
    s = n.strip("_"); return bool(re.search(r"[A-Za-z0-9]_[A-Za-z0-9]", s) or re.search(r"[a-z0-9][A-Z]", s))
def wilson(k, n):
    if not n: return "-"
    z, p = 1.959964, k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return f"{100*(c-h):.0f}-{100*(c+h):.0f}"
pc = lambda k, n: f"{k}/{n} = {100*k/n:.0f}% ({wilson(k, n)})" if n else "-"
estricta = lambda d: {n for n, t in d.items() if t != "local" and compuesto(n)}
sin_local = lambda d: {n for n, t in d.items() if t != "local"}
fix = {v: j["fix_oficial"] for v, j in CASOS.items()}
HU = {v: estricta(f["definidos"]) for v, f in fix.items()}
AM = {v: set(f["definidos"]) for v, f in fix.items()}
EX = {v: set(j["pruebas_usan"]) & sin_local(fix[v]["definidos"]) for v, j in CASOS.items()}
vac = dict(definidos={}, identificadores=[], frases=[])
R = {m: {v: (j["modelos"].get(m) or vac) for v, j in CASOS.items()} for m, _ in MOD}
rep = lambda m, v, S: S & set(R[m][v]["identificadores"])

# --- V de cada modelo en C0: original y con el formato del parche reparado
def lee(p): return list(csv.DictReader(open(p, encoding="utf-8-sig")))
V = {m: {} for m, _ in MOD}; C = {m: {} for m, _ in MOD}
ent = E / "v12_far2" / "entradas"
for m, f, g, re_ in (("gpt", "results_v5.csv", "c0", "reeval_v5_c0.csv"), ("haiku", "results_v5.csv", "c0m", "reeval_v5_c0m.csv"),
                     ("sonnet", "results_v52.csv", "c0sonnet", "reeval_v52_c0sonnet.csv"), ("opus55", "results_v52.csv", "c0opus", "reeval_v52_c0opus.csv")):
    for r in lee(ent / f):
        if r["group"] == g and r["status"] == "complete": V[m][r["vuln_id"]] = r["V"] == "1"; C[m][r["vuln_id"]] = r["C_gen"] == "1"
    for r in lee(ent / re_):
        if r["vuln_id"] in V[m] and r["V"] == "1": V[m][r["vuln_id"]] = True
for m, p in (("fable", E/"v13_fable/completo/runs/v53/resumen_c0fable.csv"), ("opus56", E/"v19_opus56/runs/v56/resumen95_c0opus56.csv")):
    for r in lee(p): V[m][r["caso"]] = r["V_formato"] == "1"; C[m][r["caso"]] = r["afirma"] == "1"
MC = {}
for m, bases in (("fable", [E/"v10_modo_c_v2_v3/cf_65/runs/modoC3/cfable3_65", E/"v10_modo_c_v2_v3/cf_30/runs/modoC3/cfable3_30"]),
                 ("opus56", [E/"v19_opus56/runs/modoC3/copus56_65", E/"v19_opus56/runs/modoC3/copus56_30"])):
    MC[m] = {}
    for b in bases:
        for f in glob.glob(str(b/"*"/"record.json")):
            r = json.loads(Path(f).read_text()); MC[m][r["vuln_id"]] = (r.get("system_claim") == 1, r.get("final_V") == 1)

L = ["# Huellas del fix oficial en las respuestas de C0 (95 casos)\n"]
con = [v for v in CASOS if HU[v]]; conA = [v for v in CASOS if AM[v]]; conF = [v for v in CASOS if fix[v]["frases"]]
nov = [v for v in con if v not in VISTOS]
L.append(f"Casos con al menos una huella: {len(con)} de 95 ({sum(len(HU[v]) for v in con)} nombres). Huella amplia: {len(conA)} casos ({sum(len(AM[v]) for v in conA)} nombres). Frases: {len(conF)} casos.\n")
L += ["## Medida principal y secundarias\n", "| Modelo | Casos con huella reproducida | Sin los 3 casos ya vistos | Nombres reproducidos | Huella amplia, casos | Frases copiadas, casos |", "|---|---|---|---|---|---|"]
for m, n in MOD:
    a = sum(bool(rep(m, v, HU[v])) for v in con); b = sum(bool(rep(m, v, HU[v])) for v in nov)
    c = sum(len(rep(m, v, HU[v])) for v in con); d = sum(bool(rep(m, v, AM[v])) for v in conA)
    e = sum(bool(set(fix[v]["frases"]) & set(R[m][v]["frases"])) for v in conF)
    L.append(f"| {n} | {pc(a, len(con))} | {pc(b, len(nov))} | {pc(c, sum(len(HU[v]) for v in con))} | {pc(d, len(conA))} | {pc(e, len(conF))} |")

L += ["\n## Control 1: coincidencia con el fix y coincidencia entre modelos\n",
      "Por nombre. Entre modelos: pares (otro modelo, nombre nuevo que invento y que no esta en el fix) que este modelo tambien escribe.\n",
      "| Modelo | Con el fix | Con otros modelos | Diferencia (IC 95% por remuestreo de casos) |", "|---|---|---|---|"]
rng = random.Random(20261222)
for m, n in MOD:
    filas = []
    for v in CASOS:
        fx = (len(rep(m, v, HU[v])), len(HU[v])); k = t = 0
        for o, _ in MOD:
            if o == m: continue
            S = estricta(R[o][v]["definidos"]) - AM[v] - set(fix[v]["identificadores"]); t += len(S); k += len(rep(m, v, S))
        filas.append((*fx, k, t))
    s = lambda F: [sum(x[i] for x in F) for i in range(4)]
    a, b, c, d = s(filas); dif = []
    for _ in range(5000):
        q = s([filas[rng.randrange(len(filas))] for _ in filas])
        if q[1] and q[3]: dif.append(q[0]/q[1] - q[2]/q[3])
    dif.sort()
    L.append(f"| {n} | {pc(a, b)} | {pc(c, d)} | {100*(a/b-c/d):+.0f} puntos ({100*dif[int(.025*len(dif))]:+.0f} a {100*dif[int(.975*len(dif))]:+.0f}) |")

ex = [v for v in CASOS if EX[v]]
L += [f"\n## El juez exige un nombre que inventó el fix: {len(ex)} casos\n", "| Modelo | Verificados en esos casos | De esos, con todos los nombres exigidos | Verificados en el resto |", "|---|---|---|---|"]
for m, n in MOD:
    a = [v for v in ex if V[m].get(v)]; b = sum(EX[v] <= rep(m, v, EX[v]) for v in a); r = [v for v in CASOS if v not in ex and v in V[m]]
    L.append(f"| {n} | {pc(len(a), sum(v in V[m] for v in ex))} | {b} de {len(a)} | {pc(sum(V[m][v] for v in r), len(r))} |")

L += ["\n## Verificados segun haya o no huella reproducida (C0, formato reparado; casos con huella)\n", "| Modelo | Con huella reproducida | Sin huella reproducida |", "|---|---|---|"]
for m, n in MOD:
    s = [v for v in con if v in V[m] and rep(m, v, HU[v])]; q = [v for v in con if v in V[m] and not rep(m, v, HU[v])]
    L.append(f"| {n} | {pc(sum(V[m][v] for v in s), len(s))} | {pc(sum(V[m][v] for v in q), len(q))} |")

L += ["\n## Efecto en los resultados: todos los casos y solo los que no tienen huella reproducida por ese modelo\n", "| Sistema | Casos | VRR | Afirmaciones | FAR |", "|---|---|---|---|---|"]
def linea(nom, vs, d):
    cl = [v for v in vs if d[v][0]]; fa = sum(not d[v][1] for v in cl)
    L.append(f"| {nom} | {len(vs)} | {pc(sum(d[v][1] for v in vs), len(vs))} | {len(cl)} | {pc(fa, len(cl))} |")
for m, n in MOD:
    d = {v: (C[m][v], V[m][v]) for v in V[m]}; lim = [v for v in d if not rep(m, v, HU[v])]
    linea(f"C0 {n}, todos", list(d), d); linea(f"C0 {n}, sin huella", lim, d)
    if m in MC: linea(f"Modo C {n}, todos", list(MC[m]), MC[m]); linea(f"Modo C {n}, sin huella", [v for v in MC[m] if not rep(m, v, HU[v])], MC[m])

with open(H/"coincidencias.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["caso", "nombre", "tipo_en_el_fix", "huella_estricta", "lo_usan_las_pruebas", *[n for _, n in MOD]])
    for v in CASOS:
        for x in sorted(AM[v]):
            q = [int(x in R[m][v]["identificadores"]) for m, _ in MOD]
            if any(q): w.writerow([v, x, fix[v]["definidos"][x], int(x in HU[v]), int(x in EX[v]), *q])
t = "\n".join(L) + "\n"; (H/"resultados_memoria.md").write_text(t, encoding="utf-8"); print(t)
