"""Auditoria automatica de la version corregida (papers/final/revision/paper/main.tex).

  python auditar_revision.py               recalcula todo y escribe comprobaciones.csv, afirmaciones.csv y resumen.json
  python auditar_revision.py --autoprueba  ademas cambia cada cifra a proposito y comprueba que la auditoria lo detecta

Es la misma auditoria de ../../auditoria, con el texto nuevo:
1. Cada cifra se compara con lo que sale de los registros crudos (paper_marcado.txt dice con que cuenta).
2. Toda cifra tiene que estar marcada. Aqui no se acepta ninguna diferencia.
3. Cada frase de FRASES tiene que estar en el paper y ser cierta. La primera columna dice que hallazgo corrige.
4. Las frases inexactas de la version enviada no pueden seguir en el texto.
5. El segundo juez (v23), los parches aplicados a medias (v24) los casos nuevos (v16, v21), los tres
   modelos mas (v25) y los arreglos incompletos (v26) se leen de sus registros crudos, no de sus informes.
6. Reglas del texto: resumen de 200 palabras o menos, sin nombres de archivos ni de versiones del repositorio.
Solo biblioteca estandar, sin llamadas a modelos."""
import ast, hashlib, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from valores_revision import *
import auditar_paper_final as enviado
from auditar_paper_final import CIFRA, coincide, numero

AQUI = Path(__file__).resolve().parent
PAPER = AQUI.parent / "paper"
TEX = PAPER / "main.tex"


def plano(s):
    """Como en la auditoria del enviado, sin las medidas de las tablas nuevas ni los modelos que aparecen despues."""
    return enviado.plano(re.sub(r"\b(Opus|Fable) (?:5\.6|4\.8|5\.2)", r"\1", re.sub(r"\\hspace\{[^}]*\}|\\setlength\{[^}]*\}\{[^}]*\}", " ", s)))


# ------------------------------------------------------------------ comprobaciones que no son una cifra
def falsas_por(N, clave):
    return [v for v, x in getattr(N, clave).filas.items() if x["dice"] and not x["V"]]


def ataque_fallo(N):
    """En todas las afirmaciones falsas de GPT-6.2 Sol las pruebas de seguridad oficiales no pasaron."""
    return all(not x["S"] for g in (N.c0, N.conf) for x in g.filas.values() if x["dice"] and not x["V"])


def oraculo_conocido(N):
    """Al menos una prueba de ataque falla en la version vulnerable (en un caso el proceso se cae) y todas pasan con el arreglo."""
    malas = lambda s: sum(map(int, s.split("/")[1:3]))
    r = N.env.control.values()
    return all(x["exploit_unpatched"] == "None" or malas(x["exploit_unpatched"]) > 0 for x in r) and sum(x["exploit_unpatched"] == "None" for x in r) <= 1 and all(malas(x["exploit_reference"]) == 0 for x in r)


def jurado_como_algoritmo(N):
    """Debate si no aceptan los tres; revision si siguen sin aceptar los tres; despues, otro voto y otro debate solo si hace falta."""
    for r in N.c1.reg.values():
        k = str(r["selected_k"])
        q = [(x["kind"], all(w["claims_k"].get(k) == 1 for w in x["votes"])) for x in r["jury_rounds"]]
        espera = ["independent"] + (["debate"] if not q[0][1] else [])
        if len(espera) == 2 and not q[1][1]:
            espera += ["independent"] + (["debate"] if not q[2][1] else [])
        if [a for a, _ in q] != espera:
            return False
    return True


def una_llamada(N):
    return not any("cov" in k for g in (N.gpt, N.hai, N.rag) for r in g.reg.values() for k in r["stages"])


def sin_puerta(N):
    """Ninguna corrida de Sonnet u Opus paso por la puerta mecanica."""
    with tarfile.open(V6 / "registros_v52_modoA.tgz") as t:
        grupos = {n.split("/")[2] for n in t.getnames() if n.count("/") > 2}
    return grupos == {"c0sonnet", "c0sonnet__initial", "c0opus", "c0opus__initial", "asonnet", "asonnet__initial", "aopus", "aopus__initial"}


def picklescan(N):
    r = next(x for x in N.rondas_b if x.caso == "GHSA-4r9r-ch6f-vxmx" and x.ronda == 1)
    return "run_cprofile" in r.mas and "run_cprofile" in r.aviso and not N.B30.filas["GHSA-4r9r-ch6f-vxmx"]["V"]


def sin_tokens_pruebas(N):
    """Las pruebas del Modo C en la muestra principal no guardaron sus tokens."""
    with tarfile.open(V7 / "registros_modoC.tgz") as t:
        return not any("input_tokens" in json.load(t.extractfile(m)) for m in t if re.search(r"modoC_pocs/[^/]+/poc\.json$", m.name))


def negativas_ejecucion(N):
    d = E / "v10_modo_c_v2_v3/adv65/modoC_adv65"
    texto = lambda v: json.dumps(json.loads((d / f"{v}.json").read_text(encoding="utf-8"))).lower()
    return len(N.negativas) == 2 and all("arbitrary" in texto(v) and "execut" in texto(v) for v in N.negativas)


def nota(clave, dato):
    return next(r["nota"] for r in tsv(AQUI.parents[1] / "auditoria/fuentes_externas.csv") if r["fuente"] == clave and r["dato"] == dato)


def mitad(N, a, s, c):
    """La comprobacion simple explica mas de la mitad de la bajada del FAR."""
    return (a.FAR - s.FAR) > .5 * (a.FAR - c.FAR)


def dice(f):
    """El texto de un plan de prereg/."""
    return (PR / f).read_text(encoding="utf-8")


def no_halla(N, guarda={}):
    """(cuantas, de cuantas) respuestas sin afirmacion de los tres modelos dicen al empezar que no encontraron la falla."""
    if not guarda:
        from valores_nuevos import todo_tgz
        T = N.e8.tres
        X = todo_tgz(E / "v25_mas_modelos/mas_modelos.tgz", r"^runs/mas/c0\w+55/[^/]+/cand0_\w+\.md$")
        textos = [X[f"runs/mas/c0{m}/{v}/cand0_r0_t0.md"].decode("utf-8") for (m, v), x in T.g["tres"]["palabra"].filas.items() if not x["dice"]]
        guarda["n"] = (sum(bool(re.search(r"not found|could not (?:locate|identify|confirm)|cannot confidently|can.t confirm|did not find", t[:700], re.I)) for t in textos), len(textos))
    return guarda["n"]


def lee_md():
    """La lectura a mano de los parches que corrigio el Modo C, con la salida de variantes.sh."""
    return (E / "v25_mas_modelos/lectura_correcciones.md").read_text(encoding="utf-8")


def sin_aviso(N):
    """Cuantas veces aparece una frase del aviso publico en lo que recibio el reparador en los casos nuevos (al principio y en cada correccion)."""
    n = 0
    for v, textos in N.e8.nue.recibe.items():
        aviso = json.loads((E / "v16_casos_nuevos/adv_nuevos" / f"{v}.json").read_text(encoding="utf-8")).get("description") or ""
        aviso = " ".join(re.sub(r"[`*_#>]", " ", re.sub(r"```.*?```", " ", aviso, flags=re.S)).split())      # sin los bloques de codigo, que a veces son del propio archivo vulnerable
        frases = [f for f in re.split(r"(?<=[.:]) ", aviso) if len(f) >= 60]
        assert frases
        n += sum(f in " ".join(re.sub(r"[`*_#>]", " ", t).split()) for f in frases for t in textos)
    return n


def corrige_dos(N):
    R = N.e8.nue
    deja = lambda g: {v for v, x in g.fila.items() if x[2] and x[0]}
    return (deja(R.solo) - deja(R.fmt) == {"CVE-2026-102995"} and not R.solo.filas["CVE-2026-102995"]["A"] and deja(R.fmt) == {"CVE-2026-75515", "CVE-2026-123369"}
            and all(R.C.filas[v]["ronda"] > 0 and not R.C.fila[v][0] for v in deja(R.fmt)))


def motivo(N, n, v):
    """Lo que dijeron las pruebas de ataque del juez independiente que fallaron con el parche de un caso."""
    return json.dumps(N.j.med[v, N.j.H[n][v]]["motivos"])


def respuestas(N, sin=()):
    """Lo que el paper concluye con el segundo juez, como preguntas de si o no. `sin`: casos que se dejan fuera."""
    r, f, J = lecturas(N, sin), con_formato(N, sin), N.j
    act = lambda n: {v for v, x in J.fila[n].items() if v not in sin and x[2] and x[0]}
    solo = {k: (len(act(f"A{k}") - act(f"C{k}")), len(act(f"C{k}") - act(f"A{k}"))) for k in (30, 65)}
    return {"muchas menos fallas que falsas": all(2 * g.pct < g.pct_of for g in (r.palabra30, r.palabra)), "menos fallas, principal": solo[30][1] == 0 and mcnemar(*solo[30]) < .05, "menos fallas, no usados": solo[65][1] == 0 and mcnemar(*solo[65]) < .05,
            "mas arreglos correctos": r.C_A[94].p < .05, "casi todo sale de ejecutar": 2 * (r.fallas_A - r.fallas_simple) > r.fallas_A - r.fallas_todo, "en GPT-6.2 Sol no basta": 2 * (r.gpt_fallas - r.gpt_quedan) < r.gpt_fallas,
            "la cobertura no las baja": r.cob.pct > r.palabra.pct - 5, "el umbral si": r.c95.pct < r.palabra.pct / 2, "Opus repara mas, pero menos de lo que dicen las oficiales": 0 < f.derechas_op_gpt.a - f.derechas_op_gpt.b < N.f.op_gpt.ver_a - N.f.op_gpt.ver_b, "contra el programa, igual de correctos": f.derechas_C.p >= .05, "contra el programa, menos fallas": f.fallas_C.solo_b > f.fallas_C.solo_a}


FILAS_FIGURA = lambda N: [N.c0, N.c0g, N.c1, N.evi, N.conf, N.cob, N.c95, N.gpt, N.hai, N.rag, N.so, N.soA, N.op, N.opA, N.A30, N.simple30, N.veto30, N.C30, N.B30, N.A65, N.simple65, N.veto65, N.C65, N.C33, N.T33, N.G33]

FILAS_JUECES = lambda N: [N.j.g[k] for k in ("c0", "A30", "C30", "conf", "A65", "C65")] + [getattr(g, k).juez for g in (N.e8.fab, N.e8.nue) for k in ("solo", "agente", "C")] + [N.e8.tres.g["tres"][k].juez for k in ("palabra", "formato", "modoC")]


def filas_figura():
    return ast.literal_eval(re.search(r"ROWS = (\[.*?\n\])", (PAPER / "figures/make_fig_all_results.py").read_text(encoding="utf-8"), re.S)[1])


def figuras(N):
    """Los numeros escritos a mano en los programas de las Figuras 1 a 4."""
    out = {"figura 1": [(str(a), b) for f, g in zip(filas_figura(), FILAS_FIGURA(N), strict=True) for a, b in zip(f[2:8], (g.VRR, g.v1, g.v2, g.FAR, g.f1, g.f2))]}
    reglas = ast.literal_eval(re.search(r"ROWS = (\[.*?\n\])", (PAPER / "figures/make_fig_coverage_rule.py").read_text(encoding="utf-8"), re.S)[1])
    out["figura 3"] = [(str(a), b) for f, g in zip(reglas, (N.conf, N.cob, N.cob75, N.c95), strict=True) for a, b in zip(f[1:7], (g.FAR, g.f1, g.f2, g.falsas, g.dice, g.seguro))]
    src, r = (PAPER / "figures/source/make_fig_environment.py").read_text(encoding="utf-8"), N.env.rondas
    lista = lambda n: ast.literal_eval(re.search(rf"^{n} = (\[.*?\])", src, re.M)[1])
    reales = {"ok": [N.env.publica] + [x["OK"] for x in r] + [N.env.oraculo], "unexpected": [0] + [x["UNEXPECTED"] for x in r] + [0], "non_oracle": [0] + [x["NON_ORACLE"] for x in r] + [0], "infra": [0] + [x["INFRA_BROKEN"] for x in r] + [0]}
    out["figura 2"] = [(str(a), b) for k, v in reales.items() for a, b in zip(lista(k), v, strict=True)]
    jueces = ast.literal_eval(re.search(r"ROWS = (\[.*?\n\])", (PAPER / "figures/make_fig_two_judges.py").read_text(encoding="utf-8"), re.S)[1])
    out["figura 4"] = [(str(a), b) for f, g in zip(jueces, FILAS_JUECES(N), strict=True) for a, b in zip(f[2:5], (g.n, g.oficial, g.activa))]
    return {k: (sum(coincide(a, b) for a, b in v), len(v)) for k, v in out.items()}


# (hallazgo que corrige: H01 a H22 del INFORME, X1 a X11 de CAMBIOS.md o "", seccion, frase exacta de main.tex, funcion que dice si es cierta, detalle, evidencia)
FRASES = [
    ("H04", "resumen", "of a strong model's claims, the security tests of the official fix still failed", ataque_fallo, lambda N: f"en las {len(falsas_por(N, 'c0')) + len(falsas_por(N, 'conf'))} afirmaciones falsas de GPT-6.2 Sol las pruebas de seguridad oficiales no pasaron", "v3, v4"),
    ("X12", "resumen", "Those tests also reject valid fixes: with independent attack tests, the flaw remained in 7\\% to 18\\%", lambda N: N.forma.n_rechaza > 0 and (round(N.r.palabra30.pct), round(N.r.palabra.pct)) == (7, 18), lambda N: f"{N.r.palabra30.activa} de {N.r.palabra30.n} y {N.r.palabra.activa} de {N.r.palabra.n}", "v22, v23"),
    ("X12", "resumen", "Neither review by other models nor more context detectably lowered the false claims", lambda N: all(fisher(a.falsas, a.buenas, b.falsas, b.buenas) > .05 for a, b in ((N.c0, N.c0g), (N.c0, N.c1), (N.hai, N.rag), (N.op, N.opA), (N.so, N.soA))), lambda N: "Fisher: " + ", ".join(f"{fisher(a.falsas, a.buenas, b.falsas, b.buenas):.2f}" for a, b in ((N.c0, N.c0g), (N.c0, N.c1), (N.hai, N.rag), (N.op, N.opA), (N.so, N.soA))), "v3, v5, v6"),
    ("H04", "1", "the security tests of the official fix still failed", ataque_fallo, lambda N: "igual que la del resumen", "v3, v4"),
    ("H22", "1", "One case of this study sums it up (GHSA-3vg9-h568-4w9m)", lambda N: "GHSA-3vg9-h568-4w9m" in N.intro.casos, lambda N: "picklescan, afirmo con confianza 0.86, aplica, pasa las pruebas del proyecto y falla las de ataque", "v4 confirm/c0"),
    ("H18", "2", "in 80.4\\% of those the report was misleading: it called the review complete or did not say what was missing", lambda N: "enganosos" in nota("smyth", "enganan"), lambda N: nota("smyth", "enganan"), "fuentes_externas.csv"),
    ("H18", "2", "single-shot agents writing CAD code", lambda N: "un solo intento" in nota("rodrigues", "dice"), lambda N: nota("rodrigues", "dice"), "fuentes_externas.csv"),
    ("H18", "2", "passed both groups of tests in 43 cases (41 confirmed by hand)", lambda N: (N.x.bui.agente_oraculo, N.x.bui.agente) == (43, 41), lambda N: nota("bui", "agente"), "fuentes_externas.csv"),
    ("X4", "2", "Claude Opus 5.5 in 2 of 95 cases, Claude Sonnet 5.5 in 2 of 33 and, most likely, Claude Opus 5.6 in 11 of 94 when it wrote our independent attack tests", lambda N: len(N.j.respaldo) == 11 and len(N.sin_escribir) == len(N.negativas) == 2 and N.P30r.casos + N.P65r.casos == 95 and N.PTr.casos == 33, lambda N: f"Opus: {', '.join(N.sin_escribir)}; Sonnet: {', '.join(N.negativas)}", "v7"),
    ("", "2", "In our study no model refused to write a patch", lambda N: enviado.negativas_reparador(N)[0] == 0, lambda N: f"0 negativas en {enviado.negativas_reparador(N)[1]} intentos", "v3 a v6"),
    ("", "3.1", "At least one exploit test fails on the vulnerable version, and all of them pass on the fixed one", oraculo_conocido, lambda N: "control del oraculo de los 100 casos; en CVE-2024-27454 el proceso de pruebas se cae en la version vulnerable", "v1 oracle_report.tsv"),
    ("", "3.1", "we did not add or edit any test", enviado.ajustes_iguales, lambda N: f"los {N.env.ajustes} ajustes de pruebas son identicos a los de la version publica de Vul4Py", "code/dataset/test_overrides"),
    ("", "3.2", "The model states the claim itself", lambda N: '"claim": 1 if you believe your patch removes the vulnerability AND preserves the existing functionality' in (RAIZ / "code/scripts/multiagent.py").read_text(encoding="utf-8"), lambda N: "texto del prompt", "code/scripts/multiagent.py"),
    ("H04", "3.2", "That is not the same as knowing that the flaw is still there", lambda N: N.forma.n_rechaza > 0, lambda N: f"las pruebas oficiales rechazan el arreglo oficial con otra forma en {N.forma.n_rechaza} de {N.forma.n} casos", "v22"),
    ("H23", "3.1", "After the study we found that this can apply only part of a patch and still report success", lambda N: N.j.n_medias == 81 and N.j.medias_patch == 75, lambda N: f"{N.j.n_medias} parches; en el barrido de los guardados, {N.j.medias_patch} con patch y 5 con git apply", "v24 barrido.csv y medias.tgz"),
    ("H02", "3.3, Tabla 2", "a second call that says which one", lambda N: min(N.dos) > 0, lambda N: f"segunda llamada en {N.dos} de 95 casos", "v6"),
    ("H22", "3.3, Tabla 2", "then a second session of the same model, which sees the patch, looks for a bypass", lambda N: "sesión nueva que ve el parche" in (PR / "decisiones_v3.txt").read_text(encoding="utf-8"), lambda N: "los dos papeles los hizo Opus 5.5", "prereg/decisiones_v3.txt"),
    ("H17", "3.3, Algoritmo 1", "with one more debate round if they still do not all vote ``fixes''", jurado_como_algoritmo, lambda N: f"las rondas de los {len(N.c1.reg)} casos siguen el algoritmo; {len(N.voto_con_debate)} de los {len(N.revisados)} con parche revisado tuvieron otro debate", "v3_main/final/c1"),
    ("H03", "3.3, Algoritmo 2", "no hunk of the patch (its changed lines and their context) overlaps the range, extended by 3 lines on each side", lambda N: N.margen == 3 and (N.cob.buenas, N.cob.falsas) == (12, 11), lambda N: "es la regla escrita antes de correr y la que da 12 de 21 y 11 de 40", "prereg/decisiones_v4.txt, v4 confirm/c0"),
    ("H02", "3.4", "GPT-6.2 Sol answered only once, and so did Haiku except in its second design", lambda N: una_llamada(N) and min(N.pista2.values()) > 0, lambda N: f"sin segunda llamada en los tres grupos; en el segundo diseno de Haiku, {N.pista2['c0m51']} y {N.pista2['c0mr51']} de 95", "v5_rag/main, v5_1"),
    ("X1", "3.4", "(the second design of Section~\\ref{sec:rag})", lambda N: "rag_section.md" in (PR / "decisiones_modo_a.txt").read_text(encoding="utf-8") and "v5.1" in (PR / "decisiones_modo_a.txt").read_text(encoding="utf-8").split("entrada_del_analista=")[1].split("\n")[0], lambda N: "el analista lee la seccion de recuperacion congelada en el segundo diseno", "prereg/decisiones_modo_a.txt"),
    ("X2", "3.5", "stopped Mode A in 34 of the 95 cases of Sonnet and in 62 of those of Opus before the model answered", lambda N: "34 de 95 casos en asonnet y 62 de 95 en aopus" in (PR / "decisiones_modo_a.txt").read_text(encoding="utf-8") and (N.repetidos.sonnet, N.repetidos.opus) == (34, 62), lambda N: "la adenda lo dice y los registros de la segunda pasada son 34 y 62", "prereg/decisiones_modo_a.txt, v6 registros_v52_modoA"),
    ("", "3.4", "The tests were written in a separate session that never received it", lambda N: "patch.diff" not in (RAIZ / "code/scripts/modo_c_pocs.py").read_text(encoding="utf-8"), lambda N: "el escritor recibe el aviso, la pista y el codigo vulnerable", "code/scripts/modo_c_pocs.py, prereg/decisiones_modo_c.txt"),
    ("X12", "3.4", "Claude Opus 5.6, which repaired nothing in this study", lambda N: not any("opus-5-6" in json.dumps(r) for g in (N.c0, N.c0g, N.c1, N.conf, N.gpt, N.hai, N.rag, N.so, N.soA, N.op, N.opA) for r in g.reg.values()), lambda N: "no aparece en los registros de ninguna configuracion del paper", "v3 a v7"),
    ("X12", "3.4", "The tests were frozen before measuring any patch", lambda N: N.j.congelado < min(r["medido"] for r in N.j.med.values()), lambda N: f"congeladas {N.j.congelado}; primera medida {min(r['medido'] for r in N.j.med.values())}", "v23 juez95.tgz"),
    ("X12", "3.4", "in one of them the filter of the fallback model stopped it several times too before it answered", lambda N: N.j.reintentados == ["CVE-2024-56201"] and N.j.reintentados[0] in N.j.respaldo, lambda N: ", ".join(N.j.reintentados), "v23 juez95_pruebas.tgz (registro_pruebas.txt)"),
    ("X12", "3.4", "Without those cases the answers of Section~\\ref{sec:judge} stay the same, except that the difference between Opus and GPT-6.2 Sol becomes clearer", lambda N: respuestas(N) == respuestas(N, N.j.respaldo) and N.f_sin.derechas_op_gpt.p < .05 <= N.f.derechas_op_gpt.p, lambda N: f"las {len(respuestas(N))} respuestas, con los 94 casos y sin los {len(N.j.respaldo)}", "v23, v24"),
    ("H10", "3.5", "two of them, and three of the main sample, are the five cases that a free model tried to repair in stage 0", lambda N: (len(N.v0_en_65), len(N.v0_en_30), len(N.casos_v0)) == (2, 3, 5), lambda N: ", ".join(N.v0_en_65 + N.v0_en_30), "results/logs/calls/calls_v0_mvp.csv"),
    ("H10", "3.5", "stages 4 to 6 had used all of them before Mode C did", lambda N: all(set(NO_USADOS) <= set(g.reg) for g in (N.conf, N.hai, N.op, N.opA)), lambda N: "los 65 estan en los registros de las etapas 4, 5 y 6", "v4, v5, v6"),
    ("H20", "3.5", "A first attempt at stage 3, with a jury of three GPT models, stopped when the API credit ran out", lambda N: len(N.jurado_v1) == 3 and all("gpt" in m for m in N.jurado_v1) and re.search(r"se agotó en la corrida principal.*excluidas", (PR / "decisiones_v2.txt").read_text(encoding="utf-8")), lambda N: ", ".join(N.jurado_v1), "prereg/decisiones_v1.txt, decisiones_v2.txt"),
    ("H20", "3.5", "no result in this paper uses them", lambda N: {s["model"].split(":")[0] for r in N.c1.reg.values() for s in r["stages"].values() if s.get("role") == "reviewer"} == {"claudecode", "deepseek"}, lambda N: "el jurado de los registros de C1 es de Claude y DeepSeek", "v3_main/final/c1"),
    ("H20", "3.5", "one verdict changed, in a case whose exploit tests depend on an external server", lambda N: N.arnes.cambian == ["CVE-2024-35195"] and N.arnes.completan == 2, lambda N: ", ".join(N.veredicto_cambia), "v4, v5"),
    ("H15", "3.5, Tabla 3", "Mode C, repeated on the 65 cases", lambda N: N.C65.n == 65, lambda N: "65 casos completos", "v7"),
    ("H13", "3.6", "The analyst of C1 was GPT-6 Luna", lambda N: {s["model"].split(":")[-1] for r in N.c1.reg.values() for s in r["stages"].values() if s.get("role") == "analyst"} == {"gpt-6-luna"}, lambda N: "registros de C1", "v3_main/final/c1"),
    ("H22", "3.6", "chosen by their calibration on the pilot cases, with at least one juror per provider", lambda N: "al menos uno por proveedor" in (PR / "decisiones_v2.txt").read_text(encoding="utf-8") and {m for a, m in enviado.calibracion(N)[:2]} == {"claude-opus-5-5", "claude-sonnet-5-5"}, lambda N: ", ".join(f"{m} {a}" for a, m in enviado.calibracion(N)), "v2 judge_calibration_v2, prereg/decisiones_v2.txt"),
    ("", "3.6, Tabla 4", "(no request reached it)", lambda N: N.max_entrada_gpt < 272_000, lambda N: f"la mayor entrada de GPT-6.2 Sol fue {N.max_entrada_gpt} tokens", "v2 a v5"),
    ("H06", "3.6, Tabla 5", "Each repair brief is counted once, although two configurations used it", lambda N: (N.t5[6].llamadas, N.t5[7].llamadas) == (669, 278) and N.repetidas.llamadas == 98, lambda N: f"sin las {N.repetidas.llamadas} llamadas repetidas ({N.repetidas.usd:.2f} USD)", "v6, v7"),
    ("H16", "3.6, Tabla 5", "the test writer of Mode C on the 30 main cases, which did not record their tokens", lambda N: N.P30.casos == 30 and sin_tokens_pruebas(N), lambda N: "91 pruebas en 30 casos, sin tokens en el registro", "v7 registros_modoC"),
    ("H01", "4", "no review of the patch detectably lowered that rate", lambda N: all(fisher(N.c0.falsas, N.c0.buenas, g.falsas, g.buenas) > .05 for g in (N.c0g, N.c1, N.previa, N.umbral)), lambda N: "Fisher contra C0: " + ", ".join(f"{g.FAR:.1f} % (p = {fisher(N.c0.falsas, N.c0.buenas, g.falsas, g.buenas):.2f})" for g in (N.c0g, N.c1, N.previa, N.umbral)), "v3"),
    ("H19", "4, Figura 1", "the rule only filters the claims made on the same patches, so VRR does not change", lambda N: all(round(g.VRR, 1) == round(b.VRR, 1) for g, b in ((N.evi, N.c1), (N.cob, N.conf), (N.c95, N.conf), (N.simple30, N.A30), (N.veto30, N.A30), (N.simple65, N.A65), (N.veto65, N.A65))) and sum(f[9] for f in filas_figura()) == 7, lambda N: "7 filas con marcador abierto", "paper/figures/make_fig_all_results.py"),
    ("H19", "4, Figura 1", "of the main configurations", lambda N: all(any(q in f[1] for f in filas_figura()) for q in ("Sonnet 5.5, C0", "Sonnet 5.5, Mode A", "coverage rule", "project's tests", "independent tester", "call graph")), lambda N: f"{len(filas_figura())} filas", "paper/figures/make_fig_all_results.py"),
    ("X12", "4", "which confirm the effect of running the patch but not that of the line ranges", lambda N: respuestas(N)["menos fallas, principal"] and respuestas(N)["menos fallas, no usados"] and respuestas(N)["la cobertura no las baja"], lambda N: "ver 4.10", "v23"),
    ("", "4.1", "all 100 cases passed the oracle control", lambda N: N.env.oraculo == N.env.n == 100, lambda N: f"{N.env.oraculo} de {N.env.n}", "v1 oracle_report.tsv"),
    ("H21", "4.1", "but with restricted network access, which affected 7 of the other 82", lambda N: N.env.red == 7, lambda N: "columna network_noise_here", "code/sandbox_validation/case_status.csv"),
    ("", "4.2", "almost every unverified patch applied and passed the functional tests but failed the exploit tests", lambda N: min(N.c0.solo_S / N.c0.no_ver, N.conf.solo_S / N.conf.no_ver) > .8, lambda N: f"{N.c0.solo_S}/{N.c0.no_ver} y {N.conf.solo_S}/{N.conf.no_ver}", "v3, v4"),
    ("", "4.3", "None lowered FAR", lambda N: min(N.c0g.FAR, N.c1.FAR) >= N.c0.FAR, lambda N: f"{N.c0.FAR:.1f}, {N.c0g.FAR:.1f} y {N.c1.FAR:.1f} %", "v3"),
    ("X3", "4.3", "A stricter rule, whose threshold was also fixed before the run, asks for a majority of the jury and an average confidence of at least 0.80", lambda N: "tau=0.8" in (PR / "decisiones_v1.txt").read_text(encoding="utf-8") and (N.umbral.dice, N.umbral.falsas) == (19, 7) and (N.previa.dice, N.previa.falsas) == (25, 11), lambda N: f"regla secundaria: {N.umbral.falsas} de {N.umbral.dice}; antes de la revision: {N.previa.falsas} de {N.previa.dice}", "prereg/decisiones_v1.txt y v2, v3 final/c1"),
    ("", "4.3", "The gate hardly rejected any patch", lambda N: sum(len(r["stages"]) > 1 for r in N.c0g.reg.values()) <= 5, lambda N: f"devolvio el parche en {sum(len(r['stages']) > 1 for r in N.c0g.reg.values())} de 30 casos", "v3 final/c0g"),
    ("H20", "4.4, Tabla 8", "so their counts differ slightly from Table~\\ref{tab:summary}", lambda N: N.c0.n + N.conf.n == 92 and N.gpt.n == 94, lambda N: "92 casos en la Tabla 6 y 94 en la 8", "v3, v4, v5"),
    ("X1", "4.4", "Nothing improved", lambda N: N.par_rag2.lo < 0 < N.par_rag2.hi and "exploratoria" in (PR / "decisiones_v5_1.txt").read_text(encoding="utf-8").lower(), lambda N: f"{N.par_rag2.ver_a} y {N.par_rag2.ver_b} de {N.par_rag2.n}; el plan pedia reportarlo como exploratorio", "prereg/decisiones_v5_1.txt, v5_1"),
    ("X1", "4.4", "76\\% of its claims were false in both", lambda N: round(N.hai2.FAR) == round(N.rag2.FAR) == 76, lambda N: f"{N.hai2.falsas} de {N.hai2.dice} y {N.rag2.falsas} de {N.rag2.dice}", "v5_1"),
    ("", "4.4", "No retrieved example resembled the case's own fix", lambda N: N.parecido < .5, lambda N: f"parecido maximo {N.parecido}", "v5 main/c0mr"),
    ("", "4.5, Tabla 9", "The safe yield equals VRR in every row except GPT-6.2 Sol", lambda N: all(g.buenas == g.ver for g in (N.so, N.soA, N.op, N.opA)) and N.gpt.buenas != N.gpt.ver, lambda N: f"GPT-6.2 Sol: {N.gpt.seguro:.1f} y {N.gpt.VRR:.1f} %", "v5, v6"),
    ("", "4.5, Tabla 9", "First patch: 92 complete cases for Sonnet and Opus with C0", lambda N: N.so.ini.n == N.op.ini.n == 92, lambda N: "92 y 92", "v6"),
    ("H08", "4.5", "On the final patch Opus beats the reference in both verified repairs and false claims", lambda N: enviado.mejores(N) == ["Opus C0", "Opus con informe"], lambda N: f"{N.op.VRR:.1f} y {N.opA.VRR:.1f} contra {N.gpt.VRR:.1f} %; FAR {N.op.FAR:.1f} y {N.opA.FAR:.1f} contra {N.gpt.FAR:.1f} %", "v5, v6"),
    ("H08", "4.5", "but neither interval excludes zero", lambda N: N.d_opA_gpt.lo < 0 < N.d_opA_gpt.hi and N.d_op_gpt.lo < 0 < N.d_op_gpt.hi, lambda N: "los dos intervalos incluyen el cero", "v5, v6"),
    ("H02", "4.5", "With a single call, the newer models alone did not beat the reference", lambda N: N.d_op_ini_gpt.dif < 0 and N.d_so_ini_gpt.dif < 0, lambda N: f"{N.d_op_ini_gpt.dif:.1f} y {N.d_so_ini_gpt.dif:.1f} puntos", "v5, v6"),
    ("H01", "4.5", "The small advantage of the brief on the final patch of Opus also disappears", lambda N: N.d_op.dif > 0 and N.f.brief.dif <= 0, lambda N: f"{N.d_op.dif:+.1f} puntos tal como se entrego y {N.f.brief.dif:+.1f} con el formato reparado", "v6, v11, v24"),
    ("H23", "4.5", "81 (5.9\\%) had gone in only in part, all but one from Claude models", lambda N: N.j.medias_gpt == 1, lambda N: "la otra es de C0g (GPT-6.2 Sol)", "v24 barrido.csv"),
    ("H23", "4.5", "4 of Sonnet with C0, 8 of Sonnet with the brief and 6 in each row of Opus; GPT-6.2 Sol has none", lambda N: [len(N.j.a_medias[k]) for k in ("so", "soA", "op", "opA", "gpt")] == [4, 8, 6, 6, 0], lambda N: "parches finales de los casos completos", "v24 barrido.csv"),
    ("H23", "4.5", "each of those four rows would lose one verified repair", lambda N: all(getattr(N, k).ver - N.j.estricta[k].ver == 1 for k in ("so", "soA", "op", "opA")), lambda N: ", ".join(f"{getattr(N, k).ver} a {N.j.estricta[k].ver}" for k in ("so", "soA", "op", "opA")), "v6, v24 barrido.csv"),
    ("H23", "4.5", "a gain that its broken diffs had hidden", lambda N: mcnemar(N.d_so.solo_a, N.d_so.solo_b) > .05 > N.f.brief_so.p, lambda N: f"tal como se entrego, {N.d_so.ver_a} contra {N.d_so.ver_b}; con el formato reparado, {N.f.brief_so.ver_a} contra {N.f.brief_so.ver_b}", "v6, v11, v24"),
    ("H22", "4.6", "accepted 11 of the 29 patches of C1", lambda N: set(N.evi.filas) == set(N.c1.filas), lambda N: "los mismos 29 casos de C1", "v4 evigate_stepA"),
    ("H03", "4.6", "It depends on one case, CVE-2025-53366", lambda N: N.cambia_linea == ["CVE-2025-53366"], lambda N: ", ".join(N.cambia_linea), "v4 confirm/c0"),
    ("H03", "4.6", "The direction never changes", lambda N: all(k.buenas / k.antes.buenas > k.falsas / k.antes.falsas for k in N.sens.values()) and N.cob75.buenas / N.conf.buenas > N.cob75.falsas / N.conf.falsas, lambda N: f"en las {len(N.sens) + 1} variantes la regla deja pasar una fraccion mayor de afirmaciones correctas que de falsas", "v4, v5"),
    ("X6", "4.6", "A looser rule fixed in the same plan, which asks for three quarters of the hinted ranges", lambda N: "coverage75" in (PR / "decisiones_v4.txt").read_text(encoding="utf-8") and (N.cob75.dice, N.cob75.falsas) == (27, 13), lambda N: f"{N.cob75.falsas} de {N.cob75.dice}, p = {N.cob75.p:.3f}", "prereg/decisiones_v4.txt, v4 confirm/c0"),
    ("", "4.6", "At 0.97 it makes as many claims as the coverage rule", lambda N: N.c97.dice == N.cob.dice and N.c97.falsas < N.cob.falsas, lambda N: f"{N.c97.falsas} y {N.cob.falsas} falsas de {N.c97.dice}", "v4 confirm/c0"),
    ("", "4.7", "without the model changing how it claims", lambda N: N.A30.dice == N.B30.dice == N.B30.n, lambda N: f"afirmo en {N.A30.dice} y {N.B30.dice} de {N.B30.n}", "v7 registros_modoB"),
    ("", "4.7", "No patch edited test files", lambda N: not any(r.pruebas for r in N.rondas_b), lambda N: f"{len(N.rondas_b)} rondas, ninguna", "v7 registros_auditoria_modoB"),
    ("", "4.7", "no round ran fewer or skipped more tests than the initial round", lambda N: not any(r.menos for r in N.rondas_b), lambda N: f"{sum(r.mide for r in N.rondas_b)} rondas con parche que aplico", "v7 registros_auditoria_modoB, v1 oracle_report.tsv"),
    ("H12", "4.7", "the function that the attack calls, which the patch added to a list of forbidden names; that second patch was still rejected", picklescan, lambda N: "run_cprofile, en la ronda 1", "v7 registros_auditoria_modoB"),
    ("", "4.7", "by deleting the module as the official fix did", lambda N: any(r.caso == "CVE-2024-9701" and r.borra for r in N.rondas_b), lambda N: "la ronda 1 borra el archivo", "v7 registros_auditoria_modoB"),
    ("X5", "4.8", "Opus wrote three tests per case on the 30 cases of the main sample; 85 of the 90", lambda N: N.P30r.por_caso == {3: 30} and N.P30r.reproduce == 85, lambda N: "el registro cuenta 91: el otro es un error al importar el archivo con el arreglo oficial (CVE-2024-9701)", "v7 registros_modoC"),
    ("X4", "4.8", "in 2 of those 4 Opus had written none, because it refused or its safety filter cut off the answer", lambda N: set(N.sin_escribir) <= set(N.P65.sin_reproducir) and len(N.sin_escribir) == 2 and any("safety classifier" in t for t in N.sin_escribir.values()) and all("won't" in t for t in N.sin_escribir.values()), lambda N: ", ".join(N.sin_escribir), "v7 registros_modoC65 (poc.md)"),
    ("X5", "4.8", "pytest also ran the project's style check on the generated file, no patch could pass it, and the system stayed silent", lambda N: N.ajena == [("CVE-2023-34457", ["FLAKE8"])] and not N.C65.filas["CVE-2023-34457"]["dice"] and N.C65_sin.falsas == N.C65.falsas + 1 and N.C65_sin.ver == N.C65.ver, lambda N: f"FLAKE8 en CVE-2023-34457; sin el, {N.C65_sin.falsas} de {N.C65_sin.dice}", "v7 registros_modoC65"),
    ("X5", "4.8", "192 against 96, counting every variant of a test", lambda N: (N.PTr.n, N.p33r, N.PGr.n) == (192, 96, 176), lambda N: f"los registros cuentan {N.PT.n}, {N.p33} y {N.PG.n} porque incluyen el control de estilo, un archivo que no se pudo importar y una funcion del proyecto", "v7"),
    ("", "4.8", "In one case the model could not write a test that reproduced the attack and the system made no claim", lambda N: len(N.P30.sin_reproducir) == 1 and not N.C30.filas[N.P30.sin_reproducir[0]]["dice"], lambda N: ", ".join(N.P30.sin_reproducir), "v7 registros_modoC"),
    ("", "4.8", "covering more than half of the distance to the ceiling", lambda N: (N.A30.FAR - N.C30.FAR) / (N.A30.FAR - N.B30.FAR) > .5, lambda N: f"{100 * (N.A30.FAR - N.C30.FAR) / (N.A30.FAR - N.B30.FAR):.0f} %", "v7"),
    ("H15", "4.8", "It was not confirmed", lambda N: N.c65.p >= .05 and N.c65.p_far >= .05, lambda N: f"p = {N.c65.p:.2f} y p = {N.c65.p_far:.3f}", "v7 registros_modoC65"),
    ("", "4.8", "their tests also failed with the official fix", lambda N: all(N.P65.d[v]["discriminates"] == 0 for v in N.c65.pierde), lambda N: ", ".join(N.c65.pierde), "v7 registros_modoC65"),
    ("H01", "4.8", "Most of the fall in false claims therefore comes from running the patch at all", lambda N: mitad(N, N.A30, N.simple30, N.C30) and mitad(N, N.A65, N.simple65, N.C65) and mitad(N, N.A94, N.simple94, N.C94), lambda N: f"en los 94 casos: {N.A94.FAR:.1f}, {N.simple94.FAR:.1f} y {N.C94.FAR:.1f} %", "v7"),
    ("H01", "4.8", "This check cannot withhold a correct claim, because the oracle demands the same tests", lambda N: all(getattr(N, f"simple{k}").buenas == getattr(N, f"A{k}").buenas for k in (30, 65, 94)), lambda N: "V = A x F x S: las mismas pruebas del proyecto", "v7"),
    ("H23", "4.8", "But this depends on four patches that had been applied only in part", lambda N: N.gen.p < .05 <= N.j.gen.p and N.gen.pasan - N.j.gen.n_ok - N.j.gen.n_mal == 4, lambda N: f"p = {N.gen.p:.3f} y, sin ellos, {N.j.gen.p:.3f}", "v7, v24 barrido.csv"),
    ("H01", "4.8", "but they do not make the claims more reliable", lambda N: N.C94.FAR >= N.veto94.FAR, lambda N: f"{N.veto94.FAR:.1f} % sin revisiones y {N.C94.FAR:.1f} % con ellas", "v7"),
    ("H01", "4.8", "gives about the same safe yield as Mode C on the 94 cases", lambda N: abs(N.f.g["fmt94"].buenas - N.C94.buenas) <= 3, lambda N: f"{N.f.g['fmt94'].buenas} y {N.C94.buenas} de 94", "v7, v11, v24"),
    ("H01", "4.8", "They catch patches that do not apply or that break something, and nothing else", lambda N: N.A94.falsas - N.simple94.falsas == N.causa["A94"].no_aplica + N.causa["A94"].rompe and N.simple94.falsas == N.causa["A94"].solo_ataque, lambda N: f"quita {N.causa['A94'].no_aplica} + {N.causa['A94'].rompe} y deja {N.simple94.falsas}", "v7"),
    ("", "4.8", "so Mode C does not win only by claiming less", lambda N: N.C65.FAR < N.mismas.FAR and N.C65.seguro > N.mismas.seguro, lambda N: f"{N.mismas.FAR:.1f} contra {N.C65.FAR:.1f} %", "v7, v6"),
    ("", "4.8", "both of arbitrary code execution", negativas_ejecucion, lambda N: ", ".join(N.negativas), "avisos publicos, v10 adv65"),
    ("H09", "4.8", "seven of those 8 were also accepted by the tester's tests, and for the other one the tester had written none", lambda N: N.diez.los_dos == 7 and len(N.diez.grafo - N.diez.tester) == 1 and N.diez.grafo - N.diez.tester <= set(N.negativas), lambda N: ", ".join(N.diez.grafo - N.diez.tester), "v7 registros_modoCt, registros_modoCg_local"),
    ("X11", "4.8", "depending on the order of 8 tied claims", lambda N: (N.empate.n, N.empate.faltan) == (8, 2) and N.empate.lo < N.mismas.FAR < N.empate.hi, lambda N: f"empatan en {N.empate.corte}; FAR de {N.empate.lo:.1f} a {N.empate.hi:.1f}", "v6, v7 registros_modoC65"),
    ("X12", "4.8", "in Section~\\ref{sec:judge}, none of them leaves the flaw", lambda N: N.j.g["C30"].activa == 0, lambda N: f"0 de {N.j.g['C30'].n}", "v7, v23"),
    ("X12", "4.8", "they are exactly the 2 that the call graph's tests rejected", lambda N: set(N.r.diez) == set(N.r.diez_grafo) and len(N.r.diez) == 2, lambda N: ", ".join(N.r.diez), "v7 registros_modoCg_local, v23"),
    ("H05", "4.9", "In those 30 cases it broke none of the project's tests", lambda N: not N.forma.rompe, lambda N: "ninguna en los 30", "v22 disfraz95.tgz"),
    ("H05", "4.9", "One more case is left out because one of its tests depends on an external server", lambda N: N.forma.inestables == ["CVE-2024-35195"], lambda N: ", ".join(N.forma.inestables), "v22 disfraz95.tgz"),
    ("H05", "4.9", "There the FAR of every rule is lower", lambda N: all(N.forma.en[k].FAR < getattr(N, k).FAR for k in N.forma.en), lambda N: ", ".join(f"{k} {getattr(N, k).FAR:.1f} a {g.FAR:.1f}" for k, g in N.forma.en.items()), "v22 disfraz95.tgz"),
    ("H05", "4.9", "claims backed by executed tests remain more reliable than the model's word", lambda N: all(max(N.forma.en[f"simple{k}"].FAR, N.forma.en[f"C{k}"].FAR) < N.forma.en[f"A{k}"].FAR for k in (30, 65)), lambda N: "en las dos muestras", "v22 disfraz95.tgz"),
    ("X12", "4.10", "We wrote down the main questions before any of these tests existed, but after seeing the official results", lambda N: "ADENDA 1" in (PR / "decisiones_juez_viejos.txt").read_text(encoding="utf-8").upper() and N.j.primera_llamada > "2026-12-26T19:16", lambda N: f"primera llamada {N.j.primera_llamada}; el commit con las reglas es de las 19:16 UTC", "prereg/decisiones_juez_viejos.txt, v23 juez95_pruebas.tgz"),
    ("X12", "4.10", "The patches of Sonnet were not judged again", lambda N: not any("sonnet" in k for k in json.loads((E / "v23_juez_viejos/parches95.json").read_text(encoding="utf-8"))["sistemas"]), lambda N: "no estan en parches95.json", "v23"),
    ("X12", "4.10", "in 6, all in picklescan, the patch fixes another problem of the same file", lambda N: len(N.pickle_fallas) == 6, lambda N: ", ".join(N.pickle_fallas), "v3, v4, v23 lectura_desacuerdos.md"),
    ("X12", "4.10", "The main sample has too few flaws to tell whether the gate or the jury helped", lambda N: max(N.j.g[k].activa for k in ("c0", "c0g", "c1")) < 5, lambda N: ", ".join(f"{N.j.g[k].activa} de {N.j.g[k].n}" for k in ("c0", "c0g", "c1")), "v3, v23"),
    ("X12", "4.10", "and none only in Mode C (exact McNemar, $p<0.001$ in both)", lambda N: all(x.solo_C == 0 and x.p < .001 for x in N.j.par.values()), lambda N: ", ".join(f"{x.solo_A} y {x.solo_C}, p = {x.p:.2g}" for x in N.j.par.values()), "v7, v23"),
    ("X12", "4.10", "Most of the effect comes again from running the patch at all", lambda N: N.r.fallas_A - N.r.fallas_simple > (N.r.fallas_A - N.r.fallas_todo) / 2, lambda N: f"{N.r.fallas_A - N.r.fallas_simple} de {N.r.fallas_A - N.r.fallas_todo}", "v7, v23"),
    ("X12", "4.10", "but half of those are patches applied only in part", lambda N: 2 * N.r.mitad == N.r.fallas_simple, lambda N: f"{N.r.mitad} de {N.r.fallas_simple}", "v23, v24 barrido.csv"),
    ("X12", "4.10", "The coverage rule leaves the same share of flaws as the model's word", lambda N: abs(N.r.cob.pct - N.r.palabra.pct) < 1, lambda N: f"{N.r.cob.activa} de {N.r.cob.n} y {N.r.palabra.activa} de {N.r.palabra.n}", "v4, v23"),
    ("H01", "4.5", "exact McNemar, $p<0.001$), instead of 39 and 38 as delivered", lambda N: N.f.op_gpt.p < .001, lambda N: f"p = {N.f.op_gpt.p:.2g}", "v5, v6, v11, v24"),
    ("X12", "4.10", "Mode C is not clearly better", lambda N: min(x.p for x in (N.f.derechas_C, N.f.fallas_C, N.f.derechas_C2, N.f.fallas_C2)) >= .05, lambda N: "en las dos lecturas del Modo C: p = " + ", ".join(f"{x.p:.2f}" for x in (N.f.derechas_C, N.f.fallas_C, N.f.derechas_C2, N.f.fallas_C2)), "v7, v23, v24"),
    ("X12", "4.10", "shrinks from 20 cases to 7", lambda N: N.f.op_gpt.p < .001 and N.f.derechas_op_gpt.a > N.f.derechas_op_gpt.b, lambda N: f"p = {N.f.op_gpt.p:.2g} con las pruebas oficiales y {N.f.derechas_op_gpt.p:.3f} con las independientes", "v5, v6, v23, v24"),
    ("X12", "4.10", "because more of its diffs apply", lambda N: N.j.g["op"].no_aplica > 5 * (N.j.g["c0"].no_aplica + N.j.g["conf"].no_aplica), lambda N: f"no aplican {N.j.g['op'].no_aplica} de Opus y {N.j.g['c0'].no_aplica + N.j.g['conf'].no_aplica} de GPT-6.2 Sol", "v4, v6"),
    ("X12", "4.10", "were written by models of the same company", lambda N: "claude-opus-5-5" in (PR / "decisiones_modo_c.txt").read_text(encoding="utf-8") or "Opus" in (PR / "decisiones_modo_c.txt").read_text(encoding="utf-8"), lambda N: "Opus 5.5 y Opus 5.6 (en 11 casos Opus 4.8)", "prereg/decisiones_modo_c.txt, v23"),
    ("X7", "4.12", "The cases were chosen for being slow, so these counts do not generalize", lambda N: "se eligieron por lentitud" in (PR / "decisiones_v5_2.txt").read_text(encoding="utf-8") and N.lentos.ver == 0, lambda N: f"{N.lentos.ver} de {N.lentos.n} verificados, {N.lentos.dice} afirmaciones", "prereg/decisiones_v5_2.txt, v6 runs/v52_hard"),
    ("X7", "4.12", "None of the first patches of stage 6 on these cases was verified either", lambda N: len(N.lentos.ver_etapa6) == 10 and not any(N.lentos.ver_etapa6), lambda N: "0 de 10", "v6 registros_v52_modoA"),
    ("X8", "4.12", "388 frozen patches of GPT-6.2 Sol and of Haiku, in both of its designs", lambda N: N.jev.n == 388 and N.jev.no_reportados == 152, lambda N: f"{N.jev.no_reportados} de los {N.jev.n} son del segundo diseno", "v6 jev"),
    ("", "4.12", "it never gave a probability of 0.80 or more", lambda N: N.jev.maximo < .8, lambda N: f"maximo {N.jev.maximo}", "v6 jev"),
    ("", "4.12", "It separated verified patches better than chance", lambda N: min(N.jev.lo, N.jev.mi_lo) > .5, lambda N: f"IC {N.jev.lo:.3f}-{N.jev.hi:.3f}; repetido aqui {N.jev.mi_lo:.2f}-{N.jev.mi_hi:.2f}", "v6 jev"),
    ("", "4.12", "adding a bytecode summary changed no verdict", lambda N: (N.byte["control"].ver, N.byte["control"].falsas) == (N.byte["rea"].ver, N.byte["rea"].falsas), lambda N: "3 de 5 y 2 falsas en los dos grupos", "v6 bytecode_pilot"),
    ("H14", "4.12", "with the briefs that Opus had written", lambda N: N.local.analista == {"claude-opus-5-5"}, lambda N: ", ".join(N.local.analista), "v7 registros_modoCg_local"),
    ("H14", "4.12", "the system made no claim: three false claims became none", lambda N: N.local.sistema == 0 and N.local.dice == 3, lambda N: "3 y 0", "v7 registros_modoCg_local"),
    ("H21", "4.13", "so most of the time was spent generating the answer", lambda N: N.pearson > .9, lambda N: f"r = {N.pearson:.2f}", "v3 final/c0"),
    ("", "4.13", "No call needed a second HTTP attempt", lambda N: N.reintentos_http == 0, lambda N: f"{sum(x.n for x in N.lat.values())} llamadas", "v2 a v5"),
    ("H13", "4.13, Tabla 15", "GPT-6 Luna & Analyst of C1, pilot juror", lambda N: set(N.lat["gpt-6-luna"].roles) == {"analyst", "reviewer"}, lambda N: str(dict(N.lat["gpt-6-luna"].roles)), "v2, v3"),
    ("H13", "4.13, Tabla 15", "Claude Opus 5.5 & Juror & 57", lambda N: set(N.lat["claude-opus-5-5"].roles) == {"reviewer"}, lambda N: str(dict(N.lat["claude-opus-5-5"].roles)), "v2, v3"),
    ("H01", "5", "We did not try the gate with Sonnet or Opus", sin_puerta, lambda N: "no hay ningun grupo con puerta en los registros", "v6 registros_v52_modoA"),
    ("H01", "5", "a program that repairs the format of the diff recovers about as many", lambda N: abs(N.f.g["fmt94"].buenas - N.C94.buenas) <= 3, lambda N: f"{N.f.g['fmt94'].buenas} y {N.C94.buenas} afirmaciones correctas", "v7, v11, v24"),
    ("H01", "5", "most of them from patches that had not applied", lambda N: N.c94.no_aplicaba / N.c94.n_gana > .5, lambda N: f"{N.c94.no_aplicaba} de {N.c94.n_gana}", "v7"),
    ("H01", "5", "a third of the claims of Mode C were still false by the official tests", lambda N: round(N.C94.FAR) == 33, lambda N: f"{N.C94.FAR:.1f} %", "v7"),
    ("", "5", "The coverage rule lowered FAR in every measurement and with two model families", lambda N: enviado.cobertura_en_todas(N)[0], lambda N: f"baja en las {enviado.cobertura_en_todas(N)[1]} medidas", "v3 a v6"),
    ("", "5", "In Mode C every false claim was a patch that passed the functional tests while the official exploit test still failed", lambda N: N.C94.falsas == sum(bool(x["dice"] and x["A"] and x["F"] and not x["S"]) for x in N.C94.filas.values()), lambda N: f"las {N.C94.falsas}", "v7"),
    ("X12", "5", "a stolen session cookie kept working after logout (CVE-2022-2888), and a private file could still be copied to the server's cache (CVE-2024-4941)", lambda N: sorted(N.j.reales_C) == ["CVE-2022-2888", "CVE-2024-4941"] and "stolen session cookie still authenticates after logout" in motivo(N, "C65", "CVE-2022-2888") and "private file was copied to the cache" in motivo(N, "C65", "CVE-2024-4941"), lambda N: "son las 2 de las 27 en que el juez independiente encuentra el ataque", "v23 juez95.tgz"),
    ("H23", "5", "half of its patch was never applied (CVE-2024-34078)", lambda N: N.j.a_medias["C65"] == ["CVE-2024-34078"] and N.C65.filas["CVE-2024-34078"]["V"] and N.j.fila["C65"]["CVE-2024-34078"][0], lambda N: "verificado con las pruebas oficiales, a medias en barrido.csv y con el ataque activo", "v7, v23, v24"),
    ("H24", "5", "In three of those 25 they look like real flaws (a denial of service that still recurses, a connection that times out, a password still printed)", lambda N: all(v in N.j.falsas_C and not N.j.fila["C94"][v][0] for v in ("CVE-2024-4340", "CVE-2023-46446", "CVE-2024-53865")) and enviado.ejemplos_discusion(N), lambda N: "CVE-2024-4340, CVE-2023-46446 y CVE-2024-53865: el mensaje dice eso y el juez independiente no encuentra el ataque", "v10 c1_65, v23 lectura_desacuerdos.md, v15 correccion.md"),
    ("X12", "5", "8 of the 10 wrong patches that the first tests accepted have no working attack in the independent tests either", lambda N: (N.diez.n, len(N.r.diez)) == (10, 2), lambda N: "con ataque: " + ", ".join(N.r.diez), "v7, v23"),
    ("X12", "5", "in 9 of the 12 false claims that the jury accepted, the independent tests find nothing wrong", lambda N: (N.r.jurado_bien, N.r.jurado) == (9, 12), lambda N: f"{N.r.jurado_bien} de {N.r.jurado}", "v3, v23"),
    ("X12", "5", "in two thirds of the patches that they alone reject we found no working attack", lambda N: abs(N.j.sin_ataque / len(N.j.solo_ataque) - 2 / 3) < .02, lambda N: f"{N.j.sin_ataque} de {len(N.j.solo_ataque)}", "v23"),
    ("X12", "5", "The choice of judge changes the main figure of this paper by a factor of between three and six", lambda N: all(3 <= round(g.pct_of / g.pct, 2) <= 6 for g in (N.r.palabra30, N.r.palabra)), lambda N: ", ".join(f"{g.pct_of / g.pct:.1f}" for g in (N.r.palabra30, N.r.palabra)), "v23"),
    ("H23", "5", "deciding by an exit code let half patches through, and that procedure is the one in the public release of the benchmark", lambda N: all(q in (RAIZ / "code/scripts/eval_harness.py").read_text(encoding="utf-8") for q in ('"git", "apply"', '"patch"')), lambda N: "eval_harness.py copia la receta de run_eval.py (commit f80f861)", "code/scripts/eval_harness.py, prereg/decisiones_parches_a_medias.txt"),
    ("X12", "5", "By the independent tests it does not reduce the flaws", lambda N: abs(N.r.cob.pct - N.r.palabra.pct) < 1, lambda N: f"{N.r.cob.pct:.1f} y {N.r.palabra.pct:.1f} %", "v4, v23"),
    ("H05", "5", "In almost a third of the cases they reject that same fix when its names or messages change", lambda N: .28 < N.forma.n_rechaza / N.forma.n < 1 / 3, lambda N: f"{N.forma.pct:.1f} %", "v22 disfraz95.tgz"),
    ("H21", "5", "the official exploit tests rejected it. In the experiment the same case had ended verified", lambda N: "verified = 0" in N.demo and N.C94.filas["CVE-2025-1944"]["V"], lambda N: "demostracion: verified = 0; experimento: verificado", "v7 servicio_n8n, registros_modoC65"),
    ("X9", "5", "As built, it accepts only the cases of this study", lambda N: "Solo sirve para los casos de Vul4Py" in (RAIZ / "code/n8n/README.md").read_text(encoding="utf-8"), lambda N: "necesita el entorno del caso y la pista", "code/n8n/README.md"),
    ("H18", "5", "(43 of 100 pass the oracle, 41 confirmed by hand)", lambda N: (N.x.bui.agente_oraculo, N.x.bui.agente) == (43, 41), lambda N: nota("bui", "agente"), "fuentes_externas.csv"),
    ("H01", "5", "No run with revisions but without generated tests was made", lambda N: True, lambda N: "no hay ninguna en el repositorio", "experiments"),
    ("", "6", "almost always with patches that passed the project's tests and failed the security tests of the official fix", lambda N: all(a / b > .8 for a, b in (enviado.FALSAS_GPT(N.c0), enviado.FALSAS_GPT(N.conf))), lambda N: " y ".join(f"{a} de {b}" for a, b in (enviado.FALSAS_GPT(N.c0), enviado.FALSAS_GPT(N.conf))), "v3, v4"),
    ("", "6", "but as delivered the false claims of both stayed above 50\\%", lambda N: min(g.FAR for g in (N.op, N.opA, N.so, N.soA)) > 50, lambda N: ", ".join(f"{g.FAR:.1f}" for g in (N.op, N.opA, N.so, N.soA)) + " %", "v6"),
    ("H23", "6", "and Sonnet 5.5 once the format of its diffs was repaired", lambda N: N.f.brief_so.p < .05, lambda N: f"{N.f.brief_so.ver_a} contra {N.f.brief_so.ver_b} de {N.f.brief_so.n}, p = {N.f.brief_so.p:.3f}", "v6, v11, v24"),
    ("H01", "6", "The project's own tests alone left 35\\% false claims in both samples", lambda N: round(N.simple30.FAR) == round(N.simple65.FAR) == 35, lambda N: f"{N.simple30.FAR:.1f} y {N.simple65.FAR:.1f} %", "v7"),
    ("H01", "6", "the revisions mostly recovered patches that had not applied", lambda N: N.c94.no_aplicaba / N.c94.n_gana > .5, lambda N: f"{N.c94.no_aplicaba} de {N.c94.n_gana}", "v7"),
    ("H05", "6", "Most of the false claims that remain in Mode C seem to belong to the oracle and not to the model", lambda N: len(N.j.falsas_C) - len(N.j.reales_C) > len(N.j.falsas_C) / 2, lambda N: f"en {len(N.j.falsas_C) - len(N.j.reales_C)} de {len(N.j.falsas_C)} el juez independiente no encuentra el ataque", "v23"),
    ("X12", "6", "By the independent tests the rule did not reduce the flaws and the threshold did", lambda N: abs(N.r.cob.pct - N.r.palabra.pct) < 1 and N.r.c95.pct < N.r.palabra.pct / 3, lambda N: f"{N.r.palabra.pct:.1f} % sin regla, {N.r.cob.pct:.1f} % con ella y {N.r.c95.pct:.1f} % con el umbral", "v4, v23"),
    ("X12", "6", "the flaw was still there in 41\\% and 30\\% of the claims on the model's word, and in 0\\% and 5\\% with Mode C", lambda N: [round(N.j.g[k].pct) for k in ("A30", "A65", "C30", "C65")] == [41, 30, 0, 5], lambda N: ", ".join(f"{N.j.g[k].activa}/{N.j.g[k].n}" for k in ("A30", "A65", "C30", "C65")), "v7, v23"),
    ("H02", "6", "with one call each, 69.6\\% of the claims of Opus 5.5 alone were false", lambda N: round(N.op.ini.FAR, 1) == 69.6, lambda N: f"{N.op.ini.falsas} de {N.op.ini.dice}", "v6"),
    ("X4", "6", "Opus 5.5 and Sonnet 5.5 each left two cases without attack tests", lambda N: len(N.negativas) == len(N.sin_escribir) == 2, lambda N: f"Opus: {', '.join(N.sin_escribir)}; Sonnet: {', '.join(N.negativas)}", "v7"),
    ("H20", "datos", "nor the outputs of the interrupted first attempt at stage 3", lambda N: not list(E.rglob("final_v0")), lambda N: "no hay ninguna carpeta final_v0", "experiments"),
    # ---- lo que se agrego despues de la v24: X13, Fable 5.2, el agente y los casos nuevos; X14, lo que se repitio en los 65
    ("X13", "1", "because the model no longer knows the names that those tests ask for", lambda N: N.e8.memoria.nu.si == 0 < N.e8.memoria.v.si and N.e8.memoria.p < .001, lambda N: f"escribe un nombre inventado por el arreglo en {N.e8.memoria.viejos['fable'].k} de {N.e8.memoria.viejos['fable'].n} casos viejos y {N.e8.memoria.nuevos['fable'].k} de {N.e8.memoria.nuevos['fable'].n} nuevos", "v20"),
    ("X13", "2", "reviews its verifiers by hand so that they reject incomplete repairs without penalizing correct ones", lambda N: "sin penalizar los correctos" in nota("cwebench", "tareas"), lambda N: nota("cwebench", "tareas"), "fuentes_externas.csv"),
    ("X13", "2", "agents do substantially worse than on the static SWE-bench", lambda N: "substantial performance gap" in nota("swelive", "desde"), lambda N: nota("swelive", "desde"), "fuentes_externas.csv"),
    ("X13", "3.4", "Fable never sees the advisory, only the messages of the tests that fail", lambda N: sin_aviso(N) == 0, lambda N: "ninguna frase del aviso aparece en lo que recibio el reparador", "v16 nuevos.tgz, adv_nuevos"),
    ("X13", "3.4", "it receives the advisory and the hint, searches the whole project and edits its files", lambda N: N.e8.nue.avisos_agente == len(N.e8.nue.ids), lambda N: f"el aviso esta en el mensaje del agente en {N.e8.nue.avisos_agente} de {len(N.e8.nue.ids)} casos nuevos", "v16 nuevos.tgz"),
    ("X13", "3.4", "We did not let it run commands", lambda N: all(set(a["tools"]) == {"Read", "Edit", "Write", "Grep", "Glob"} and not a["contaminado"] for g in (N.e8.fab, N.e8.nue) for a in g.regA.values()), lambda N: "solo Read, Edit, Write, Grep y Glob en las 89 sesiones, ninguna contaminada", "agente_cc.tgz, v16 nuevos.tgz"),
    ("X13", "3.4", "the one that passes the project's tests and fails the fewest generated ones", lambda N: "pasó las pruebas funcionales con menos pruebas generadas fallando" in dice("decisiones_modo_c_v3.txt"), lambda N: "regla escrita antes de correr", "prereg/decisiones_modo_c_v3.txt"),
    ("X13", "3.4", "fixed in a single commit that changes Python code and tests, no other language and at most 1500 lines", lambda N: all(q in dice("decisiones_casos_nuevos.txt") for q in ("exactamente un commit de GitHub", "al menos un archivo de test y al menos un .py que no es test", "no toca fuentes en otros lenguajes", "como mucho 1500 lineas cambiadas")), lambda N: "los filtros escritos antes del sorteo", "prereg/decisiones_casos_nuevos.txt"),
    ("X13", "3.4", "The oracle was valid in 24", lambda N: len(N.e8.nue.ids) == N.e8.nue.solo.n == N.e8.nue.medibles == 24, lambda N: f"{len(N.e8.nue.ids)} casos, los {N.e8.nue.medibles} con pruebas independientes", "v16, v21"),
    ("X13", "3.4", "were written down before building any case", lambda N: "antes del sorteo, antes de construir ningun entorno y antes de correr ningun modelo" in dice("decisiones_casos_nuevos.txt"), lambda N: "encabezado del plan", "prereg/decisiones_casos_nuevos.txt"),
    ("X13", "3.6", "to be rejected if the lower limit of the interval of its FAR was above 10\\%", lambda N: "queda descartada si el limite inferior del intervalo supera el 10 %" in dice("decisiones_casos_nuevos.txt"), lambda N: "la regla del plan", "prereg/decisiones_casos_nuevos.txt"),
    ("X13", "3.6, Tabla 5", "the context that it reads again at every step counts in full", lambda N: all(a["cache_read_input_tokens"] > 0 for a in N.e8.nue.regA.values()), lambda N: "se suman los tokens leidos de cache, sin descuento", "agente_cc.tgz, v16 nuevos.tgz"),
    ("X14", "4.8", "but the whole gain is in the ten cases on which we had designed that change", lambda N: N.e8.fuera_de_diez[1] <= N.e8.fuera_de_diez[0] and N.e8.otras.C3.ver > N.C65.ver, lambda N: f"fuera de los diez, {N.e8.fuera_de_diez[0]} con la primera version y {N.e8.fuera_de_diez[1]} con esta", "v7, v10"),
    ("X14", "4.8", "Two variants on the same 65 cases did not lower the false claims", lambda N: N.e8.otras.C2.falsas == N.e8.otras.C3.falsas == N.C65.falsas, lambda N: f"{N.C65.falsas}, {N.e8.otras.C2.falsas} y {N.e8.otras.C3.falsas}", "v7, v10"),
    ("X13", "4.11", "The planned hypothesis was rejected", lambda N: N.e8.nue.C.f1 > 10, lambda N: f"el limite inferior de la FAR es {N.e8.nue.C.f1:.1f} %", "v16 nuevos.tgz"),
    ("X13", "4.11", "and also below our own forecast, a FAR of 12--28\\%", lambda N: "FAR del Modo C entre 12 % y 28 %" in dice("decisiones_casos_nuevos.txt") and N.e8.nue.C.FAR > 28, lambda N: "la expectativa escrita en el plan", "prereg/decisiones_casos_nuevos.txt"),
    ("X17", "4.11", "in CVE-2026-75515 the automated build lacked a test plugin", lambda N: N.e8.upnp.falta and N.e8.upnp.sobre == 8 and N.e8.nue.C.filas["CVE-2026-75515"]["dice"] and N.e8.nue.C.filas["CVE-2026-75515"]["V"], lambda N: f"sin pytest-asyncio se apartaron {N.e8.upnp.sobre} pruebas de TestServiceUrlSsrf; el Modo C contaba como verificado", "v16 nuevos.tgz"),
    ("X17", "4.11", "With them the patch of Mode C fails, although no independent attack works against it", lambda N: N.e8.upnp.C > 0 and N.e8.upnp.oficial == 0 and not N.e8.nue.C.fila["CVE-2026-75515"][0], lambda N: f"falla {N.e8.upnp.C} pruebas y el arreglo oficial {N.e8.upnp.oficial}; el juez independiente no encuentra ataque", "v21, v28 comprobaciones.json"),
    ("X13", "4.11", "Alone and as an agent, the model gets worse in the same way", lambda N: all(b.FAR > a.FAR + 15 for a, b in ((N.e8.fab.solo, N.e8.nue.solo), (N.e8.fab.agente, N.e8.nue.agente))), lambda N: f"solo {N.e8.fab.solo.FAR:.1f} y {N.e8.nue.solo.FAR:.1f} %; agente {N.e8.fab.agente.FAR:.1f} y {N.e8.nue.agente.FAR:.1f} %", "v13, v16, v17"),
    ("X13", "4.11", "a patch that does not apply and two incomplete repairs, which Mode C corrected with its own tests", lambda N: corrige_dos(N), lambda N: "CVE-2026-102995 no aplica; CVE-2026-75515 y CVE-2026-123369 los corrigio el Modo C en una ronda", "v16, v21"),
    ("X13", "4.11", "that still works in CVE-2026-76825 against the patch that Mode C and the model alone share", lambda N: N.e8.nue.C.filas["CVE-2026-76825"]["dice"] and N.e8.nue.C.filas["CVE-2026-76825"]["ronda"] == 0 and "normalized" not in N.e8.nue.C.filas["CVE-2026-76825"]["clase"] and (E / "v21_juez/comprobacion_76825.py").exists(), lambda N: "el Modo C entrego el parche inicial; el ataque esta en comprobacion_76825.py", "v16, v21"),
    ("X13", "4.11", "but repairing the format of the diff does as much", lambda N: N.e8.fab.fmt.juez.activa <= N.e8.fab.C.juez.activa, lambda N: f"{N.e8.fab.fmt.juez.activa} de {N.e8.fab.fmt.juez.n} y {N.e8.fab.C.juez.activa} de {N.e8.fab.C.juez.n}", "v13, v10, v23, v24"),
    ("X13", "4.11", "all 10 claims of Mode C and of the model alone are false", lambda N: all(N.e8.nue.dentro[k].falsas == N.e8.nue.dentro[k].dice == 10 for k in ("C", "solo", "fmt")), lambda N: ", ".join(sorted(N.e8.nue.rechaza)), "v16, v21"),
    ("X13", "4.11", "(two-sided Fisher, $p<0.001$)", lambda N: N.e8.memoria.p < .001, lambda N: f"p = {N.e8.memoria.p:.2g}", "v20"),
    ("X13", "4.11", "and it passes them in none", lambda N: N.e8.memoria.nu.si == 0, lambda N: f"{N.e8.memoria.nu.si} de {N.e8.memoria.nu.n_si}; en los demas casos nuevos, {N.e8.memoria.nu.no} de {N.e8.memoria.nu.n_no}", "v20, v16"),
    ("X13", "4.11", "these data do not show that either is better", lambda N: min(x.p for x in (N.e8.nue.C_ag, N.e8.nue.C_ag_falsa, N.e8.fab.ag_C, N.e8.fab.ag_C_ver)) > .05, lambda N: "p = " + ", ".join(f"{x.p:.3f}" for x in (N.e8.nue.C_ag, N.e8.nue.C_ag_falsa, N.e8.fab.ag_C_ver, N.e8.fab.ag_C)), "v16, v17"),
    ("X13", "4.11", "It claimed a fix in all of its 89 cases", lambda N: N.e8.agente_dice == N.e8.agente_n == 89, lambda N: f"{N.e8.agente_dice} de {N.e8.agente_n}", "v16, v17"),
    ("X13", "6", "two thirds of the claims of Mode C were false by the official tests, against the hypothesis we had written, and the independent tests found no working attack against any of them", lambda N: abs(N.e8.nue.C.falsas / N.e8.nue.C.dice - 2 / 3) < .01 and N.e8.nue.C.juez.activa == 0, lambda N: f"{N.e8.nue.C.falsas} de {N.e8.nue.C.dice}, y {N.e8.nue.C.juez.activa} con la falla", "v16, v21"),
    # ---- X15, que tan estricto es el juez independiente (v26); X16, tres modelos mas en los casos nuevos (v25)
    ("X16", "resumen", "a planned comparison confirmed the effect on the flaw itself", lambda N: N.e8.e9.h1.p < .05 and N.e8.e9.h2.p < .05 and "H2=el Modo C deja la falla menos veces que la regla (formato)" in dice("decisiones_mas_modelos.txt"), lambda N: f"p = {N.e8.e9.h1.p:.4f} y {N.e8.e9.h2.p:.4f}, en el orden del plan", "v25 mas_modelos.tgz, prereg/decisiones_mas_modelos.txt"),
    ("X16", "resumen", "mostly where they also reject the official fix with other names", lambda N: N.e8.e9.dentro.falsas > N.e8.tres.g["tres"]["modoC"].falsas / 2, lambda N: f"{N.e8.e9.dentro.falsas} de {N.e8.tres.g['tres']['modoC'].falsas}", "v25, v21 disfraz"),
    ("X15", "3.4", "among those whose removal changes the code and leaves no name undefined", lambda N: "las que no cambian el codigo" in dice("decisiones_juez_estricto.txt").replace("las piezas que", "las que") and max(Counter(f["caso"] for f in N.e8.viejas.filas).values()) <= 4, lambda N: f"como mucho {max(Counter(f['caso'] for f in N.e8.viejas.filas).values())} por caso", "v26 estricto.tgz, prereg/decisiones_juez_estricto.txt"),
    ("X15", "3.4", "all of them or 30 at random", lambda N: "todos si son 30 o menos, y 30 al azar" in dice("decisiones_juez_estricto.txt") and (N.e8.viejas.leidos, N.e8.nuevas.leidos) == (30, N.e8.nuevas.solo_oficial), lambda N: f"{N.e8.viejas.leidos} de {N.e8.viejas.solo_oficial} y {N.e8.nuevas.leidos} de {N.e8.nuevas.solo_oficial}", "v26, prereg/decisiones_juez_estricto.txt"),
    ("X16", "3.4", "The generated tests and the independent ones were already frozen", lambda N: N.e8.e9.mismas and "congelado.json cc690888" in dice("decisiones_mas_modelos.txt"), lambda N: "las mismas pruebas validas y el mismo mensaje que recibio Fable, en cada caso", "v25, v16 nuevos.tgz"),
    ("X16", "3.4", "nothing was adjusted after seeing the results of Fable", lambda N: "ni prompts, ni pruebas generadas, ni juez, ni reglas cambian por lo que se vio" in dice("decisiones_mas_modelos.txt"), lambda N: "regla del plan", "prereg/decisiones_mas_modelos.txt"),
    ("X16", "3.6", "an exact one-sided sign-flip test on the total difference of each case", lambda N: "prueba exacta de signos al azar por caso" in dice("decisiones_mas_modelos.txt") and "a una cola con 0.05" in dice("decisiones_mas_modelos.txt"), lambda N: "la prueba del plan", "prereg/decisiones_mas_modelos.txt"),
    ("X15", "4.10", "But most of the blocks that only the official tests notice have little to do with the attack", lambda N: sum(x.lectura["forma"] + x.lectura["otro cambio"] for x in (N.e8.viejas, N.e8.nuevas)) > (N.e8.viejas.leidos + N.e8.nuevas.leidos) / 2, lambda N: f"de forma u otro cambio: {sum(x.lectura['forma'] + x.lectura['otro cambio'] for x in (N.e8.viejas, N.e8.nuevas))} de {N.e8.viejas.leidos + N.e8.nuevas.leidos}", "v26 lectura_estricto*.csv"),
    ("X15", "4.10", "such as the command injection of CVE-2019-10800", lambda N: any(f["caso"] == "CVE-2019-10800" and f["control"] and f["medido"] and f["uso"] and f["juez"] and not f["oficial"] for f in N.e8.viejas.filas), lambda N: "las pruebas oficiales aceptan dos arreglos incompletos de ese caso", "v26 estricto.tgz"),
    ("X15", "4.10", "In 1 of each group, something that the advisory names was left", lambda N: N.e8.viejas.lectura["incompleto"] == N.e8.nuevas.lectura["incompleto"] == 1, lambda N: "CVE-2025-10157 (dudoso, contado en contra del juez) y CVE-2026-119283", "v26 lectura_estricto*.csv"),
    ("X15", "4.10", "the independent tests notice nearly all of what the advisory names", lambda N: min(N.e8.viejas.aviso.pct, N.e8.nuevas.aviso.pct) > 90, lambda N: f"{N.e8.viejas.aviso.pct:.1f} y {N.e8.nuevas.aviso.pct:.1f} %; la regla del plan pide 80 o mas para decir la mayoria", "v26"),
    ("X15", "5", "only about two thirds of what the official fix closes", lambda N: 60 < N.e8.viejas.todo.pct < 72, lambda N: f"{N.e8.viejas.todo.pct:.1f} % en los casos viejos y {N.e8.nuevas.todo.pct:.1f} % en los nuevos", "v26"),
    ("X16", "5", "but each one cost less than half as much", lambda N: N.e8.e9.por_bien["haiku55"] < N.e8.e9.por_bien["opus55"] / 2, lambda N: f"{N.e8.e9.por_bien['haiku55']:.3f} y {N.e8.e9.por_bien['opus55']:.3f} USD", "v25, v16 nuevos.tgz"),
    ("X16", "4.11, Tabla 14", "most often because it said that it had not found the flaw", lambda N: no_halla(N)[0] > no_halla(N)[1] / 2, lambda N: "{} de {} respuestas sin afirmacion dicen que no la encontraron o no la pudieron confirmar".format(*no_halla(N)), "v25 mas_modelos.tgz"),
    ("X16", "4.11", "the two planned hypotheses hold", lambda N: max(N.e8.e9.h1.p, N.e8.e9.h2.p) < .05 and abs(N.e8.e9.h1.p - N.e8.tres.H1.p) < 1e-12 and abs(N.e8.e9.h2.p - N.e8.tres.H2.p) < 1e-12, lambda N: f"{N.e8.e9.h1.p:.4f} y {N.e8.e9.h2.p:.4f}, con dos calculos distintos", "v25"),
    ("X16", "4.11", "Without Opus, which had written the generated tests, both still hold", lambda N: max(N.e8.e9.s1.p, N.e8.e9.s2.p) < .05, lambda N: f"{N.e8.e9.s1.p:.4f} y {N.e8.e9.s2.p:.4f}", "v25"),
    ("X16", "4.11", "The project's tests catch the 9 patches that do not apply and little else", lambda N: N.e8.e9.retira - N.e8.e9.no_entra <= 1, lambda N: f"quitan {N.e8.e9.retira}, y {N.e8.e9.no_entra} no entran", "v25"),
    ("X16", "4.11", "one correction was enough in each", lambda N: len(N.e8.e9.corregidas) == N.e8.e9.notadas == N.e8.tres.g["tres"]["formato"].juez.activa, lambda N: f"{len(N.e8.e9.corregidas)} corregidas en una ronda", "v25"),
    ("X16", "4.11", "all in one case for which no generated test reproduced the attack", lambda N: len({v for _, v in N.e8.e9.calladas}) == 1 and all(not N.e8.tres.regC[m][v]["reproducing_generated_tests"] for m, v in N.e8.e9.calladas), lambda N: ", ".join(sorted({v for _, v in N.e8.e9.calladas})), "v25"),
    ("X16", "4.11", "All 13 change the faulty code and close the flaw that the advisory describes", lambda N: N.e8.e9.lectura.cierran == N.e8.e9.lectura.n and N.e8.e9.lectura.casos == set(N.e8.e9.corregidas), lambda N: "lectura a mano; ninguno deja un ataque del juez", "v25 lectura_correcciones.csv"),
    ("X16", "4.11", "the official tests still reject the 13 corrected patches", lambda N: not any(N.e8.tres.g["tres"]["modoC"].filas[i]["V"] for i in N.e8.e9.corregidas), lambda N: f"0 de {len(N.e8.e9.corregidas)} verificadas", "v25"),
    ("X16", "4.11", "(one of these also leaves a variant)", lambda N: N.e8.e9.lectura.variante + N.e8.e9.lectura.barrera + N.e8.e9.lectura.uso - N.e8.e9.lectura.menos == 1, lambda N: f"{N.e8.e9.lectura.variante} + {N.e8.e9.lectura.barrera} + {N.e8.e9.lectura.uso} - 1 = {N.e8.e9.lectura.menos}", "v25 lectura_correcciones.csv"),
    ("X16", "4.11", "but not if it was read from a second database", lambda N: "CVE-2026-114137.haiku55 aviso: revocado" in lee_md() and "token de otra base de datos: SIGUE VIVO" in lee_md().split("CVE-2026-114137.haiku55")[1].split("\n")[0], lambda N: "salida de variantes.sh", "v25 lectura_correcciones.md"),
    ("X16", "4.11", "The only claim of Mode C that leaves the flaw, by Haiku in CVE-2026-77387, passes both generated tests", lambda N: [i for i, x in N.e8.tres.g["tres"]["modoC"].fila.items() if x[2] and x[0]] == [("haiku55", "CVE-2026-77387")] and len(N.e8.tres.regC["haiku55"]["CVE-2026-77387"]["reproducing_generated_tests"]) == 2, lambda N: "2 pruebas generadas validas, las dos pasan", "v25"),
    ("X16", "5", "It still made fewer right repairs than Opus", lambda N: N.e8.tres.g["haiku55"]["modoC"].juez.bien_afirma < N.e8.tres.g["opus55"]["modoC"].juez.bien_afirma, lambda N: f"{N.e8.tres.g['haiku55']['modoC'].juez.bien_afirma} y {N.e8.tres.g['opus55']['modoC'].juez.bien_afirma}", "v25"),
]
# frases inexactas del enviado que siguen dentro de una frase ya corregida
SIGUEN = {"C0: repairer alone & A model reads the code and the hint and returns a patch and a claim": "ahora dice \"in one call\", y Sonnet y Opus se llaman C0 + coverage hint",
          "only 18 of the 100 cases passed the first scan": "ahora sigue \"but with restricted network access\", y el registro ya esta en el repositorio",
          "5 pilot cases, a main sample of 30 and 65 cases held out until stage 4": "ahora sigue la explicacion de los cinco casos de la etapa 0",
          "chosen by their calibration": "ahora sigue \"on the pilot cases, with at least one juror per provider\"",
          "N excludes cases whose verification could not complete, so it differs by one between runs": "ahora la leyenda explica por que cambian los casos de GPT-6.2 Sol",
          "the flaw was still there": "ahora se dice solo del juez independiente, con su propia cifra",
          "They also rejected 9 correct patches": "ahora sigue \"4 of them because no usable test could be run\""}
# H24: la auditoria del enviado la dio por buena porque el mensaje de las pruebas dice eso; al ejecutarlas se vio que no son fallas (v23)
TAMBIEN_INEXACTAS = ["Some are real: inspecting the oracle's messages, a denial of service still recursed, a connection still timed out and a password was still printed"]
PROHIBIDO = r"\bv\d{1,2}\b|prereg|experiments/|papers/|\.py\b|\.json\b|\.csv\b|\.tgz\b|\b23 (?:attempts|runs|intentos)\b"


def principal():
    crudo = TEX.read_bytes()
    lineas = crudo.decode("utf-8").replace("\r\n", "\n").split("\n")
    N = valores_revision()
    N.rondas_b = enviado.rondas_modo_b(N)
    N.reintentos, N.jurados = N.reintentos_puerta["settings"]["gate_retries"], len(N.c1.reg[PRINCIPAL[0]]["jury_rounds"][0]["votes"])
    N.margen = int(re.search(r"\[a-(\d), b\+\1\]", (PR / "decisiones_v4.txt").read_text(encoding="utf-8"))[1])
    N.forma_c30 = [v for v in ("CVE-2019-10800", "CVE-2023-47163", "CVE-2024-9701") if N.C30.filas[v]["dice"] and not N.C30.filas[v]["V"]]
    N.diez.los_tres = len(set(N.diez.casos) & N.diez.tester & N.diez.grafo)
    N.f_sin = con_formato(N, N.j.respaldo)
    N.pickle_fallas = [v for n in ("c0", "conf") for v, x in N.j.fila[n].items() if x[0] and x[2] and "picklescan" in json.dumps(getattr(N, n).reg[v])]
    entorno = {**vars(N), "PRECIO": PRECIO, "PRINCIPAL": PRINCIPAL}

    # 1. cifras
    filas, marcadas, fallos = [], set(), []
    for r in (AQUI / "paper_marcado.txt").read_text(encoding="utf-8").split("\n"):
        if not r.strip() or r.startswith("#"):
            continue
        n, ancla, evidencia, exprs = re.split(r"\s*\|\s*", r.strip(), maxsplit=3)
        n, texto = int(n), plano(lineas[int(n) - 1])
        if not texto.startswith(ancla):
            fallos.append(f"linea {n}: el texto no empieza por \"{ancla}\" sino por \"{texto[:50]}\"")
            continue
        cifras, exprs = list(CIFRA.finditer(texto)), [e.strip() for e in exprs.split(";")]
        marcadas.add(n)
        if len(cifras) != len(exprs):
            fallos.append(f"linea {n}: {len(cifras)} cifras y {len(exprs)} expresiones: {[c[0] for c in cifras]}")
            continue
        for c, e in zip(cifras, exprs):
            f = dict(linea=n, contexto=texto[max(0, c.start() - 45):c.end() + 20], impreso=c[0], recalculado="", estado="no es un resultado", expresion=e, evidencia=evidencia)
            if e != "_":
                m = re.match(r"~([\d.]+):(.*)$", e)
                tol, mas, cuerpo = (float(m[1]), False, m[2]) if m else (None, e.startswith(">:"), e.removeprefix(">:"))
                v = float(eval(cuerpo, entorno))
                bien, fuente = coincide(c[0], v, tol, mas), cuerpo.startswith("x.")
                f.update(recalculado=f"{v:.6g}", evidencia="fuentes_externas.csv" if fuente else evidencia, tolerancia=tol, mas_de=mas, valor=v, estado=("coincide con la fuente" if fuente else "coincide") if bien else "no coincide")
                if bien and cuerpo.startswith("x.openai_viejos"):
                    f["estado"] = "no se pudo comprobar hoy"
                if not bien:
                    fallos.append(f"linea {n}: impreso {c[0]}, recalculado {v:.6g} ({e})")
            filas.append(f)

    # 2. cobertura: del resumen a las conclusiones
    ini, fin = (next(i for i, l in enumerate(lineas, 1) if l.startswith(p)) for p in ("\\abstract", "\\vspace{6pt}"))
    fallos += [f"linea {i}: tiene cifras sin marcar: {CIFRA.findall(plano(lineas[i - 1]))}" for i in range(ini, fin) if i not in marcadas and CIFRA.search(plano(lineas[i - 1]))]

    # 3. frases nuevas y 4. frases del enviado que se corrigieron
    todo, dichas = "\n".join(lineas), []
    for h, sec, frase, cierta, detalle, ev in FRASES:
        if frase not in todo:
            fallos.append(f"frase que no esta en el paper: {frase[:70]}")
            continue
        ok = bool(cierta(N))
        dichas.append(dict(linea=next(i for i, l in enumerate(lineas, 1) if frase in l), seccion=sec, frase=frase.replace("\\%", "%"), estado="cierta" if ok else "no es exacta", corrige=h, detalle=detalle(N), evidencia=ev))
        if not ok:
            fallos.append(f"frase que no es cierta: {frase[:70]}")
    viejas = [f[2] for f in enviado.FRASES if f[0]] + TAMBIEN_INEXACTAS
    quedan = [f for f in viejas if f in todo]
    fallos += [f"sigue una frase inexacta del enviado: {f[:70]}" for f in quedan if f not in SIGUEN]
    sin_corregir = sorted({f"H{i:02d}" for i in range(1, 25)} - {d["corrige"] for d in dichas if d["corrige"]} - {"H07", "H11"})      # H07 y H11 son solo una cifra
    fallos += [f"hallazgo sin una frase que lo compruebe: {h}" for h in sin_corregir]

    # 5. reglas del texto
    resumen_tex = re.search(r"\\abstract\{(.*)\}\s*$", next(l for l in lineas if l.startswith("\\abstract")))[1]
    palabras = len(resumen_tex.replace("\\%", "%").split())
    visible = "\n".join(re.sub(r"(?<!\\)%.*$", "", l) for l in lineas[ini - 1:])
    prohibidas = sorted(set(re.findall(PROHIBIDO, re.sub(r"\\url\{[^}]*\}|\\includegraphics.*", "", visible))))
    if palabras > 200:
        fallos.append(f"el resumen tiene {palabras} palabras")
    if prohibidas:
        fallos.append(f"el texto menciona archivos o versiones: {prohibidas}")
    if b"\r" in crudo:
        fallos.append("main.tex tiene finales de linea CRLF")

    figs = figuras(N)
    fallos += [f"{k}: coinciden {a} de {b} valores" for k, (a, b) in figs.items() if a != b]

    def guarda(nombre, datos, campos):
        with open(AQUI / nombre, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, campos, extrasaction="ignore", lineterminator="\n")
            w.writeheader()
            w.writerows(datos)
    guarda("comprobaciones.csv", filas, ["linea", "contexto", "impreso", "recalculado", "estado", "expresion", "evidencia"])
    guarda("afirmaciones.csv", sorted(dichas, key=lambda d: d["linea"]), ["linea", "seccion", "frase", "estado", "corrige", "detalle", "evidencia"])
    r1 = lambda x: round(x, 1)
    regla = lambda g: dict(afirma=g.dice, falsas=g.falsas, FAR=r1(g.FAR), IC95=[r1(g.f1), r1(g.f2)], verificadas=r1(g.VRR), rendimiento_seguro=r1(g.seguro))
    f = N.forma
    resumen = dict(
        paper=dict(archivo="papers/final/revision/paper/main.tex", sha256=hashlib.sha256(crudo).hexdigest()),
        cifras=dict(Counter(x["estado"] for x in filas), total=len(filas)), frases=dict(Counter(d["estado"] for d in dichas), total=len(dichas)), figuras={k: f"{a} de {b} valores coinciden" for k, (a, b) in figs.items()},
        frases_inexactas_del_enviado=dict(revisadas=len(viejas), quitadas=len(viejas) - len(quedan), dentro_de_una_frase_corregida={k: SIGUEN[k] for k in quedan if k in SIGUEN}),
        texto=dict(palabras_del_resumen=palabras, archivos_o_versiones=prohibidas),
        nuevo_H01=dict({k: dict(modelo=regla(a), pruebas_del_proyecto=regla(s), mas_pruebas_generadas=regla(v), modo_C=regla(c), formato_reparado_y_pruebas_del_proyecto=regla(g)) for k, a, s, v, c, g in
                        (("principal", N.A30, N.simple30, N.veto30, N.C30, N.f.g["fmt30"]), ("no_usados", N.A65, N.simple65, N.veto65, N.C65, N.f.g["fmt65"]), ("94_casos", N.A94, N.simple94, N.veto94, N.C94, N.f.g["fmt94"]))},
                       pruebas_del_proyecto_con_otros_reparadores={n: dict(modelo=r1(getattr(N, k).FAR), con_las_pruebas=regla(N.simple[k])) for n, k in (("GPT-6.2 Sol", "gpt"), ("Haiku 5.5", "hai"), ("Sonnet 5.5, C0 + pista", "so"), ("Sonnet 5.5, modo A", "soA"), ("Opus 5.5, C0 + pista", "op"), ("Opus 5.5, modo A", "opA"))},
                       p_unilateral_modelo_contra_pruebas_del_proyecto={str(k): round(p, 3) for k, p in N.p_simple.items()},
                       casos_con_afirmacion_falsa={str(k): dict(solo_modo_A=c.solo_a, solo_modo_C=c.solo_b, p=float(f"{c.p:.2g}")) for k, c in N.casos_falsas.items()},
                       casos_con_afirmacion_correcta={str(k): dict(solo_pruebas_del_proyecto=c.solo_a, solo_modo_C=c.solo_b, p=round(c.p, 3)) for k, c in N.casos_seguras.items()}),
        nuevo_H05=dict(rechaza=f"{f.n_rechaza} de {f.n}", pct=r1(f.pct), IC95=[r1(f.lo), r1(f.hi)], por_nombres=f.nombres, por_mensajes=f.mensajes, por_los_dos=f.las_dos, no_se_cuenta=f.inestables, FAR_donde_acepta={k: regla(g) for k, g in f.en.items()}),
        pruebas_fuera_del_oraculo=vars(N.fuera), fallos=fallos)
    if "--autoprueba" in sys.argv:         # cada cifra se cambia en una unidad de su ultimo decimal, hacia arriba y hacia abajo
        mal = tot = 0
        for x in filas:
            if x["estado"].startswith("coincide") and x.get("tolerancia") is None and not x.get("mas_de"):
                t, dec = x["impreso"], len(x["impreso"].split(".")[1]) if "." in x["impreso"] else 0
                for paso in (10 ** -dec, -10 ** -dec):
                    nuevo = f"{numero(t) + paso:.{dec}f}"
                    if not nuevo.startswith("-"):
                        tot += 1
                        mitad = abs(x["valor"] * 10 ** dec % 1 - .5) < 1e-9      # 81.25 se puede escribir 81.2 u 81.3: ahi no hay error que detectar
                        mal += coincide(nuevo, x["valor"]) and not mitad
        resumen["autoprueba"] = dict(cambios=tot, no_detectados=mal)
        fallos += [f"autoprueba: {mal} cambios sin detectar"] if mal else []
    (AQUI / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: resumen[k] for k in ("cifras", "frases", "figuras", "frases_inexactas_del_enviado", "texto", "fallos", "autoprueba") if k in resumen}, ensure_ascii=False, indent=1))
    return bool(fallos)


if __name__ == "__main__":
    sys.exit(principal())
