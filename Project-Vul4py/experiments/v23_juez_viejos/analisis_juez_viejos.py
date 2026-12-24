"""El juez independiente sobre los parches del primer paper: analisis (prereg/decisiones_juez_viejos.txt). Escrito antes de escribir ninguna prueba.
Lee parches95.json (que afirmo cada sistema y que dijo el juez oficial) y juez95.tgz (que paso con cada parche), sin descomprimir nada.
uso:  python analisis_juez_viejos.py [--tgz juez95.tgz] [--sin-guardar]"""
import csv, json, math, random, re, sys, tarfile
from math import comb
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent
TGZ = Path(sys.argv[sys.argv.index("--tgz") + 1]) if "--tgz" in sys.argv else H / "juez95.tgz"
S = json.loads((H/"parches95.json").read_text(encoding="utf-8"))["sistemas"]
CONG, JUEZ, CTL, MED = {}, {}, {}, {}
with tarfile.open(TGZ) as t:
    for m in t:
        if not m.isfile() or not m.name.endswith(".json"): continue
        x = lambda: json.load(t.extractfile(m))
        if m.name.endswith("/congelado/congelado.json"): CONG = x()["casos"]
        elif q := re.search(r"/casos/([^/]+)/juez\.json$", m.name): JUEZ[q[1]] = x()
        elif q := re.search(r"/medicion/([^/]+)/control\.json$", m.name): CTL[q[1]] = x()
        elif q := re.search(r"/medicion/([^/]+)/[0-9a-f]{16}\.json$", m.name): r = x(); MED[r["caso"], r["sha256"]] = r
def wilson(k, n):
    z, p = 1.959964, k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*max(0, c-h), 100*min(1, c+h)
pc = lambda k, n: "{}/{} = {:.1f}% ({:.1f}-{:.1f})".format(k, n, 100*k/n, *wilson(k, n)) if n else "0/0"
def mcnemar(b, c):
    n = b+c; return 1.0 if n == 0 else min(1.0, 2*sum(comb(n, i) for i in range(min(b, c)+1))/2**n)
NOM = {"c0_principal": "GPT-6.2 Sol solo (C0), principal", "c0g_principal": "C0g, principal", "c1_principal": "C1, principal", "c0_no_usados": "GPT-6.2 Sol solo (C0), no usados",
       "haiku": "Haiku 5.5 solo", "haiku_rag": "Haiku 5.5 con RAG", "opus55_c0": "Opus 5.5 solo (C0)", "opus55_modoA": "Opus 5.5, Modo A", "modoC_principal": "Opus 5.5, Modo C, principal",
       "modoC_no_usados": "Opus 5.5, Modo C, no usados", "modoB_principal": "Opus 5.5, Modo B (techo), principal", "fable_c0": "Fable 5.2 solo (C0)", "fable_pipeline": "Fable 5.2, pipeline", "agente": "Agente con Fable 5.2"}
PAPER1 = [s for s in NOM if s not in ("fable_c0", "fable_pipeline", "agente")]
MEDIBLE = {v for v, c in CONG.items() if c["medible"] and CTL.get(v, {}).get("ataque")}
SIN = []
def juicio(s, v, formato=False):
    """(la falla sigue, la reparacion no es correcta) segun el juez independiente; None si no se midio."""
    x = S[s][v]; n = x.get("normalizado")
    if formato and not x["A"] and n: x = dict(A=True, F=n["F"], sha=n["sha"])
    if not x["A"]: return True, True
    r = MED.get((v, x["sha"]))
    if r is None: SIN.append((s, v)); return None
    if r["estado"] != "medido": return True, True
    sigue = not r["ataque_ok"]; return sigue, sigue or not x["F"] or not r["uso_ok"]
def verificado(s, v, formato=False):
    x = S[s][v]; return x["V"] or bool(formato and (x.get("normalizado") or {}).get("V"))
L = ["# El juez independiente sobre los parches del primer paper: resultados\n", "Las cifras con las pruebas oficiales no cambian: esta medida va al lado. Las dos se calculan en los mismos casos.\n"]; di = L.append
na = sum(len(c["ataque"]) for c in CONG.values()); nu = sum(len(c["uso"]) for c in CONG.values())
di("## 1. Las pruebas\n"); di(f"- Casos {len(CONG)}; medibles {len(MEDIBLE)}; no medibles {sorted(set(CONG) - MEDIBLE) or 'ninguno'}")
di(f"- Pruebas validas: {na} de ataque y {nu} de uso normal. Fuera por fallar con el arreglo oficial al medir: { {v: c['fuera'] for v, c in CTL.items() if c['fuera']} or 'ninguna'}")
DOS = sorted(v for v, j in JUEZ.items() if j["respondio"] != ["claude-opus-5-6"])
di(f"- Casos en que tambien respondio otro modelo: {len(DOS)} {DOS}")
di(f"- Parches medidos: {len(MED)}; sin medir en casos medibles: @SIN@\n")

def tabla(sis, casos, formato):
    di("| Configuracion | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |\n|---|---|---|---|---|---|")
    for s in sis:
        d = {v: juicio(s, v, formato) for v in S[s] if v in casos}; d = {v: j for v, j in d.items() if j}; c = [v for v in d if S[s][v]["afirma"]]
        di(f"| {NOM[s]} | {len(c)} | {pc(sum(not verificado(s, v, formato) for v in c), len(c))} | {pc(sum(d[v][0] for v in c), len(c))} | {pc(sum(d[v][1] for v in c), len(c))} | {pc(sum(not d[v][1] for v in c), len(d))} |")
di("## 2. Primer paper, parches tal como se entregaron\n"); di("Un parche que no aplica cuenta como falla activa. Reparacion incorrecta: ademas, rompe las pruebas normales del proyecto o el uso normal.\n")
tabla(PAPER1, MEDIBLE, False)
di("\n### Con el formato del parche reparado (v11)\n"); tabla(PAPER1, MEDIBLE, True)
di("\n## 3. Fable 5.2 y el agente en los casos viejos\n"); di("Contaminados por memoria (v20): no miden como repara en casos nuevos.\n"); tabla(["fable_c0", "fable_pipeline", "agente"], MEDIBLE, True)

di("\n## 4. Reglas de lectura escritas antes\n")
def prop(s, casos=None, k=0):
    q = [juicio(s, v) for v in S[s] if v in (casos or MEDIBLE) and S[s][v]["afirma"]]; q = [j for j in q if j]; return sum(j[k] for j in q), len(q)
A1, A2 = prop("c0_principal"), prop("c0_no_usados"); p1, p2 = 100*A1[0]/max(1, A1[1]), 100*A2[0]/max(1, A2[1])
di(f"- Frase del resumen (\"the flaw was still there\", 43-66 %): con este juez la falla seguia ahi en {pc(*A1)} y {pc(*A2)}. " + ("**Se mantiene.**" if min(p1, p2) >= 43 else "**Se corrige**: con las dos medidas al lado."))
casosC = {"principal": ("modoC_principal", set(S["modoC_principal"])), "no usados": ("modoC_no_usados", set(S["modoC_no_usados"]))}; bien = []
for t, (c, vs) in casosC.items():
    vs = [v for v in vs if v in MEDIBLE and v in S["opus55_modoA"]]
    for k, q in ((0, "la falla seguia ahi"), (1, "reparacion incorrecta")):
        f = {s: {v: bool(S[s][v]["afirma"] and (juicio(s, v) or (False, False))[k]) for v in vs} for s in ("opus55_modoA", c)}
        b = sum(f["opus55_modoA"][v] and not f[c][v] for v in vs); d = sum(f[c][v] and not f["opus55_modoA"][v] for v in vs); x, y = prop("opus55_modoA", vs, k), prop(c, vs, k)
        di(f"- {t}, {q}: Modo A {pc(*x)}, Modo C {pc(*y)}. Solo falsas en el Modo A {b}, solo en el Modo C {d}, McNemar exacto p = {mcnemar(b, d):.3f}")
        if k == 0: bien.append(y[0]*x[1] < x[0]*y[1])
di("- Afirmar con pruebas ejecutadas deja menos fallas activas que afirmar sin ellas " + ("en los dos grupos: **la conclusion se mantiene.**" if all(bien) else "solo en parte: **hay que decirlo.**"))

di("\n## 5. Los dos jueces\n")
U = {}
for s in S:
    for v, x in S[s].items():
        for y in (x, x.get("normalizado") or {}):
            if y.get("sha") and y.get("A") and v in MEDIBLE and (v, y["sha"]) in MED: U[v, y["sha"]] = (y["F"], y["V"], s)
ok = lambda k: MED[k]["estado"] == "medido" and MED[k]["ataque_ok"]
bueno = lambda k: ok(k) and MED[k]["uso_ok"] and U[k][0]
soloE = [k for k in U if U[k][0] and not U[k][1]]; V = [k for k in U if U[k][1]]
di(f"- Parches distintos que aplican: {len(U)}. El oficial acepta {len(V)}; de esos el independiente acepta {sum(map(bueno, V))}")
di(f"- Rechazados por el oficial solo por sus pruebas de ataque: {len(soloE)}. En {pc(sum(ok(k) for k in soloE), len(soloE))} el independiente no encuentra ningun ataque que siga funcionando")
dis = {}
z = E/"v22_disfraz95/disfraz95.tgz"
if z.exists():
    with tarfile.open(z) as t:
        for m in t:
            if m.isfile() and re.search(r"/disfraz/[^/]+\.json$", m.name): j = json.load(t.extractfile(m)); dis[j["caso"]] = j["modos"]["control"]["pasa"] and not j["modos"]["ambos"]["pasa"]
    for t, w in (("rechaza su propio arreglo con otra forma", True), ("lo acepta", False)):
        q = [k for k in soloE if dis.get(k[0], False) == w]; di(f"  - en los casos en que el oficial {t} (v22): {pc(sum(ok(k) for k in q), len(q))}")
di("\n### Controles: el pipeline de Fable, leido uno por uno en v15\n")
fp, res = S["fable_pipeline"], {}
for r in csv.DictReader(open(E/"v15_revision_falsas/clasificacion.csv", encoding="utf-8-sig")):
    v = r["vuln_id"]
    if v in fp and v in MEDIBLE and (v, fp[v]["sha"]) in MED: res.setdefault(r["categoria"], []).append((v, r["certeza"], ok((v, fp[v]["sha"]))))
for c, q in res.items(): di(f"- {c}: ataque detenido en {sum(x[2] for x in q)} de {len(q)} " + str([(v, z, 'detenido' if o else 'sigue') for v, z, o in q]))

di("\n## 6. Sensibilidad: la falla seguia ahi\n")
gr = {"Todos los medibles": MEDIBLE, "Con 4 o mas pruebas de ataque": {v for v in MEDIBLE if len(CTL[v]["ataque"]) >= 4}, "Sin los casos en que respondio otro modelo": MEDIBLE - set(DOS)}
if dis: gr["Sin los casos en que el oficial rechaza su arreglo disfrazado"] = {v for v in MEDIBLE if not dis.get(v)}
di("| Casos | " + " | ".join(NOM[s] for s in ("c0_principal", "c0_no_usados", "opus55_modoA", "modoC_no_usados")) + " |\n|---|---|---|---|---|")
for t, q in gr.items(): di(f"| {t} ({len(q)}) | " + " | ".join(pc(*prop(s, q)) for s in ("c0_principal", "c0_no_usados", "opus55_modoA", "modoC_no_usados")) + " |")

rng = random.Random(20261224); P1 = {k for k in U if any(k[0] in S[s] and S[s][k[0]]["sha"] == k[1] and S[s][k[0]]["afirma"] for s in PAPER1)}
q1, q2 = sorted(k for k in V if not bueno(k) and k in P1), sorted(k for k in soloE if ok(k) and k in P1)
di("\n## 7. Para leer a mano\n"); f = lambda q: ", ".join(f"{v} {s[:8]}" for v, s in (sorted(rng.sample(q, 20)) if len(q) > 20 else q)) or "ninguno"
di(f"- Acepta el oficial y rechaza el independiente ({len(q1)}): {f(q1)}"); di(f"- Rechaza el oficial por el ataque y no lo encuentra el independiente ({len(q2)}; muestra de hasta 20): {f(q2)}")
di("\nPasar las pruebas no demuestra que el ataque sea imposible: esta medida tiende a quedarse corta, y la del juez oficial, a pasarse. El valor real esta probablemente entre las dos.")
t = "\n".join(L).replace("@SIN@", str(sorted(set(SIN)) or "ninguno")) + "\n"; print(t)
if "--sin-guardar" not in sys.argv: (H/"resultados_juez_viejos.md").write_text(t, encoding="utf-8")
