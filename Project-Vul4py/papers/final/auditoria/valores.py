"""Valores recalculados para auditar el paper final. Cada nombre se usa en las expresiones de paper_marcado.txt."""
import random
from registros import *


# ------------------------------------------------------------------ figuras de otros papers y precios, leidos en su fuente (fuentes_externas.csv)
def externas():
    out = defaultdict(NS)
    for r in tsv(Path(__file__).with_name("fuentes_externas.csv")):
        setattr(out[r["fuente"]], r["dato"], float(r["valor"]))
    return NS(**out)


def valores():
    N = NS(x=externas())
    N.todos, N.n95 = len(set(PRINCIPAL + NO_USADOS + PILOTO)), len(CASOS95)
    N.n30, N.n65, N.n5 = len(PRINCIPAL), len(NO_USADOS), len(PILOTO)

    # ---- entornos
    publica = tsv(RAIZ / "code/sandbox_validation/case_status.csv")
    ronda = [Counter(r["status"] for r in tsv(E / f"v1_environment/scan_report_round{i}.tsv")) for i in range(6)]
    oraculo = tsv(E / "v1_environment/oracle_report.tsv")
    N.env = NS(publica=sum(r["rounds"].startswith("r0:OK") for r in publica), R=[r["OK"] for r in ronda], inesperado=ronda[0]["UNEXPECTED"], rota=ronda[0]["INFRA_BROKEN"], rondas=ronda,
               oraculo=sum(r["healthy"] == "True" for r in oraculo), n=len(oraculo), desde=int(min(r["fix_date"] for r in publica)[:4]), hasta=int(max(r["fix_date"] for r in publica)[:4]),
               red=sum(r["network_noise_here"] == "True" for r in publica), ajustes=len(list((RAIZ / "code/dataset/test_overrides").iterdir())),
               control={r["vuln_id"]: r for r in oraculo})

    # ---- RQ1 y RQ2: GPT-6.2 Sol solo, con puerta y con jurado
    N.c0, N.c0g, c1 = (carpeta(f"v3_main/final/{g}") for g in ("c0", "c0g", "c1"))
    N.conf = carpeta("v4_evigate_confirmation/confirm/c0")

    def jurado(v, x, ronda=-1):
        r = c1.reg[v]
        votos = [w for w in r["jury_rounds"][ronda]["votes"] if w["status"] == "ok"]
        return len(votos) == 3 and all(w["claims_k"].get(str(r["selected_k"])) == 1 for w in votos)
    N.c1, N.c1ind = c1.con(jurado), c1.con(lambda v, x: jurado(v, x, 0))
    N.c1.reg = c1.reg
    N.jurado_veces, N.jurado_total = N.c1.pv / N.c0.pv, N.c1.costo / N.c0.costo
    N.revisados = [v for v, r in c1.reg.items() if len(r["jury_rounds"]) > 2]
    N.voto_con_debate = [v for v, r in c1.reg.items() if [q["kind"] for q in r["jury_rounds"]][2:] == ["independent", "debate"]]
    N.reintentos_puerta = json.loads((E / "v3_main/experiment_c0g.json").read_text(encoding="utf-8"))
    ini = [x["conf"] for v, x in N.conf.filas.items() if x["dice"] and x["A"] and x["F"] and not x["S"] and "picklescan" in json.dumps(N.conf.reg[v]) and x["conf"] == .86]
    N.intro = NS(conf=100 * ini[0], casos=[v for v, x in N.conf.filas.items() if x["dice"] and x["A"] and x["F"] and not x["S"] and "picklescan" in json.dumps(N.conf.reg[v]) and x["conf"] == .86])

    # ---- RQ3a: Haiku con y sin recuperacion; GPT evaluado otra vez en los 95
    N.gpt, N.hai, N.rag = (carpeta(f"v5_rag/main/{g}") for g in ("c0", "c0m", "c0mr"))
    N.par_rag = pareada(N.rag, N.hai)
    N.par_rag.p1 = mcnemar(N.par_rag.solo_a, N.par_rag.solo_b, 1)
    N.par_rag.pa, N.par_rag.pb = 100 * N.par_rag.ver_a / N.par_rag.n, 100 * N.par_rag.ver_b / N.par_rag.n
    sale = lambda g: [c[2] for r in g.reg.values() for c in llamadas(r)]
    N.texto_haiku = statistics.mean(sale(N.hai) + sale(N.rag)) / statistics.mean(sale(N.gpt))
    N.precio_haiku = PRECIO["gpt-6.2-sol"][0] / PRECIO["claude-haiku-5-5"][0]
    N.barato = N.gpt.pv / N.hai.pv
    N.parecido = max(x["ratio"] for r in N.rag.reg.values() for x in r["rag"]["leak_audit"])

    # ---- RQ3b: Sonnet y Opus. C0 aqui es C0 mas la pista de cobertura (hasta dos llamadas)
    s = v6()
    N.so, N.soA, N.op, N.opA = s["c0sonnet"], s["asonnet"], s["c0opus"], s["aopus"]
    N.d_op, N.d_op_ini = pareada(N.opA, N.op), pareada(N.opA.ini, N.op.ini)
    N.d_so, N.d_so_ini = pareada(N.soA, N.so), pareada(N.soA.ini, N.so.ini)
    N.d_opA_gpt, N.d_so_gpt, N.d_so_ini_gpt = pareada(N.opA, N.gpt), pareada(N.so, N.gpt), pareada(N.so.ini, N.gpt)
    N.d_op_gpt, N.d_op_ini_gpt = pareada(N.op, N.gpt), pareada(N.op.ini, N.gpt)
    memo = set(json.loads((V6 / "analisis.json").read_text(encoding="utf-8"))["memoria"]["strong"])
    N.memo, N.d_op_sin, N.d_op_ini_sin = memo, pareada(N.opA, N.op, memo), pareada(N.opA.ini, N.op.ini, memo)
    N.n_memo = len(memo)
    N.nombres = set(re.findall(r"^\| ((?:CVE|GHSA)-[\w-]+) \|", re.search(r"## 5\..*?(?=\n## 6)", (V6 / "analisis.md").read_text(encoding="utf-8"), re.S)[0], re.M))
    N.n_nombres = len(N.nombres)
    todas = [N.gpt, N.so, N.soA, N.op, N.opA]
    N.far_fin_min, N.far_fin_max = min(g.FAR for g in todas[1:]), max(g.FAR for g in todas[1:])
    N.far_ini_max = max(g.ini.FAR for g in todas[1:])
    N.far_solo_min, N.far_solo_max = min(N.c0.FAR, N.conf.FAR), max(N.hai.FAR, N.rag.FAR)

    # ---- RQ4a: pruebas escritas por un modelo sobre los parches de C1, y regla de cobertura
    ev = tsv(E / "v4_evigate_confirmation/evigate_stepA/evigate_stepA_cases.csv")
    N.evi = Grupo({r["vuln_id"]: dict(ok=True, dice=r["claim_evidence"] == "1", V=r["V"] == "1", A=None, F=None, S=None) for r in ev})
    N.evi.correctos_rechazados = [r["status"] for r in ev if r["V"] == "1" and r["claim_evidence"] != "1"]
    N.cob, N.cob_linea, N.cob_haiku = regla_cobertura(N.conf), regla_cobertura(N.conf, "linea"), regla_cobertura(N.hai)
    N.c95 = N.conf.con(lambda v, x: x["dice"] and x["conf"] >= .95)

    # ---- RQ4b y RQ4c
    N.A30 = lazo("registros_modoC.tgz", r"runs/modoC/copus/[^/]+/record\.json$", None, True)
    N.A65 = lazo("registros_modoC65.tgz", r"runs/modoC65/copus/[^/]+/record\.json$", None, True)
    N.B30 = lazo("registros_modoB.tgz", r"runs/modoB/bopus/[^/]+/record\.json$", "final_claim")
    N.C30 = lazo("registros_modoC.tgz", r"runs/modoC/copus/[^/]+/record\.json$", "system_claim")
    N.C65 = lazo("registros_modoC65.tgz", r"runs/modoC65/copus/[^/]+/record\.json$", "system_claim")
    N.T33 = lazo("registros_modoCt.tgz", r"runs/modoCt/copus/[^/]+/record\.json$", "system_claim")
    N.G33 = lazo("registros_modoCg_local.tgz", r"runs/modoCg/copus/[^/]+/record\.json$", "system_claim")
    N.A94, N.C94 = Grupo({**N.A30.filas, **N.A65.filas}), Grupo({**N.C30.filas, **N.C65.filas})
    N.regA = {**N.A30.reg, **N.A65.reg}
    N.b, N.c, N.c65, N.c94 = ganancias(N.A30, N.B30), ganancias(N.A30, N.C30), ganancias(N.A65, N.C65), ganancias(N.A94, N.C94)
    ronda = [N.B30.reg[v]["final_round"] for v in N.b.gana]
    N.b.una, N.b.dos = ronda.count(1), ronda.count(2)
    N.b.nombres = len(set(N.b.gana) & N.nombres)
    N.P30 = pruebas("registros_modoC.tgz", r"runs/modoC_pocs/[^/]+/validation\.json$")
    N.P65 = pruebas("registros_modoC65.tgz", r"runs/modoC_pocs65/[^/]+/validation\.json$")
    N.PT = pruebas("registros_modoCt.tgz", r"runs/modoCt_pocs/[^/]+/validation\.json$")
    N.PG = pruebas("registros_modoCg_local.tgz", r"runs/modoCg_pocs/[^/]+/validation\.json$")
    pasa0 = lambda reg: (lambda v, x: bool(reg[v]["rounds"][0]["evidence_pass"]))
    N.veto30, N.veto65 = N.A30.con(pasa0(N.C30.reg)), N.A65.con(pasa0(N.C65.reg))
    N.veto94 = Grupo({**N.veto30.filas, **N.veto65.filas})
    N.ciclo = NS(buenas=N.C65.buenas - N.veto65.buenas, falsas=N.C65.falsas - N.veto65.falsas)
    conf = {v: N.opA.filas[v]["conf"] for v in N.A65.filas}
    corte = sorted(conf, key=lambda v: (-conf[v], v))[:N.C65.dice]
    N.mismas = N.A65.con(lambda v, x: v in corte)
    N.sin_memo_A, N.sin_memo_C = (Grupo({v: x for v, x in g.filas.items() if v not in memo}) for g in (N.A65, N.C65))
    dificiles = [v for v, x in N.A65.filas.items() if not x["V"]]
    N.n33, N.C33 = len(dificiles), N.C65.solo(dificiles)
    N.p33 = sum(N.P65.d[v]["n"] for v in dificiles)
    falsas = [v for v, x in N.C65.filas.items() if x["dice"] and not x["V"]]
    entrada = [v for v in falsas if N.C65.reg[v]["final_round"] == 0]
    acepta = lambda g: {v for v in entrada if g.reg[v]["rounds"][0]["evidence_pass"]}
    N.diez = NS(casos=entrada, n=len(entrada), tester=acepta(N.T33), grafo=acepta(N.G33))
    N.diez.n_t, N.diez.n_g, N.diez.los_dos = len(N.diez.tester), len(N.diez.grafo), len(N.diez.tester & N.diez.grafo)
    N.negativas = [v for v, x in N.PT.d.items() if x["n"] == 0]
    with tarfile.open(V7 / "registros_modoCg_local.tgz") as t:
        N.caminos = sum(json.load(t.extractfile(m))["graph"]["paths"] > 0 for m in t if re.match(r"runs/modoCg_pocs/[^/]+/poc\.json$", m.name))
    aud = json.loads((V7 / "auditoria_loop_modoB.json").read_text(encoding="utf-8"))
    N.aud_B = NS(rondas=N.B30.llamadas, copias=sum(bool(x["copied_strings"] or x["copied_ids"]) for x in aud), detalle=[(x["vid"], x["round"], x["copied_strings"]) for x in aud if x["copied_strings"] or x["copied_ids"]])

    # ---- comprobacion sin modelos: el parche aplica y pasan las pruebas del proyecto
    aplica = lambda v, x: x["dice"] and x["A"] and x["F"]
    N.simple30, N.simple65, N.simple94 = N.A30.con(aplica), N.A65.con(aplica), N.A94.con(aplica)
    re_eval = defaultdict(dict)
    with tarfile.open(E / "v11_reeval_formato/reeval.tgz") as t:
        for m in t:
            if q := re.match(r"runs/reeval/(\w+)/((?:CVE|GHSA)-[\w-]+)/eval\.json$", m.name):
                re_eval[q[1]][q[2]] = json.load(t.extractfile(m))
    def formato(g, clave):
        return Grupo({v: ({**x, "V": None, **{k: bool(re_eval[clave][v][c]) for k, c in (("A", "apply_ok"), ("F", "func_ok"), ("S", "exploit_ok"))}} if v in re_eval[clave] else dict(x)) for v, x in g.filas.items()})
    def arregla(g):
        for x in g.filas.values():
            x["V"] = bool(x["A"] and x["F"] and x["S"])
        return Grupo(g.filas)
    N.opA_fmt, N.op_fmt, N.soA_fmt, N.so_fmt = (arregla(formato(g, k)) for g, k in ((N.opA, "modoA_aopus"), (N.op, "v52_c0opus"), (N.soA, "modoA_asonnet"), (N.so, "v52_c0sonnet")))
    N.fmt94 = N.opA_fmt.solo(N.C94.filas).con(aplica)
    N.fmt30, N.fmt65 = N.fmt94.solo(N.C30.filas), N.fmt94.solo(N.C65.filas)
    N.fmt_vs_C = pareada(N.C94, N.fmt94)
    q = [x for x in N.simple94.filas.items() if x[1]["dice"]]
    N.prueba_generada = NS(ok=sum(N.veto94.filas[v]["dice"] for v, x in q if x["V"]), n_ok=sum(x["V"] for v, x in q), mal=sum(N.veto94.filas[v]["dice"] for v, x in q if not x["V"]), n_mal=sum(not x["V"] for v, x in q))
    N.prueba_generada.p = fisher(N.prueba_generada.ok, N.prueba_generada.n_ok - N.prueba_generada.ok, N.prueba_generada.mal, N.prueba_generada.n_mal - N.prueba_generada.mal)

    # ---- otros jueces y pilotos
    jev = {}
    with tarfile.open(V6 / "jev/registros_jev.tgz") as t:
        for m in t:
            if q := re.match(r"cal1/(c0|c0m|c0mr|c0m51|c0mr51)/([^/]+)\.json$", m.name):
                jev[q[1], q[2]] = json.load(t.extractfile(m))
            elif m.name == "cal1/metrics.json":
                N.jev_res = json.load(t.extractfile(m))["discrimination"]["pooled"]
    brazo = {"c0": N.gpt.filas, "c0m": N.hai.filas, "c0mr": N.rag.filas}
    with tarfile.open(E / "v5_1_context_cwe/registros_v51.tgz") as t:
        r51 = {}
        for m in t:
            if q := re.match(r"v51/(c0mr?51)/([^/]+)/(llm_response|eval)\.json$", m.name):
                r51.setdefault((q[1], q[2]), {})[q[3]] = json.load(t.extractfile(m))
    for (g, v), d in r51.items():
        e = d.get("eval")
        if completo(e):
            brazo.setdefault(g, {})[v] = dict(V=bool(e["apply_ok"] and e["func_ok"] and e["exploit_ok"]), conf=d["llm_response"]["generator"]["confidence"])
    filas = [(r["p_yes"], brazo[g][v]["V"], brazo[g][v]["conf"], v) for (g, v), r in jev.items() if r["status"] == "ok" and v in brazo[g]]
    azar, por = random.Random(1), defaultdict(list)
    for f in filas:
        por[f[3]].append(f)
    area = lambda fs, i: auroc([f[i] for f in fs if f[1]], [f[i] for f in fs if not f[1]])
    rep = sorted(area([f for c in azar.choices(sorted(por), k=len(por)) for f in por[c]], 0) for _ in range(300))
    N.jev = NS(n=sum(r["status"] == "ok" for r in jev.values()), con_veredicto=len(filas), auroc=area(filas, 0), conf=area(filas, 2), maximo=max(r["p_yes"] for r in jev.values() if r["status"] == "ok"),
               lo=N.jev_res["auroc_jev_ci95"][0], hi=N.jev_res["auroc_jev_ci95"][1], mi_lo=rep[7], mi_hi=rep[292], no_reportados=sum(r["status"] == "ok" for (g, v), r in jev.items() if g.endswith("51")), entrada=sum(r.get("input_tokens") or 0 for r in jev.values()))
    b = tsv(V6 / "bytecode_pilot/codex_rea_eval.csv")
    N.byte = {g: NS(n=sum(r["run"] == g for r in b), ver=sum(r["run"] == g and r["V"] == "1" for r in b), falsas=sum(r["run"] == g and r["claim"] == "1" and r["V"] != "1" for r in b)) for g in ("control", "rea")}
    loc = V7 / "registros_modoCg_local.tgz"
    ev = [d for g in ("aqwen", "aqwen__initial") for d in del_tgz(loc, rf"runs/local/modoA/{g}/[^/]+/eval\.json$").values()]
    lr, val = del_tgz(loc, r"runs/local/modoA/aqwen/[^/]+/llm_response\.json$"), del_tgz(loc, r"runs/local/pocs/[^/]+/validation\.json$")
    rc = del_tgz(loc, r"runs/local/modoC/cqwen/[^/]+/record\.json$")
    vel = re.search(r"~([\d.]+) tokens/s", texto_tgz(loc, "runs/local/speed.log"))
    N.local = NS(casos=len(lr), parches=len(ev), aplican=sum(bool(e["apply_ok"]) for e in ev), pruebas=sum(x["n"] for x in val.values()), reproducen=sum(x["reproduces"] for x in val.values()), dice=sum(r["generator"]["claim"] == 1 for r in lr.values()),
                 conf=100 * min(r["generator"]["confidence"] for r in lr.values()), sistema=sum(r["system_claim"] == 1 for r in rc.values()), vel=float(vel[1]), analista={r["stages"]["analyst"]["model"].split(":")[-1] for r in lr.values()})
    N.demo = (V7 / "servicio_n8n/report_CVE-2025-1944.md").read_text(encoding="utf-8")
    N.demo_pruebas = int(re.search(r"tests written from the advisory: (\d+)", N.demo)[1])

    # ---- llamadas: latencia (etapas 2 a 5) y tokens por etapa
    piloto = [(d.name, c) for a in sorted((E / "v2_pilot_tournament/pilot").iterdir()) if a.is_dir() and not a.name.startswith("_") for d in sorted(a.iterdir()) if (d / "llm_response.json").exists() for c in llamadas(json.loads((d / "llm_response.json").read_text(encoding="utf-8")))]
    dev = [(d.name, c) for a in ("c0m", "c0mr") for d in sorted((E / "v5_rag/dev_gate" / a).iterdir()) if (d / "llm_response.json").exists() for c in llamadas(json.loads((d / "llm_response.json").read_text(encoding="utf-8")))]
    de = lambda *gs: [(v, c) for g in gs for v, r in g.reg.items() for c in llamadas(r)]
    et = {2: piloto, 3: de(N.c0, N.c0g, N.c1), 4: de(N.conf), 5: de(N.hai, N.rag) + dev}
    N.lat, tiempos = {}, defaultdict(list)
    for k in et:
        for v, c in et[k]:
            tiempos[c[0]].append(c)
    for m, cs in tiempos.items():
        t = [c[3] / 1000 for c in cs]
        N.lat[m] = NS(n=len(cs), mediana=statistics.median(t), p90=percentil(t, .9), maximo=max(t), roles=Counter(c[4] for c in cs))
    N.reintentos_http = sum(c[6] > 1 for cs in tiempos.values() for c in cs)
    seis = ("claude-sonnet-5-5", "claude-opus-5-5", "gpt-6-luna", "claude-haiku-5-5", "gpt-6.2-sol", "deepseek-v4-pro")
    N.n_lat, N.modelos_lat = sum(N.lat[m].n for m in seis), len(seis)
    N.lat_min, N.lat_max = min(N.lat[m].mediana for m in seis), max(N.lat[m].mediana for m in seis)
    N.max_entrada_gpt = max(c[1] for c in tiempos["gpt-6.2-sol"])
    a, b = zip(*[(c[2], c[3] / 1000) for v, c in de(N.c0)])
    N.pearson, N.tok_s, N.n_pearson = statistics.correlation(a, b), statistics.median(x / y for x, y in zip(a, b)), len(a)
    cal = tsv(RAIZ / "results/logs/calls/calls_v2_judge_calibration_totals.csv")
    v0 = tsv(RAIZ / "results/logs/calls/calls_v0_mvp.csv")
    et[2] = piloto + [("calibracion", (r["model"].split(":")[-1], int(r["input_tokens"]), int(r["output_tokens"]), None, None, int(r["calls"]), 1)) for r in cal]
    et[0] = [(r["case"], ("poolside/laguna-xs-2.1", int(r["input_tokens"]), int(r["output_tokens"]), None, None, 1, 1)) for r in v0]
    N.casos_v0 = {r["case"] for r in v0}
    with tarfile.open(E / "v5_1_context_cwe/registros_v51.tgz") as t:
        et[51] = [(m.name.split("/")[-2], c) for m in t if re.match(r"(?:.*/)?c0mr?51/[^/]+/llm_response\.json$", m.name) for c in llamadas(json.load(t.extractfile(m)))]
    et[6] = de(N.so, N.soA, N.op, N.opA)
    suma = lambda cs: NS(llamadas=sum(c[5] if isinstance(c[5], int) else 1 for v, c in cs), entra=sum(c[1] for v, c in cs) / 1e6, sale=sum(c[2] for v, c in cs) / 1e6, usd=sum(usd(c[0], c[1], c[2], not isinstance(c[5], int)) for v, c in cs))
    N.t5 = {k: suma(cs) for k, cs in et.items()}
    vistas, repetidas = set(), []
    for v, c in et[6]:                       # el informe del analista se escribio una vez por caso y lo usan los dos brazos
        k = (v, *c[:4])
        if c[4] == "analyst" and k in vistas:
            repetidas.append((v, c))
        vistas.add(k)
    N.rep6 = suma(repetidas)
    loc_ll = [(v, c) for v, r in lr.items() for c in llamadas(r)]
    N.rep7 = suma([(v, c) for v, c in loc_ll if c[4] == "analyst" and (v, *c[:4]) in vistas])
    escritores = []
    for f, p in (("registros_modoC65.tgz", r"runs/modoC_pocs65/[^/]+/poc\.json$"), ("registros_modoCt.tgz", r"runs/modoCt_pocs/[^/]+/poc\.json$"), ("registros_modoCg_local.tgz", r"runs/modoCg_pocs/[^/]+/poc\.json$")):
        escritores.append([(v, (r["model"].split(":")[-1], r["input_tokens"], r["output_tokens"], None, None, "x", 1)) for v, r in del_tgz(V7 / f, p).items()])
    N.costo_pruebas65 = suma(escritores[0]).usd
    ciclos = [("", ("claude-opus-5-5", g.entra, g.sale, None, None, g.llamadas, 1)) for g in (N.B30, N.C30, N.C65, N.T33, N.G33)]
    N.t5[7] = suma(ciclos + [c for e in escritores for c in e] + loc_ll)
    jev_t = NS(llamadas=0, entra=N.jev.entrada / 1e6, sale=0, usd=usd("jev-latest", N.jev.entrada, 0))
    resta = lambda a, b: NS(**{k: getattr(a, k) - getattr(b, k) for k in ("llamadas", "entra", "sale", "usd")})
    mas = lambda *q: NS(**{k: sum(getattr(a, k) for a in q) for k in ("llamadas", "entra", "sale", "usd")})
    N.t5[6] = mas(N.t5[6], jev_t)
    N.t5_impresa = {k: x for k, x in N.t5.items()}
    N.t5_impresa["total"] = mas(*N.t5.values())
    N.t5 = {**N.t5, 6: resta(N.t5[6], N.rep6), 7: resta(N.t5[7], N.rep7)}
    N.t5["total"] = mas(*N.t5.values())
    N.repetidas = mas(N.rep6, N.rep7)

    # ---- sensibilidades de la regla de cobertura
    piloto0 = N.casos_v0 & set(NO_USADOS)
    N.v0_en_65, N.v0_en_30 = sorted(piloto0), sorted(N.casos_v0 & set(PRINCIPAL))
    g65 = N.gpt.solo(NO_USADOS)
    g65.reg, g65.ruta = N.gpt.reg, N.gpt.ruta
    N.sens = {(e, m, q): regla_cobertura(g, m, piloto0 if q else ()) for e, g in (("etapa 4", N.conf), ("etapa 5", g65)) for m in ("bloque", "linea") for q in (False, True)}
    N.cambia_linea = [v for v in N.cob.filas if N.cob.filas[v]["dice"] != N.cob_linea.filas[v]["dice"]]
    N.g65 = g65
    N.veredicto_cambia = [v for v in NO_USADOS if (v in N.conf.filas) != (v in g65.filas) or (v in N.conf.filas and N.conf.filas[v]["V"] != g65.filas[v]["V"])]

    N.supuesto = lambda far: far + .06 * (100 - far)
    N.disfraz = [int(x) for x in re.search(r"\*\*(?:El juez oficial rechaza[^*]*?)?en (\d+) de (\d+) casos\*\*", (E / "v22_disfraz95/README.md").read_text(encoding="utf-8")).groups()]
    return N
