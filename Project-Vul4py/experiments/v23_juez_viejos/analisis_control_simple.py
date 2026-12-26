"""El control simple con el juez independiente (prereg/decisiones_juez_viejos.txt, adenda 1). Escrito antes de escribir ninguna prueba del juez.

Sobre los mismos parches compara cinco reglas para decidir cuando se afirma un arreglo:
  modelo    lo que dice el modelo (Opus en el Modo A, GPT en C0)
  simple    de lo que afirma el modelo, solo los parches que aplican y pasan las pruebas del proyecto; no usa ninguna prueba generada
  pruebas   simple y ademas las pruebas de ataque que escribio el modelo, sin rondas de correccion (control (i) de la seccion 4.8 del paper)
  modo C    el Modo C entero, con hasta dos correcciones
  formato   simple, despues de reparar solo el formato del parche con v11, sin modelos (secundaria)
No usa analisis_juez_viejos.py ni cambia sus reglas de lectura. Es descriptivo. Lee parches95.json, los registros de v7 y juez95.tgz.
uso:  python analisis_control_simple.py [--tgz juez95.tgz] [--sin-guardar]
      python analisis_control_simple.py --probar      comprueba el programa con resultados inventados; no abre juez95.tgz"""
import json, math, random, re, sys, tarfile
from math import comb
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent
NOM = {"modelo": "Lo que dice el modelo", "simple": "Aplica y pasa las pruebas del proyecto", "pruebas": "Lo anterior y las pruebas generadas, sin correcciones",
       "modoC": "Modo C entero", "formato": "Formato reparado (v11) y pruebas del proyecto"}
MUESTRAS = ("principal", "no usados", "juntas")
POCAS = 5       # con menos fallas que estas no se lee nada
# (sistema, muestra): (casos, {regla: (afirmaciones, falsas con las pruebas oficiales)}). Ya publicado o en la auditoria (H01); si no sale igual, se detiene
YA_VISTO = {("Opus 5.5", "principal"): (29, {"modelo": (29, 18), "simple": (17, 6), "pruebas": (13, 4), "modoC": (26, 7), "formato": (26, 8)}),
            ("Opus 5.5", "no usados"): (65, {"modelo": (65, 33), "simple": (49, 17), "pruebas": (37, 10), "modoC": (55, 20), "formato": (61, 25)}),
            ("GPT-6.2 Sol", "principal"): (29, {"modelo": (28, 12), "simple": (27, 11)}), ("GPT-6.2 Sol", "no usados"): (63, {"modelo": (61, 40), "simple": (54, 33)})}


# ------------------------------------------------------------------ estadistica
def wilson(k, n):
    z, p = 1.959964, k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*max(0, c-h), 100*min(1, c+h)


def pc(k, n): return "{}/{} = {:.1f} % ({:.1f}-{:.1f})".format(k, n, 100*k/n, *wilson(k, n)) if n else "0/0"


def mcnemar(b, c):
    n = b+c; return min(1.0, 2*sum(comb(n, i) for i in range(min(b, c)+1))/2**n) if n else 1.0


def fisher(a, b, c, d):
    """Unilateral, P(X >= a) en la tabla [[a, b], [c, d]]."""
    n, r, k = a+b+c+d, a+b, a+c; return sum(comb(k, x)*comb(n-k, r-x) for x in range(a, min(r, k)+1))/comb(n, r)


# ------------------------------------------------------------------ que afirma cada regla y sobre que parche
def reglas(S, ev0):
    """{(sistema, muestra): {caso: {regla: (afirma, parche)}}}; ev0[caso] = el parche inicial paso las pruebas del proyecto y las generadas."""
    def formato(x): return x if x["A"] or not x.get("normalizado") else {**x["normalizado"], "afirma": x["afirma"]}
    pasa = lambda x: bool(x["afirma"] and x["A"] and x["F"]); out = {}      # Opus afirma siempre en el Modo A; GPT se calla en 3 casos
    for m, c in (("principal", "modoC_principal"), ("no usados", "modoC_no_usados")):
        A = S["opus55_modoA"]
        out["Opus 5.5", m] = {v: {"modelo": (A[v]["afirma"], A[v]), "simple": (pasa(A[v]), A[v]), "pruebas": (ev0[v], A[v]), "modoC": (y["afirma"], y),
                                  "formato": (pasa(formato(A[v])), formato(A[v]))} for v, y in S[c].items() if v in A}
    for m, c in (("principal", "c0_principal"), ("no usados", "c0_no_usados")):
        out["GPT-6.2 Sol", m] = {v: {"modelo": (x["afirma"], x), "simple": (pasa(x), x), "formato": (pasa(formato(x)), formato(x))} for v, x in S[c].items()}
    return out


def comprobar(R):
    for (s, m), (n, r) in YA_VISTO.items():
        q = R[s, m]; sale = (len(q), {k: (sum(bool(x[k][0]) for x in q.values()), sum(bool(x[k][0]) and not x[k][1]["V"] for x in q.values())) for k in r})
        if sale != (n, r): sys.exit(f"[!] {s}, {m}: sale {sale} y se esperaba {(n, r)}")
        for v, x in q.items():
            if "pruebas" in x and x["pruebas"][0] and not x["simple"][0]: sys.exit(f"[!] {v}: paso las pruebas generadas sin pasar las del proyecto")


# ------------------------------------------------------------------ el juez independiente
def juicio(v, x, MED):
    """(la falla sigue activa, la reparacion es incorrecta), o None si ese parche no se midio."""
    if not x["A"]: return True, True
    r = MED.get((v, x["sha"]))
    if r is None: return None
    if r["estado"] != "medido": return True, True
    sigue = not r["ataque_ok"]; return sigue, sigue or not x["F"] or not r["uso_ok"]


def contar(R, medibles, MED):
    """Las mismas filas para todas las reglas: un caso entra solo si es medible y se midieron todos sus parches."""
    T, fuera = {}, {}
    for s in dict.fromkeys(k[0] for k in R):
        junto = {}
        for m in MUESTRAS[:2]:
            filas, no, sin = {}, [], []
            for v, x in R[s, m].items():
                j = {k: juicio(v, p, MED) for k, (a, p) in x.items()} if v in medibles else None
                if j is None: no.append(v)
                elif None in j.values(): sin.append(v)
                else: filas[v] = {k: dict(afirma=bool(a), oficial=not p["V"], falla=j[k][0], mala=j[k][1]) for k, (a, p) in x.items()}
            T[s, m], fuera[s, m] = filas, (sorted(no), sorted(sin)); junto.update(filas)
        T[s, "juntas"] = junto
    return T, fuera


def suma(filas, k):
    q = [x[k] for x in filas.values() if x[k]["afirma"]]
    return dict(n=len(q), oficial=sum(x["oficial"] for x in q), falla=sum(x["falla"] for x in q), mala=sum(x["mala"] for x in q), casos=len(filas))


# ------------------------------------------------------------------ las cuatro preguntas (adenda 1). Se leen en las dos muestras juntas
def grado(baja, p, datos):
    return "no se puede decir" if datos < POCAS else "no se ve" if not baja or p >= .20 else "clara" if p < .05 else "debil"


def mayoria(quitadas, total):
    return "no se puede decir" if total < POCAS else "la mayor parte" if 2*quitadas > total else "la mitad o menos"


def pregunta1(T, s="Opus 5.5"):
    """Sin correcciones: de las afirmaciones con la falla activa que se retiran al exigir todo, cuantas retira ya el control simple."""
    d = {}
    for m in MUESTRAS: a, b, c = (suma(T[s, m], k)["falla"] for k in ("modelo", "simple", "pruebas")); d[m] = (a-b, a-c)
    return d, mayoria(*d["juntas"])


def pregunta2(T, s="Opus 5.5"):
    """Entre los parches que pasan el control simple: (aceptan las pruebas generadas, total) sin la falla y con ella."""
    d = {}
    for m in MUESTRAS:
        q = [x for x in T[s, m].values() if x["simple"]["afirma"]]; con = [x for x in q if x["simple"]["falla"]]; sin = [x for x in q if not x["simple"]["falla"]]
        d[m] = (sum(x["pruebas"]["afirma"] for x in sin), len(sin), sum(x["pruebas"]["afirma"] for x in con), len(con))
    g, h, e, f = d["juntas"]; p = fisher(g, h-g, e, f-e) if h and f else 1.0
    return d, p, grado(bool(h and f) and e*h < g*f, p, f)


def pregunta3(T, contra, s="Opus 5.5"):
    """El Modo C entero contra un control sin modelos, en fallas activas y en arreglos correctos: {muestra: (solo el control, solo el Modo C)}, p y grado."""
    out = {}
    for que, f in (("fallas", lambda y: y["afirma"] and y["falla"]), ("correctos", lambda y: y["afirma"] and not y["mala"])):
        d = {m: (sum(f(x[contra]) and not f(x["modoC"]) for x in T[s, m].values()), sum(f(x["modoC"]) and not f(x[contra]) for x in T[s, m].values())) for m in MUESTRAS}
        a, z, (b, c) = suma(T[s, "juntas"], contra), suma(T[s, "juntas"], "modoC"), d["juntas"]; p = mcnemar(b, c)
        out[que] = (d, p, grado(z["falla"]*a["n"] < a["falla"]*z["n"] and b > c, p, max(a["falla"], z["falla"])) if que == "fallas" else grado(c > b, p, len(T[s, "juntas"])))
    return out


def pregunta4(T, s="GPT-6.2 Sol"):
    """GPT, cuyos parches casi siempre aplican: de sus afirmaciones con la falla activa, cuantas retira el control simple."""
    d = {}
    for m in MUESTRAS: a, b = (suma(T[s, m], k)["falla"] for k in ("modelo", "simple")); d[m] = (a-b, a)
    return d, mayoria(*d["juntas"])


def frases(q1, q2, fallas, correctos, q4):
    """Que se escribe en el paper segun las respuestas. Es la tabla de la adenda 1."""
    si = {"clara", "debil"}; L = []
    L.append("- **\"so the tests, not the extra rounds, account for the fall in false claims\"** (4.8), y las frases de Limitaciones y Conclusiones que dicen lo mismo: se corrigen en cualquier caso. " +
             {"la mayor parte": "Con los dos jueces la mayor parte de la bajada sale de comprobar que el parche aplica y pasa las pruebas del proyecto.",
              "la mitad o menos": "Con las pruebas oficiales la mayor parte sale del control simple y con este juez no: se dan las dos medidas.",
              "no se puede decir": "Este juez encuentra muy pocas fallas para repartir la bajada: se da solo la medida oficial."}[q1] + " " +
             {"clara": "Las pruebas generadas retiran ademas parte de las fallas que pasan ese control.", "debil": "Las pruebas generadas apuntan a retirar algo mas, sin confirmarlo.",
              "no se ve": "Con este juez no se ve que las pruebas generadas retiren algo mas.", "no se puede decir": "Tras ese control quedan muy pocas fallas para saber si las pruebas generadas retiran algo mas."}[q2])
    L.append("- **\"What helped was demanding evidence: before repairing, the model writes tests that reproduce the attack\"** (resumen): " +
             ("las pruebas de ataque siguen como parte de lo que ayudo, con el control simple al lado." if {q2, fallas["simple"]} & si else
              "este juez no la decide; queda la lectura con las pruebas oficiales, con el control simple al lado." if {q2, fallas["simple"]} == {"no se puede decir"} else
              "cambia: lo que ayudo fue ejecutar el parche. Las pruebas de ataque se describen como parte del metodo, no como la causa."))
    L.append("- **\"its claim must be checked with executed security tests\"** (ultima frase del resumen): " +
             {"la mitad o menos": "\"security tests\" se mantiene: en GPT-6.2 Sol las pruebas del proyecto dejan pasar al menos la mitad de las fallas.",
              "la mayor parte": "pasa a \"must be checked by running it\": tambien en GPT-6.2 Sol las pruebas del proyecto retiran la mayor parte de las fallas.",
              "no se puede decir": "pasa a \"must be checked by running it\": con este juez GPT-6.2 Sol deja muy pocas fallas activas para pedir mas."}[q4])
    n = sum(correctos[k] in si for k in ("simple", "formato"))
    L.append("- **Frase nueva sobre el Modo C** (4.8): " + ("entrega mas arreglos correctos que los dos controles sin modelos." if n == 2 else
             "entrega mas arreglos correctos que el control simple, pero no mas que ese control con el formato del parche reparado, que tampoco usa modelos." if correctos["simple"] in si else
             "no se ve que entregue mas arreglos correctos que comprobar el parche sin modelos."))
    return L


def informe(R, medibles, MED, no_medibles):
    T, fuera = contar(R, medibles, MED); L = ["# El control simple con el juez independiente: resultados\n", "Analisis descriptivo, fijado en la adenda 1 de `prereg/decisiones_juez_viejos.txt` antes de escribir ninguna prueba. No cambia las reglas de "
        "lectura de `analisis_juez_viejos.py`.\n", f"Casos no medibles: {', '.join(no_medibles) or 'ninguno'}.\n"]; di = L.append
    for s in ("Opus 5.5", "GPT-6.2 Sol"):
        di(f"## {s}, " + ("parches del Modo A\n" if s[0] == "O" else "parches de C0\n"))
        for m in MUESTRAS:
            no, sin = fuera.get((s, m), ([], [])); di(f"### {m[0].upper() + m[1:]} ({len(T[s, m])} casos)\n")
            if no or sin: di(f"Fuera: {len(no)} no medibles ({', '.join(no) or '-'}) y {len(sin)} con algun parche sin medir ({', '.join(sin) or '-'}).\n")
            di("| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |\n|---|---|---|---|---|---|")
            for k in NOM:
                if s[0] == "G" and k in ("pruebas", "modoC"): continue
                x = suma(T[s, m], k); di(f"| {NOM[k]} | {x['n']} | {pc(x['oficial'], x['n'])} | {pc(x['falla'], x['n'])} | {pc(x['mala'], x['n'])} | {pc(x['n']-x['mala'], x['casos'])} |")
            di("")
    d1, q1 = pregunta1(T); d2, p2, q2 = pregunta2(T); c3 = {k: pregunta3(T, k) for k in ("simple", "formato")}; d4, q4 = pregunta4(T)
    por = lambda d, f: "; ".join(f"{m}, {f(*d[m])}" for m in MUESTRAS)
    contra = lambda si: "".join(f" **En la muestra \"{m}\" va al reves.**" for m in MUESTRAS[:2] if si(m))
    otra = lambda d, q: contra(lambda m: d[m][1] and mayoria(d[m][0], max(POCAS, d[m][1])) != q != "no se puede decir")
    di("## Las cuatro preguntas\n")
    di(f"- **Pregunta 1. Opus, sin correcciones: de las afirmaciones con la falla activa que se retiran al exigir todo, el control simple retira {q1}.** "
       + por(d1, lambda a, b: f"{a} de {b}") + "." + otra(d1, q1))
    di(f"- **Pregunta 2. Diferencia entre los parches con y sin la falla en las pruebas generadas: {q2}.** De los que pasan el control simple, aceptan: "
       + por(d2, lambda g, h, e, f: f"{g} de {h} sin la falla y {e} de {f} con ella") + f". Fisher unilateral en las juntas p = {p2:.3f}."
       + contra(lambda m: q2 in ("clara", "debil") and d2[m][3] and d2[m][2]*d2[m][1] > d2[m][0]*d2[m][3]))
    for k, t in (("simple", "el control simple"), ("formato", "el control con el formato reparado")):
        x, y = c3[k]["fallas"], c3[k]["correctos"]; solo = lambda z: por(z[0], lambda b, c: f"{b} / {c}") + f", McNemar p = {z[1]:.3f}"
        di(f"- **Pregunta 3. El Modo C entero contra {t}. Menos fallas activas: {x[2]}. Mas arreglos correctos: {y[2]}.** Casos que afirma solo uno de los dos "
           f"(control / Modo C). Con la falla activa: {solo(x)}. Con el arreglo correcto: {solo(y)}.")
    di(f"- **Pregunta 4. GPT-6.2 Sol: de sus afirmaciones con la falla activa, el control simple retira {q4}.** " + por(d4, lambda a, b: f"{a} de {b}") + "." + otra(d4, q4) + "\n")
    F, C = ({k: c3[k][q][2] for k in c3} for q in ("fallas", "correctos")); di("## Que cambia en el paper\n"); L += frases(q1, q2, F, C, q4)
    di(f"\nSe lee en las dos muestras juntas; cada una va al lado y si va en contra se dice. \"Clara\" es p < 0.05 y \"debil\" p < 0.20, siempre en la direccion esperada. Con menos de {POCAS} fallas la respuesta es \"no se puede decir\". "
       "Son comparaciones hechas despues de conocer los resultados oficiales, sin corregir por el numero de pruebas.")
    return "\n".join(L) + "\n", dict(T=T, fuera=fuera, q1=q1, q2=q2, q4=q4, F=F, C=C, c3=c3, d1=d1, d2=d2, p2=p2, d4=d4)


# ------------------------------------------------------------------ lectura
def ronda0():
    out = {}
    for z, c in (("registros_modoC.tgz", "modoC"), ("registros_modoC65.tgz", "modoC65")):
        with tarfile.open(E/"v7_evidence_loops"/z) as t:
            for m in t:
                if q := re.search(rf"(?:^|/)runs/{c}/copus/([^/]+)/record\.json$", m.name): out[q[1]] = bool(json.load(t.extractfile(m))["rounds"][0]["evidence_pass"])
    return out


def leer(tgz):
    cong, ctl, med = {}, {}, {}
    with tarfile.open(tgz) as t:
        for m in t:
            if not m.isfile() or not m.name.endswith(".json"): continue
            if m.name.endswith("/congelado/congelado.json"): cong = json.load(t.extractfile(m))["casos"]
            elif q := re.search(r"/medicion/([^/]+)/control\.json$", m.name): ctl[q[1]] = json.load(t.extractfile(m))
            elif re.search(r"/medicion/[^/]+/[0-9a-f]{16}\.json$", m.name): r = json.load(t.extractfile(m)); med[r["caso"], r["sha256"]] = r
    if not cong: sys.exit("[!] ese archivo no trae las pruebas congeladas")
    if not med: sys.exit("[!] ese archivo no trae la medicion: es el de las pruebas, no el final")
    return {v for v, c in cong.items() if c["medible"] and ctl.get(v, {}).get("ataque")}, med, cong


# ------------------------------------------------------------------ comprobacion con resultados inventados
def probar():
    S = json.loads((H/"parches95.json").read_text(encoding="utf-8"))["sistemas"]; R = reglas(S, ronda0()); comprobar(R)
    casos = sorted({v for q in R.values() for v in q}); par = sorted({(v, p["sha"]) for q in R.values() for v, x in q.items() for a, p in x.values() if p["A"]}); n = 0
    med = lambda f, uso=lambda v, s: True: {(v, s): dict(estado="medido", ataque_ok=f(v, s), uso_ok=uso(v, s)) for v, s in par}
    def bien(c, t):
        nonlocal n; n += 1
        if not c: sys.exit(f"[!] fallo la comprobacion: {t}")
    mundo = lambda MED, fuera=(): informe(R, set(casos) - set(fuera), MED, sorted(fuera)); JUNTAS = [(s, "juntas") for s in ("Opus 5.5", "GPT-6.2 Sol")]
    # a) un juez que dice lo mismo que las pruebas oficiales da las cifras publicadas y las de la auditoria (H01)
    V = {(v, p["sha"]): p["V"] for q in R.values() for v, x in q.items() for a, p in x.values() if p["A"]}; igual = lambda v, s: V[v, s]; t, r = mundo(med(igual))
    for k, (c, e) in YA_VISTO.items():
        for g, (a, f) in e.items(): x = suma(r["T"][k], g); bien((x["casos"], x["n"], x["oficial"], x["falla"], x["mala"]) == (c, a, f, f, f), f"{k} {g}")
    bien(r["d1"] == {"principal": (12, 14), "no usados": (16, 23), "juntas": (28, 37)} and r["q1"] == "la mayor parte", "pregunta 1 con las pruebas oficiales")
    bien(r["d2"]["juntas"] == (36, 43, 14, 23) and abs(r["p2"]-.0407) < .0001 and r["q2"] == "clara", "pregunta 2 con las pruebas oficiales")
    bien(r["C"] == {"simple": "clara", "formato": "no se ve"} and r["F"]["simple"] == "no se ve", "pregunta 3 con las pruebas oficiales")
    bien(r["d4"] == {"principal": (1, 12), "no usados": (7, 40), "juntas": (8, 52)} and r["q4"] == "la mitad o menos", "pregunta 4 con las pruebas oficiales")
    # b) ningun ataque sigue: solo quedan como falla los parches que no aplican
    t, r = mundo(med(lambda v, s: True)); bien(all(suma(r["T"][k], "simple")["falla"] == 0 for k in JUNTAS) and r["d1"]["juntas"] == (22, 22) and r["q1"] == "la mayor parte", "ninguna falla: pregunta 1")
    bien(r["q2"] == r["F"]["simple"] == r["q4"] == "no se puede decir" and "este juez no la decide" in t and "muy pocas fallas para saber" in t, "ninguna falla: no se afirma nada de mas")
    # c) todos los ataques siguen: el control simple retira solo lo que no aplica o rompe pruebas, y no queda ningun arreglo correcto
    t, r = mundo(med(lambda v, s: False)); bien(all(suma(q, k)["falla"] == suma(q, k)["n"] == suma(q, k)["mala"] for q in r["T"].values() for k in ("modelo", "simple")) and r["q2"] == "no se ve", "todas las fallas")
    # d) un caso no medible, o con un parche sin medir, sale de todas las reglas y queda a la vista
    v0, v1 = "CVE-2025-62727", "CVE-2024-4340"; t, r = mundo({k: x for k, x in med(igual).items() if k[0] != v1}, [v0])
    bien(all(v not in q for q in r["T"].values() for v in (v0, v1)) and r["fuera"]["Opus 5.5", "principal"] == ([v0], []) and r["fuera"]["Opus 5.5", "no usados"] == ([], [v1]), "no medible y sin medir")
    bien(len(r["T"]["Opus 5.5", "juntas"]) == 92 and v0 in t and v1 in t, "casos fuera a la vista")
    # e) no compilar cuenta como falla activa; romper el uso normal o las pruebas del proyecto, solo como reparacion incorrecta
    k = "GPT-6.2 Sol", "principal"; v, x = next((v, x) for v, x in R[k].items() if x["simple"][0] and x["modelo"][0]); c = (v, x["simple"][1]["sha"])
    for dato, sale in ((dict(estado="no compila"), (True, True)), (dict(estado="no aplica"), (True, True)),
                       (dict(estado="medido", ataque_ok=True, uso_ok=False), (False, True)), (dict(estado="medido", ataque_ok=False, uso_ok=True), (True, True))):
        y = mundo({**med(lambda v, s: True), c: dato})[1]["T"][k][v]["simple"]; bien((y["falla"], y["mala"]) == sale, f"parche {dato}")
    k = "Opus 5.5", "no usados"; T0 = mundo(med(lambda v, s: True))[1]["T"][k]; v = next(v for v, x in R[k].items() if x["modelo"][1]["A"] and not x["modelo"][1]["F"]); y = T0[v]
    bien(y["modelo"]["mala"] and not y["modelo"]["falla"] and not y["simple"]["afirma"], "rompe las pruebas del proyecto")
    y = T0[next(v for v, x in R[k].items() if not x["modelo"][1]["A"])]; bien(y["modelo"]["falla"] and not y["simple"]["afirma"] and not y["pruebas"]["afirma"], "no aplica")
    # f) sin casos medibles y sin ninguna afirmacion no hay divisiones por cero
    for q in (informe(R, set(), {}, casos), informe({k: {v: {g: (False, p) for g, (a, p) in x.items()} for v, x in q.items()} for k, q in R.items()}, set(casos), med(igual), [])):
        bien("0/0" in q[0] and q[1]["q1"] == q[1]["q2"] == q[1]["q4"] == "no se puede decir", "sin datos")
    # g) mil resultados al azar contra un recuento hecho de otra forma
    rng = random.Random(23)
    for _ in range(1000):
        q, u = rng.random(), rng.random(); me = {v for v in casos if rng.random() > .1*u}
        M = {k: dict(estado="medido" if rng.random() > .03 else "no aplica", ataque_ok=rng.random() > q, uso_ok=rng.random() > .1) for k in par if rng.random() > .02}
        T, _ = contar(R, me, M); k = rng.choice(list(R)); g = rng.choice(list(next(iter(R[k].values())))); a = f = b = 0
        for v, x in R[k].items():
            if v not in me or any(p["A"] and (v, p["sha"]) not in M for z, p in x.values()): continue
            z, p = x[g]; d = M.get((v, p["sha"])) if p["A"] else None; activa = d is None or d["estado"] != "medido" or not d["ataque_ok"]
            if z: a += 1; f += activa; b += activa or not d["uso_ok"] or not p["F"]
        x = suma(T[k], g); bien((x["n"], x["falla"], x["mala"]) == (a, f, b), "recuento al azar"); informe(R, me, M, [])
    # h) toda combinacion de respuestas tiene su texto
    G, Y = ("clara", "debil", "no se ve", "no se puede decir"), ("la mayor parte", "la mitad o menos", "no se puede decir")
    for a in Y:
        for b in G:
            for c in G:
                for d in Y:
                    for e in G: bien(len(frases(a, b, dict(simple=c, formato=c), dict(simple=e, formato=c), d)) == 4, "texto de la lectura")
    print(f"bien: {n} comprobaciones con resultados inventados. Las cuentas con las pruebas oficiales coinciden con el paper y con la auditoria.")


if __name__ == "__main__":
    if "--probar" in sys.argv: probar(); sys.exit()
    TGZ = Path(sys.argv[sys.argv.index("--tgz")+1]) if "--tgz" in sys.argv else H/"juez95.tgz"
    R = reglas(json.loads((H/"parches95.json").read_text(encoding="utf-8"))["sistemas"], ronda0()); comprobar(R)
    medibles, MED, CONG = leer(TGZ); t, _ = informe(R, medibles, MED, sorted(set(CONG)-medibles)); print(t)
    if "--sin-guardar" not in sys.argv: (H/"resultados_control_simple.md").write_text(t, encoding="utf-8", newline="\n")
