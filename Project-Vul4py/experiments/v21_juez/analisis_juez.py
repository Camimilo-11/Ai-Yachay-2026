"""Juez independiente en los casos nuevos: analisis (prereg/decisiones_juez.txt). Escrito y probado con una corrida simulada antes
de correr nada en los casos nuevos.
uso:  tar xzf ../v16_casos_nuevos/nuevos.tgz -C . ; tar xzf juez.tgz -C . ; python analisis_juez.py [--runs <carpeta runs>] [--sin-guardar]"""
import csv, json, math, sys
from collections import Counter
from math import comb
from pathlib import Path
H = Path(__file__).resolve().parent
R = Path(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else H / "runs"
IDS = (R / "nuevos_ids.txt").read_text().split()
leer = lambda f: json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
NOM = {"pipeline": "Pipeline", "agente": "Agente", "c0": "C0 con formato"}
CORREGIDOS_POR_LA_EVIDENCIA = ("CVE-2026-75515", "CVE-2026-123369", "CVE-2026-132277", "CVE-2026-132275")
CONTROLES = ("CVE-2026-75515", "CVE-2026-123369", "CVE-2026-132277")     # C0 sigue vulnerable segun pruebas de ataque validas anteriores
EN_VUL4PY = ("CVE-2026-97688", "CVE-2026-102265", "CVE-2026-102995", "CVE-2026-76825")

def wilson(k, n):
    if not n: return 0.0, 100.0
    z, p = 1.959964, k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*max(0, c-h), 100*min(1, c+h)
def pc(k, n):
    a, b = wilson(k, n); return f"{k}/{n} = {100*k/n:.1f}% ({a:.1f}-{b:.1f})" if n else "0/0"
def mcnemar(b, c):
    n = b+c; return 1.0 if n == 0 else min(1.0, 2*sum(comb(n, i) for i in range(min(b, c)+1))/2**n)

# ---- lo que ya se sabia: afirmacion, veredicto oficial y pruebas normales de cada sistema (mismas reglas que analisis_nuevos.py)
S = {"pipeline": {}, "agente": {}, "c0": {}}
C0 = {r["caso"]: r for r in csv.DictReader(open(R/"nuevos"/"resumen_c0fable.csv")) if r["estado"] == "complete"}
for v in IDS:
    if v in C0:
        e = leer(R/"reeval"/"nuevos_c0fable"/v/"eval.json") or leer(R/"nuevos"/"c0fable"/v/"eval.json")
        S["c0"][v] = dict(claim=C0[v]["afirma"] == "1", V=C0[v]["V_formato"] == "1", normal=bool(e.get("apply_ok") and e.get("func_ok")))
    r = leer(R/"nuevos_modoC3"/"cfable3_nuevos"/v/"record.json")
    if r and r.get("final_status") == "complete" and r["rounds"][-1].get("status") != "incomplete":
        d = r["rounds"][r["delivered_index"]]
        S["pipeline"][v] = dict(claim=r["system_claim"] == 1, V=r["final_V"] == 1, normal=bool(d.get("applied") and d.get("functional_ok")))
    g, e = leer(R/"agente_nuevos"/"ccfable"/v/"agent.json"), leer(R/"agente_nuevos"/"ccfable"/v/"eval.json")
    if g and g.get("status") != "error" and (e.get("env_check") or {}).get("healthy") is not False:
        S["agente"][v] = dict(claim=g["self_claim"] == 1, V=bool(e.get("apply_ok") and e.get("func_ok") and e.get("exploit_ok")),
                              normal=bool(e.get("apply_ok") and e.get("func_ok")))
J = leer(R/"juez"/"congelado"/"congelado.json")["casos"]; DIS = {v: leer(R/"juez"/"disfraz"/f"{v}.json") for v in IDS}
CASO = {v: leer(R/"juez"/"casos"/v/"juez.json") for v in IDS}
for s, d in S.items():
    for v, x in d.items():
        m = leer(R/"juez"/"medicion"/s/f"{v}.json")
        x["medido"] = J[v]["medible"] and m.get("estado") not in (None, "incompleto")
        x["ataque"] = bool(m.get("ataque_ok")); x["uso"] = bool(m.get("uso_ok")); x["fallan"] = m.get("fallan", [])
        x["J"] = x["normal"] and x["ataque"] and x["uso"]        # reparacion correcta segun el juez independiente
        x["JA"] = x["normal"] and x["ataque"]                    # lo mismo sin las pruebas de uso
MED = [v for v in IDS if J[v]["medible"]]

L = [f"# Juez independiente: resultados ({len(IDS)} casos nuevos)\n"]; di = L.append
di("Analisis posterior a los resultados con el juez oficial. La hipotesis original ya quedo descartada con ese juez y aqui no cambia.\n")
# ---- 1. disfraz
di("## 1. El juez oficial frente al arreglo oficial disfrazado\n")
ok = {v: x for v, x in DIS.items() if x and x["modos"]["control"]["pasa"]}
rec = lambda m: [v for v in ok if not ok[v]["modos"][m]["pasa"]]
di(f"- Casos medidos: {len(ok)} de {len(IDS)}" + (f"; sin medir {[v for v in IDS if v not in ok]}" if len(ok) < len(IDS) else ""))
for m, t in (("nombres", "otros nombres"), ("mensajes", "otros mensajes"), ("ambos", "otros nombres y otros mensajes")):
    di(f"- Rechaza el arreglo oficial con {t}: {pc(len(rec(m)), len(ok))}")
rotos = [v for v in rec("ambos") if not (ok[v].get("funcionales_ambos") or {}).get("pasa")]
di(f"- De los rechazados con las dos cosas, el disfraz pasa todas las pruebas normales del proyecto en {len(rec('ambos'))-len(rotos)} de {len(rec('ambos'))}" + (f"; no en {rotos}" if rotos else ""))
di("\n| Caso | Nombres nuevos | Mensajes nuevos | Control | Nombres | Mensajes | Ambos | Primera prueba que falla |\n|---|---|---|---|---|---|---|---|")
for v in IDS:
    x = DIS[v]
    if not x: di(f"| {v} | - | - | sin medir | | | | |"); continue
    q = {m: "pasa" if y["pasa"] else "rechaza" for m, y in x["modos"].items()}; f = x["modos"]["ambos"].get("fallan") or []
    di(f"| {v} | {len(x['nombres'])} | {len(x['mensajes'])} | {q['control']} | {q['nombres']} | {q['mensajes']} | {q['ambos']} | "
       + (f"{f[0]['prueba']}: {f[0]['motivo'][:110]}".replace("|", "/") if f else "") + " |")
def tabla(casos, clave):
    out = ["\n| Sistema | n | Reparaciones | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |", "|---|---|---|---|---|---|---|"]
    for s, d in S.items():
        vs = [v for v in casos if v in d and (clave == "V" or d[v]["medido"])]; cl = [v for v in vs if d[v]["claim"]]; ver = sum(d[v][clave] for v in vs); fa = sum(not d[v][clave] for v in cl)
        a, b = wilson(fa, len(cl)); x, y = wilson(ver, len(vs))
        out.append(f"| {NOM[s]} | {len(vs)} | {ver} = {100*ver/max(1,len(vs)):.1f}% ({x:.1f}-{y:.1f}) | {len(cl)} | {fa} | {100*fa/max(1,len(cl)):.1f}% ({a:.1f}-{b:.1f}) | {100*(len(cl)-fa)/max(1,len(vs)):.1f}% |")
    return out
firmes = [v for v in ok if v not in rec("ambos")]
di(f"\n### Juez oficial solo en los {len(firmes)} casos en que acepta su propio arreglo disfrazado"); L += tabla(firmes, "V")
di(f"\n### Juez oficial en los {len(rec('ambos'))} casos en que lo rechaza"); L += tabla(rec("ambos"), "V")
# ---- 2. juez independiente
di("\n## 2. Juez independiente\n")
nat, nus = sum(len(J[v]["ataque"]) for v in MED), sum(len(J[v]["uso"]) for v in MED)
di(f"- Medibles {len(MED)} de {len(IDS)}" + (f"; no medibles {[v for v in IDS if v not in MED]}" if len(MED) < len(IDS) else "") + f". Pruebas validas: {nat} de ataque y {nus} de uso normal; por caso, de ataque: {dict(sorted(Counter(len(J[v]['ataque']) for v in MED).items()))}")
di(f"- Intentos por caso: {dict(sorted(Counter(c.get('intentos') for c in CASO.values() if c).items()))}. Modelo que respondio: {dict(Counter(x for c in CASO.values() if c for x in c['respondio']))}. Costo equivalente {sum(c.get('usd_equivalente') or 0 for c in CASO.values()):.2f} USD")
di("\nReparacion correcta = aplica, pasa las pruebas normales del proyecto, detiene todos los ataques validos y no rompe el uso normal."); L += tabla(MED, "J")
di("\nSin las pruebas de uso normal (solo ataques):"); L += tabla(MED, "JA")
P = S["pipeline"]; cl = [v for v in MED if v in P and P[v]["medido"] and P[v]["claim"]]; fa = sum(not P[v]["J"] for v in cl); a, b = wilson(fa, len(cl))
di(f"\nPrecision de afirmacion del pipeline con este juez: {100-100*fa/max(1,len(cl)):.1f} % ({100-b:.1f}-{100-a:.1f}), {fa} falsas de {len(cl)}. Regla escrita antes: "
   + ("**la precision observada llega a 90 %**; es un indicio que hay que confirmar en casos no usados" if cl and fa/len(cl) <= .10 else
      "**tampoco se cumple con este juez** (el limite inferior de la FAR supera 10 %)" if a > 10 else "**no concluyente**"))
di("\n### Comparaciones pareadas (McNemar exacto)\n")
for x, y in (("pipeline", "agente"), ("pipeline", "c0"), ("agente", "c0")):
    vs = [v for v in MED if v in S[x] and v in S[y] and S[x][v]["medido"] and S[y][v]["medido"]]
    g = lambda s, v: S[s][v]["J"]; f = lambda s, v: S[s][v]["claim"] and not S[s][v]["J"]
    b1, c1 = sum(g(x, v) and not g(y, v) for v in vs), sum(g(y, v) and not g(x, v) for v in vs); b2, c2 = sum(f(x, v) and not f(y, v) for v in vs), sum(f(y, v) and not f(x, v) for v in vs)
    di(f"- {NOM[x]} contra {NOM[y]} ({len(vs)} casos). Reparaciones: {b1} contra {c1}, p = {mcnemar(b1, c1):.3f}. Afirmaciones falsas: {b2} contra {c2}, p = {mcnemar(b2, c2):.3f}")
# ---- 3. concordancias
di("\n## 3. Los dos jueces\n\n| Sistema | Los dos aceptan | Solo el oficial | Solo el independiente | Los dos rechazan |\n|---|---|---|---|---|")
for s, d in S.items():
    q = Counter((x["V"], x["J"]) for v, x in d.items() if x["medido"]); di(f"| {NOM[s]} | {q[1, 1]} | {q[1, 0]} | {q[0, 1]} | {q[0, 0]} |")
raro = [(NOM[s], v, x["fallan"]) for s, d in S.items() for v, x in d.items() if x["medido"] and x["V"] and not x["J"]]
di(f"\nParches que acepta el oficial y rechaza el independiente (se leen a mano; pruebas demasiado estrictas o ataques que el oficial no cubre): {raro or 'ninguno'}")
FL = H.parent/"v16_casos_nuevos"/"falsas_nuevos.csv"
if FL.exists():
    q = Counter(); mal = []
    for r in csv.DictReader(open(FL)):
        x = S[r["sistema"]].get(r["caso"])
        if x and x["medido"]: q[r["categoria"], x["J"]] += 1; mal += [(NOM[r["sistema"]], r["caso"], r["categoria"], r["certeza"])] if (r["categoria"] == "forma") != x["J"] else []
    n = sum(q.values()); di(f"\nLectura de las afirmaciones falsas (falsas_nuevos.csv) contra lo ejecutado: coinciden {q['forma', True]+q['incompleto', False]} de {n}. Leidas como forma: {q['forma', True]} pasan y {q['forma', False]} no. Leidas como incompletas: {q['incompleto', False]} fallan y {q['incompleto', True]} pasan. Diferencias: {mal or 'ninguna'}")
ctl = {v: (not S["c0"][v]["ataque"]) for v in CONTROLES if v in S["c0"] and S["c0"][v]["medido"]}
di(f"\nControles positivos (C0 sigue vulnerable segun pruebas de ataque validas anteriores): el juez los detecta en {sum(ctl.values())} de {len(ctl)} {ctl}")
# ---- 4. sensibilidad
di("\n## 4. Sensibilidad, afirmaciones falsas con el juez independiente\n\n| Casos | " + " | ".join(NOM.values()) + " |\n|---|---|---|---|")
for t, vs in (("Todos los medibles", MED), ("Con 4 o mas pruebas de ataque validas", [v for v in MED if len(J[v]["ataque"]) >= 4]),
              ("Sin los 4 casos que el pipeline corrigio con sus pruebas", [v for v in MED if v not in CORREGIDOS_POR_LA_EVIDENCIA]),
              ("Sin los repositorios que ya estan en Vul4Py", [v for v in MED if v not in EN_VUL4PY])):
    fila = []
    for d in S.values():
        q = [v for v in vs if v in d and d[v]["medido"] and d[v]["claim"]]; fila.append(pc(sum(not d[v]["J"] for v in q), len(q)))
    di(f"| {t} ({len(vs)}) | " + " | ".join(fila) + " |")
di("\nPasar las pruebas no demuestra que el ataque sea imposible: la FAR de este juez tiende a quedarse corta, y la del juez oficial, a pasarse.")
di("\n## 5. Caso por caso (oficial / independiente; entre parentesis, las pruebas del juez que fallan)\n\n| Caso | Ataque | Uso | " + " | ".join(NOM.values()) + " |\n|---|---|---|---|---|---|")
for v in IDS:
    f = []
    for d in S.values():
        x = d.get(v); f.append("sin resultado" if not x else f"{'si' if x['V'] else 'no'} / {'no medido' if not x['medido'] else 'si' if x['J'] else 'no'}" + ("" if x["claim"] else ", no afirma")
                               + (f" ({', '.join(t.replace('test_', '') for t in x['fallan'])})" if x["fallan"] else "") + ("" if x["normal"] else ", rompe pruebas normales o no aplica"))
    di(f"| {v} | {len(J[v]['ataque'])} | {len(J[v]['uso'])} | " + " | ".join(f) + " |")
t = "\n".join(L) + "\n"; print(t)
if "--sin-guardar" not in sys.argv: (H/"resultados_juez.md").write_text(t, encoding="utf-8")
