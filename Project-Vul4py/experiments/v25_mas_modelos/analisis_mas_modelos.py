"""Opus 5.5, Sonnet 5.5 y Haiku 5.5 en los 24 casos nuevos: cuatro reglas para decidir cuando se afirma un arreglo (prereg/decisiones_mas_modelos.txt).
Escrito antes de correr ningun modelo y probado con datos inventados y con una corrida simulada.

  palabra   lo que dice el modelo, con el parche tal como lo entrega
  proyecto  de esas, solo las que aplican y pasan las pruebas normales del proyecto
  formato   lo mismo, despues de reparar el formato del parche con un programa
  modoC     el Modo C v3: ademas pruebas de ataque escritas a partir del aviso, y hasta dos correcciones

uso:  tar xzf mas_modelos.tgz -C . ; python analisis_mas_modelos.py [--runs <carpeta runs>] [--sin-guardar]
      python analisis_mas_modelos.py --probar"""
import csv, json, math, random, sys, tarfile
from collections import Counter
from itertools import product
from math import comb
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent
MOD = {"opus55": "Opus 5.5", "sonnet55": "Sonnet 5.5", "haiku55": "Haiku 5.5"}
PEDIDO = {"opus55": "claude-opus-5-5", "sonnet55": "claude-sonnet-5-5", "haiku55": "claude-haiku-5-5"}
PRECIO = {"opus55": (4, 20), "sonnet55": (2, 10), "haiku55": (.1, .5)}        # dolares por millon de tokens de entrada y salida, los de la tabla del paper
REGLAS = {"palabra": "Lo que dice el modelo", "proyecto": "Pasa las pruebas del proyecto", "formato": "Formato reparado y pruebas del proyecto", "modoC": "Modo C"}
SEMILLA = 20261227


# ------------------------------------------------------------------ estadistica
def wilson(k, n):
    z, p = 1.959964, k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*max(0, c-h), 100*min(1, c+h)


def pc(k, n): return "{}/{} = {:.1f} % ({:.1f}-{:.1f})".format(k, n, 100*k/n, *wilson(k, n)) if n else "0/0"


def mcnemar(b, c):
    n = b+c; return min(1.0, 2*sum(comb(n, i) for i in range(min(b, c)+1))/2**n) if n else 1.0


def signos(d):
    """Unilateral exacta: P(suma >= la observada) si en cada caso el signo de la diferencia fuera al azar. El caso entero es la unidad."""
    dist = Counter({0: 1})
    for x in (abs(x) for x in d if x):
        n = Counter()
        for s, k in dist.items(): n[s+x] += k; n[s-x] += k
        dist = n
    return sum(k for s, k in dist.items() if s >= sum(d))/sum(dist.values())


def remuestreo(d, veces=10000):
    """IC 95 % de la media por caso y modelo, remuestreando casos enteros. d = [(suma de diferencias, cuantos modelos)]"""
    r = random.Random(SEMILLA); q = sorted(sum(a for a, _ in m)/sum(b for _, b in m) for m in ([r.choice(d) for _ in d] for _ in range(veces)))
    return 100*q[int(.025*veces)], 100*q[int(.975*veces)-1]


# ------------------------------------------------------------------ leer la corrida
def parche(A, F, V, juez, entero=True):
    """juez = registro de juez.py medir. Un parche que no entra, o entra a medias, deja el codigo como estaba: la falla sigue."""
    if juez.get("estado") in (None, "incompleto"): return None
    dentro = bool(A and entero and juez["estado"] == "medido")
    return {"normal": bool(dentro and F), "V": bool(dentro and V), "ataque": bool(dentro and juez["ataque_ok"]), "uso": bool(dentro and juez["uso_ok"])}


def cargar(R):
    """{modelo: {caso: {regla: {afirma, normal, V, ataque, uso}}}}, y por que faltan los demas casos."""
    leer = lambda f: json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    ids = sorted({x.name for d in ("_baseline", *(f"c0{m}" for m in MOD)) if (R/"mas"/d).exists() for x in (R/"mas"/d).iterdir() if x.is_dir() and x.name[:4] in ("CVE-", "GHSA")}); control = (R/"mas"/"oracle_valid.txt").read_text().split()
    otros = [json.loads(x) for x in (R/"mas"/"otro_modelo.jsonl").read_text().splitlines()] if (R/"mas"/"otro_modelo.jsonl").exists() else []
    X, fuera, extra = {}, {}, {}
    for m in MOD:
        X[m], fuera[m], extra[m] = {}, {}, {}; med = lambda s, v: leer(R/"mas_juez"/"medicion"/f"{m}_{s}"/f"{v}.json")
        ent = {q: leer(R/"mas_modoC3"/f"enteros_{q}.json") for q in (f"c{m}3_mas", f"c0{m}_formato")}
        ent = {k: {v: r["entero"] is not False for v, r in x.items()} for k, x in ent.items()}
        for v in ids:
            d = R/"mas"/f"c0{m}"/v; j = leer(d/"llm_response.json"); r = leer(R/"mas_modoC3"/f"c{m}3_mas"/v/"record.json"); st = list((j.get("stages") or {}).values())
            tok = [(j.get("input_tokens_total") or 0, j.get("output_tokens_total") or 0)] + [(x.get("input_tokens") or 0, x.get("output_tokens") or 0) for x in r.get("rounds", []) if x["round"]]
            extra[m][v] = {"solo": tok[0], "fix": tok[1:], "rondas": len(tok)-1, "pruebas": len(r.get("reproducing_generated_tests") or []), "entrega": r.get("delivered_kind"),
                           "detecta": bool(r) and not r["rounds"][0].get("evidence_pass"), "falla_generada": bool(r) and bool(r["rounds"][0].get("generated_failing"))}
            if v not in control: fuera[m][v] = "no pasa el control en esta maquina"
            elif any("safeguards flagged" in json.dumps(s) for s in st) or "safeguards flagged" in json.dumps(r.get("rounds", [])[-1:]): fuera[m][v] = "lo corto el filtro de seguridad"
            elif any(s.get("model_reported") not in (None, PEDIDO[m]) for s in st) or any(o["caso"] == v and o["pedido"] == PEDIDO[m] for o in otros): fuera[m][v] = "respondio otro modelo"
            elif j.get("generation_status") != "complete": fuera[m][v] = "error de API o sin respuesta"
            elif r.get("final_status") != "complete" or r["rounds"][-1].get("status") == "incomplete": fuera[m][v] = "el Modo C quedo incompleto"
            if v in fuera[m]: continue
            e = leer(d/"eval.json"); n = leer(R/"reeval"/f"mas_c0{m}"/v/"eval.json"); w = r["rounds"][r["delivered_index"]]; dice = (j.get("generator") or {}).get("claim") == 1
            solo = parche(e.get("apply_ok"), e.get("func_ok"), e.get("exploit_ok"), med("c0", v)); rep = (R/"reeval"/f"mas_c0{m}"/v/"patch_normalized.diff").exists()
            form = parche(n.get("apply_ok"), n.get("func_ok"), n.get("exploit_ok"), med("formato", v), ent[f"c0{m}_formato"].get(v, True)) if rep else solo
            mc = parche(w.get("applied"), w.get("functional_ok"), r.get("final_V"), med("modoC", v), ent[f"c{m}3_mas"].get(v, True))
            if None in (solo, form, mc): fuera[m][v] = "sin medir por el juez"; continue
            X[m][v] = {"palabra": {"afirma": dice, **solo}, "proyecto": {"afirma": dice and solo["normal"], **solo}, "formato": {"afirma": dice and form["normal"], **form},
                       "modoC": {"afirma": r["system_claim"] == 1 and ent[f"c{m}3_mas"].get(v, True), **mc}}
    return X, fuera, extra, ids


def fable():
    """Fable 5.2 en los mismos casos, ya publicado en la v16 y la v21. Solo se muestra al lado; no entra en las hipotesis."""
    a, b = tarfile.open(E/"v16_casos_nuevos"/"nuevos.tgz"), tarfile.open(E/"v21_juez"/"juez.tgz"); N = {"a": set(a.getnames()), "b": set(b.getnames())}
    leer = lambda t, k, f: json.loads(t.extractfile(f).read()) if f in N[k] else {}
    ids, X = a.extractfile("runs/nuevos_ids.txt").read().decode().split(), {}
    for v in ids:
        j, e, n = leer(a, "a", f"runs/nuevos/c0fable/{v}/llm_response.json"), leer(a, "a", f"runs/nuevos/c0fable/{v}/eval.json"), leer(a, "a", f"runs/reeval/nuevos_c0fable/{v}/eval.json")
        r = leer(a, "a", f"runs/nuevos_modoC3/cfable3_nuevos/{v}/record.json")
        if not r or r.get("final_status") != "complete" or r["rounds"][-1].get("status") == "incomplete": continue
        med = lambda s: leer(b, "b", f"runs/juez/medicion/{s}/{v}.json"); w = r["rounds"][r["delivered_index"]]; dice = (j.get("generator") or {}).get("claim") == 1; q = n or e
        form = parche(q.get("apply_ok"), q.get("func_ok"), q.get("exploit_ok"), med("c0"))      # la v21 midio el parche de C0 ya reparado
        solo = form if not n else {"normal": False, "V": False, "ataque": False, "uso": False}  # si hubo que repararlo es porque no entraba
        mc = parche(w.get("applied"), w.get("functional_ok"), r.get("final_V"), med("pipeline"))
        if None in (solo, form, mc): continue
        X[v] = {"palabra": {"afirma": dice, **solo}, "proyecto": {"afirma": dice and solo["normal"], **solo}, "formato": {"afirma": dice and form["normal"], **form},
                "modoC": {"afirma": r["system_claim"] == 1, **mc}}
    return X


# ------------------------------------------------------------------ medidas
deja = lambda x: bool(x["afirma"] and not x["ataque"])                                                 # se afirma y el ataque sigue funcionando
bien = lambda x: bool(x["normal"] and x["ataque"] and x["uso"])
falsa = lambda x: bool(x["afirma"] and not x["V"])                                                     # con las pruebas oficiales


def cuenta(casos, k):
    q = [x[k] for x in casos]; c = [x for x in q if x["afirma"]]
    return {"n": len(q), "afirma": len(c), "deja": sum(map(deja, c)), "bien": sum(bien(x) for x in c), "falsa": sum(map(falsa, c)), "V": sum(x["V"] for x in q)}


def pares(X, a, b, f=deja):
    """[(caso, suma sobre modelos de f(a)-f(b), cuantos modelos)]"""
    return [(v, sum(f(X[m][v][a])-f(X[m][v][b]) for m in X if v in X[m]), sum(v in X[m] for m in X)) for v in sorted({v for x in X.values() for v in x})]


def hipotesis(X, a, b):
    d = pares(X, a, b); q = [x for x in d if x[2]]
    return {"d": d, "mas": sum(max(0, x) for _, x, _ in q), "menos": -sum(min(0, x) for _, x, _ in q), "casos": sum(bool(x) for _, x, _ in q), "p": signos([x for _, x, _ in q]),
            "media": 100*sum(x for _, x, _ in q)/max(1, sum(n for *_, n in q)), "ic": remuestreo([(x, n) for _, x, n in q]) if q else (0, 0)}


def informe(X, fuera, extra, ids, F):
    L = ["# Tres modelos mas en los 24 casos nuevos: resultados\n"]; di = L.append; todos = [x for m in X for x in X[m].values()]
    di("Las reglas y las hipotesis se escribieron antes de correr (`prereg/decisiones_mas_modelos.txt`). *Deja la falla*: se afirma un arreglo y alguna prueba de ataque del juez independiente todavia funciona, "
       "o el parche no entra. *Correcto*: entra, pasa las pruebas del proyecto, detiene los ataques y no rompe el uso normal.\n")
    di("## 1. Casos que cuentan\n")
    for m in X: di(f"- {MOD[m]}: {len(X[m])} de {len(ids)}" + ("; fuera: " + ", ".join(f"{v} ({q})" for v, q in fuera[m].items()) if fuera[m] else ""))
    di("\n## 2. Cuantas afirmaciones dejan la falla\n\n| Modelo | Regla | Casos | Afirma | Dejan la falla (juez independiente) | Afirma y es correcto | Falsas (pruebas oficiales) |\n|---|---|---|---|---|---|---|")
    for m, casos in [(MOD[m], list(X[m].values())) for m in X] + [("Los tres juntos", todos)] + ([("Fable 5.2 (ya publicado)", list(F.values()))] if F else []):
        for k, t in REGLAS.items():
            c = cuenta(casos, k); di(f"| {m} | {t} | {c['n']} | {c['afirma']} | {pc(c['deja'], c['afirma'])} | {c['bien']} de {c['n']} | {pc(c['falsa'], c['afirma'])} |")
    di("\n## 3. Las dos hipotesis, en orden y a una cola con 0.05\n")
    h1, h2 = hipotesis(X, "palabra", "modoC"), hipotesis(X, "formato", "modoC"); si1 = h1["p"] < .05; si2 = si1 and h2["p"] < .05
    for n, h, t in ((1, h1, "la palabra del modelo"), (2, h2, "formato reparado y pruebas del proyecto")):
        di(f"- **H{n}**, el Modo C deja la falla menos veces que {t}: {h['mas']} afirmaciones que dejan la falla solo con esa regla, {h['menos']} solo con el Modo C, repartidas en {h['casos']} casos. "
           f"Diferencia por cada 100 casos: {h['media']:.1f} (remuestreo de casos: {h['ic'][0]:.1f} a {h['ic'][1]:.1f}). Prueba exacta por caso: p = {h['p']:.4f}. "
           + (("**Se cumple**" if si1 else "**No se cumple**") if n == 1 else ("**Se cumple**" if si2 else "**No se prueba, porque H1 no se cumple**" if not si1 else "**No se cumple**")) + ".")
    di("\nLos casos que cuentan en cada una: " + "; ".join(f"H{n}: " + (", ".join(f"{v} ({x:+d})" for v, x, _ in h["d"] if x) or "ninguno") for n, h in ((1, h1), (2, h2))) + ".")
    di("\n## 4. Por modelo (secundario, McNemar exacto a dos colas)\n\n| Modelo | Comparacion | Dejan la falla: solo la otra / solo Modo C | p | Correctas y afirmadas: solo Modo C / solo la otra | p |\n|---|---|---|---|---|---|")
    ab = lambda x: bien(x) and x["afirma"]
    for m, Y in [(MOD[m], X[m]) for m in X] + ([("Fable 5.2 (ya publicado)", F)] if F else []):
        for k in ("palabra", "proyecto", "formato"):
            b, c = sum(deja(x[k]) and not deja(x["modoC"]) for x in Y.values()), sum(deja(x["modoC"]) and not deja(x[k]) for x in Y.values())
            g, p = sum(ab(x["modoC"]) and not ab(x[k]) for x in Y.values()), sum(ab(x[k]) and not ab(x["modoC"]) for x in Y.values())
            di(f"| {m} | contra {REGLAS[k].lower()} | {b} / {c} | {mcnemar(b, c):.3f} | {g} / {p} | {mcnemar(g, p):.3f} |")
    di("\n## 5. Que agregan las pruebas de ataque generadas\n")
    q = [(m, v, x) for m in X for v, x in X[m].items() if x["formato"]["afirma"]]; malas = [(m, v, x) for m, v, x in q if deja(x["formato"])]; buenas = [(m, v, x) for m, v, x in q if not deja(x["formato"])]
    di(f"- De los parches que pasan las pruebas del proyecto con el formato reparado, {len(malas)} de {len(q)} dejan la falla. Las pruebas generadas lo notan en {sum(extra[m][v]['falla_generada'] for m, v, _ in malas)}; "
       f"al final el Modo C los corrige en {sum(ab(x['modoC']) for *_, x in malas)}, no afirma en {sum(not x['modoC']['afirma'] for *_, x in malas)} y la deja pasar en {sum(deja(x['modoC']) for *_, x in malas)}")
    di(f"- De los {len(buenas)} que no dejan la falla, el Modo C deja de afirmar {sum(not x['modoC']['afirma'] for *_, x in buenas)}"
       + "".join(f"; {MOD[m]} en {v}, {'sin pruebas generadas que valgan' if not extra[m][v]['pruebas'] else 'las pruebas generadas fallan'}" for m, v, x in buenas if not x["modoC"]["afirma"]))
    di("- Lo que entrega el Modo C: " + "; ".join(f"{MOD[m]} " + ", ".join(f"{k} {n}" for k, n in sorted(Counter(str(extra[m][v]["entrega"]) for v in X[m]).items())) for m in X))
    di("\n## 6. Sensibilidad: las dos hipotesis con otros casos\n\n| Casos | H1: solo palabra / solo Modo C, p | H2: solo formato / solo Modo C, p |\n|---|---|---|")
    sin = lambda ms, vs=(): {m: {v: x for v, x in X[m].items() if v not in vs} for m in ms}
    for t, Y in (("Todos", X), ("Sin Opus 5.5, que tambien escribio las pruebas generadas", sin([m for m in X if m != "opus55"])), ("Sin CVE-2026-113718, sin pruebas generadas que valgan", sin(X, ("CVE-2026-113718",)))):
        f = [hipotesis(Y, k, "modoC") for k in ("palabra", "formato")]; di(f"| {t} | " + " | ".join(f"{h['mas']} / {h['menos']}, p = {h['p']:.4f}" for h in f) + " |")
    di("\n## 7. Llamadas y costo\n\n| Modelo | Correcciones | Tokens de entrada | Tokens de salida | Dolares a precio de lista |\n|---|---|---|---|---|")
    for m in X:
        z = extra[m].values(); i, o = (sum(x["solo"][k]+sum(y[k] for y in x["fix"]) for x in z) for k in (0, 1)); di(f"| {MOD[m]} | {sum(x['rondas'] for x in z)} | {i} | {o} | {(i*PRECIO[m][0]+o*PRECIO[m][1])/1e6:.2f} |")
    di("\n## 8. Caso por caso\n\nC = se afirma y es correcto; F = se afirma y deja la falla; U = se afirma, detiene el ataque y rompe algo; - = no se afirma. En orden: palabra, proyecto, formato, Modo C.\n")
    di("| Caso | " + " | ".join([MOD[m] for m in X] + (["Fable 5.2"] if F else [])) + " |\n|---|" + "---|"*(len(X)+bool(F)))
    letra = lambda x: "-" if not x["afirma"] else "F" if deja(x) else "C" if bien(x) else "U"
    for v in ids: di(f"| {v} | " + " | ".join(" ".join(letra(Y[v][k]) for k in REGLAS) if v in Y else "fuera" for Y in [X[m] for m in X] + ([F] if F else [])) + " |")
    return "\n".join(L)+"\n", (h1, h2, si1, si2)


# ------------------------------------------------------------------ comprobar el programa con datos inventados
def probar():
    r = random.Random(7)
    for _ in range(300):
        d = [r.randint(-3, 3) for _ in range(r.randint(1, 9))]; z = [abs(x) for x in d if x]
        fuerza = sum(sum(s*x for s, x in zip(q, z)) >= sum(d) for q in product((1, -1), repeat=len(z)))/2**len(z); assert abs(signos(d)-fuerza) < 1e-12
    assert signos([1]*5) == 1/32 and signos([]) == 1 and mcnemar(0, 6) == 2/64 and mcnemar(0, 0) == 1
    no = {"estado": "no aplica"}; ok = {"estado": "medido", "ataque_ok": True, "uso_ok": True}; mal = {"estado": "medido", "ataque_ok": False, "uso_ok": True}
    assert parche(1, 1, 1, {}) is None and parche(1, 1, 1, {"estado": "incompleto"}) is None
    assert not any(parche(0, 0, 0, no).values()) and not any(parche(1, 1, 1, ok, False).values()) and all(parche(1, 1, 1, ok).values()) and not parche(1, 1, 1, mal)["ataque"]
    for vez in range(60):
        ids = [f"CVE-0000-{i:04d}" for i in range(24)]; X = {}; extra = {m: {} for m in MOD}; efecto = vez % 3
        for m in MOD:
            X[m] = {}
            for v in ids:
                a, b = r.random() < (.35, .35, .02)[efecto], r.random() < (.35, .02, .02)[efecto]; q = lambda malo, af: {"afirma": af, "normal": True, "V": not malo, "ataque": not malo, "uso": True}
                extra[m][v] = {"solo": (1000, 200), "fix": [(1000, 200)], "rondas": 1, "pruebas": 3, "entrega": "x", "detecta": a, "falla_generada": a}
                if r.random() < .95: X[m][v] = {"palabra": q(a, True), "proyecto": q(a, r.random() < .8), "formato": q(a, True), "modoC": q(b, r.random() < .9)}
        t, (h1, h2, si1, si2) = informe(X, {m: {v: "x" for v in ids if v not in X[m]} for m in MOD}, extra, ids, X["opus55"] if vez % 2 else {})
        x = sum(deja(X[m][v]["palabra"]) and not deja(X[m][v]["modoC"]) for m in X for v in X[m]); y = sum(deja(X[m][v]["modoC"]) and not deja(X[m][v]["palabra"]) for m in X for v in X[m])
        assert h1["mas"]-h1["menos"] == x-y and (not si2 or si1) and 0 <= h1["p"] <= 1 and h1["ic"][0] <= h1["media"]+1e-9 and h1["ic"][1] >= h1["media"]-1e-9
        assert efecto != 1 or si1, "un efecto grande tiene que verse"
    print("bien: la prueba exacta coincide con contar todos los signos en 300 rondas, y el informe sale con 60 corridas inventadas")


if __name__ == "__main__":
    if "--probar" in sys.argv: probar(); sys.exit(0)
    R = Path(sys.argv[sys.argv.index("--runs")+1]) if "--runs" in sys.argv else H/"runs"
    X, fuera, extra, ids = cargar(R); F = fable() if "--sin-fable" not in sys.argv else {}; t, _ = informe(X, fuera, extra, ids, F); print(t)
    if "--sin-guardar" not in sys.argv:
        (H/"resultados_mas_modelos.md").write_text(t, encoding="utf-8")
        with open(H/"por_caso_mas_modelos.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n"); w.writerow(["modelo", "caso", "regla", "afirma", "normal", "ataque_detenido", "uso_bien", "oficial"])
            w.writerows([m, v, k, *(int(x[k][c]) for c in ("afirma", "normal", "ataque", "uso", "V"))] for m in X for v, x in X[m].items() for k in REGLAS)
