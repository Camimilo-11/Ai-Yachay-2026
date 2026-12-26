"""Parches aplicados a medias: analisis (prereg/decisiones_parches_a_medias.txt). Escrito antes de la corrida.

Dos lecturas de lo mismo:
  medida      como salio: vale lo que el evaluador de Vul4Py dio por aplicado. Es lo publicado y lo que fijo la v23
  corregida   el evaluador exige el parche entero. Tal como se entrego, un parche a medias no aplica: el arreglo no cuenta y un sistema que
              comprueba antes de afirmar (control simple, pruebas generadas, Modo C) no afirma. Con el formato reparado vale el parche entero
Las cifras medidas salen de papers/final/auditoria (los registros crudos) y de los scripts fijos de la v23, que no se modifican.

uso:  python analisis_medias.py [--tgz medias.tgz] [--sin-guardar]        escribe resultados_medias.md
      python analisis_medias.py --probar                                  resultados inventados; no abre medias.tgz"""
import copy, csv, importlib.util, json, re, sys, tarfile
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; V23 = H.parent/"v23_juez_viejos"; sys.path.insert(0, str(H.parents[1]/"papers/final/revision/auditoria"))
from valores_revision import Grupo, aplica, completo, fisher, mcnemar, pareada, valores_revision
_e = importlib.util.spec_from_file_location("control_simple", V23/"analisis_control_simple.py"); cs = importlib.util.module_from_spec(_e); _e.loader.exec_module(cs)
CONF = {"sonnet55_c0": ("Sonnet 5.5, C0", "so"), "sonnet55_modoA": ("Sonnet 5.5, Modo A", "soA"), "opus55_c0": ("Opus 5.5, C0", "op"), "opus55_modoA": ("Opus 5.5, Modo A", "opA")}
SOLAS = {"c0g_principal": ("GPT-6.2 Sol, C0g, principal", "c0g"), "haiku": ("Haiku 5.5", "hai"), "haiku_rag": ("Haiku 5.5 con RAG", "rag")}
NOM23 = {"c0_principal": "GPT-6.2 Sol solo (C0), principal", "c0g_principal": "C0g, principal", "c1_principal": "C1, principal", "c0_no_usados": "GPT-6.2 Sol solo (C0), no usados", "haiku": "Haiku 5.5 solo",
         "haiku_rag": "Haiku 5.5 con RAG", "opus55_c0": "Opus 5.5 solo (C0)", "opus55_modoA": "Opus 5.5, Modo A", "modoC_principal": "Opus 5.5, Modo C, principal", "modoC_no_usados": "Opus 5.5, Modo C, no usados",
         "modoB_principal": "Opus 5.5, Modo B, principal", "fable_c0": "Fable 5.2 solo (C0)", "fable_pipeline": "Fable 5.2, pipeline", "agente": "Agente con Fable 5.2"}
FUERZA = {"no se puede decir": 0, "no se ve": 0, "debil": 1, "clara": 2}
nada = dict(A=False, F=False, S=False, V=False)


# ------------------------------------------------------------------ que paso con cada parche entero
def leer(tgz):
    """{k: datos de la lista + entero + oficial (A, F, S, V, o None si no se completo) + sha del reparado + juez independiente}."""
    ev, nor, med, conf = {}, {}, {}, None
    with tarfile.open(tgz) as t:
        for m in t:
            if not m.isfile(): continue
            if m.name.endswith("medias/confirmacion.json"): conf = json.load(t.extractfile(m))
            elif q := re.search(r"/reeval/src_(\w+)/[^/]+/eval\.json$", m.name): ev[q[1]] = json.load(t.extractfile(m))
            elif re.search(r"/juez/entrada/parches95\.json$", m.name): nor = {p["k"]: p["sha256"] for p in json.load(t.extractfile(m))["parches"]}
            elif re.search(r"/juez/medicion/[^/]+/[0-9a-f]{16}\.json$", m.name): r = json.load(t.extractfile(m)); med[r["caso"], r["sha256"]] = r
    if conf is None: sys.exit("[!] medias.tgz no trae confirmacion.json")
    for k, p in conf.items():
        e = ev.get(k); bien = p["entero"] is False and completo(e)
        p.update(oficial=dict(A=bool(e["apply_ok"]), F=bool(e["func_ok"]), S=bool(e["exploit_ok"]), V=bool(e["apply_ok"] and e["func_ok"] and e["exploit_ok"])) if bien else None, reparado=nor.get(k), juez=med.get((p["caso"], nor.get(k))))
    return conf


def por_sistema(P):
    out = {}
    for p in P.values():
        if p["entero"] is False:
            for s in p["sistemas"]: out.setdefault(s, {})[p["caso"]] = p
    return out


# ------------------------------------------------------------------ las pruebas oficiales
def estricta(g, M, comprueba=False):
    return Grupo({v: {**x, **nada, "dice": x["dice"] and not comprueba} if v in M else x for v, x in g.filas.items()}, g.costo)


def entera(g, M):
    """Con el formato reparado: donde el parche quedo a medias, lo que dio entero. Si no se completo, se deja como estaba."""
    return Grupo({v: {**x, **M[v]["oficial"]} if v in M and M[v]["oficial"] else x for v, x in g.filas.items()}, g.costo)


def iniciales(N):
    """El primer parche de cada configuracion de la Tabla 9: (medida, corregida, cuantos a medias). Sale de barrido.csv."""
    out = {}; malos = [r for r in csv.DictReader(open(H/"barrido.csv", encoding="utf-8")) if r["resultado"] == "a medias"]
    for s, d in (("sonnet55_c0", "v52/c0sonnet"), ("sonnet55_modoA", "modoA/asonnet"), ("opus55_c0", "v52/c0opus"), ("opus55_modoA", "modoA/aopus")):
        g = getattr(N, CONF[s][1]).ini; M = {r["caso"] for r in malos if f"runs/{d}__initial/{r['caso']}/patch.diff" in r["donde"]} | {r["caso"] for r in malos if f"runs/{d}/{r['caso']}/patch_initial.diff" in r["donde"]}
        out[s] = (g, estricta(g, M), sum(v in M for v in g.filas))
    return out


def oficiales(N, D):
    """Todo lo que el paper dice con el formato reparado o con los controles de la seccion 4.8, en las dos lecturas."""
    A, C, O = D.get("opus55_modoA", {}), {**D.get("modoC_no_usados", {}), **D.get("modoC_principal", {})}, {"medida": {}, "corregida": {}}
    m, c = O["medida"], O["corregida"]
    for s, (_, n) in {**CONF, **SOLAS}.items(): m[n], c[n] = getattr(N, n), estricta(getattr(N, n), D.get(s, {}))
    for s, (_, n) in CONF.items(): m[n+"_fmt"] = getattr(N, n+"_fmt"); c[n+"_fmt"] = entera(m[n+"_fmt"], D.get(s, {}))
    for k in (30, 65, 94):
        a, y, z = (getattr(N, f"{q}{k}") for q in ("A", "veto", "C")); casos = z.filas
        m[f"A{k}"], m[f"simple{k}"], m[f"veto{k}"], m[f"C{k}"], m[f"fmt{k}"] = a, a.con(aplica), y, z, m["opA_fmt"].solo(casos).con(aplica)
        c[f"A{k}"], c[f"veto{k}"], c[f"C{k}"], c[f"fmt{k}"] = estricta(a, A), estricta(y, A, True), estricta(z, C, True), c["opA_fmt"].solo(casos).con(aplica); c[f"simple{k}"] = c[f"A{k}"].con(aplica)
    for x in (m, c):
        x["op_gpt"], x["brief"], x["brief_so"], x["C_fmt"] = pareada(x["op_fmt"], N.gpt), pareada(x["opA_fmt"], x["op_fmt"]), pareada(x["soA_fmt"], x["so_fmt"]), pareada(x["C94"], x["fmt94"])
        q = {v: f for v, f in x["simple94"].filas.items() if f["dice"]}; si = lambda V: (sum(x["veto94"].filas[v]["dice"] for v, f in q.items() if f["V"] == V), sum(f["V"] == V for f in q.values()))
        x["generadas"] = (*si(True), *si(False)); a, b, d, e = x["generadas"]; x["p_generadas"] = fisher(a, b-a, d, e-d)
    return O


# ------------------------------------------------------------------ el juez independiente
def corregir23(S, ev0, MED, D):
    """Las entradas de la v23 en la lectura corregida: a medias = no aplica, y con el formato reparado vale el parche entero."""
    S, MED, ev0 = copy.deepcopy(S), dict(MED), dict(ev0)
    for s, q in S.items():
        for v, p in D.get(s, {}).items():
            if v not in q: continue
            x = q[v]; x.update(A=False, F=False, V=False); o = p["oficial"]
            if o and o["A"] and p["reparado"]: x["normalizado"] = dict(A=True, F=o["F"], V=o["V"], sha=p["reparado"])
            if p["juez"]: MED[v, p["reparado"]] = p["juez"]
            if s.startswith("modoC"): x["afirma"] = False
            if s == "opus55_modoA": ev0[v] = False
    return S, ev0, MED


def tabla23(S, MED, medibles):
    """{sistema: (casos, afirmaciones, activas, incorrectas, activas con formato, incorrectas con formato)}."""
    out = {}
    for s, q in S.items():
        n = a = 0; r = [0]*4
        for v, x in q.items():
            y = x if x["A"] or not x.get("normalizado") else {**x["normalizado"], "afirma": x["afirma"]}; j, f = cs.juicio(v, x, MED), cs.juicio(v, y, MED)
            if v not in medibles or j is None or f is None: continue
            n += 1; a += x["afirma"]; r = [z + (x["afirma"] and w) for z, w in zip(r, (*j, *f))]
        out[s] = (n, a, *r)
    return out


def evidencia(S, MED, medibles):
    """La regla de la evidencia de la v23: fallas activas afirmadas en el Modo A y en el Modo C, por muestra, y McNemar."""
    out = {}
    for m, c in (("principal", "modoC_principal"), ("no usados", "modoC_no_usados")):
        A = S["opus55_modoA"]; vs = [v for v in S[c] if v in medibles and v in A]; f = {k: {v: bool(q[v]["afirma"] and (cs.juicio(v, q[v], MED) or (0,))[0]) for v in vs} for k, q in (("A", A), ("C", S[c]))}
        n = {k: sum(bool(q[v]["afirma"]) for v in vs) for k, q in (("A", A), ("C", S[c]))}; b, d = sum(f["A"][v] and not f["C"][v] for v in vs), sum(f["C"][v] and not f["A"][v] for v in vs)
        out[m] = (sum(f["A"].values()), n["A"], sum(f["C"].values()), n["C"], b, d, mcnemar(b, d))
    return out


# ------------------------------------------------------------------ el informe
def informe(N, P, S, ev0, medibles, MED):
    D = por_sistema(P); O = oficiales(N, D); S2, ev2, MED2 = corregir23(S, ev0, MED, D); L = ["# Parches aplicados a medias: resultados\n",
        "Lecturas fijadas en `prereg/decisiones_parches_a_medias.txt` antes de la corrida. **Medida**: como salio con el evaluador de Vul4Py. **Corregida**: el evaluador exige el parche entero.\n"]; di = L.append
    pc = cs.pc; letras = lambda o: "no se completo" if o is None else "".join(k if o[k] else "-" for k in "AFSV"); jz = lambda r: "-" if not r else r["estado"] if r["estado"] != "medido" else ("ataque detenido" if r["ataque_ok"] else "el ataque sigue") + ("" if r["uso_ok"] else ", uso roto")
    malos = [p for p in P.values() if p["entero"] is False]; di("## 1. Los parches\n")
    di(f"- En los entornos reales: {len(malos)} a medias, {sum(bool(p['entero']) for p in P.values())} enteros, {sum(not p['aplica'] for p in P.values())} no aplican y {sum(p['aplica'] and p['entero'] is None for p in P.values())} sin comparar, de {len(P)} mirados")
    h = [p for p in malos if p["oficial"]]; antes = {p["k"]: p for p in malos}; di(f"- Enteros, las pruebas oficiales aceptan {sum(p['oficial']['V'] for p in h)} de {len(h)}. Sin completar: {[p['k']+' '+p['caso'] for p in malos if not p['oficial']] or 'ninguno'}")
    q = [p for p in malos if p["juez"]]; sig = lambda r: r["estado"] != "medido" or not r["ataque_ok"]; w = [p for p in q if (p["caso"], p["sha256"]) in MED]
    di(f"- Juez independiente, {len(w)} parches de la v23: a medias la falla seguia activa en {sum(sig(MED[p['caso'], p['sha256']]) for p in w)}; enteros, en {sum(sig(p['juez']) for p in w)}\n")
    di("| | Caso | Quien lo entrego | Entero, pruebas oficiales | Juez, a medias | Juez, entero |\n|---|---|---|---|---|---|")
    for k, p in antes.items(): di(f"| {k} | {p['caso']} | {', '.join(p['sistemas'])} | {letras(p['oficial'])} | {jz(MED.get((p['caso'], p['sha256'])))} | {jz(p['juez'])} |")
    di("\nA: aplica. F: pasa las pruebas del proyecto. S: pasa las de ataque. V: las tres.\n\n## 2. Pruebas oficiales\n")
    di("| Configuracion | Casos | A medias | Verificados: medida | corregida | formato, v11 | formato, corregida | Falsas: medida | corregida | formato, v11 | formato, corregida |\n|---|---|---|---|---|---|---|---|---|---|---|")
    m, c = O["medida"], O["corregida"]; r1, r2 = (lambda g: f"{g.ver} = {g.VRR:.1f} %"), (lambda g: f"{g.falsas}/{g.dice} = {g.FAR:.1f} %")
    for s, (t, n) in {**CONF, **SOLAS}.items():
        f = [m.get(n+"_fmt"), c.get(n+"_fmt")]; di(f"| {t} | {m[n].n} | {sum(v in m[n].filas for v in D.get(s, {}))} | {r1(m[n])} | {r1(c[n])} | " + " | ".join(r1(g) if g else "-" for g in f) + f" | {r2(m[n])} | {r2(c[n])} | " + " | ".join(r2(g) if g else "-" for g in f) + " |")
    di("\nEn las demas configuraciones del paper no hay parches finales a medias, o el sistema no afirmo con ellos.\n"); I = iniciales(N)
    di("- Primer parche, tal como se entrego (no depende de esta corrida): " + "; ".join(f"{CONF[s][0]}, {n} a medias de {g.n}, verificados {g.ver} y {e.ver}, falsas {g.falsas}/{g.dice} = {g.FAR:.1f} % y {e.falsas}/{e.dice} = {e.FAR:.1f} %" for s, (g, e, n) in I.items()))
    q = [(p, t, n) for p in malos for s, (t, n) in CONF.items() if s in p["sistemas"] and p["caso"] not in m[n].filas]; di("- Casos que habian quedado fuera de la tabla por no completarse y tenian el parche a medias: " + (", ".join(f"{p['caso']} ({t}), entero {letras(p['oficial'])}" for p, t, n in q) or "ninguno"))
    di("\n### Con el formato reparado\n")
    for t, k in (("Opus C0 contra GPT-6.2 Sol C0", "op_gpt"), ("Opus, Modo A contra C0", "brief"), ("Sonnet, Modo A contra C0", "brief_so")):
        di(f"- {t}: " + "; ".join(f"{l}, {x[k].ver_a} y {x[k].ver_b} verificados en {x[k].n} casos, solo uno de los dos {x[k].solo_a} / {x[k].solo_b}, McNemar p = {mcnemar(x[k].solo_a, x[k].solo_b):.4f}" for l, x in O.items()))
    di("\n### Los controles de la seccion 4.8 (Opus, Modo A y Modo C)\n"); di("| Regla para afirmar | Muestra | Falsas: medida | corregida | Rendimiento seguro: medida | corregida |\n|---|---|---|---|---|---|")
    for t, k in (("Lo que dice el modelo", "A"), ("Aplica y pasa las pruebas del proyecto", "simple"), ("Lo anterior y las pruebas generadas", "veto"), ("Modo C entero", "C"), ("Formato reparado y pruebas del proyecto", "fmt")):
        for n, z in ((30, "principal"), (65, "no usados"), (94, "juntas")): a, b = m[f"{k}{n}"], c[f"{k}{n}"]; di(f"| {t} | {z} | {pc(a.falsas, a.dice)} | {pc(b.falsas, b.dice)} | {a.seguro:.1f} % | {b.seguro:.1f} % |")
    di("\n- Las pruebas generadas, entre los parches que pasan el control simple: " + "; ".join("{}, aceptan {} de {} correctos y {} de {} malos, Fisher unilateral p = {:.3f}".format(l, *x["generadas"], x["p_generadas"]) for l, x in O.items()))
    di("- El Modo C contra el formato reparado con las pruebas del proyecto: " + "; ".join(f"{l}, {x['C94'].ver} y {x['fmt94'].ver} verificados de {x['C94'].n}, solo uno de los dos {x['C_fmt'].solo_a} / {x['C_fmt'].solo_b}, McNemar p = {mcnemar(x['C_fmt'].solo_a, x['C_fmt'].solo_b):.3f}" for l, x in O.items()))
    a, b = tabla23(S, MED, medibles), tabla23(S2, MED2, medibles); di("\n## 3. Juez independiente: la falla seguia activa\n")
    di("| Configuracion | Tal como se entrego: medida | corregida | Con el formato reparado: v11 | corregida | Incorrecta, formato reparado: v11 | corregida |\n|---|---|---|---|---|---|---|")
    for s, t in NOM23.items(): x, y = a[s], b[s]; di(f"| {t} | {pc(x[2], x[1])} | {pc(y[2], y[1])} | {pc(x[4], x[1])} | {pc(y[4], y[1])} | {pc(x[5], x[1])} | {pc(y[5], y[1])} |")
    E = {"medida": evidencia(S, MED, medibles), "corregida": evidencia(S2, MED2, medibles)}; bien = {l: all(z*y < x*w for x, y, z, w, *_ in e.values()) for l, e in E.items()}; di("\n## 4. Las lecturas de la v23\n")
    for l, e in E.items(): di(f"- Regla de la evidencia, {l}: " + "; ".join(f"{q}, Modo A {x}/{y} y Modo C {z}/{w}, solo en uno {g} / {h}, p = {p:.3f}" for q, (x, y, z, w, g, h, p) in e.items()))
    di("- **La conclusion de que afirmar con pruebas ejecutadas deja menos fallas activas " + ("se mantiene en las dos lecturas.**" if all(bien.values()) else "no se sostiene en las dos lecturas: hay que decirlo.**"))
    r = {"medida": cs.informe(cs.reglas(S, ev0), medibles, MED, [])[1], "corregida": cs.informe(cs.reglas(S2, ev2), medibles, MED2, [])[1]}; x, y = r["medida"], r["corregida"]
    menor = lambda a, b: b if FUERZA[b] <= FUERZA[a] else a; igual = lambda a, b: a if a == b else None
    q2 = menor(x["q2"], y["q2"]); F, C = ({k: menor(x[g][k], y[g][k]) for k in x[g]} for g in "FC"); q1, q4 = igual(x["q1"], y["q1"]), igual(x["q4"], y["q4"])
    di("\n| Pregunta (adenda 1 de la v23) | Medida | Corregida | Vale |\n|---|---|---|---|")
    di("| 1. De lo que retiran todas las exigencias, el control simple retira | {} de {}: {} | {} de {}: {} | {} |".format(*x["d1"]["juntas"], x["q1"], *y["d1"]["juntas"], y["q1"], q1 or "no coinciden: se dan las dos"))
    di("| 2. Las pruebas generadas aceptan, sin la falla y con ella | {} de {} y {} de {}, p = {:.3f}: {} | {} de {} y {} de {}, p = {:.3f}: {} | {} |".format(*x["d2"]["juntas"], x["p2"], x["q2"], *y["d2"]["juntas"], y["p2"], y["q2"], q2))
    for k, t in (("simple", "el control simple"), ("formato", "el control con el formato reparado")):
        for g, z, u in (("fallas", "menos fallas activas", F), ("correctos", "mas arreglos correctos", C)):
            i, j = x["c3"][k][g], y["c3"][k][g]; di("| 3. Modo C contra {}: {} (solo el control / solo el Modo C) | {} / {}, p = {:.3f}: {} | {} / {}, p = {:.3f}: {} | {} |".format(t, z, *i[0]["juntas"], i[1], i[2], *j[0]["juntas"], j[1], j[2], u[k]))
    di("| 4. GPT-6.2 Sol: el control simple retira | {} de {}: {} | {} de {}: {} | {} |".format(*x["d4"]["juntas"], x["q4"], *y["d4"]["juntas"], y["q4"], q4 or "no coinciden: se dan las dos"))
    di("\nVale el grado mas debil de las dos lecturas.\n\n## 5. Que se escribe en el paper\n")
    if q1 and q4: L += cs.frases(q1, q2, F, C, q4)
    else: di("- Las dos lecturas reparten distinto lo que retira el control simple: se dan las dos y las frases 1 y 3 se escriben a mano, con la mas debil.")
    di("\nEl juez independiente tiende a quedarse corto y el oficial a pasarse. Las rondas del Modo B y del Modo C recibieron el resultado del parche a medias; eso no se puede rehacer sin llamar otra vez al modelo.")
    return "\n".join(L) + "\n", dict(O=O, E=E, r=r, a=a, b=b, vale=dict(q1=q1, q2=q2, q4=q4, F=F, C=C), D=D)


# ------------------------------------------------------------------ comprobacion con resultados inventados
def probar(N, S, ev0, medibles, MED):
    lista, n = json.loads((H/"lista.json").read_text(encoding="utf-8")), 0
    def bien(c, t):
        nonlocal n; n += 1
        if not c: sys.exit(f"[!] fallo la comprobacion: {t}")
    fila = {(s, v): x for s, (_, g) in {**CONF, **SOLAS}.items() for v, x in getattr(N, g).filas.items()}
    def mundo(oficial, juez):
        """oficial(p, lo que dio a medias) -> (A, F, S) o None; juez(p, lo que dio a medias) -> (ataque_ok, uso_ok) o None."""
        P = {}
        for p in lista:
            med = p["k"][0] == "p"; o = next((fila[s, p["caso"]] for s in p["sistemas"] if (s, p["caso"]) in fila), None); q = oficial(p, o) if med else None; r = MED.get((p["caso"], p["sha256"])) if p["v23"] else None; z = juez(p, r) if med and p["v23"] else None
            P[p["k"]] = {**p, "aplica": True, "entero": not med, "oficial": dict(zip("AFS", q), V=all(q)) if q else None, "reparado": "x"+p["sha256"] if p["v23"] and med else None, "juez": dict(estado="medido", ataque_ok=z[0], uso_ok=z[1]) if z else None}
        return informe(N, P, S, ev0, medibles, MED)
    mismo = lambda p, o: (o["A"], o["F"], o["S"]) if o else (True, True, False); mismo2 = lambda p, r: (r["ataque_ok"], r["uso_ok"]) if r else (True, True); van = lambda g: (g.ver, g.falsas, g.dice)
    # a) si entero da lo mismo que a medias, el formato corregido es el de v11, que es el publicado
    t, r = mundo(mismo, mismo2); m, c = r["O"]["medida"], r["O"]["corregida"]
    bien([(round(m[k].VRR, 1), round(m[k].FAR, 1)) for k in ("so_fmt", "soA_fmt", "op_fmt", "opA_fmt")] == [(43.6, 52.9), (51.1, 48.4), (60.9, 39.1), (57.4, 42.6)], "Tabla 9, formato publicado")
    bien(all(van(m[k]) == van(c[k]) for k in ("so_fmt", "soA_fmt", "op_fmt", "opA_fmt", "fmt30", "fmt65", "fmt94")), "mismo resultado, mismo formato")
    bien((m["op_gpt"].ver_a, m["op_gpt"].ver_b, m["op_gpt"].solo_a, m["op_gpt"].solo_b, m["op_gpt"].n) == (56, 38, 21, 3, 92) and (m["fmt94"].falsas, m["fmt94"].dice) == (33, 87) and m["generadas"] == (36, 43, 14, 23), "comparaciones publicadas")
    bien([(m[f"{k}{j}"].falsas, m[f"{k}{j}"].dice) for k in ("simple", "veto", "C") for j in (30, 65)] == [(6, 17), (17, 49), (4, 13), (10, 37), (7, 26), (20, 55)], "controles publicados")
    # b) la medida del juez independiente es, letra por letra, la que ya se guardo
    bien(cs.informe(cs.reglas(S, ev0), medibles, MED, [])[0] == (V23/"resultados_control_simple.md").read_text(encoding="utf-8"), "resultados_control_simple.md"); txt = (V23/"resultados_juez_viejos.md").read_text(encoding="utf-8")
    for s, z in r["a"].items():
        l = [x for x in txt.split("\n") if x.startswith(f"| {NOM23[s]} |") or (s == "modoB_principal" and x.startswith("| Opus 5.5, Modo B"))]; i, j = l[0].split("|"), l[-1].split("|"); bien(f" {z[4]}/{z[1]} =" in j[4] and (s in ("fable_c0", "fable_pipeline", "agente") or f" {z[2]}/{z[1]} =" in i[4]), f"tabla de la v23, {s}")
    # c) la lectura estricta, contada de otra forma: desde barrido.csv y los verificados que se pierden
    M = {(q["caso"], s) for p in lista if p["k"][0] == "p" for q in [p] for s in p["sistemas"]}
    for s, (_, g) in {**CONF, **SOLAS}.items():
        x = getattr(N, g).filas; q = [v for v in x if (v, s) in M]; bien((c[g].ver, c[g].dice, c[g].falsas) == (m[g].ver - sum(x[v]["V"] for v in q), m[g].dice, m[g].falsas + sum(bool(x[v]["V"] and x[v]["dice"]) for v in q)), f"estricta, {g}")
    # los sistemas de la lista, contra los registros de la v23: ni uno de mas ni uno de menos
    cual = {p["sha256"]: p for p in lista if p["k"][0] == "p"}; bien({(s, v) for s, q in S.items() for v, x in q.items() if x["sha"] in cual} == {(s, v) for s, q in r["D"].items() if s in S for v in q if v in S[s]}, "sistemas de la v23")
    bien((c["C65"].dice, c["C65"].ver, c["C65"].falsas) == (54, 36, 20) and (r["b"]["modoC_no_usados"][1], r["a"]["modoC_no_usados"][1]) == (54, 55), "el Modo C no afirma con un parche a medias")
    # los controles: se pierden justo las afirmaciones que descansaban en un parche a medias
    x = N.A94.filas; q = [v for v in x if (v, "opus55_modoA") in M]; sim = [v for v in q if m["simple94"].filas[v]["dice"]]; gen = [v for v in q if m["veto94"].filas[v]["dice"]]; mal = lambda z: sum(not x[v]["V"] for v in z)
    bien(sim and gen and (c["simple94"].dice, c["simple94"].falsas) == (m["simple94"].dice-len(sim), m["simple94"].falsas-mal(sim)) and (c["veto94"].dice, c["veto94"].falsas) == (m["veto94"].dice-len(gen), m["veto94"].falsas-mal(gen)), "control simple y pruebas generadas")
    y, z = (cs.suma(r["r"][l]["T"]["Opus 5.5", "juntas"], g)["n"] for l, g in (("medida", "pruebas"), ("corregida", "pruebas"))); bien(y-z == len(gen), "pruebas generadas con el juez independiente")
    # d) todos bien y todos mal, en los dos jueces
    for ok in (True, False):
        t, r = mundo(lambda p, o: (True, True, ok), lambda p, z: (ok, True)); m, c = r["O"]["medida"], r["O"]["corregida"]
        for s, (_, g) in CONF.items():
            x = getattr(N, g).filas; q = [v for v in x if (v, s) in M]; bien(c[g+"_fmt"].ver == m[g+"_fmt"].ver + (sum(not x[v]["V"] for v in q) if ok else -sum(x[v]["V"] for v in q)), f"formato, {g}, {ok}")
        x = N.A94.filas; q = [v for v in x if (v, "opus55_modoA") in M]; bien(c["fmt94"].ver == m["fmt94"].ver + (sum(not x[v]["V"] for v in q) if ok else -sum(x[v]["V"] for v in q)) and c["fmt94"].dice == m["fmt94"].dice + sum(not x[v]["F"] for v in q), f"formato y pruebas del proyecto, {ok}")
        for s in NOM23:
            q = [v for v in S[s] if v in r["D"].get(s, {}) and v in medibles and S[s][v]["afirma"]]; a, b = r["a"][s], r["b"][s]; antes = sum(not MED[v, S[s][v]["sha"]]["ataque_ok"] for v in q); fuera = len(q) if s.startswith("modoC") else 0
            bien(b[1] == a[1]-fuera and b[2] == a[2]-antes+len(q)-fuera and b[4] == a[4]-antes+(0 if ok or fuera else len(q)), f"juez, {s}, {ok}")
    # e) sin completar: todo queda como estaba y se dice
    t, r = mundo(lambda p, o: None, lambda p, z: None); bien(all(van(r["O"]["medida"][k]) == van(r["O"]["corregida"][k]) for k in ("so_fmt", "op_fmt", "opA_fmt", "soA_fmt")) and "aceptan 0 de 0" in t, "sin completar")
    # f) el grado que vale nunca es mas fuerte que el de ninguna de las dos lecturas
    bien(all(FUERZA[r["vale"]["q2"]] <= min(FUERZA[z["q2"]] for z in r["r"].values()) for r in [r]), "vale el mas debil")
    print(f"bien: {n} comprobaciones con resultados inventados")


if __name__ == "__main__":
    S = json.loads((V23/"parches95.json").read_text(encoding="utf-8"))["sistemas"]; medibles, MED, _ = cs.leer(V23/"juez95.tgz"); N = valores_revision()
    if "--probar" in sys.argv: probar(N, S, cs.ronda0(), medibles, MED); sys.exit()
    t, _ = informe(N, leer(Path(sys.argv[sys.argv.index("--tgz")+1]) if "--tgz" in sys.argv else H/"medias.tgz"), S, cs.ronda0(), medibles, MED); print(t)
    if "--sin-guardar" not in sys.argv: (H/"resultados_medias.md").write_text(t, encoding="utf-8", newline="\n")
