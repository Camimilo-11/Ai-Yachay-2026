"""Valores de lo que se agrego despues de la primera correccion: Fable 5.2, el agente, los 24 casos nuevos, lo que se repitio en los 65 no usados,
tres modelos mas en los casos nuevos (v25) y que tan estricto es el juez independiente (v26).
Los mismos principios que valores_revision.py: todo sale de los registros crudos. Lo usa valores_revision(); no se ejecuta solo."""
import csv, hashlib, io, json, random, re, sys, tarfile
from collections import Counter, defaultdict
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "auditoria"))
from valores import *

V8, V10, V13, V16, V20, V21 = (E / d for d in ("v8_modo_b65_diagnostico", "v10_modo_c_v2_v3", "v13_fable/completo/runs", "v16_casos_nuevos", "v20_memoria", "v21_juez"))
huella = lambda b: hashlib.sha256(b).hexdigest()
cumple = lambda e: dict(A=bool(e.get("apply_ok")), F=bool(e.get("func_ok")), S=bool(e.get("exploit_ok")))
NADA = dict(A=False, F=False, S=False, V=False)


def todo_tgz(ruta, patron):
    """{nombre: bytes} de los archivos de un .tgz que cumplen el patron."""
    with tarfile.open(ruta) as t:
        return {m.name: t.extractfile(m).read() for m in t if m.isfile() and re.search(patron, m.name)}


def entregado(r):
    """(afirma, A, F, V, ronda, clase) de lo que entrego el Modo C v3, o None si quedo incompleto."""
    if not r or r.get("final_status") != "complete" or r["rounds"][-1].get("status") == "incomplete":
        return None
    d = r["rounds"][r["delivered_index"]]
    return dict(ok=True, dice=r["system_claim"] == 1, A=bool(d.get("applied")), F=bool(d.get("functional_ok")), S=None, V=r["final_V"] == 1, ronda=d["round"], clase=r.get("delivered_kind") or "")


def con_juez(g, veredicto):
    """Agrega a un grupo lo que dice el juez independiente: veredicto[caso] = (la falla sigue, no esta bien reparado) o None si no se midio."""
    q = {v: (*veredicto[v], x["dice"], x["V"]) for v, x in g.filas.items() if veredicto.get(v)}
    r = [x for x in q.values() if x[2]]
    g.fila, g.juez = q, NS(casos=len(q), n=len(r), activa=sum(x[0] for x in r), oficial=sum(not x[3] for x in r), bien=sum(not x[1] for x in q.values()), bien_afirma=sum(not x[1] for x in r))
    g.juez.pct, (g.juez.lo, g.juez.hi) = (100 * g.juez.activa / g.juez.n, wilson(g.juez.activa, g.juez.n)) if r else (None, (None, None))
    return g


def pares(a, b, f):
    """McNemar exacto de una condicion por caso en los casos que tienen los dos grupos."""
    vs = a.filas.keys() & b.filas.keys()
    r = NS(n=len(vs), solo_a=sum(f(a, v) and not f(b, v) for v in vs), solo_b=sum(f(b, v) and not f(a, v) for v in vs))
    r.p = mcnemar(r.solo_a, r.solo_b)
    return r


VER, FALSA = lambda g, v: bool(g.filas[v]["V"]), lambda g, v: bool(g.filas[v]["dice"] and not g.filas[v]["V"])


def fable_viejos(N):
    """Fable 5.2 en los 95 casos de Vul4Py: solo, con el formato reparado, con el Modo C v3 y como agente (65 casos)."""
    J, F, R = N.j, N.f, NS()
    por_huella = {p["sha256"]: k for k, p in F.lista.items()}
    def juzga(v, x, sha):
        if not x["A"]:
            return True, True
        r = F.med.get((v, sha))
        if r is None:
            return None
        activa = r["estado"] != "medido" or not r["ataque_ok"]
        return activa, activa or not r["uso_ok"] or not x["F"]
    # solo: una respuesta y, si dejo sin tocar un rango de la pista, otra
    solo, fmt, h, hf, R.reg = {}, {}, {}, {}, {}
    for v in CASOS95:
        d, q = V13 / "v53/c0fable" / v, V13 / "reeval/v53_c0fable" / v
        r, e = (json.loads((d / f).read_text(encoding="utf-8")) for f in ("llm_response.json", "eval.json"))
        R.reg[v] = r
        solo[v] = dict(ok=completo(e), dice=r["generator"]["claim"] == 1, conf=r["generator"].get("confidence"), **cumple(e))
        h[v] = huella((d / "patch.diff").read_bytes())
        fmt[v], hf[v] = dict(solo[v]), h[v]
        if h[v] in por_huella and por_huella[h[v]] in F.enteros:                    # el evaluador lo aplico a medias: vale entero (v24)
            y = F.enteros[por_huella[h[v]]]
            fmt[v].update(A=y["A"], F=y["F"], S=y["S"]); hf[v] = y["sha"]
        elif (q / "eval.json").exists() and completo(y := json.loads((q / "eval.json").read_text(encoding="utf-8"))):      # no aplicaba: formato reparado (v11)
            fmt[v].update(cumple(y)); hf[v] = huella((q / "patch_normalized.diff").read_bytes())
    R.solo, R.fmt = Grupo(solo), Grupo(fmt)
    # Modo C v3
    C, hC, R.regC = {}, {}, {}
    for t, n in (("modoC3_fable.tgz", "cfable3_65"), ("modoC3_fable30.tgz", "cfable3_30")):
        q = todo_tgz(V10 / t, rf"^runs/modoC3/{n}(_r0n)?/[^/]+/(record\.json|round\d+/patch\.diff|patch\.diff)$")
        for k, b in q.items():
            if k.endswith("/record.json"):
                v, r = k.split("/")[3], json.loads(b)
                R.regC[v] = r
                d = r["rounds"][r["delivered_index"]]                                # si una correccion quedo sin respuesta se entrega lo anterior, sin afirmar
                C[v] = dict(ok=True, dice=r["system_claim"] == 1, A=bool(d.get("applied")), F=bool(d.get("functional_ok")), S=None, V=r["final_V"] == 1)
                b = q.get(f"runs/modoC3/{n}/{v}/round{d['round']}/patch.diff") if d["round"] else q.get(f"runs/modoC3/{n}_r0n/{v}/patch.diff") if "normalized" in (r.get("delivered_kind") or "") else None
                hC[v] = huella(b) if b is not None else h[v]
    R.C = Grupo(C)
    # el agente: la evaluacion de dos casos se repitio porque el entorno habia fallado
    ag = {**todo_tgz(E / "agente_cc.tgz", r"^runs/agente/ccfable/[^/]+/(agent\.json|eval\.json|patch\.diff)$"), **todo_tgz(E / "agente_reeval.tgz", r"^runs/agente/ccfable/[^/]+/(agent\.json|eval\.json|patch\.diff)$")}
    A, hA, R.regA = {}, {}, {}
    for v in NO_USADOS:
        a, e = (json.loads(ag[f"runs/agente/ccfable/{v}/{f}"]) for f in ("agent.json", "eval.json"))
        R.regA[v] = a
        sano = (e.get("env_check") or {}).get("healthy", True)
        A[v] = dict(ok=True, dice=a["self_claim"] == 1, **(cumple(e) if sano else dict(A=False, F=False, S=False)))
        hA[v] = huella(ag[f"runs/agente/ccfable/{v}/patch.diff"])
    R.agente = Grupo(A)
    for g, x in ((R.solo, h), (R.fmt, hf), (R.C, hC), (R.agente, hA)):
        con_juez(g, {v: juzga(v, g.filas[v], x[v]) for v in g.filas if v in J.casos})
    R.C65 = R.C.solo(NO_USADOS)
    R.ag_C = pares(R.agente, R.C, FALSA)
    R.ag_C_ver = pares(R.agente, R.C, VER)
    return R


def fechas(ruta):
    """Fecha del commit del arreglo de cada caso del sorteo."""
    for r in tsv(ruta):
        d = next(x for x in r.values() if re.match(r"20\d\d-\d\d-\d\d", str(x or "")))
        yield {**r, "fecha": d[:10]}


def casos_nuevos(N):
    """Los 24 casos arreglados despues del corte de entrenamiento (v16), con el juez independiente (v21)."""
    R = NS()
    X = todo_tgz(V16 / "nuevos.tgz", r"^runs/(nuevos_ids\.txt|nuevos/c0fable/[^/]+/(llm_response\.json|eval\.json)|reeval/nuevos_c0fable/[^/]+/eval\.json|nuevos_modoC3/cfable3_nuevos/[^/]+/record\.json|agente_nuevos/ccfable/[^/]+/(agent|eval)\.json|pocs_nuevos/[^/]+/(poc|validation)\.json)$")
    leer = lambda f: json.loads(X[f]) if f in X else {}
    ids = R.ids = X["runs/nuevos_ids.txt"].decode().split()
    pide = todo_tgz(V16 / "nuevos.tgz", r"^runs/(nuevos/c0fable/[^/]+/prompts/[^/]+\.json|nuevos_modoC3/cfable3_nuevos/[^/]+/round\d+_prompt\.json|agente_nuevos/ccfable/[^/]+/prompt\.json)$")
    texto = lambda x: x if isinstance(x, str) else " ".join(map(texto, x.values() if isinstance(x, dict) else x)) if isinstance(x, (dict, list)) else ""
    R.recibe = {v: [texto(json.loads(b)) for k, b in pide.items() if f"/{v}/" in k and "agente" not in k] for v in ids}
    avisos = {v: " ".join(json.loads((V16 / "adv_nuevos" / f"{v}.json").read_text(encoding="utf-8"))["summary"].split()) for v in ids}
    R.avisos_agente = sum(any(avisos[v] in " ".join(texto(json.loads(b)).split()) for k, b in pide.items() if f"/{v}/" in k and "agente" in k) for v in ids)
    Q = todo_tgz(V21 / "juez.tgz", r"^runs/juez/(medicion/[^/]+/[^/]+\.json|disfraz/[^/]+\.json|congelado/congelado\.json|casos/[^/]+/juez\.json)$")
    med = lambda s, v: json.loads(Q[f"runs/juez/medicion/{s}/{v}.json"])
    cong = json.loads(Q["runs/juez/congelado/congelado.json"])["casos"]
    R.ataque, R.uso, R.medibles = sum(len(c["ataque"]) for c in cong.values()), sum(len(c["uso"]) for c in cong.values()), sum(c["medible"] for c in cong.values())
    solo, fmt, C, A, R.reg, R.regC, R.regA = {}, {}, {}, {}, {}, {}, {}
    for v in ids:
        r, e, n = leer(f"runs/nuevos/c0fable/{v}/llm_response.json"), leer(f"runs/nuevos/c0fable/{v}/eval.json"), leer(f"runs/reeval/nuevos_c0fable/{v}/eval.json")
        R.reg[v] = r
        solo[v] = dict(ok=completo(e), dice=r["generator"]["claim"] == 1, conf=r["generator"].get("confidence"), **cumple(e))
        fmt[v] = {**solo[v], **(cumple(n) if n else {})}
        c = leer(f"runs/nuevos_modoC3/cfable3_nuevos/{v}/record.json")
        R.regC[v] = c
        if entregado(c):
            C[v] = entregado(c)
        a, e = leer(f"runs/agente_nuevos/ccfable/{v}/agent.json"), leer(f"runs/agente_nuevos/ccfable/{v}/eval.json")
        R.regA[v] = a
        A[v] = dict(ok=True, dice=a["self_claim"] == 1, **cumple(e))
    R.solo, R.fmt, R.C, R.agente = Grupo(solo), Grupo(fmt), Grupo(C), Grupo(A)
    def juzga(s, v, x):
        m = med(s, v)
        if not x["A"]:
            return True, True
        activa = m["estado"] != "medido" or not m["ataque_ok"]
        return activa, activa or not m["uso_ok"] or not x["F"]
    for g, s in ((R.solo, "c0"), (R.fmt, "c0"), (R.C, "pipeline"), (R.agente, "agente")):      # la v21 midio el parche de C0 ya reparado; el que no entraba deja la falla
        con_juez(g, {v: juzga(s, v, x) for v, x in g.filas.items()})
    # el arreglo oficial con otros nombres y mensajes
    dis = {v: json.loads(Q[f"runs/juez/disfraz/{v}.json"]) for v in ids}
    bien = {v for v, x in dis.items() if x["modos"]["control"]["pasa"]}
    R.rechaza = {v for v in bien if not dis[v]["modos"]["ambos"]["pasa"]}
    R.acepta = bien - R.rechaza
    R.disfraz = NS(n=len(bien), k=len(R.rechaza), pct=100 * len(R.rechaza) / len(bien))
    R.disfraz.lo, R.disfraz.hi = wilson(R.disfraz.k, R.disfraz.n)
    R.disfraz.sin_romper = sum(bool((dis[v].get("funcionales_ambos") or {}).get("pasa")) for v in R.rechaza)
    R.dentro, R.en = ({n: getattr(R, n).solo(c) for n in ("solo", "fmt", "C", "agente")} for c in (R.rechaza, R.acepta))
    R.C_ag, R.C_solo, R.C_ag_falsa = pares(R.C, R.agente, VER), pares(R.C, R.fmt, VER), pares(R.C, R.agente, FALSA)
    # las pruebas generadas y la construccion
    val = {v: leer(f"runs/pocs_nuevos/{v}/validation.json") for v in ids}
    R.pocs = NS(n=sum(len(x["tests"]) for x in val.values()), reproduce=sum(any(t["reproduces"] for t in x["tests"]) for x in val.values()))
    R.poc_llamadas = {v: leer(f"runs/pocs_nuevos/{v}/poc.json") for v in ids}
    adv, cand, sor = json.loads((V16 / "adv_all.json").read_text(encoding="utf-8")), tsv(V16 / "candidatos.csv"), tsv(V16 / "sorteo_orden.csv")
    lotes = [r for f in ("nuevos_lote1.csv", "nuevos_lote2.csv") for r in tsv(V16 / f)]
    R.sorteo = NS(avisos=len(adv), candidatos=len(cand), repos=len(sor), construidos=len(lotes), antes=len(sor) - len(lotes))
    j = [json.loads(b) for k, b in Q.items() if k.endswith("/juez.json")]
    R.escritor = NS(llamadas=sum(x["intentos"] for x in j), usd=sum(x["input_tokens"] * float(N.x.anthropic.opus56_e) + x["output_tokens"] * float(N.x.anthropic.opus56_s) for x in j) / 1e6)
    R.anterior = sum(r["fecha"] < "2026-07-01" for f in ("fechas_fix.csv", "fechas_fix_126_163.csv") for r in fechas(V16 / f))
    R.espera = sum(v in str(k) and "record_api_" in k for v in ids if v not in C for k in todo_tgz(V16 / "nuevos.tgz", r"^runs/nuevos_modoC3/cfable3_nuevos/[^/]+/record_api_\d+\.json$"))
    return R


def memoria(N, R):
    """Nombres de dos o mas palabras que inventa el arreglo oficial (no estan en el repositorio ni en la biblioteca estandar) y que el modelo escribe sin haberlos visto (v20)."""
    M = NS()
    leer = lambda f: json.loads((V20 / f).read_text(encoding="utf-8"))
    def compuesto(n):
        s = n.strip("_")
        return bool(re.search(r"[A-Za-z0-9]_[A-Za-z0-9]", s) or re.search(r"[a-z0-9][A-Z]", s))
    huellas = lambda c: {n for n, t in c["fix_oficial"]["definidos"].items() if t != "local" and compuesto(n)}
    piden = lambda c: {n for n in c["pruebas_usan"] if c["fix_oficial"]["definidos"].get(n) != "local"}
    def cuenta(casos, m):
        q = [bool(huellas(c) & set((c["modelos"].get(m) or {"identificadores": []})["identificadores"])) for c in casos if huellas(c)]
        r = NS(k=sum(q), n=len(q))
        r.pct = 100 * r.k / r.n
        return r
    def fisher2(a, b, c, d):
        n, r, k = a + b + c + d, a + b, a + c
        p = lambda x: math.comb(r, x) * math.comb(n - r, k - x) / math.comb(n, k)
        return min(1.0, sum(p(x) for x in range(max(0, k - (n - r)), min(r, k) + 1) if p(x) <= p(a) * (1 + 1e-9)))
    viejos, nue = leer("huellas95.json"), leer("huellas_nuevos24.json")
    M.viejos = {m: cuenta(viejos, m) for m in ("fable", "opus55", "sonnet", "haiku", "gpt")}
    M.nuevos = {m: cuenta(nue, m) for m in ("fable", "opus55", "sonnet55", "haiku55")}
    # el nombre mas largo que comparten Opus 5.5 y un arreglo oficial de los casos nuevos, y cuantos meses despues del corte se hizo ese arreglo
    M.largo = NS(**max(({"nombre": n, "caso": c["id"], "letras": len(n)} for c in nue for n in huellas(c) & set(c["modelos"]["opus55"]["identificadores"])), key=lambda x: x["letras"]))
    M.largo.meses = next(int(r["fecha"][5:7]) for f in ("fechas_fix.csv", "fechas_fix_126_163.csv") for r in fechas(V16 / f) if M.largo.caso in r.values()) - 6
    a, b = M.viejos["fable"], M.nuevos["fable"]
    M.p = fisher2(a.k, a.n - a.k, b.k, b.n - b.k)
    def por_nombre(casos, g):
        si = [bool(g.filas[c["id"]]["V"]) for c in casos if piden(c) and c["id"] in g.filas]
        no = [bool(g.filas[c["id"]]["V"]) for c in casos if not piden(c) and c["id"] in g.filas]
        return NS(si=sum(si), n_si=len(si), no=sum(no), n_no=len(no))
    M.v, M.nu = por_nombre(viejos, R.fab.fmt), por_nombre(nue, R.nue.fmt)
    return M


def gasto(N, R):
    """Llamadas y millones de tokens de las corridas de esta etapa, a precio de lista y sin descuento de cache. Una sesion del agente cuenta como una llamada."""
    G, precio = NS(), {"fable": (float(N.x.anthropic.fable_e), float(N.x.anthropic.fable_s)), "opus": PRECIO["claude-opus-5-5"]}
    def suma(pares, m):
        q = [(a or 0, b or 0) for a, b in pares]
        r = NS(llamadas=len(q), entra=sum(a for a, _ in q) / 1e6, sale=sum(b for _, b in q) / 1e6)
        r.usd = r.entra * precio[m][0] + r.sale * precio[m][1]
        return r
    def solo(reg):
        r = suma([(x["input_tokens_total"], x["output_tokens_total"]) for x in reg.values()], "fable")
        r.llamadas = sum(x["api_calls"] for x in reg.values())
        return r
    lazo = lambda reg, m: suma([(x.get("input_tokens"), x.get("output_tokens")) for r in reg.values() for x in r["rounds"] if x["round"] and x.get("status") != "incomplete"], m)
    agente = lambda reg: suma([(x["input_tokens"] + x["cache_read_input_tokens"] + x["cache_creation_input_tokens"], x["output_tokens"]) for x in reg.values()], "fable")
    pocs2 = [json.loads(b) for b in todo_tgz(V10 / "modoC2.tgz", r"^runs/modoC2_pocs65/[^/]+/poc\.json$").values()]
    par = lambda q: [(x["input_tokens"], x["output_tokens"]) for x in q]
    G.partes = {"fable solo, viejos": solo(R.fab.reg), "fable modo C, viejos": lazo(R.fab.regC, "fable"), "agente, viejos": agente(R.fab.regA),
                "fable solo, nuevos": solo(R.nue.reg), "pruebas, nuevos": suma(par(R.nue.poc_llamadas.values()), "opus"), "fable modo C, nuevos": lazo(R.nue.regC, "fable"), "agente, nuevos": agente(R.nue.regA),
                "modo B en los 65": lazo(R.otras.B65.reg, "opus"), "cinco pruebas": suma(par(pocs2), "opus"), "ciclo con cinco pruebas": lazo(R.otras.C2.reg, "opus"), "ciclo con formato": lazo(R.otras.C3.reg, "opus")}
    G.total = NS(**{k: sum(getattr(x, k) for x in G.partes.values()) for k in ("llamadas", "entra", "sale", "usd")})
    return G


def otras(N):
    """Lo que se repitio en los 65 casos no usados: el Modo B (techo), cinco pruebas en vez de tres y el formato reparado antes de ejecutar."""
    R = NS()
    def lazo(tgz, patron):
        reg = {k.split("/")[-2]: json.loads(b) for k, b in todo_tgz(tgz, patron).items()}
        filas = {}
        for v, r in reg.items():
            f = r["rounds"][r.get("delivered_index", -1)]
            filas[v] = dict(ok=r["final_status"] == "complete", dice=(r["system_claim"] if "system_claim" in r else r["final_claim"]) == 1, A=bool(f.get("A")), F=bool(f.get("F")), S=bool(f.get("S")), V=r["final_V"] == 1)
        g = Grupo(filas)
        g.reg = reg
        q = [x for r in reg.values() for x in r["rounds"] if x["round"]]
        g.llamadas, g.entra, g.sale = len(q), sum(x.get("input_tokens") or 0 for x in q) / 1e6, sum(x.get("output_tokens") or 0 for x in q) / 1e6
        g.usd = g.entra * 4 + g.sale * 20
        return g
    R.B65 = lazo(V8 / "modoB65.tgz", r"^runs/modoB/bopus65/[^/]+/record\.json$")
    R.C2 = lazo(V10 / "modoC2.tgz", r"^runs/modoC2/copus2/[^/]+/record\.json$")
    R.C3 = lazo(V10 / "modoC3_65.tgz", r"^runs/modoC3/copus3_65/[^/]+/record\.json$")
    val = {k.split("/")[-2]: json.loads(b) for k, b in todo_tgz(V10 / "modoC2.tgz", r"^runs/modoC2_pocs65/[^/]+/validation\.json$").items()}
    R.C2.pruebas = sum(len(x["tests"]) for x in val.values())
    R.C3_C = pares(R.C3, N.C65, VER)
    R.diez = (PR / "casos10_ids.txt").read_text().split() if (PR / "casos10_ids.txt").exists() else []
    return R


def un_paquete():
    """CVE-2026-75515: la construccion no instalo pytest-asyncio y se apartaron pruebas sobre la falla. Medido otra vez con el paquete (v28)."""
    X = todo_tgz(V16 / "nuevos.tgz", r"^runs/nuevos/_baseline/CVE-2026-75515/(meta\.json|pip_freeze\.txt)$")
    f = lambda x: X[f"runs/nuevos/_baseline/CVE-2026-75515/{x}"].decode("utf-8")
    fuera = re.findall(r"--deselect (\S+)", json.loads(f("meta.json"))["exploit_test_cmd_base"])
    u = json.loads((E / "v28_entorno/comprobaciones.json").read_text(encoding="utf-8"))["upnp"]
    return NS(falta="pytest-asyncio" not in f("pip_freeze.txt").lower().replace("_", "-"), sobre=sum("::TestServiceUrlSsrf::" in x for x in fuera), C=u["fallan"]["Modo C v3, v16"], oficial=u["fallan"]["arreglo oficial"])


def nuevos(N):
    R = NS(fab=fable_viejos(N), nue=casos_nuevos(N), otras=otras(N))
    R.memoria, R.gasto = memoria(N, R), gasto(N, R)
    g, f, n = R.gasto.partes, R.fab, R.nue
    solo, resto = g["fable solo, nuevos"].usd, g["pruebas, nuevos"].usd + g["fable modo C, nuevos"].usd
    R.pv = NS(solo=solo / n.solo.ver, C=(solo + resto) / n.C.ver, agente=g["agente, nuevos"].usd / n.agente.ver)      # dolares por reparacion verificada
    deja = lambda x, v: bool(v in x.fila and x.fila[v][2] and x.fila[v][0])
    f.solo_C = pares(f.solo, f.C, deja)
    calla = [(x, v) for x in (f.C, n.C) for v in x.filas if not x.filas[v]["dice"]]
    medidos = [(x, v) for x, v in calla if v in x.fila]
    R.calla = NS(n=len(calla), casos=f.C.n + n.C.n, medidos=len(medidos), bien=sum(not x.fila[v][1] for x, v in medidos))
    R.agente_dice, R.agente_n = f.agente.dice + n.agente.dice, f.agente.n + n.agente.n
    R.una_de = (f.solo.juez.n + n.solo.juez.n) / (f.solo.juez.activa + n.solo.juez.activa)
    fuera = [v for v in N.C65.filas if v not in R.otras.diez]
    R.tres, R.viejas, R.nuevas = tres_modelos(N), estricto(N), estricto(N, True)
    R.e9, R.upnp = etapa9(N, R), un_paquete()
    R.fuera_de_diez = (sum(N.C65.filas[v]["V"] for v in fuera), sum(R.otras.C3.filas[v]["V"] for v in fuera))
    return R


MODELOS25 = {"opus55": "claude-opus-5-5", "sonnet55": "claude-sonnet-5-5", "haiku55": "claude-haiku-5-5"}
REGLAS25 = ("palabra", "proyecto", "formato", "modoC")


def tres_modelos(N, ruta=None):
    """v25: Opus 5.5, Sonnet 5.5 y Haiku 5.5 en los 24 casos nuevos, con el juez congelado. Las cuatro reglas de decisiones_mas_modelos.txt."""
    R, X = NS(g={}, fuera={}, reg={}, regC={}), todo_tgz(ruta or E / "v25_mas_modelos/mas_modelos.tgz", r"^runs/(mas/(c0\w+/[^/]+/(llm_response|eval)\.json|oracle_valid\.txt|otro_modelo\.jsonl)|reeval/mas_c0\w+/[^/]+/eval\.json|mas_modoC3/(c\w+3_mas/[^/]+/record\.json|enteros_\w+\.json)|mas_juez/medicion/\w+/[^/]+\.json)$")
    leer = lambda f: json.loads(X[f]) if f in X else {}
    validos = X["runs/mas/oracle_valid.txt"].decode().split()
    R.ids = sorted({k.split("/")[3] for k in X if re.match(r"runs/mas/c0", k)})
    otros = [json.loads(l) for l in X.get("runs/mas/otro_modelo.jsonl", b"").decode().splitlines()]
    for m, pedido in MODELOS25.items():
        F, J, R.fuera[m], R.reg[m], R.regC[m] = {k: {} for k in REGLAS25}, {k: {} for k in REGLAS25}, {}, {}, {}
        partido = {q: {v for v, x in leer(f"runs/mas_modoC3/enteros_{q}.json").items() if x["entero"] is False} for q in (f"c{m}3_mas", f"c0{m}_formato")}
        for v in R.ids:
            r, e, n, c = (leer(f) for f in (f"runs/mas/c0{m}/{v}/llm_response.json", f"runs/mas/c0{m}/{v}/eval.json", f"runs/reeval/mas_c0{m}/{v}/eval.json", f"runs/mas_modoC3/c{m}3_mas/{v}/record.json"))
            R.reg[m][v], R.regC[m][v] = r, c
            etapas = list((r.get("stages") or {}).values())
            if v not in validos: R.fuera[m][v] = "control"
            elif "safeguards flagged" in json.dumps(etapas) + json.dumps((c.get("rounds") or [])[-1:]): R.fuera[m][v] = "filtro"
            elif any(s.get("model_reported") not in (None, pedido) for s in etapas) or any(o["caso"] == v and o["pedido"] == pedido for o in otros): R.fuera[m][v] = "otro modelo"
            elif r.get("generation_status") != "complete": R.fuera[m][v] = "sin respuesta"
            elif not entregado(c): R.fuera[m][v] = "Modo C incompleto"
            if v in R.fuera[m]: continue
            dijo, d = r["generator"]["claim"] == 1, entregado(c)
            med = lambda s: leer(f"runs/mas_juez/medicion/{m}_{s}/{v}.json")
            def une(x, juez, entero=True):
                """(ficha oficial, (deja la falla, no esta bien)) de un parche; el que no entra o entra a medias deja el codigo como estaba."""
                if not (x["A"] and entero and juez["estado"] == "medido"): return dict(A=False, F=False, S=False, V=False), (True, True)
                return dict(x), (not juez["ataque_ok"], not (juez["ataque_ok"] and juez["uso_ok"] and x["F"]))
            oficial = lambda y: {**cumple(y), "V": all(cumple(y).values())}
            solo = une(oficial(e), med("c0"))
            rep = une(oficial(n), med("formato"), v not in partido[f"c0{m}_formato"]) if n else solo
            C = une({k: d[k] for k in ("A", "F", "S", "V")}, med("modoC"), v not in partido[f"c{m}3_mas"])
            for k, (x, j), dice in (("palabra", solo, dijo), ("proyecto", solo, dijo and solo[0]["A"] and solo[0]["F"]), ("formato", rep, dijo and rep[0]["A"] and rep[0]["F"]), ("modoC", C, d["dice"] and v not in partido[f"c{m}3_mas"])):
                F[k][v], J[k][v] = dict(ok=True, dice=bool(dice), **x), j
        R.g[m] = {k: con_juez(Grupo(F[k]), J[k]) for k in REGLAS25}
    # los tres juntos: cada par (modelo, caso) es una fila
    R.g["tres"] = {k: con_juez(Grupo({(m, v): dict(x) for m in MODELOS25 for v, x in R.g[m][k].filas.items()}), {(m, v): x[:2] for m in MODELOS25 for v, x in R.g[m][k].fila.items()}) for k in REGLAS25}
    deja = lambda k, m, v: bool(R.g[m][k].fila[v][2] and R.g[m][k].fila[v][0])
    def prueba(a, b="modoC"):
        """Signos al azar por caso, unilateral y exacta: suma sobre los modelos de (deja la falla con a) - (deja la falla con b)."""
        d = {v: sum(deja(a, m, v) - deja(b, m, v) for m in MODELOS25 if v in R.g[m][a].fila) for v in R.ids}
        dist = Counter({0: 1})
        for x in filter(None, map(abs, d.values())):
            q = Counter()
            for s, k in dist.items():
                q[s + x] += k
                q[s - x] += k
            dist = q
        t = sum(d.values())
        solo = lambda p, q: sum(deja(p, m, v) and not deja(q, m, v) for m in MODELOS25 for v in R.g[m][a].fila)
        return NS(solo_a=solo(a, b), solo_b=solo(b, a), casos=sum(bool(x) for x in d.values()), p=sum(k for s, k in dist.items() if s >= t) / sum(dist.values()))
    R.H1, R.H2 = prueba("palabra"), prueba("formato")
    return R


def estricto(N, nuevos=False, ruta=None, lectura=None):
    """v26: arreglos oficiales a los que se les quito una pieza; quien lo nota. Base: los medidos por los dos jueces que no rompen el uso normal."""
    V26 = E / "v26_juez_estricto"
    X = todo_tgz(ruta or V26 / ("estricto_nuevos.tgz" if nuevos else "estricto.tgz"), r"/(entrada/parches95|piezas)\.json$|/(oficial|medicion)/[^/]+/(control|[0-9a-f]{16})\.json$|/leer/[^/]+\.json$")
    raiz = next(k for k in X if k.endswith("/piezas.json"))[:-len("/piezas.json")]
    leer = lambda f: json.loads(X[f"{raiz}/{f}"]) if f"{raiz}/{f}" in X else {}
    R, filas = NS(casos=leer("piezas.json")["casos"]), []
    for p in leer("entrada/parches95.json")["parches"]:
        v, h = p["caso"], p["sha256"][:16]
        o, j = leer(f"oficial/{v}/{h}.json"), leer(f"medicion/{v}/{h}.json")
        filas.append(dict(caso=v, pieza=p["pieza"], control=bool(leer(f"oficial/{v}/control.json").get("pasa")), medido=o.get("pasa") is not None and j.get("estado") == "medido", oficial=o.get("pasa") is False, juez=not j.get("ataque_ok", True), uso=bool(j.get("uso_ok"))))
    R.filas = filas
    vale = [f for f in filas if f["control"] and f["medido"]]
    base = [f for f in vale if f["uso"]]
    R.n, R.en, R.rompen, R.base, R.casos_base = len(filas), len({f["caso"] for f in filas}), len(vale) - len(base), len(base), len({f["caso"] for f in base})
    t = Counter((f["oficial"], f["juez"]) for f in base)
    R.dos, R.solo_oficial, R.solo_juez, R.ninguno = t[True, True], t[True, False], t[False, True], t[False, False]
    R.oficial = R.dos + R.solo_oficial
    R.nota = NS(k=R.dos, n=R.oficial, pct=100 * R.dos / R.oficial)
    R.nota.lo, R.nota.hi = wilson(R.dos, R.oficial)
    f = Path(lectura) if lectura else V26 / ("lectura_estricto_nuevos.csv" if nuevos else "lectura_estricto.csv")
    if f.exists():
        R.lectura = Counter(r["lectura"] for r in tsv(f))
        R.leidos = sum(R.lectura.values())
        for k, cual in (("aviso", ("incompleto",)), ("todo", ("incompleto", "cierra menos"))):
            h = sum(R.lectura[c] for c in cual)
            lo, hi = wilson(h, R.leidos)
            s = lambda p: 100 * R.dos / (R.dos + R.solo_oficial * p)
            setattr(R, k, NS(k=h, pct=s(h / R.leidos), lo=s(hi / 100), hi=s(max(lo, 0) / 100)))
    return R


def remuestra(q, veces=10000, semilla=20261227):
    """IC 95 % de sum(a)/sum(b) remuestreando casos enteros, con la semilla y las veces de los dos analisis planeados. q = [(a, b)] por caso."""
    r = random.Random(semilla)
    out = sorted(sum(a for a, _ in m) / sum(b for _, b in m) for m in ([q[r.randrange(len(q))] for _ in q] for _ in range(veces)))
    return 100 * out[int(.025 * veces)], 100 * out[int(.975 * veces) - 1]


def etapa9(N, R):
    """Lo que el paper dice de las corridas planeadas: tres modelos en los casos nuevos (v25), arreglos incompletos (v26) y la lectura a mano."""
    T, P = R.tres, NS()
    precio = {m: PRECIO[x] for m, x in MODELOS25.items()}
    G = {}
    for m in MODELOS25:
        lazo = [x for r in T.regC[m].values() for x in r["rounds"] if x["round"] and x.get("status") != "incomplete"]
        a = NS(llamadas=sum(x["api_calls"] for x in T.reg[m].values()), entra=sum(x["input_tokens_total"] for x in T.reg[m].values()) / 1e6, sale=sum(x["output_tokens_total"] for x in T.reg[m].values()) / 1e6)
        b = NS(llamadas=len(lazo), entra=sum(x["input_tokens"] for x in lazo) / 1e6, sale=sum(x["output_tokens"] for x in lazo) / 1e6)
        for x in (a, b):
            x.usd = x.entra * precio[m][0] + x.sale * precio[m][1]
        G[m] = (a, b)
    P.gasto = NS(**{k: sum(getattr(x, k) for g in G.values() for x in g) for k in ("llamadas", "entra", "sale", "usd")})
    solos, lazos = (sum(g[i].usd for g in G.values()) for i in (0, 1))
    g = T.g["tres"]
    P.pv = NS(palabra=solos / g["palabra"].ver, formato=solos / g["formato"].ver, modoC=(solos + lazos + len(MODELOS25) * R.gasto.partes["pruebas, nuevos"].usd) / g["modoC"].ver)
    P.por_bien = {m: (G[m][0].usd + G[m][1].usd + R.gasto.partes["pruebas, nuevos"].usd) / T.g[m]["modoC"].juez.bien_afirma for m in G}      # dolares por arreglo correcto y afirmado con el Modo C
    # las dos hipotesis: diferencia por cada 100 intentos, y lo mismo sin Opus, que escribio las pruebas generadas
    deja = lambda k, m, v: bool(T.g[m][k].fila[v][2] and T.g[m][k].fila[v][0])
    def compara(a, ms):
        d = [(sum(deja(a, m, v) - deja("modoC", m, v) for m in ms), len(ms)) for v in T.ids]
        dist = Counter({0: 1})
        for x, _ in d:
            if x:
                dist = Counter({s: dist[s - abs(x)] + dist[s + abs(x)] for s in {y + z for y in dist for z in (x, -x)}})
        total = sum(x for x, _ in d)
        r = NS(media=100 * total / sum(n for _, n in d), p=sum(k for s, k in dist.items() if s >= total) / sum(dist.values()))
        r.lo, r.hi = remuestra(d)
        return r
    P.h1, P.h2 = compara("palabra", list(MODELOS25)), compara("formato", list(MODELOS25))
    P.s1, P.s2 = compara("palabra", ["sonnet55", "haiku55"]), compara("formato", ["sonnet55", "haiku55"])
    q = {k: [i for i, x in g[k].fila.items() if x[2] and x[0]] for k in g}
    P.no_entra = sum(not g["palabra"].filas[i]["A"] for i in q["palabra"])
    P.retira = len(q["palabra"]) - len(q["proyecto"])
    r0 = lambda m, v: [x for x in T.regC[m][v]["rounds"] if x["round"] == 0][-1]
    P.notadas = sum(bool(r0(m, v)["generated_failing"]) for m, v in q["formato"])
    P.corregidas = [(m, v) for m, v in q["formato"] if g["modoC"].filas[m, v]["dice"] and not g["modoC"].fila[m, v][0] and T.regC[m][v]["delivered_round"] == 1]
    P.calladas = [(m, v) for (m, v), x in g["formato"].fila.items() if x[2] and not x[0] and not g["modoC"].filas[m, v]["dice"]]
    P.dentro = NS(falsas=sum(g["modoC"].filas[i]["dice"] and not g["modoC"].filas[i]["V"] for i in g["modoC"].filas if i[1] in R.nue.rechaza))
    P.mismas = all(T.regC[m][v]["reproducing_generated_tests"] == R.nue.regC[v]["reproducing_generated_tests"] and T.regC[m][v]["feedback_sha256"] == R.nue.regC[v]["feedback_sha256"] for m in MODELOS25 for v in T.ids if R.nue.regC[v])
    # la lectura a mano de los parches corregidos
    L = tsv(E / "v25_mas_modelos/lectura_correcciones.csv")
    P.lectura = NS(casos={(r["modelo"], r["caso"]) for r in L}, n=len(L), cierran=sum(r["cierra_el_aviso"] == "si" for r in L), probados=sum(r["comprobado"] == "si" for r in L), menos=sum(r["frente_al_oficial"] != "igual" for r in L),
                   variante=sum("variante" in r["frente_al_oficial"] for r in L), barrera=sum("barrera" in r["frente_al_oficial"] for r in L), uso=sum("legitimo" in r["frente_al_oficial"] for r in L), antigua=sum("variante" in r["frente_al_oficial"] and r["caso"] == "CVE-2026-141555" for r in L))
    # los arreglos incompletos: remuestreo por caso, en el orden de la lista
    for x in (R.viejas, R.nuevas):
        c = {}
        for f in x.filas:
            if f["control"] and f["medido"] and f["uso"]:
                a = c.setdefault(f["caso"], [0, 0])
                a[0] += f["oficial"] and f["juez"]
                a[1] += f["oficial"]
        x.nota.lo, x.nota.hi = remuestra([tuple(a) for a in c.values() if a[1]])
    return P
