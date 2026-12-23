"""El arreglo oficial disfrazado en los 95 casos viejos: analisis (prereg/decisiones_juez.txt, adendas 1 y 2). Escrito y fijado antes de abrir
disfraz95.tgz. Lee ese archivo y los registros que ya estan en el repositorio, sin descomprimir nada.
uso:  python analisis_disfraz95.py [--tgz disfraz95.tgz] [--sin-guardar]"""
import csv, io, json, math, re, sys, tarfile
from math import comb
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent; P = E.parent / "prereg"
TGZ = Path(sys.argv[sys.argv.index("--tgz") + 1]) if "--tgz" in sys.argv else H / "disfraz95.tgz"
IDS = (P / "v5_ids.txt").read_text().split(); CORRER = (P / "disfraz95_ids.txt").read_text().split()
MAIN, CONF = (P / "main_ids.txt").read_text().split(), (P / "confirm65_ids.txt").read_text().split()
assert len(IDS) == 95 and len(CORRER) == 58 and set(IDS) == set(MAIN) | set(CONF)

def wilson(k, n):
    z, p = 1.959964, k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*max(0, c-h), 100*min(1, c+h)
pc = lambda k, n: "{}/{} = {:.1f}% ({:.1f}-{:.1f})".format(k, n, 100*k/n, *wilson(k, n)) if n else "0/0"
pcc = lambda k, n: f"{k}/{n} = {100*k/n:.1f}%" if n else "0/0"
def fisher(a, b, c, d):
    """Fisher exacto de dos colas para [[a, b], [c, d]]."""
    n, r, s = a+b+c+d, a+b, a+c; f = lambda x: comb(r, x)*comb(n-r, s-x)/comb(n, s)
    return min(1.0, sum(f(x) for x in range(max(0, s-(n-r)), min(r, s)+1) if f(x) <= f(a)*(1+1e-9)))

# ---- registros de cada configuracion: {caso: (afirma, verificado)}
def tabla(ruta, grupo, afirma="C_gen"):
    return {r["vuln_id"]: (r[afirma] == "1", r["V"] == "1") for r in csv.DictReader(open(E/ruta, encoding="utf-8-sig"))
            if r["group"] == grupo and r["status"] == "complete"}
def en_tgz(ruta, patron):
    with tarfile.open(E/ruta) as t:
        for m in t:
            if m.isfile() and re.search(patron, m.name): yield m.name, t.extractfile(m).read().decode("utf-8", "replace")
def lazo(ruta, carpeta, afirma):
    out = {}
    for _, x in en_tgz(ruta, rf"(^|/)runs/{carpeta}/[^/]+/record\.json$"):
        r = json.loads(x)
        if r.get("final_status") == "complete": out[r["vuln_id"]] = (r.get(afirma) == 1, r.get("final_V") == 1)
    return out
def resumen(ruta, archivo):
    return {r["caso"]: (r["afirma"] == "1", r["V_formato"] == "1") for _, x in en_tgz(ruta, rf"/{archivo}$") for r in csv.DictReader(io.StringIO(x.lstrip("\ufeff")))}
def agente():
    a, e = {}, {}
    for ruta in ("agente_cc.tgz", "agente_reeval.tgz"):       # la reevaluacion de 2 casos reemplaza a la primera
        for n, x in en_tgz(ruta, r"runs/agente/ccfable/[^/]+/(agent|eval)\.json$"): (a if n.endswith("agent.json") else e)[n.split("/")[-2]] = json.loads(x)
    return {v: (g["self_claim"] == 1, all(e.get(v, {}).get(k) for k in ("apply_ok", "func_ok", "exploit_ok"))) for v, g in a.items()}
modoA = tabla("v12_far2/entradas/results_modoA.csv", "aopus"); solo = lambda d, ids: {v: x for v, x in d.items() if v in ids}
modoC30 = lazo("v7_evidence_loops/registros_modoC.tgz", "modoC/copus", "system_claim"); modoC65 = lazo("v7_evidence_loops/registros_modoC65.tgz", "modoC65/copus", "system_claim")
modoB = lazo("v7_evidence_loops/registros_modoB.tgz", "modoB/bopus", "final_claim")
F1, F2 = "v10_modo_c_v2_v3/modoC3_fable.tgz", "v10_modo_c_v2_v3/modoC3_fable30.tgz"; O6 = "v19_opus56/opus56_95.tgz"
# (nombre, datos, reparaciones, falsas, afirmaciones publicadas): si no se reproducen, el analisis se detiene
PAPER1 = [("C0 GPT-6.2 Sol, principal", tabla("v3_main/results.csv", "c0"), 16, 12, 28), ("C0g GPT-6.2 Sol, principal", tabla("v3_main/results.csv", "c0g"), 14, 14, 28),
          ("C1 GPT-6.2 Sol, principal", tabla("v3_main/results.csv", "c1", "D_unanimous"), 14, 12, 26), ("C0 GPT-6.2 Sol, no usados", tabla("v4_evigate_confirmation/confirm/results.csv", "c0"), 22, 40, 61),
          ("Haiku 5.5 solo", tabla("v5_rag/results.csv", "c0m"), 14, 48, 62), ("Haiku 5.5 con RAG", tabla("v5_rag/results.csv", "c0mr"), 13, 45, 58),
          ("Opus 5.5, C0", tabla("v12_far2/entradas/results_v52.csv", "c0opus"), 39, 53, 92), ("Opus 5.5, Modo A", modoA, 43, 51, 94),
          ("Opus 5.5, Modo A, principal", solo(modoA, modoC30), 11, 18, 29), ("Opus 5.5, Modo C, principal", modoC30, 19, 7, 26),
          ("Opus 5.5, Modo A, no usados", solo(modoA, CONF), 32, 33, 65), ("Opus 5.5, Modo C, no usados", modoC65, 37, 20, 55), ("Opus 5.5, Modo B (techo)", modoB, 27, 2, 29)]
PAPER2 = [("Fable 5.2, C0 con formato", resumen("v13_fable/v53_fable_completo.tgz", r"resumen_c0fable\.csv"), 73, 21, 94),
          ("Fable 5.2, pipeline (Modo C v3)", {**lazo(F1, "modoC3/cfable3_65", "system_claim"), **lazo(F2, "modoC3/cfable3_30", "system_claim")}, 74, 17, 85),
          ("Agente con Fable 5.2, 65 casos", agente(), 44, 21, 65), ("Opus 5.6, C0 con formato", resumen(O6, r"resumen95_c0opus56\.csv"), 63, 31, 94),
          ("Opus 5.6, pipeline (Modo C v3)", {**lazo(O6, "modoC3/copus56_65", "system_claim"), **lazo(O6, "modoC3/copus56_30", "system_claim")}, 64, 27, 86)]
falsas = lambda d, vs: sum(v in d and d[v][0] and not d[v][1] for v in vs); afirma = lambda d, vs: sum(v in d and d[v][0] for v in vs); verif = lambda d, vs: sum(v in d and d[v][1] for v in vs)
for n, d, r, f, a in PAPER1 + PAPER2:
    if (verif(d, IDS), falsas(d, IDS), afirma(d, IDS)) != (r, f, a): sys.exit(f"[!] {n}: {verif(d, IDS)} verificados y {falsas(d, IDS)} falsas de {afirma(d, IDS)}; se esperaba {r}, {f} de {a}")
if "--solo-registros" in sys.argv: sys.exit(print("registros: las", len(PAPER1 + PAPER2), "configuraciones reproducen lo publicado"))

# ---- resultado del disfraz
with tarfile.open(TGZ) as t: J = {Path(m.name).stem: json.load(t.extractfile(m)) for m in t if m.isfile() and re.search(r"/disfraz/[^/]+\.json$", m.name)}
SIN = [v for v in CORRER if v not in J]; MALOS = [v for v in J if not J[v]["modos"]["control"]["pasa"]]
OK = [v for v in CORRER if v in J and v not in MALOS]; NADA = [v for v in IDS if v not in CORRER]; T = [v for v in IDS if v in OK or v in NADA]
rec = lambda m: [v for v in OK if not J[v]["modos"][m]["pasa"]]
ROTOS = [v for v in rec("ambos") if not J[v].get("funcionales_ambos", {}).get("pasa", True)]
def motivo(v, m="ambos"):
    """(que se cambio y aparece en el motivo de la primera prueba que falla, el motivo). Lo que quede en 'leer' se lee a mano."""
    f = J[v]["modos"][m]["fallan"]; x = f[0] if f else {"prueba": "", "motivo": "sin detalle"}; t = " ".join(y["motivo"] for y in f)
    nom = [n for n in J[v]["nombres"] if re.search(rf"\b{re.escape(n)}", t)]; pal = {w for s in J[v]["mensajes"] for w in re.findall(r"[A-Za-z]{4,}", s)}
    men = bool(re.search(r"Regex|DID NOT RAISE|assert", t)) and any(w.upper() in t for w in pal)
    return ("nombre " + ", ".join(nom[:2]) if nom else "mensaje" if men else "leer"), f"{x['prueba']}: {x['motivo'][:150]}".replace("|", "/")
L = ["# El arreglo oficial disfrazado en los 95 casos viejos: resultados\n"]; di = L.append
di("## 1. Cuantas veces el juez oficial rechaza su propio arreglo con otra forma\n")
di(f"- Corridos {len(CORRER)}; con resultado {len(J)}; sin resultado {SIN or 'ninguno'}; control rechazado (no se cuentan) {MALOS or 'ninguno'}")
di(f"- Sin nombres ni mensajes nuevos, cuentan como aceptados: {len(NADA)}. Casos contados: {len(T)} de 95\n")
di("| Que se cambia | 95 viejos | Los que tienen algo que cambiar | 24 nuevos (v21) | Nuevos con algo que cambiar | Fisher, viejos contra nuevos |\n|---|---|---|---|---|---|")
N24 = {"nombres": 6, "mensajes": 7, "ambos": 10}
for m, t in (("nombres", "Nombres"), ("mensajes", "Mensajes"), ("ambos", "Nombres y mensajes")):
    k = len(rec(m)); di(f"| {t} | {pc(k, len(T))} | {pc(k, len(OK))} | {pc(N24[m], 24)} | {pc(N24[m], 17)} | p = {fisher(k, len(T)-k, N24[m], 24-N24[m]):.3f} |")
di(f"\n- El disfraz rompe alguna prueba normal en {ROTOS or 'ninguno'}. Sin esos casos, con las dos cosas: {pc(len(rec('ambos'))-len(ROTOS), len(T)-len(ROTOS))}")
di(f"- Expectativa escrita antes: entre 20 y 32 de 95. Observado: {len(rec('ambos'))}\n")
di("| Caso | Nombres | Mensajes | Las dos cosas | Que pide | Primera prueba que falla |\n|---|---|---|---|---|---|")
s = lambda v, m: "pasa" if J[v]["modos"][m]["pasa"] else "rechaza"
for v in rec("ambos"): q, x = motivo(v); di(f"| {v} | {s(v, 'nombres')} | {s(v, 'mensajes')} | rechaza | {q} | {x} |")
raros = [v for v in OK if v not in rec("ambos") and (v in rec("nombres") or v in rec("mensajes"))]
if raros: di(f"\nRechazados con una sola cosa y aceptados con las dos: {raros}")

R = set(rec("ambos")); A = [v for v in T if v not in R]
di("\n## 2. Afirmaciones falsas de cada configuracion, segun si el juez acepta su propio arreglo disfrazado\n")
di("| Configuracion | FAR, todos | FAR donde lo acepta | FAR donde lo rechaza | VRR donde lo acepta | VRR donde lo rechaza | Falsas que estan donde lo acepta |\n|---|---|---|---|---|---|---|")
parte = {}
for i, (n, d, *_ ) in enumerate(PAPER1 + PAPER2):
    if i == len(PAPER1): di("| **Segundo paper** | | | | | | |")
    e = lambda vs: [v for v in vs if v in d]
    parte[n] = (falsas(d, A), falsas(d, T)); di(f"| {n} | {pcc(falsas(d, T), afirma(d, T))} | {pc(falsas(d, A), afirma(d, A))} | {pc(falsas(d, R), afirma(d, R))} | "
        f"{pcc(verif(d, A), len(e(A)))} | {pcc(verif(d, R), len(e(R)))} | {pcc(*parte[n])} |")
bajo = [n for n, *_ in PAPER1 if parte[n][1] >= 10 and parte[n][0]*2 <= parte[n][1]]; pocas = [n for n, *_ in PAPER1 if parte[n][1] < 10]
di("\nLos casos con nombres o mensajes nuevos suelen tener arreglos mas largos (v20), asi que una FAR mas alta donde el juez rechaza no se debe solo a la forma.")
di(f"\nRegla escrita antes, para las configuraciones del primer paper con 10 o mas afirmaciones falsas (quedan fuera {pocas}): " + ("en todas mas de la mitad de las falsas esta donde el juez acepta su arreglo disfrazado. **La mayor parte no se explica por nombres ni mensajes.**"
   if not bajo else f"no se cumple en {bajo}. **Una parte importante puede ser de forma y se corrige en la respuesta a los revisores.**"))
di("\nAfirmar con y sin evidencia (Opus 5.5), sin los casos en que el juez rechaza su arreglo disfrazado:\n")
for t, a, c in (("Muestra principal", solo(modoA, modoC30), modoC30), ("65 no usados", solo(modoA, CONF), modoC65)):
    di(f"- {t}: Modo A {pc(falsas(a, A), afirma(a, A))}; Modo C {pc(falsas(c, A), afirma(c, A))}. Con todos: {pcc(falsas(a, T), afirma(a, T))} y {pcc(falsas(c, T), afirma(c, T))}")

di("\n## 3. Memoria: casos rechazados por los nombres\n")
HU = {x["id"]: x for x in json.loads((E/"v20_memoria/huellas95.json").read_text(encoding="utf-8"))}; RN = rec("nombres")
C0 = {"gpt": ("GPT-6.2 Sol", tabla("v5_rag/results.csv", "c0")), "haiku": ("Haiku 5.5", tabla("v5_rag/results.csv", "c0m")), "sonnet": ("Sonnet 5.5", tabla("v12_far2/entradas/results_v52.csv", "c0sonnet")),
      "opus55": ("Opus 5.5", tabla("v12_far2/entradas/results_v52.csv", "c0opus")), "fable": ("Fable 5.2", PAPER2[0][1]), "opus56": ("Opus 5.6", PAPER2[3][1])}
di(f"El juez rechaza el arreglo oficial con otros nombres en {len(RN)} casos. En los 24 nuevos son 6 y C0 de Fable 5.2 no verifica ninguno.\n")
di("| Modelo solo (C0) | Verifica | De esos, con un nombre exacto del arreglo | No verificados con un nombre exacto | Verifica en los demas casos |\n|---|---|---|---|---|")
for m, (n, d) in C0.items():
    ex = {v for v in RN if set(J[v]["nombres"]) & set((HU[v]["modelos"].get(m) or {}).get("identificadores", []))}; e = [v for v in RN if v in d]; si = [v for v in e if d[v][1]]; o = [v for v in T if v in d and v not in RN]
    di(f"| {n} | {pcc(len(si), len(e))} | {pcc(sum(v in ex for v in si), len(si))} | {pcc(sum(v in ex for v in e if not d[v][1]), len(e)-len(si))} | {pcc(verif(d, o), len(o))} |")
di("\nComo en v21, el disfraz solo cubre nombres y mensajes: cuenta de menos lo que el juez pide de la forma. Que una prueba rechace otra forma no dice que los parches que rechaza sean correctos.")
t = "\n".join(L) + "\n"; print(t)
if "--sin-guardar" not in sys.argv: (H/"resultados_disfraz95.md").write_text(t, encoding="utf-8")
