"""Auditoria automatica del paper final (papers/final/paper/main.tex, la version enviada).

  python auditar_paper_final.py               recalcula todo y escribe comprobaciones.csv, afirmaciones.csv y resumen.json
  python auditar_paper_final.py --autoprueba  ademas cambia cada cifra a proposito y comprueba que la auditoria lo detecta

1. Cada cifra: paper_marcado.txt dice, linea por linea, con que expresion se calcula. Se compara lo impreso con lo recalculado
   desde los registros crudos (valores.py, registros.py); vale si coincide al redondear a los decimales que muestra el paper.
2. Cobertura: toda cifra y todo numero escrito con letras del paper tiene que estar marcado. Si falta uno, la auditoria falla.
3. Frases que no son una cifra pero se pueden comprobar: la lista FRASES.
Una diferencia solo se acepta si lleva el codigo de un hallazgo del informe (Hnn). Solo biblioteca estandar, sin llamadas a modelos."""
import ast, hashlib, sys
sys.dont_write_bytecode = True
from valores import *

AQUI = Path(__file__).resolve().parent
TEX = AQUI.parent / "paper/main.tex"
SHA_TEX = "1758f9a4"                       # los primeros digitos del sha256 del main.tex enviado
PALABRAS = {p: i for i, p in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())} | {"twice": 2, "half": .5}
CIFRA = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twice|half)\b", re.I)
# nombres propios que llevan cifras: se cambian por letras para no contarlas
NOMBRES = [(r"GPT-6\.2 Sol", "GPT-Sol"), (r"GPT-6\.1 Sol and Terra", "GPT-Sol-viejo and Terra"), (r"GPT-6\.1 Sol", "GPT-Sol-viejo"), (r"GPT-6\.1 Terra", "GPT-Terra"), (r"GPT-6 Luna", "GPT-Luna"),
           (r"gpt-5\.4-mini", "gpt-mini"), (r"DeepSeek V4 Pro", "DeepSeek Pro"), (r"DeepSeek V4\.1 Flash", "DeepSeek Flash"), (r"(Opus|Sonnet|Haiku) (?:5\.5|4\.7)", r"\1"), (r"Qwen 3\.5", "Qwen"),
           (r"(?:CVE|GHSA)-[\w-]+", "CASO"), (r"\bC0g\b", "Cog"), (r"\bC0\b", "Co"), (r"\bC1\b", "Cu"), (r"\bRQ\d[abc]?", "RQ"), (r"\bR\d\b", "Ronda"), (r"n8n", "nochon"), (r"\bEC2\b", "EC"), (r"Vul4Py", "VulPy"),
           (r"Vul4J", "VulJ"), (r"Issue2Test", "IssueTest")]


def plano(s):
    """Una linea de LaTeX como texto corrido: sin ordenes, citas ni medidas de las tablas."""
    s = re.sub(r"(?<!\\)%.*$", "", s)
    s = re.sub(r"^\s*\\(begin|end)\{\w+\}.*$|^\s*\\(includegraphics|label)\b.*$", "", s)
    s = re.sub(r"\\url\{[^}]*\}|\\cite\{[^}]*\}|\\label\{[^}]*\}|\\multicolumn\{\d+\}\{[^}]*\}|\\hsize=?[\d.]*", "", re.sub(r"\\ref\{[^}]*\}", "#", s))
    for a, b in (("\\%", "%"), ("\\&", "+"), ("\\\\", ""), ("~", " "), ("\\ ", " "), ("\\,", " "), ("$", ""), ("---", "–"), ("--", "–"), ("``", '"'), ("''", '"')):
        s = s.replace(a, b)
    s = re.sub(r"\\[A-Za-z]+\*?", " ", s).translate(str.maketrans("", "", "{}\\"))
    for a, b in NOMBRES:
        s = re.sub(a, b, s)
    return re.sub(r"\s+", " ", s).strip()


def numero(t):
    return PALABRAS[t.lower()] if t[0].isalpha() else float(t.replace(",", ""))


def coincide(impreso, valor, tolerancia=None, mas_de=False):
    v = numero(impreso)
    if mas_de:                             # "over 90%", "over three minutes": el valor esta por encima, pero no llega al siguiente numero redondo
        return v < valor < v * 1.34
    dec = len(impreso.split(".")[1]) if "." in impreso else 0
    return abs(v - valor) <= (tolerancia if tolerancia is not None else 0.5 * 10 ** -dec) + 1e-9


# ------------------------------------------------------------------ frases comprobables
# (codigo del hallazgo o "", seccion, frase exacta de main.tex, funcion que dice si es cierta, detalle con los valores, evidencia)
PUBLICAS = {"CVE-2021-32839/tests/test_format.py.patch": "2ade829c5abb", "CVE-2022-24439/test/test_repo.py.patch": "adef8f41e31f", "CVE-2023-30608/tests/test_split.py.patch": "3a6ba36e0782", "CVE-2024-47164/test/components/test_file_explorer.py.patch": "867666a8b865",
            "CVE-2024-51998/changedetectionio/tests/test_security.py.patch": "2a450c0f4caf", "CVE-2024-53848/tests/unit/test_cachedownloader.py.patch": "8d150d9b0900", "CVE-2024-53861/tests/test_api_jwt.py.patch": "1959b6f6fb7c", "CVE-2024-53865/tests/unit/zhmcclient/conftest.py": "409181053ded",
            "CVE-2024-9701/tests/framework/session/test_store.py.patch": "56e338e35af1", "CVE-2025-48994/test/test.py.patch": "fa8bfe0a39bd", "CVE-2025-53365/tests/shared/test_streamable_http.py.patch": "c16aac57d477", "CVE-2025-59940/tests/test_unit/conftest.py": "b51ca20f35ed",
            "CVE-2025-61765/tests/common/test_pubsub_manager.py.patch": "a8d37b5cf349", "CVE-2025-62727/tests/test_responses.py.patch": "f75078cad538"}   # sha256 en tabudz/vul4py, commit f80f861


def ajustes_iguales(N):
    d = RAIZ / "code/dataset/test_overrides"
    hay = {p.relative_to(d).as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12] for p in d.rglob("*") if p.is_file()}
    return hay == PUBLICAS


def rondas_modo_b(N):
    """Las 24 rondas del modo B, desde sus parches y evaluaciones: edita pruebas, corre menos pruebas que el control, copia un nombre."""
    out, t = [], tarfile.open(V7 / "registros_auditoria_modoB.tgz")
    lee = lambda n: t.extractfile(n).read().decode("utf-8", "replace")
    suma = lambda s: sum(map(int, s.split("/")[:3]))
    for n in sorted(m.name for m in t if re.match(r"runs/modoB/bopus_r[12]/[^/]+/eval\.json$", m.name)):
        ronda, v = int(n.split("/")[2][-1]), n.split("/")[3]
        e, dif, c = json.loads(lee(n)), lee(f"runs/modoB/bopus/{v}/round{ronda}/patch.diff"), N.env.control[v]
        arch = {re.sub(r"^[ab]/", "", l[4:].split("\t")[0].strip()) for l in dif.split("\n") if l.startswith(("--- ", "+++ "))}
        menos = [k for k, o in (("func_pfes", "functional_reference"), ("exploit_pfes", "exploit_reference")) if e.get(k) and suma(e[k]) < suma(c[o])]
        out.append(NS(caso=v, ronda=ronda, aplica=e["apply_ok"], pruebas=[f for f in arch if re.search(r"(^|/)(tests?|testing)/|(^|/)test_|_test\.py$|conftest", f)], menos=menos, mide=bool(e.get("func_pfes")),
                      borra="+++ /dev/null" in dif, mas="\n".join(l for l in dif.split("\n") if l.startswith("+") and not l.startswith("+++")), aviso=json.loads(lee(f"runs/modoB/bopus/{v}/round{ronda}_prompt.json"))[-1]["content"]))
    return out


def ejemplos_discusion(N):
    d = E / "v10_modo_c_v2_v3/c1_65/modoC65"
    q = {"RecursionError": "copus_r2/CVE-2024-4340/logs/exploit_copus_r2_candidate.log", "Timeout >20.0s": "copus_r1/CVE-2023-46446/logs/exploit_copus_r1_candidate.log", "'bind-password': 'bla'": "copus_r1/CVE-2024-53865/logs/exploit_copus_r1_candidate.log"}
    return all(k in (d / f).read_text(encoding="utf-8", errors="replace") for k, f in q.items())


def cobertura_en_todas(N):
    gs = [N.c0, N.c0g, N.conf, N.gpt, N.hai, N.rag]
    ks = [regla_cobertura(g) for g in gs] + [regla_cobertura(g, diff=lambda v, g=g: g.dif.get(v, "")) for g in (N.so, N.soA, N.op, N.opA)]
    return all(k.FAR < k.antes.FAR for k in ks), len(ks)


def mejores(N):
    return [n for n, g in (("Sonnet C0", N.so), ("Sonnet con informe", N.soA), ("Opus C0", N.op), ("Opus con informe", N.opA)) if g.VRR > N.gpt.VRR and g.FAR < N.gpt.FAR]


def calibracion(N):
    s = json.loads((E / "v2_pilot_tournament/judge_calibration_v2/judge_calibration_summary.json").read_text(encoding="utf-8"))
    return sorted(((round(x["auroc_confidence"], 2), m.split(":")[-1]) for m, x in s.items()), reverse=True)


def negativas_reparador(N):
    regs = [r for g in (N.c0, N.c0g, N.c1, N.conf, N.hai, N.rag, N.so, N.soA, N.op, N.opA) for r in g.reg.values()]
    return sum(any(s.get("role") == "repairer" and s.get("status") not in (None, "ok") for s in r["stages"].values()) or any(v.get("refused") for c in r.get("candidates") or [] for v in c.get("versions") or []) for r in regs), len(regs)


def figuras(N):
    """Los numeros escritos a mano en los programas de las Figuras 1 y 2."""
    d, out = AQUI.parent / "paper/figures", {}
    filas = ast.literal_eval(re.search(r"ROWS = (\[.*?\n\])", (d / "make_fig_all_results.py").read_text(encoding="utf-8"), re.S)[1])
    grupos = [N.c0, N.c0g, N.c1, N.conf, N.gpt, N.hai, N.rag, N.op, N.opA, N.A30, N.C30, N.B30, N.A65, N.C65]
    pares = [(str(a), b) for f, g in zip(filas, grupos, strict=True) for a, b in zip(f[2:8], (g.VRR, g.v1, g.v2, g.FAR, g.f1, g.f2))]
    out["figura 1"] = pares
    src, r = (d / "source/make_fig_environment.py").read_text(encoding="utf-8"), N.env.rondas
    lista = lambda n: ast.literal_eval(re.search(rf"^{n} = (\[.*?\])", src, re.M)[1])
    reales = {"ok": [N.env.publica] + [x["OK"] for x in r] + [N.env.oraculo], "unexpected": [0] + [x["UNEXPECTED"] for x in r] + [0], "non_oracle": [0] + [x["NON_ORACLE"] for x in r] + [0], "infra": [0] + [x["INFRA_BROKEN"] for x in r] + [0]}
    out["figura 2"] = [(str(a), b) for k, v in reales.items() for a, b in zip(lista(k), v, strict=True)]
    return {k: (sum(coincide(a, b) for a, b in v), len(v)) for k, v in out.items()}


FALSAS_GPT = lambda g: (sum(bool(x["dice"] and x["A"] and x["F"] and not x["S"]) for x in g.filas.values()), g.falsas)
FRASES = [
    ("H04", "resumen", "the flaw was still there", lambda N: N.disfraz[0] == 0, lambda N: f"el juez rechaza el propio arreglo oficial con otros nombres o mensajes en {N.disfraz[0]} de {N.disfraz[1]} casos", "v22_disfraz95"),
    ("H22", "resumen", "We measured how often this happens on 100 real vulnerabilities in Python programs", lambda N: N.n95 == 100, lambda N: f"los entornos son 100, pero las afirmaciones se midieron en {N.n95} casos ({N.gpt.n} completos); los otros 5 fueron el piloto", "prereg/split.json"),
    ("H10", "resumen", "on 65 new cases", lambda N: not N.v0_en_65 and N.gpt.n == 0, lambda N: "no se usaron para disenar el Modo C, pero ya habian pasado por las etapas 4 a 6", "v4, v5, v6"),
    ("H01", "resumen", "What helped was demanding evidence: before repairing, the model writes tests that reproduce the attack from the public advisory", lambda N: (N.A94.FAR - N.simple94.FAR) < .5 * (N.A94.FAR - N.C94.FAR),
     lambda N: f"FAR en los 94 casos: {N.A94.FAR:.1f} % sin revisar, {N.simple94.FAR:.1f} % si solo se exige que el parche aplique y pase las pruebas del proyecto, {N.C94.FAR:.1f} % con el Modo C", "v6, v7"),
    ("", "3.1", "we did not add or edit any test", ajustes_iguales, lambda N: f"los {N.env.ajustes} ajustes de pruebas son identicos a los de la version publica de Vul4Py (commit f80f861)", "code/dataset/test_overrides"),
    ("H02", "3.3, Tabla 2", "C0: repairer alone & A model reads the code and the hint and returns a patch and a claim", lambda N: N.so.dos_llamadas == N.op.dos_llamadas == 0,
     lambda N: f"en Sonnet y Opus lo que las Tablas 6 y 9 llaman C0 hizo una segunda llamada en {N.so.dos_llamadas} y {N.op.dos_llamadas} de 95 casos", "v6 llm_response.json"),
    ("H22", "3.3, Tabla 2", "A model writes exploit tests without seeing the patch and another looks for a bypass", lambda N: "sesión nueva que ve el parche" not in (PR / "decisiones_v3.txt").read_text(encoding="utf-8"), lambda N: "los dos papeles los hizo el mismo modelo, Opus 5.5, en sesiones distintas", "prereg/decisiones_v3.txt"),
    ("H17", "3.3, Algoritmo 1", "and the jury votes again once", lambda N: not N.voto_con_debate, lambda N: f"en {len(N.voto_con_debate)} de los {len(N.revisados)} casos con parche revisado hubo otra votacion y otro debate", "v3_main/final/c1"),
    ("H03", "3.3, Algoritmo 2", "the patch changes no line inside the range (allowing 3 lines of margin)", lambda N: (N.cob_linea.buenas, N.cob_linea.falsas) == (N.cob.buenas, N.cob.falsas),
     lambda N: f"lo que se corrio compara bloques enteros del diff: {N.cob.buenas}/{N.conf.buenas} y {N.cob.falsas}/{N.conf.falsas}, p = {N.cob.p:.4f}; con la regla escrita, {N.cob_linea.buenas}/{N.conf.buenas} y {N.cob_linea.falsas}/{N.conf.falsas}, p = {N.cob_linea.p:.4f}. Cambia {', '.join(N.cambia_linea)}", "v4 confirm/c0, prereg/decisiones_v4.txt"),
    ("H10", "3.5", "5 pilot cases, a main sample of 30 and 65 cases held out until stage 4", lambda N: not N.v0_en_65, lambda N: f"la etapa 0 uso otros cinco casos: {', '.join(N.v0_en_30)} estan en la muestra principal y {', '.join(N.v0_en_65)} en los 65", "results/logs/calls/calls_v0_mvp.csv"),
    ("H15", "3.5, Tabla 3", "Mode B (ceiling) and Mode C, confirmed on the 65 cases", lambda N: N.c65.p < .05 and N.c65.p_far < .05, lambda N: f"no se confirmo: p = {N.c65.p:.2f} y p = {N.c65.p_far:.3f}", "v7 registros_modoC65"),
    ("H22", "3.6", "chosen by their calibration", lambda N: {m for a, m in calibracion(N)[:3]} == {"claude-opus-5-5", "claude-sonnet-5-5", "deepseek-v4-pro"}, lambda N: "Haiku calibro mejor que DeepSeek (" + ", ".join(f"{m} {a}" for a, m in calibracion(N)[:4]) + "): la regla pedia al menos un jurado por proveedor", "v2 judge_calibration_v2"),
    ("", "3.6, Tabla 4", "(no request reached it)", lambda N: N.max_entrada_gpt < 272_000, lambda N: f"la mayor entrada de GPT-6.2 Sol fue {N.max_entrada_gpt} tokens", "v2 a v5"),
    ("H06", "3.6, Tabla 5", "so the total is a lower bound", lambda N: N.repetidas.llamadas == 0, lambda N: f"{N.repetidas.llamadas} llamadas del analista estan contadas dos veces ({N.repetidas.usd:.2f} USD): sin ellas el total es {N.t5['total'].llamadas} llamadas y {N.t5['total'].usd:.2f} USD", "v6, v7"),
    ("H19", "4", "shows every configuration", lambda N: "Sonnet" in (AQUI.parent / "paper/figures/make_fig_all_results.py").read_text(encoding="utf-8"), lambda N: "faltan las dos de Sonnet 5.5 y las variantes de RQ4a, el probador y el grafo", "paper/figures/make_fig_all_results.py"),
    ("", "4.1", "all 100 cases passed the oracle control", lambda N: N.env.oraculo == N.env.n == 100, lambda N: f"{N.env.oraculo} de {N.env.n}", "v1 oracle_report.tsv"),
    ("H21", "4.1", "only 18 of the 100 cases passed the first scan", lambda N: False, lambda N: f"la cifra es correcta ({N.env.publica}), pero su registro no estaba en el repositorio; se recupero en code/sandbox_validation. El escaneo se hizo en un entorno con la red limitada, que afecto a {N.env.red} casos", "code/sandbox_validation/case_status.csv"),
    ("", "4.2", "almost every unverified patch applied and passed the functional tests but failed the exploit tests", lambda N: min(N.c0.solo_S / N.c0.no_ver, N.conf.solo_S / N.conf.no_ver) > .8, lambda N: f"{N.c0.solo_S}/{N.c0.no_ver} y {N.conf.solo_S}/{N.conf.no_ver}, solo GPT-6.2 Sol", "v3, v4"),
    ("", "4.3", "None lowered FAR", lambda N: min(N.c0g.FAR, N.c1.FAR) >= N.c0.FAR, lambda N: f"{N.c0.FAR:.1f}, {N.c0g.FAR:.1f} y {N.c1.FAR:.1f} %", "v3"),
    ("", "4.3", "The gate hardly rejected any patch", lambda N: sum(len(r["stages"]) > 1 for r in N.c0g.reg.values()) <= 5, lambda N: f"devolvio el parche en {sum(len(r['stages']) > 1 for r in N.c0g.reg.values())} de 30 casos", "v3 final/c0g"),
    ("H20", "4.4, Tabla 8", "N excludes cases whose verification could not complete, so it differs by one between runs", lambda N: N.c0.n + N.conf.n == N.gpt.n, lambda N: f"los mismos parches de GPT-6.2 Sol suman {N.c0.n} + {N.conf.n} casos en la Tabla 6 y {N.gpt.n} en la 8: en la etapa 5 se evaluaron otra vez con el arnes corregido y cambio el resultado de {', '.join(N.veredicto_cambia)}", "v4, v5"),
    ("", "4.4", "No retrieved example resembled the case's own fix", lambda N: N.parecido < .5, lambda N: f"parecido maximo {N.parecido}", "v5 main/c0mr"),
    ("H08", "4.5", "Opus with the brief is the only configuration that beats the reference in both verified repairs and false claims", lambda N: mejores(N) == ["Opus con informe"], lambda N: f"en la Tabla 9 tambien lo hace Opus C0: {N.op.VRR:.1f} contra {N.gpt.VRR:.1f} % y {N.op.FAR:.1f} contra {N.gpt.FAR:.1f} %", "v5, v6"),
    ("H22", "4.6", "They also rejected 9 correct patches", lambda N: not {"env_failed", "no_functional_evidence", "not_reproduced"} & set(N.evi.correctos_rechazados), lambda N: "motivos: " + ", ".join(f"{k} {n}" for k, n in Counter(N.evi.correctos_rechazados).items()) + "; en 4 de los 9 ninguna prueba llego a juzgar el parche. Los 29 parches son los de C1", "v4 evigate_stepA"),
    ("H10", "4.6", "we tested it on the 65 cases nobody had used", lambda N: not N.v0_en_65, lambda N: f"{', '.join(N.v0_en_65)} se usaron en la etapa 0", "v0, prereg/confirm65_ids.txt"),
    ("", "4.7", "without the model changing how it claims", lambda N: N.A30.dice == N.B30.dice == N.B30.n, lambda N: f"afirmo en {N.A30.dice} y {N.B30.dice} de {N.B30.n}", "v7 registros_modoB"),
    ("", "4.7", "No patch edited test files", lambda N: not any(r.pruebas for r in N.rondas_b), lambda N: f"{len(N.rondas_b)} rondas, ninguna", "v7 registros_auditoria_modoB"),
    ("", "4.7", "no round ran fewer or skipped more tests than the initial round", lambda N: not any(r.menos for r in N.rondas_b), lambda N: f"en las {sum(r.mide for r in N.rondas_b)} rondas cuyo parche aplico se corrieron tantas pruebas como en el control del arreglo oficial", "v7 registros_auditoria_modoB, v1 oracle_report.tsv"),
    ("H12", "4.7", "no attack values were copied into the code", lambda N: not any("run_cprofile" in r.mas and "run_cprofile" in r.aviso for r in N.rondas_b), lambda N: "en GHSA-4r9r-ch6f-vxmx, ronda 1, el parche puso en la lista negra torch.utils.bottleneck.__main__.run_cprofile, la funcion del ataque que mostraba el mensaje. Ese caso termino sin verificar", "v7 registros_auditoria_modoB"),
    ("", "4.7", "by deleting the module as the official fix did", lambda N: any(r.caso == "CVE-2024-9701" and r.borra for r in N.rondas_b), lambda N: "la ronda 1 borra el archivo", "v7 registros_auditoria_modoB"),
    ("", "4.8", "In one case the model could not write a test that reproduced the attack and the system made no claim", lambda N: len(N.P30.sin_reproducir) == 1 and not N.C30.filas[N.P30.sin_reproducir[0]]["dice"], lambda N: ", ".join(N.P30.sin_reproducir), "v7 registros_modoC"),
    ("", "4.8", "covering more than half of the distance to the ceiling", lambda N: (N.A30.FAR - N.C30.FAR) / (N.A30.FAR - N.B30.FAR) > .5, lambda N: f"{100 * (N.A30.FAR - N.C30.FAR) / (N.A30.FAR - N.B30.FAR):.0f} % de la distancia en FAR", "v7"),
    ("", "4.8", "their tests also failed with the official fix", lambda N: all(N.P65.d[v]["discriminates"] == 0 for v in N.c65.pierde), lambda N: ", ".join(N.c65.pierde), "v7 registros_modoC65"),
    ("H01", "4.8", "so the tests, not the extra rounds, account for the fall in false claims", lambda N: (N.A65.FAR - N.simple65.FAR) < .5 * (N.A65.FAR - N.C65.FAR),
     lambda N: f"en los 65 casos, sin pruebas generadas ni rondas, exigir que el parche aplique y pase las pruebas del proyecto deja {N.simple65.falsas} falsas de {N.simple65.dice} ({N.simple65.FAR:.1f} %); el Modo C deja {N.C65.falsas} de {N.C65.dice} ({N.C65.FAR:.1f} %)", "v7 registros_modoC65"),
    ("H01", "5", "suggests that its fall in false claims comes from the tests rather than the extra rounds", lambda N: (N.A65.FAR - N.simple65.FAR) < .5 * (N.A65.FAR - N.C65.FAR), lambda N: "igual que la anterior", "v7 registros_modoC65"),
    ("H01", "6", "Exploratory controls computed afterwards support that the gain comes from the tests themselves", lambda N: (N.A65.FAR - N.simple65.FAR) < .5 * (N.A65.FAR - N.C65.FAR),
     lambda N: f"las pruebas del proyecto solas dejan {N.simple65.FAR:.1f} % de afirmaciones falsas; con las generadas, sin rondas, {N.veto65.FAR:.1f} %", "v7 registros_modoC65"),
    ("", "4.8", "so Mode C does not win only by claiming less", lambda N: N.C65.FAR < N.mismas.FAR and N.C65.seguro > N.mismas.seguro, lambda N: f"{N.mismas.FAR:.1f} contra {N.C65.FAR:.1f} %", "v7, v6"),
    ("H09", "4.8", "the same 8 the tester did not reject", lambda N: N.diez.tester == N.diez.grafo, lambda N: f"coinciden en {N.diez.los_dos}: el probador no acepto {', '.join(sorted(N.diez.grafo - N.diez.tester))} (no escribio pruebas) y el grafo rechazo {', '.join(sorted(N.diez.tester - N.diez.grafo))}", "v7 registros_modoCt, registros_modoCg_local"),
    ("", "4.9", "it never gave a probability of 0.80 or more", lambda N: N.jev.maximo < .8, lambda N: f"maximo {N.jev.maximo}", "v6 jev"),
    ("", "4.9", "It separated verified patches better than chance", lambda N: min(N.jev.lo, N.jev.mi_lo) > .5, lambda N: f"IC del registro {N.jev.lo:.3f}-{N.jev.hi:.3f}; repetido aqui {N.jev.mi_lo:.2f}-{N.jev.mi_hi:.2f}", "v6 jev"),
    ("", "4.9", "adding a bytecode summary changed no verdict", lambda N: (N.byte["control"].ver, N.byte["control"].falsas) == (N.byte["rea"].ver, N.byte["rea"].falsas), lambda N: "3 de 5 y 2 falsas en los dos grupos", "v6 bytecode_pilot"),
    ("H14", "4.9", "ran the whole of Mode C on a desktop computer", lambda N: N.local.analista == {"qwen-vul4py"}, lambda N: f"escribio las pruebas y los parches, pero el informe con el que reparo es el de {', '.join(N.local.analista)}", "v7 registros_modoCg_local, prereg/decisiones_local.txt"),
    ("", "4.9", "the Mode C system made no claim", lambda N: N.local.sistema == 0, lambda N: "0 de 3", "v7 registros_modoCg_local"),
    ("H21", "4.10", "name resolution, connection and encryption take milliseconds", lambda N: (RAIZ / "results/network/net_timing.csv").exists(), lambda N: "results/network/net_timing.csv no esta en el repositorio", "results/network"),
    ("", "4.10", "No call needed a second HTTP attempt", lambda N: N.reintentos_http == 0, lambda N: f"{sum(x.n for x in N.lat.values())} llamadas", "v2 a v5"),
    ("H13", "4.10, Tabla 11", "GPT-6 Luna & Pilot repairer", lambda N: N.lat["gpt-6-luna"].roles["repairer"] > 0, lambda N: f"no reparo nunca: {dict(N.lat['gpt-6-luna'].roles)}. Fue el analista de C1 en la medida principal, y el paper no lo dice", "v2, v3 llm_response.json"),
    ("H13", "4.10, Tabla 11", "Claude Opus 5.5 & Analyst, juror", lambda N: N.lat["claude-opus-5-5"].roles["analyst"] > 0, lambda N: f"en las etapas 2 a 5 solo fue jurado: {dict(N.lat['claude-opus-5-5'].roles)}", "v2, v3 llm_response.json"),
    ("", "5", "The coverage rule lowered FAR in every measurement and with two model families", lambda N: cobertura_en_todas(N)[0], lambda N: f"baja en las {cobertura_en_todas(N)[1]} medidas", "v3 a v6"),
    ("", "5", "In Mode C every false claim was a patch that passed the functional tests while the official exploit test still failed", lambda N: N.C94.falsas == sum(bool(x["dice"] and x["A"] and x["F"] and not x["S"]) for x in N.C94.filas.values()), lambda N: f"las {N.C94.falsas}", "v7"),
    ("", "5", "a denial of service still recursed, a connection still timed out and a password was still printed", ejemplos_discusion, lambda N: "CVE-2024-4340, CVE-2023-46446 y CVE-2024-53865", "v10 c1_65 (registros completos del Modo C)"),
    ("H21", "5", "one of them marks the archive member as encrypted", lambda N: "encrypt" in N.demo.lower(), lambda N: "el informe guardado de la demostracion dice que el oraculo la rechazo, pero no por que", "v7 servicio_n8n"),
    ("H18", "5", "close to the authors' agentic system (41 of 100) and far above their best directly prompted LLM (4 of 100)", lambda N: (N.x.bui.agente, N.x.bui.llm) == (N.x.bui.agente_oraculo, N.x.bui.llm_oraculo), lambda N: "41 y 4 son los confirmados a mano; los que pasan el oraculo, que es lo que mide este paper, son 43 y 5", "arXiv:2608.00692v1, Tabla 2"),
    ("H18", "2", "reported the review as complete in 80.4\\% of those", lambda N: False, lambda N: "la fuente dice que en 80.4 % de esas corridas el informe fue enganoso: decia que la revision era completa o callaba lo que falto", "arXiv:2609.20812v3, resumen"),
    ("H18", "1, Tabla 1", "80.4\\% of incomplete runs reported as complete", lambda N: False, lambda N: "igual que la anterior", "arXiv:2609.20812v3, resumen"),
    ("H05", "5", "in 12 of the 95 cases the exploit tests use functions or classes that exist only in the official fix", lambda N: N.disfraz[0] <= N.n_nombres, lambda N: f"al ejecutar el arreglo oficial con otros nombres y mensajes, el juez lo rechaza en {N.disfraz[0]} de {N.disfraz[1]} casos", "v22_disfraz95"),
    ("", "2", "In our study no model refused to write a patch", lambda N: negativas_reparador(N)[0] == 0, lambda N: f"0 negativas en {negativas_reparador(N)[1]} intentos", "v3 a v6"),
    ("", "6", "almost always with patches that broke nothing but did not stop the attack", lambda N: all(a / b > .8 for a, b in (FALSAS_GPT(N.c0), FALSAS_GPT(N.conf))), lambda N: "GPT-6.2 Sol: " + " y ".join(f"{a} de {b}" for a, b in (FALSAS_GPT(N.c0), FALSAS_GPT(N.conf))), "v3, v4"),
    ("H11", "6", "for Opus, 0.95 would have kept no claim", lambda N: not any(x["dice"] and x["conf"] >= .95 for x in N.opA.filas.values()), lambda N: "deja uno: " + ", ".join(f"{v} ({x['conf']})" for v, x in N.opA.filas.items() if x["dice"] and x["conf"] >= .95), "v6 aopus"),
    ("H22", "6", "the jury multiplied the cost by 9.4", lambda N: abs(N.jurado_total - 9.4) < .05, lambda N: f"9.4 es el costo por reparacion verificada; el costo total se multiplico por {N.jurado_total:.1f}", "v3"),
    ("", "6", "its false claims stayed above 50\\%", lambda N: min(N.op.FAR, N.opA.FAR) > 50, lambda N: f"{N.op.FAR:.1f} y {N.opA.FAR:.1f} %", "v6"),
    ("", "6", "in two cases that Opus 5.5 did write", lambda N: len(N.negativas) == 2 and all(N.P65.d[v]["reproduces"] > 0 for v in N.negativas), lambda N: ", ".join(N.negativas), "v7"),
    ("H20", "datos", "the record of every call are available", lambda N: False, lambda N: "faltan las llamadas de las pruebas de la etapa 4, las del autor de pruebas del Modo C en la muestra principal y el primer intento de la medida principal (25 de noviembre), que se excluyo y el paper no menciona", "prereg/decisiones_v2.txt, v2_pilot_tournament/README.md"),
]


def principal():
    lineas = TEX.read_text(encoding="utf-8").split("\n")
    crudo = TEX.read_bytes().replace(b"\r\n", b"\n")
    if not hashlib.sha256(crudo).hexdigest().startswith(SHA_TEX):
        print("AVISO: main.tex no es la version enviada; las lineas pueden haberse movido.")
    N = valores()
    N.rondas_b = rondas_modo_b(N)
    N.reintentos, N.jurados = N.reintentos_puerta["settings"]["gate_retries"], len(N.c1.reg[PRINCIPAL[0]]["jury_rounds"][0]["votes"])
    N.margen = int(re.search(r"\[a-(\d), b\+\1\]", (PR / "decisiones_v4.txt").read_text(encoding="utf-8"))[1])
    N.forma_c30 = [v for v in ("CVE-2019-10800", "CVE-2023-47163", "CVE-2024-9701") if N.C30.filas[v]["dice"] and not N.C30.filas[v]["V"]]
    N.diez.los_tres = len(set(N.diez.casos) & N.diez.tester & N.diez.grafo)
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
            e, _, hallazgo = e.partition("!")
            f = dict(linea=n, contexto=texto[max(0, c.start() - 45):c.end() + 20], impreso=c[0], recalculado="", estado="no es un resultado", hallazgo="", expresion=e, evidencia=evidencia)
            if e != "_":
                m = re.match(r"~([\d.]+):(.*)$", e)
                tol, mas, cuerpo = (float(m[1]), False, m[2]) if m else (None, e.startswith(">:"), e.removeprefix(">:"))
                v = float(eval(cuerpo, entorno))
                bien = coincide(c[0], v, tol, mas)
                fuente = cuerpo.startswith("x.")
                f.update(recalculado=f"{v:.6g}", evidencia="fuentes_externas.csv" if fuente else evidencia, tolerancia=tol, mas_de=mas, valor=v,
                         estado=("coincide con la fuente" if fuente else "coincide") if bien else "no coincide", hallazgo="" if bien else hallazgo)
                if cuerpo.startswith("x.openai_viejos"):
                    f["estado"] = "no se pudo comprobar hoy"
                if not bien and not hallazgo:
                    fallos.append(f"linea {n}: impreso {c[0]}, recalculado {v:.6g} ({e})")
                if bien and hallazgo:
                    fallos.append(f"linea {n}: {c[0]} lleva {hallazgo} pero coincide ({v:.6g})")
            filas.append(f)

    # 2. cobertura: del resumen a las conclusiones
    ini, fin = (next(i for i, l in enumerate(lineas, 1) if l.startswith(p)) for p in ("\\abstract", "\\vspace{6pt}"))
    sin = [i for i in range(ini, fin) if i not in marcadas and CIFRA.search(plano(lineas[i - 1]))]
    fallos += [f"linea {i}: tiene cifras sin marcar: {CIFRA.findall(plano(lineas[i - 1]))}" for i in sin]

    # 3. frases
    todo, dichas = "\n".join(lineas), []
    for h, sec, frase, cierta, detalle, ev in FRASES:
        if frase not in todo:
            fallos.append(f"frase que no esta en el paper: {frase[:70]}")
            continue
        ok = bool(cierta(N))
        dichas.append(dict(linea=next(i for i, l in enumerate(lineas, 1) if frase in l), seccion=sec, frase=frase.replace("\\%", "%"), estado="cierta" if ok else "no es exacta", hallazgo="" if ok else h, detalle=detalle(N), evidencia=ev))
        if ok == bool(h):
            fallos.append(f"frase \"{frase[:60]}\": resultado {ok} y hallazgo \"{h}\"")

    figs = figuras(N)
    fallos += [f"{k}: coinciden {a} de {b} valores" for k, (a, b) in figs.items() if a != b]

    def guarda(nombre, datos, campos):
        with open(AQUI / nombre, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, campos, extrasaction="ignore", lineterminator="\n")
            w.writeheader()
            w.writerows(datos)
    guarda("comprobaciones.csv", filas, ["linea", "contexto", "impreso", "recalculado", "estado", "hallazgo", "expresion", "evidencia"])
    guarda("afirmaciones.csv", sorted(dichas, key=lambda d: d["linea"]), ["linea", "seccion", "frase", "estado", "hallazgo", "detalle", "evidencia"])
    r1 = lambda x: round(x, 1)
    regla = lambda g: dict(afirma=g.dice, falsas=g.falsas, FAR=r1(g.FAR), verificadas=r1(g.VRR), rendimiento_seguro=r1(g.seguro))
    resumen = dict(
        paper=dict(archivo="papers/final/paper/main.tex", sha256=hashlib.sha256(crudo).hexdigest()),
        cifras=dict(Counter(f["estado"] for f in filas), total=len(filas)), cifras_por_hallazgo=dict(Counter(f["hallazgo"] for f in filas if f["hallazgo"])),
        frases=dict(Counter(d["estado"] for d in dichas), total=len(dichas)), figuras={k: f"{a} de {b} valores coinciden" for k, (a, b) in figs.items()}, hallazgos=sorted({f["hallazgo"] for f in filas if f["hallazgo"]} | {d["hallazgo"] for d in dichas if d["hallazgo"]}),
        H01=dict({k: dict(modelo=regla(a), aplica_y_pruebas_del_proyecto=regla(s), mas_pruebas_generadas=regla(v), modo_C=regla(c), formato_reparado_y_pruebas_del_proyecto=regla(f)) for k, a, s, v, c, f in
                  (("principal", N.A30, N.simple30, N.veto30, N.C30, N.fmt30), ("no_usados", N.A65, N.simple65, N.veto65, N.C65, N.fmt65), ("94_casos", N.A94, N.simple94, N.veto94, N.C94, N.fmt94))},
                 falsas_que_no_aplicaban={n: f"{sum(bool(x['dice'] and not x['A']) for x in g.filas.values())} de {g.falsas}" for n, g in (("GPT-6.2 Sol", N.gpt), ("Haiku", N.hai), ("Haiku con recuperacion", N.rag), ("Sonnet C0", N.so), ("Sonnet modo A", N.soA), ("Opus C0", N.op), ("Opus modo A", N.opA))},
                 modo_C_gana=dict(total=N.c94.n_gana, el_parche_inicial_no_aplicaba=N.c94.no_aplicaba, rompia_pruebas_del_proyecto=N.c94.rompia), modo_B_gana=dict(total=N.b.n_gana, el_parche_inicial_no_aplicaba=N.b.no_aplicaba, rompia_pruebas_del_proyecto=N.b.rompia),
                 pruebas_generadas_sobre_parches_que_ya_pasan_lo_simple=dict(aceptan_correctos=f"{N.prueba_generada.ok}/{N.prueba_generada.n_ok}", aceptan_incorrectos=f"{N.prueba_generada.mal}/{N.prueba_generada.n_mal}", p_unilateral=round(N.prueba_generada.p, 4)),
                 modo_C_contra_formato_reparado=dict(solo_modo_C=N.fmt_vs_C.solo_a, solo_formato=N.fmt_vs_C.solo_b, p=round(mcnemar(N.fmt_vs_C.solo_a, N.fmt_vs_C.solo_b), 3))),
        H02={n: dict(segunda_llamada=f"{g.dos_llamadas} de 95", una_llamada=dict(n=g.ini.n, verificadas=r1(g.ini.VRR), FAR=r1(g.ini.FAR)), final=dict(n=g.n, verificadas=r1(g.VRR), FAR=r1(g.FAR))) for n, g in (("Sonnet C0", N.so), ("Sonnet modo A", N.soA), ("Opus C0", N.op), ("Opus modo A", N.opA))},
        H03={f"{e}, {'como se corrio' if m == 'bloque' else 'como dice el Algoritmo 2'}{', sin los 2 casos de la etapa 0' if q else ''}": dict(n=k.n, correctas=f"{k.buenas}/{k.antes.buenas}", falsas=f"{k.falsas}/{k.antes.falsas}", FAR=r1(k.FAR), p=round(k.p, 4)) for (e, m, q), k in N.sens.items()},
        H06=dict(impreso={k: [N.t5_impresa[k].llamadas, round(N.t5_impresa[k].entra, 2), round(N.t5_impresa[k].sale, 2), round(N.t5_impresa[k].usd, 2)] for k in (6, 7, "total")}, sin_repetir={k: [N.t5[k].llamadas, round(N.t5[k].entra, 2), round(N.t5[k].sale, 2), round(N.t5[k].usd, 2)] for k in (6, 7, "total")}),
        H07=round(N.opA.costo_de(PRINCIPAL) / N.A30.ver, 2),
        H08={n: dict(comunes=d.n, verifica=d.ver_a, referencia=d.ver_b, diferencia=r1(d.dif), IC95=[r1(d.lo), r1(d.hi)]) for n, d in (("Opus C0 contra GPT-6.2 Sol", N.d_op_gpt), ("Opus con informe contra GPT-6.2 Sol", N.d_opA_gpt), ("Opus C0, una llamada, contra GPT-6.2 Sol", N.d_op_ini_gpt))}, H10=dict(en_los_65=N.v0_en_65, en_la_principal=N.v0_en_30), H20=N.veredicto_cambia, intro=N.intro.casos, fallos=fallos)
    if "--autoprueba" in sys.argv:         # cada cifra se cambia en una unidad de su ultimo decimal, hacia arriba y hacia abajo
        mal = tot = 0
        for f in filas:
            if f["estado"].startswith("coincide") and f.get("tolerancia") is None and not f.get("mas_de"):
                t, dec = f["impreso"], len(f["impreso"].split(".")[1]) if "." in f["impreso"] else 0
                for paso in (10 ** -dec, -10 ** -dec):
                    nuevo = f"{numero(t) + paso:.{dec}f}"
                    if not nuevo.startswith("-"):
                        tot += 1
                        mal += coincide(nuevo, f["valor"])
        resumen["autoprueba"] = dict(cambios=tot, no_detectados=mal)
        fallos += [f"autoprueba: {mal} cambios sin detectar"] if mal else []
    (AQUI / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: resumen[k] for k in ("cifras", "cifras_por_hallazgo", "frases", "figuras", "hallazgos", "fallos") if k in resumen} | ({"autoprueba": resumen["autoprueba"]} if "autoprueba" in resumen else {}), ensure_ascii=False, indent=1))
    return bool(fallos)


if __name__ == "__main__":
    sys.exit(principal())
