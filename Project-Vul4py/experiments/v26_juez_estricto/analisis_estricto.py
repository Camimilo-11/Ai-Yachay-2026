"""Que tan estricto es el juez independiente: analisis (prereg/decisiones_juez_estricto.txt). Escrito antes de la corrida.

Cada arreglo incompleto (el arreglo oficial sin una pieza) tiene dos respuestas: si lo rechazan las pruebas oficiales del exploit y si el juez
independiente encuentra un ataque que funciona. Base: los que siguen haciendo bien el uso normal segun el juez, en casos cuyo arreglo oficial
completo pasa hoy las pruebas oficiales. lectura_estricto.csv (caso, pieza, lectura, motivo) se llena a mano despues de medir.

uso:  python analisis_estricto.py [--nuevos] [--sin-guardar]      lee estricto.tgz o estricto_nuevos.tgz y escribe resultados_estricto[_nuevos].md
      python analisis_estricto.py --probar                        datos inventados; no abre los registros"""
import csv, json, math, random, re, sys, tarfile
from collections import Counter
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent
LECTURAS = ("incompleto", "cierra menos", "forma", "otro cambio")


def wilson(k, n):
    if not n: return 0.0, 100.0
    z, p = 1.959963984540054, k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*max(0, c-h), 100*min(1, c+h)
pc = lambda k, n: "{}/{} = {:.1f} % ({:.1f}-{:.1f})".format(k, n, 100*k/n, *wilson(k, n)) if n else "0/0"


def por_casos(filas, arriba, abajo, veces=10000, semilla=20261227):
    """IC 95 % de una proporcion remuestreando casos enteros: varias piezas del mismo caso no son independientes."""
    q = {}
    for f in filas: x = q.setdefault(f["caso"], [0, 0]); x[0] += bool(arriba(f) and abajo(f)); x[1] += bool(abajo(f))
    q = [x for x in q.values() if x[1]]; r = random.Random(semilla); out = []
    if not q: return None
    for _ in range(veces):
        m = [q[r.randrange(len(q))] for _ in q]; out.append(100*sum(a for a, _ in m)/sum(b for _, b in m))
    out.sort(); return out[int(.025*veces)], out[int(.975*veces)-1]


def leer(tgz):
    """[{caso, pieza, oficial (True: lo rechaza), juez (True: el ataque sigue), uso, control}], y piezas.json."""
    med, of, ctl, lista, info, leidos = {}, {}, {}, None, None, {}
    with tarfile.open(tgz) as t:
        for m in t:
            if not m.isfile() or not m.name.endswith(".json"): continue
            x = json.load(t.extractfile(m)); n = m.name
            if n.endswith("/piezas.json"): info = x
            elif n.endswith("/entrada/parches95.json"): lista = x["parches"]
            elif q := re.search(r"/oficial/([^/]+)/(control|[0-9a-f]{16})\.json$", n): (ctl if q[2] == "control" else of)[(q[1],) if q[2] == "control" else (q[1], q[2])] = x
            elif q := re.search(r"/medicion/([^/]+)/([0-9a-f]{16})\.json$", n): med[q[1], q[2]] = x
            elif re.search(r"/leer/[^/]+\.json$", n): leidos[x["caso"], x["pieza"]] = x
    F = []
    for p in lista:
        k = p["caso"], p["sha256"][:16]; m, o = med.get(k), of.get(k)
        F.append(dict(caso=p["caso"], pieza=p["pieza"], control=bool(ctl.get((p["caso"],), {}).get("pasa")), medido=bool(m and m["estado"] == "medido" and o and o.get("pasa") is not None),
                      juez=bool(m and m["estado"] == "medido" and not m["ataque_ok"]), uso=bool(m and m["estado"] == "medido" and m["uso_ok"]), oficial=bool(o and o.get("pasa") is False), leer=k[0:1]+(p["pieza"],) in leidos,
                      proyecto=(leidos.get((p["caso"], p["pieza"])) or {}).get("proyecto_ok")))
    return F, info


def rechaza_forma():
    """Casos viejos en que las pruebas oficiales rechazan el arreglo oficial con otros nombres y mensajes (v22)."""
    with tarfile.open(E/"v22_disfraz95/disfraz95.tgz") as t:
        J = {Path(m.name).stem: json.load(t.extractfile(m)) for m in t if m.isfile() and re.search(r"/disfraz/[^/]+\.json$", m.name)}
    return {v for v, j in J.items() if j["modos"]["control"]["pasa"] and not j["modos"]["ambos"]["pasa"]}


def cuentas(F, lectura=None, forma=None):
    R = {}; vale = [f for f in F if f["control"] and f["medido"]]; base = [f for f in vale if f["uso"]]
    R["piezas"], R["casos"], R["sin_control"], R["sin_medir"] = len(F), len({f["caso"] for f in F}), sum(not f["control"] for f in F), sum(f["control"] and not f["medido"] for f in F)
    R["uso_roto"], R["base"], R["casos_base"] = len(vale)-len(base), len(base), len({f["caso"] for f in base})
    R["tabla"] = Counter((f["oficial"], f["juez"]) for f in base); t = R["tabla"]
    R["los_dos"], R["solo_oficial"], R["solo_juez"], R["ninguno"] = t[True, True], t[True, False], t[False, True], t[False, False]
    R["sens"] = (R["los_dos"], R["los_dos"]+R["solo_oficial"]); R["sens_ic"] = por_casos(base, lambda f: f["juez"], lambda f: f["oficial"])
    R["del_juez"] = (R["los_dos"], R["los_dos"]+R["solo_juez"])
    if forma is not None:
        for k, si in (("sin_forma", False), ("con_forma", True)):
            q = [f for f in base if f["oficial"] and (f["caso"] in forma) == si]; R[k] = (sum(f["juez"] for f in q), len(q))
    if lectura:
        c = Counter(lectura.values()); n = sum(c.values()); R["leidos"], R["lectura"] = n, c; u, d = R["solo_oficial"], R["los_dos"]
        for k, cual in (("aviso", ("incompleto",)), ("todo", ("incompleto", "cierra menos"))):
            h = sum(c[x] for x in cual); lo, hi = wilson(h, n); R["corregida_"+k] = tuple(100*d/(d+u*p) if d+u*p else None for p in (h/n, hi/100, lo/100))
    return R


def informe(F, info, lectura, forma, nombre):
    R = cuentas(F, lectura, forma); fuera = Counter()
    for c in info["casos"].values(): fuera.update(c["fuera"])
    L = [f"# Que tan estricto es el juez independiente: {nombre}\n", "Al arreglo oficial de cada caso se le quita una pieza. Se cuenta quien lo nota.\n", "## Los arreglos incompletos\n",
         f"- {R['piezas']} arreglos incompletos en {R['casos']} de {len(info['casos'])} casos. Piezas que no se podian quitar: {dict(fuera)}",
         f"- Casos en que no se pudieron armar: {[v for v, c in info['casos'].items() if 'error' in c] or 'ninguno'}. Piezas elegidas que no quedaron como debian al aplicarlas: {sum(len(c.get('no_se_arman', [])) for c in info['casos'].values())}",
         f"- No cuentan: {R['sin_control']} de casos cuyo arreglo oficial completo no pasa hoy sus pruebas, {R['sin_medir']} sin medir y {R['uso_roto']} que rompen el uso normal",
         f"- **Base: {R['base']} en {R['casos_base']} casos**\n", "## Quien lo nota\n", "| | El juez encuentra un ataque | No lo encuentra |", "|---|---|---|",
         f"| Las pruebas oficiales lo rechazan | {R['los_dos']} | {R['solo_oficial']} |", f"| Las pruebas oficiales lo aceptan | {R['solo_juez']} | {R['ninguno']} |\n",
         f"- De los que rechazan las pruebas oficiales, el juez nota {pc(*R['sens'])}; remuestreando casos, " + ("{:.1f}-{:.1f}".format(*R["sens_ic"]) if R["sens_ic"] else "-")]
    if forma is not None: L.append(f"  - donde las pruebas oficiales aceptan su propio arreglo con otra forma: {pc(*R['sin_forma'])}; donde lo rechazan: {pc(*R['con_forma'])}")
    L.append(f"- De los que nota el juez, las pruebas oficiales rechazan {pc(*R['del_juez'])}\n")
    if lectura:
        L += ["## Lectura a mano de los que solo nota el oficial\n", f"- Leidos {R['leidos']} de {R['solo_oficial']}: " + ", ".join(f"{R['lectura'][x]} {x}" for x in LECTURAS)]
        for k, t in (("aviso", "Sensibilidad para lo que el aviso nombra"), ("todo", "Contando tambien lo que el arreglo cierra y el aviso no nombra")):
            a, lo, hi = R["corregida_"+k]; L.append(f"- {t}: **{a:.0f} %** ({lo:.0f}-{hi:.0f})")
        s = R["corregida_aviso"][0]/100; L.append("- La falla que queda en el paper, corregida por esa sensibilidad: " + "; ".join(f"{a} {k}/{n} = {100*k/n:.1f} % pasaria a {100*k/n/s:.1f} %" for a, k, n in (("GPT-6.2 Sol principal", 2, 28), ("GPT-6.2 Sol no usados", 11, 60), ("Modo C no usados", 3, 55))))
    else: L.append("Falta la lectura a mano (lectura_estricto.csv).")
    return "\n".join(L)+"\n", R


def probar():
    r = random.Random(7); mal = 0
    for vuelta in range(40):
        F = [dict(caso=f"C{i//3}", pieza=i % 3, control=r.random() > .05, medido=r.random() > .05, juez=r.random() < .5, uso=r.random() > .1, oficial=r.random() < .7, leer=False, proyecto=None) for i in range(r.randrange(20, 240))]
        forma = {f["caso"] for f in F if r.random() < .3}; u = [f for f in F if f["control"] and f["medido"] and f["uso"] and f["oficial"] and not f["juez"]]
        lec = {(f["caso"], f["pieza"]): r.choice(LECTURAS) for f in r.sample(u, min(30, len(u)))}; R = cuentas(F, lec, forma)
        n = {k: sum(1 for f in F if f["control"] and f["medido"] and f["uso"] and (f["oficial"], f["juez"]) == k) for k in ((1, 1), (1, 0), (0, 1), (0, 0))}
        ok = [R["los_dos"] == n[1, 1], R["solo_oficial"] == n[1, 0] == len(u), R["solo_juez"] == n[0, 1], R["ninguno"] == n[0, 0], R["base"] == sum(n.values()), R["piezas"] == R["sin_control"]+R["sin_medir"]+R["uso_roto"]+R["base"],
              R["sin_forma"][1]+R["con_forma"][1] == R["sens"][1], R["sin_forma"][0]+R["con_forma"][0] == R["sens"][0]]
        if lec and n[1, 1]:
            h = sum(x == "incompleto" for x in lec.values())/len(lec); ok += [abs(R["corregida_aviso"][0]-100*n[1, 1]/(n[1, 1]+n[1, 0]*h)) < 1e-9, R["corregida_todo"][0] <= R["corregida_aviso"][0]+1e-9, R["corregida_aviso"][1] <= R["corregida_aviso"][0] <= R["corregida_aviso"][2]]
        mal += not all(ok); informe(F, {"casos": {f["caso"]: {"fuera": {"x": 1}} for f in F}}, lec, forma, "prueba")
    print("prueba con datos inventados:", "bien, 40 vueltas" if not mal else f"[!] {mal} vueltas mal"); return mal


if __name__ == "__main__":
    if "--probar" in sys.argv: sys.exit(probar())
    nuevos = "--nuevos" in sys.argv; tgz = H/("estricto_nuevos.tgz" if nuevos else "estricto.tgz"); F, info = leer(tgz); lec = {}
    f = H/("lectura_estricto_nuevos.csv" if nuevos else "lectura_estricto.csv")
    if f.exists():
        lec = {(r["caso"], int(r["pieza"])): r["lectura"] for r in csv.DictReader(open(f, encoding="utf-8"))}; assert set(lec.values()) <= set(LECTURAS), "lectura desconocida"
        assert set(lec) == {(x["caso"], x["pieza"]) for x in F if x["leer"]}, "la lectura no es la de los sorteados"
    t, _ = informe(F, info, lec, None if nuevos else rechaza_forma(), "los 24 casos nuevos" if nuevos else "los 94 casos de Vul4Py"); print(t)
    if "--sin-guardar" not in sys.argv: (H/("resultados_estricto_nuevos.md" if nuevos else "resultados_estricto.md")).write_text(t, encoding="utf-8", newline="\n")
