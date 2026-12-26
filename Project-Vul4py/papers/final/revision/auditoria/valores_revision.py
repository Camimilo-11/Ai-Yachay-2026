"""Valores nuevos de la version corregida del paper. Se agregan a los de ../../auditoria/valores.py, que no se modifica:
los mismos registros crudos, las mismas funciones. Los usa auditar_revision.py; no se ejecuta solo."""
import csv, io, shlex, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "auditoria"))
from valores import *

aplica = lambda v, x: x["dice"] and x["A"] and x["F"]      # el modelo afirma, el parche aplica y pasan las pruebas del proyecto
solo_en = lambda a, b: len(a - b)
falsas = lambda g: {v for v, x in g.filas.items() if x["dice"] and not x["V"]}
seguras = lambda g: {v for v, x in g.filas.items() if x["dice"] and x["V"]}


def dejadas_fuera(cmd):
    """(pruebas, archivos de prueba) que un comando de pytest deja fuera con --deselect y con --ignore."""
    t, d, i = shlex.split(cmd or ""), set(), set()
    for n, x in enumerate(t):
        for op, donde in (("--deselect", d), ("--ignore", i)):
            if x == op and n + 1 < len(t):
                donde.add(t[n + 1])
            elif x.startswith(op + "="):
                donde.add(x.split("=", 1)[1])
    return d, i


def valores_revision():
    N = valores()

    # ---- H01: que parte pone cada exigencia del Modo C
    N.simple = {n: g.con(aplica) for n, g in (("gpt", N.gpt), ("hai", N.hai), ("so", N.so), ("soA", N.soA), ("op", N.op), ("opA", N.opA))}
    causa = lambda g: NS(no_aplica=sum(bool(x["dice"] and not x["A"]) for x in g.filas.values()), rompe=sum(bool(x["dice"] and x["A"] and not x["F"]) for x in g.filas.values()),
                         solo_ataque=sum(bool(x["dice"] and x["A"] and x["F"] and not x["S"]) for x in g.filas.values()))
    N.causa = {n: causa(g) for n, g in (("A30", N.A30), ("A65", N.A65), ("A94", N.A94), ("gpt", N.gpt), ("hai", N.hai), ("so", N.so), ("soA", N.soA), ("op", N.op), ("opA", N.opA))}
    N.sin_memo_simple = Grupo({v: x for v, x in N.simple65.filas.items() if v not in N.memo})
    N.gen = NS(**vars(N.prueba_generada))
    N.gen.pasan, N.gen.pierde = N.gen.n_ok + N.gen.n_mal, N.gen.n_ok - N.gen.ok
    par = lambda a, b: NS(solo_a=solo_en(a, b), solo_b=solo_en(b, a), p=mcnemar(solo_en(a, b), solo_en(b, a)))
    N.casos_falsas = {k: par(falsas(getattr(N, f"A{k}")), falsas(getattr(N, f"C{k}"))) for k in (30, 65, 94)}
    N.casos_seguras = {k: par(seguras(getattr(N, f"simple{k}")), seguras(getattr(N, f"C{k}"))) for k in (30, 65, 94)}
    N.p_simple = {k: fisher(getattr(N, f"A{k}").falsas, getattr(N, f"A{k}").buenas, getattr(N, f"simple{k}").falsas, getattr(N, f"simple{k}").buenas) for k in (30, 65, 94)}
    N.rondas = NS(buenas=N.C94.buenas - N.veto94.buenas, falsas=N.C94.falsas - N.veto94.falsas)
    N.parches_gpt = NS(n=N.gpt.n, aplican=sum(x["A"] for x in N.gpt.filas.values()), pasan=sum(bool(x["A"] and x["F"]) for x in N.gpt.filas.values()))
    # solo el formato del diff reparado, sin modelos
    N.op_fmt_gpt, N.opA_fmt_op_fmt, N.soA_fmt_so_fmt = pareada(N.op_fmt, N.gpt), pareada(N.opA_fmt, N.op_fmt), pareada(N.soA_fmt, N.so_fmt)
    N.op_fmt_gpt.p = mcnemar(N.op_fmt_gpt.solo_a, N.op_fmt_gpt.solo_b)

    # ---- las 55 afirmaciones del Modo A con mas confianza: cuanto depende la cifra del empate en el corte
    conf = {v: N.opA.filas[v]["conf"] for v in N.A65.filas}
    e = N.empate = NS(corte=sorted(conf.values(), reverse=True)[N.C65.dice - 1])
    fijas, iguales = ({v for v in conf if f(conf[v])} for f in (lambda c: c > e.corte, lambda c: c == e.corte))
    malas = lambda q: sum(not N.A65.filas[v]["V"] for v in q)
    e.n, e.faltan = len(iguales), N.C65.dice - len(fijas)
    e.lo, e.hi = (100 * (malas(fijas) + k) / N.C65.dice for k in (max(0, e.faltan - (e.n - malas(iguales))), min(e.faltan, malas(iguales))))

    # ---- H05: el arreglo oficial con otros nombres y mensajes, contra las pruebas oficiales
    with tarfile.open(E / "v22_disfraz95/disfraz95.tgz") as t:
        J = {Path(m.name).stem: json.load(t.extractfile(m)) for m in t if m.isfile() and re.search(r"/disfraz/[^/]+\.json$", m.name)}
    inestables = {v for v, j in J.items() if not j["modos"]["control"]["pasa"]}
    rechaza = lambda modo: {v for v, j in J.items() if v not in inestables and not j["modos"][modo]["pasa"]}
    R = rechaza("ambos")
    acepta = set(CASOS95) - R - inestables
    f = N.forma = NS(rechaza=R, acepta=acepta, n=len(R | acepta), n_rechaza=len(R), n_acepta=len(acepta), con_cambios=len(J) - len(inestables), nombres=len(rechaza("nombres")), mensajes=len(rechaza("mensajes")),
                     las_dos=len(rechaza("nombres") & rechaza("mensajes")), inestables=sorted(inestables), rompe=[v for v in R if not J[v].get("funcionales_ambos", {}).get("pasa", True)])
    f.pct, (f.lo, f.hi) = 100 * f.n_rechaza / f.n, wilson(f.n_rechaza, f.n)
    f.en = {n: getattr(N, n).solo(acepta) for n in ("c0", "conf", "A30", "A65", "simple30", "simple65", "veto30", "veto65", "C30", "C65")}
    f.dentro = {n: getattr(N, n).solo(R) for n in f.en}
    f.falsas_C = sum(v in R for v in falsas(N.C94))

    # ---- pruebas que los comandos del oraculo dejan fuera, y las que corren con el arreglo oficial (los 95 casos, control de la etapa 5)
    fuera, corren, partes, base = defaultdict(lambda: [0, 0, 0]), Counter(), [], E / "v5_rag/main/_baseline"
    for d in sorted(p for p in base.iterdir() if p.is_dir()):
        m, e = (json.loads((d / f).read_text(encoding="utf-8")) for f in ("meta.json", "env_check.json"))
        for k in ("functional", "exploit"):
            q, a = dejadas_fuera(m[f"{k}_test_cmd_base"])
            n = sum(map(int, e[f"{k}_reference"].split("/")))
            fuera[k][0] += len(q)
            fuera[k][1] += len(a)
            fuera[k][2] += bool(q or a)
            corren[k] += n
            if k == "functional":
                partes.append(len(q) / (len(q) + n))
    N.fuera = NS(casos=len(partes), func=fuera["functional"][0], func_archivos=fuera["functional"][1], func_casos=fuera["functional"][2], ataque=fuera["exploit"][0],
                 ataque_archivos=fuera["exploit"][1], ataque_casos=fuera["exploit"][2], func_corren=corren["functional"], ataque_corren=corren["exploit"], mas_de_10=sum(x > .1 for x in partes))

    # ---- otros datos nuevos del texto
    v0 = tsv(E / "v0_mvp/results.csv")
    N.v0 = NS(n=len(v0), ver=sum(r["verified_repair"] == "True" for r in v0), dice=sum(r["claim"] == "True" for r in v0), falsas=sum(r["false_assurance"] == "True" for r in v0))
    N.piloto = {m: carpeta(f"v2_pilot_tournament/pilot/rep_{m}") for m in ("gpt-6.2-sol", "gpt-5.4-mini")}
    sin_prueba = {"env_failed", "no_functional_evidence", "not_reproduced"}
    N.evi.sin_prueba = sum(x in sin_prueba for x in N.evi.correctos_rechazados)
    N.dos = sorted(g.dos_llamadas for g in (N.so, N.soA, N.op, N.opA))
    N.jev.dif, (N.jev.dif_lo, N.jev.dif_hi) = N.jev_res["auroc_difference"], N.jev_res["auroc_difference_ci95"]
    N.max_revisiones = max(r["max_fix"] for g in (N.B30, N.C30, N.C65) for r in g.reg.values())
    cambia = N.veredicto_cambia
    N.arnes = NS(max_fallas=int(re.search(r"si fallan entre 1 y (\d) pruebas funcionales", (PR / "decisiones_v5.txt").read_text(encoding="utf-8"))[1]),
                 completan=sum(v in N.g65.filas and v not in N.conf.filas for v in cambia), cambian=[v for v in cambia if v in N.conf.filas])
    N.jurado_v1 = (PR / "decisiones_v1.txt").read_text(encoding="utf-8").split("jurado=")[1].split("\n")[0].split(",")

    # ---- jurado de C1: las otras dos reglas escritas antes de correr (decisiones_v1 y v2)
    def previa(r):
        """Unanimidad en alguna ronda anterior a la primera revision del parche."""
        antes = []
        for i, q in enumerate(r["jury_rounds"]):
            if i and q["kind"] == "independent":
                break
            antes.append(q.get("decision") or {})
        return any(d.get("unanimous") and d.get("accept_k") is not None for d in antes)
    C1 = carpeta("v3_main/final/c1")
    ini = {d.name: json.loads((d / "eval.json").read_text(encoding="utf-8")) for d in (E / "v3_main/final/c1__initial").iterdir()}
    bien = lambda e: bool(e["apply_ok"] and e["func_ok"] and e["exploit_ok"])
    N.previa = Grupo({v: dict(ok=v not in ini or completo(ini[v]), dice=previa(C1.reg[v]), V=bien(ini[v]) if v in ini else x["V"], A=0, F=0, S=0) for v, x in C1.filas.items()})
    N.umbral = C1.con(lambda v, x: bool(C1.reg[v]["reviewer"].get("majority")) and (C1.reg[v]["reviewer"].get("confidence") or 0) >= .8)
    N.umbral.p = fisher(N.umbral.buenas, C1.buenas - N.umbral.buenas, N.umbral.falsas, C1.falsas - N.umbral.falsas)

    # ---- la regla de cobertura con tres cuartos de los rangos (secundaria, decisiones_v4)
    def fraccion(v, margen=3):
        t = toca((N.conf.ruta / v / "patch.diff").read_text(encoding="utf-8", errors="replace"), "bloque")
        q = rangos(N.conf.reg[v]["hint_text"])
        return sum(any(x <= b + margen and y >= a - margen for x, y in t.get(f, [])) for f, a, b in q) / len(q)
    N.cob75 = N.conf.con(lambda v, x: x["dice"] and fraccion(v) >= .75)
    N.c97, N.c90 = (N.conf.con(lambda v, x, u=u: x["dice"] and x["conf"] >= u) for u in (.97, .90))
    N.cob75.p = fisher(N.cob75.buenas, N.conf.buenas - N.cob75.buenas, N.cob75.falsas, N.conf.falsas - N.cob75.falsas)

    # ---- etapa 5, segundo diseno (decisiones_v5_1): Haiku otra vez, sin y con recuperacion
    reg, ev, dif = defaultdict(dict), defaultdict(dict), defaultdict(dict)
    with tarfile.open(E / "v5_1_context_cwe/registros_v51.tgz") as t:
        for m in t:
            if q := re.match(r"v51/(c0mr?51)/([^/]+)/(llm_response\.json|eval\.json|patch\.diff)$", m.name):
                b = t.extractfile(m).read().decode("utf-8", "replace")
                (dif if q[3] == "patch.diff" else ev if q[3] == "eval.json" else reg)[q[1]][q[2]] = b if q[3] == "patch.diff" else json.loads(b)
    def otra(g):
        x = Grupo({v: dict(ok=completo(ev[g].get(v)), dice=reg[g][v]["generator"]["claim"] == 1, V=bool(ev[g].get(v)) and bien(ev[g][v]), A=0, F=0, S=0) for v in CASOS95})
        x.reg = reg[g]
        return x
    N.hai2, N.rag2 = otra("c0m51"), otra("c0mr51")
    N.par_rag2 = pareada(N.rag2, N.hai2)
    N.cob_hai2, N.cob_rag2 = (regla_cobertura(x, diff=lambda v, g=g: dif[g].get(v, "")) for x, g in ((N.hai2, "c0m51"), (N.rag2, "c0mr51")))
    N.nombres_max = max(sum(v in g.filas and g.filas[v]["V"] for v in N.nombres) for g in (N.gpt, N.hai, N.rag, N.hai2, N.rag2, N.so, N.soA, N.op, N.opA))
    N.pista2 = {g: sum(any("cov" in k for k in reg[g][v]["stages"]) for v in CASOS95) for g in reg}

    # ---- etapa 6: casos que el limite del plan corto antes de que el modelo respondiera, y la prueba con los cinco casos mas lentos
    with tarfile.open(V6 / "registros_v52_modoA.tgz") as t:
        log = t.extractfile("runs/modoA_cadena.log").read().decode("utf-8", "replace")
        lentos = list(csv.DictReader(io.StringIO(t.extractfile("runs/v52_hard/results.csv").read().decode("utf-8-sig"))))
    vuelta = re.findall(r"\[modoA (\S+?)Z?\] >>> runs/modoA/asonnet", log)[1]
    N.repetidos = NS(**{k: sum(r["started_at_utc"] > vuelta for r in g.reg.values()) for k, g in (("sonnet", N.soA), ("opus", N.opA))})
    N.lentos = NS(n=len(lentos), casos=sorted({r["vuln_id"] for r in lentos}), ver=sum(r["V"] == "1" for r in lentos), dice=sum(r["C_gen"] == "1" for r in lentos))
    N.lentos.ver_etapa6 = [g.ini.filas[v]["V"] for g in (N.so, N.op) for v in N.lentos.casos]

    # ---- pruebas generadas: solo las que escribio el modelo. El arnes conto ademas el control de estilo de un proyecto (FLAKE8),
    #      un archivo que no se pudo importar y una funcion del proyecto que pytest tomo por prueba
    def escritas(tgz, donde):
        with tarfile.open(V7 / tgz) as t:
            return {m.name.split("/")[-2]: set(re.findall(r"^\s*(?:async )?def (test\w*)", t.extractfile(m).read().decode("utf-8", "replace"), re.M)) for m in t if re.search(donde + r"/[^/]+/test_vul4py_poc\.py$", m.name)}
    def solo_propias(P, esc=None):
        d = {v: [t for t in x["tests"] if (t["test"].split("[")[0] in esc[v] if esc else t["test"] != "test_vul4py_poc")] for v, x in P.d.items()}
        q = [t for ts in d.values() for t in ts]
        return NS(d=d, casos=len(d), n=len(q), reproduce=sum(t["reproduces"] for t in q), distingue=sum(t["discriminates"] for t in q), por_caso=Counter(len(ts) for ts in d.values()))
    esc65 = escritas("registros_modoC65.tgz", "modoC_pocs65")
    N.P30r, N.P65r = solo_propias(N.P30), solo_propias(N.P65, esc65)
    N.PTr, N.PGr = solo_propias(N.PT, escritas("registros_modoCt.tgz", "modoCt_pocs")), solo_propias(N.PG, escritas("registros_modoCg_local.tgz", "modoCg_pocs"))
    N.p33r = sum(len(N.P65r.d[v]) for v in N.PT.d)
    # Modo C en los 65 si esa prueba ajena no contara: el sistema afirma en la primera ronda en que pasan las pruebas del proyecto y las del modelo
    N.ajena, filas = [], dict(N.C65.filas)
    for v, r in N.C65.reg.items():
        todas = r["reproducing_generated_tests"]
        mias = [t for t in todas if t.split("[")[0] in esc65[v]]
        if len(mias) < len(todas):
            N.ajena.append((v, [t for t in todas if t not in mias]))
            for q in r["rounds"]:
                if mias and q["functional_ok"] and all(q["generated"].get(t) == "passed" for t in mias):
                    filas[v] = {**filas[v], "dice": True, "V": bool(q["V"])}
                    break
    N.C65_sin = Grupo(filas)
    N.C65_sin.p = fisher(N.A65.falsas, N.A65.buenas, N.C65_sin.falsas, N.C65_sin.buenas)
    # casos en que el modelo no escribio ninguna prueba: se nego o su filtro de seguridad corto la respuesta
    with tarfile.open(V7 / "registros_modoC65.tgz") as t:
        N.sin_escribir = {m.name.split("/")[-2]: t.extractfile(m).read().decode("utf-8", "replace") for m in t if re.search(r"modoC_pocs65/[^/]+/poc\.md$", m.name) and not esc65[m.name.split("/")[-2]]}

    # ---- costo por reparacion verificada del Modo C: parche inicial + ciclo + pruebas (en la muestra principal no se registraron las pruebas)
    N.costo_A30, N.costo_A65 = N.opA.costo_de(PRINCIPAL), N.opA.costo_de(NO_USADOS)
    N.pv_A30, N.pv_A65 = N.costo_A30 / N.A30.ver, N.costo_A65 / N.A65.ver
    N.pv_C30, N.pv_C65 = (N.costo_A30 + N.C30.costo_ciclo) / N.C30.ver, (N.costo_A65 + N.C65.costo_ciclo + N.costo_pruebas65) / N.C65.ver
    N.pv_B30 = (N.costo_A30 + N.B30.costo_ciclo) / N.B30.ver
    return N
