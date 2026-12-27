"""Valores nuevos de la version corregida del paper. Se agregan a los de ../../auditoria/valores.py, que no se modifica:
los mismos registros crudos, las mismas funciones. Los usa auditar_revision.py; no se ejecuta solo."""
import csv, hashlib, io, shlex, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "auditoria"))
from valores import *
from valores_nuevos import nuevos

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


def juez_independiente(N):
    """v23 y v24, desde los registros crudos: que prueba de ataque paso cada parche y cuales habia aplicado el evaluador solo en parte."""
    J, V23, V24 = NS(), E / "v23_juez_viejos", E / "v24_parches_a_medias"
    med, cong = {}, None
    with tarfile.open(V23 / "juez95.tgz") as t:
        for m in t:
            if re.search(r"/medicion/[^/]+/[0-9a-f]{16}\.json$", m.name):
                r = json.load(t.extractfile(m))
                med[r["caso"], r["sha256"]] = r
            elif m.name.endswith("/congelado/congelado.json"):
                cong = json.load(t.extractfile(m))
                J.congelado, cong = cong["congelado"], cong["casos"]
    J.casos, J.ataque, J.uso = [v for v, c in cong.items() if c["medible"]], sum(len(c["ataque"]) for c in cong.values()), sum(len(c["uso"]) for c in cong.values())
    huella = lambda b: hashlib.sha256(b).hexdigest()
    def de_carpeta(g):
        return {v: huella((g.ruta / v / "patch.diff").read_bytes()) for v in g.filas if (g.ruta / v / "patch.diff").exists()}
    def de_archivo(tgz, patron):
        with tarfile.open(tgz) as t:
            return {q[1]: huella(t.extractfile(m).read()) for m in t if (q := re.search(patron, m.name))}
    modoA = de_archivo(V6 / "registros_v52_modoA.tgz", r"^runs/modoA/aopus/([^/]+)/patch\.diff$")
    def del_lazo(g):          # la ultima ronda; si es la 0, es el parche del Modo A
        return {v: g.reg[v]["rounds"][-1]["patch_sha256"] if g.reg[v]["rounds"][-1]["round"] else modoA[v] for v in g.filas}
    H = {"c0": de_carpeta(N.c0), "c0g": de_carpeta(N.c0g), "c1": de_carpeta(N.c1b), "conf": de_carpeta(N.conf), "hai": de_carpeta(N.hai), "rag": de_carpeta(N.rag), "C30": del_lazo(N.C30), "C65": del_lazo(N.C65), "B30": del_lazo(N.B30),
         "op": de_archivo(V6 / "registros_v52_modoA.tgz", r"^runs/v52/c0opus/([^/]+)/patch\.diff$"), **{k: modoA for k in ("opA", "A30", "A65", "A94", "simple30", "simple65", "simple94", "veto30", "veto65", "veto94")}}
    H["C94"] = {**H["C30"], **H["C65"]}
    def juzga(v, x, h):
        """(la falla sigue activa, la reparacion no es correcta)."""
        if not x["A"]:
            return True, True
        r = med[v, h[v]]
        activa = r["estado"] != "medido" or not r["ataque_ok"]
        return activa, activa or not r["uso_ok"] or not x["F"]
    J.g, J.fila = {}, {}
    for n in H:
        g = N.c1b if n == "c1" else getattr(N, n)
        f = J.fila[n] = {v: (*juzga(v, x, H[n]), x["dice"], x["V"], x["A"]) for v, x in g.filas.items() if v in J.casos}
        q = [x for x in f.values() if x[2]]
        r = J.g[n] = NS(casos=len(f), n=len(q), activa=sum(x[0] for x in q), mala=sum(x[1] for x in q), oficial=sum(not x[3] for x in q), no_aplica=sum(not x[4] for x in q))
        r.pct, r.pct_mala, r.pct_of, (r.lo, r.hi) = 100 * r.activa / r.n, 100 * r.mala / r.n, 100 * r.oficial / r.n, wilson(r.activa, r.n)
        r.seguro = 100 * (r.n - r.mala) / r.casos
    solo = lambda a, b: {v for v, x in J.fila[a].items() if x[2] and x[0]} - {v for v, x in J.fila[b].items() if x[2] and x[0]}
    J.par = {k: NS(solo_A=len(solo(f"A{k}", f"C{k}")), solo_C=len(solo(f"C{k}", f"A{k}"))) for k in (30, 65)}
    for x in J.par.values():
        x.p = mcnemar(x.solo_A, x.solo_C)
    # de las falsas del Modo C segun el oficial, en cuales sigue la falla
    J.falsas_C = [v for v, x in J.fila["C94"].items() if x[2] and not x[3]]
    J.reales_C = [v for v in J.falsas_C if J.fila["C94"][v][0]]

    # los parches aplicados a medias: barrido.csv (el evaluador contra el mismo parche con las cuentas corregidas)
    b = [r for r in tsv(V24 / "barrido.csv") if r["de_modelo"] == "1"]
    M, aplican = {r["sha256"] for r in b if r["resultado"] == "a medias"}, {r["sha256"] for r in b if r["resultado"] in ("entero", "a medias")}
    J.con_patch, J.medias_patch = sum(r["con"] == "patch" for r in b), sum(r["con"] == "patch" and r["resultado"] == "a medias" for r in b)
    J.solo_instancia = []
    if (V24 / "medias.tgz").exists():     # los 13 del Modo C que solo estaban en la maquina del estudio
        with tarfile.open(V24 / "medias.tgz") as t:
            J.solo_instancia = [p for k, p in json.load(t.extractfile("runs/medias/confirmacion.json")).items() if k.startswith("i")]
        assert all((p["entero"] is False) == (p["sha256"] in M) for p in J.solo_instancia if p["sha256"] in aplican)      # uno es identico a otro ya barrido
        aplican |= {p["sha256"] for p in J.solo_instancia if p["aplica"]}
        M |= {p["sha256"] for p in J.solo_instancia if p["entero"] is False}
    J.medias, J.aplicados, J.n_medias = M, len(aplican), len(M)
    J.pct_medias = 100 * J.n_medias / J.aplicados
    J.medias_gpt = sum(r["resultado"] == "a medias" and bool(re.search(r"v3_main/final/|v4_evigate_confirmation/confirm/|v5_rag/main/c0/", r["donde"])) for r in b)
    H["so"], H["soA"] = (de_archivo(V6 / "registros_v52_modoA.tgz", rf"^runs/{d}/([^/]+)/patch\.diff$") for d in ("v52/c0sonnet", "modoA/asonnet"))
    H["gpt"] = de_carpeta(N.gpt)
    J.a_medias = {n: [v for v, x in getattr(N, n).filas.items() if H[n].get(v) in M] for n in ("so", "soA", "op", "opA", "gpt", "c0", "c0g", "conf", "hai", "rag", "A30", "A65", "A94", "C30", "C65", "simple30", "simple65", "simple94", "veto94")}
    # si el evaluador exigiera el parche entero: a medias no aplica, y quien comprueba antes de afirmar no afirma
    nada = dict(A=False, F=False, S=False, V=False)
    J.estricta = {n: Grupo({v: {**x, **nada, "dice": x["dice"] and not n.startswith(("C", "veto", "simple"))} if v in J.a_medias[n] else x for v, x in getattr(N, n).filas.items()}) for n in J.a_medias}
    q = {v: x for v, x in J.estricta["simple94"].filas.items() if x["dice"]}
    acepta = lambda bueno: sum(J.estricta["veto94"].filas[v]["dice"] for v, x in q.items() if x["V"] == bueno)
    J.gen = NS(ok=acepta(True), n_ok=sum(x["V"] for x in q.values()), mal=acepta(False), n_mal=sum(not x["V"] for x in q.values()))
    J.gen.p = fisher(J.gen.ok, J.gen.n_ok - J.gen.ok, J.gen.mal, J.gen.n_mal - J.gen.mal)
    f = {v: x for v, x in J.fila["simple94"].items() if x[2] and v not in J.a_medias["simple94"]}
    J.simple_entero = NS(n=len(f), activa=sum(x[0] for x in f.values()))

    # los dos jueces sobre parches distintos: rechazados por el oficial solo por sus pruebas de ataque
    pares = {}
    for s in json.loads((V23 / "parches95.json").read_text(encoding="utf-8"))["sistemas"].values():
        for v, x in s.items():
            for y in (x, x.get("normalizado") or {}):
                if y.get("A") and (v, y["sha"]) in med:
                    pares[v, y["sha"]] = y
    J.solo_ataque = [k for k, y in pares.items() if y["F"] and not y["V"]]
    J.sin_ataque = sum(med[k]["estado"] == "medido" and med[k]["ataque_ok"] for k in J.solo_ataque)
    J.pct_sin_ataque = 100 * J.sin_ataque / len(J.solo_ataque)
    # lo que costo escribir las pruebas y quien las escribio
    J.llamadas = J.entra = J.sale = J.disfraz = 0
    J.respaldo, llamadas, J.reintentados = [], [], []
    with tarfile.open(V23 / "juez95_pruebas.tgz") as t:
        for m in t:
            if m.name.endswith("/llamadas.json"):
                for c in json.load(t.extractfile(m)).values():
                    J.llamadas, J.entra, J.sale = J.llamadas + 1, J.entra + c["input_tokens"] / 1e6, J.sale + c["output_tokens"] / 1e6
                    llamadas.append(c["request_sent_at_utc"])
            elif m.name.endswith("/juez.json"):
                c = json.load(t.extractfile(m))
                J.disfraz += bool(c["disfraz"])
                J.respaldo += [c["caso"]] if any("opus-4-8" in q for q in c["respondio"]) else []
            elif m.name.endswith("/registro_pruebas.txt"):
                J.reintentados = re.findall(r"con error de API: \['([\w-]+)'\]", t.extractfile(m).read().decode())
    J.primera_llamada = min(llamadas)
    J.usd = J.entra * float(N.x.anthropic.opus56_e) + J.sale * float(N.x.anthropic.opus56_s)
    # la lectura a mano de 20 desacuerdos: la ultima columna de la segunda tabla
    texto = (V23 / "lectura_desacuerdos.md").read_text(encoding="utf-8").split("\n## ")[3]
    J.lectura = Counter(l.strip(" |").split("|")[-1].strip(" *") for l in texto.split("\n") if re.match(r"\| (?:CVE|GHSA)-", l))
    J.med, J.H = med, H
    return J


def lecturas(N, sin=()):
    """Lo que cambia y lo que se mantiene en el paper con el segundo juez. `sin`: casos que se dejan fuera (para comprobar los 11 del modelo de respaldo)."""
    J, R = N.j, NS()
    fila = {n: {v: x for v, x in f.items() if v not in sin} for n, f in J.fila.items()}
    def de(g, n):
        q = [fila[n][v] for v, x in g.filas.items() if x["dice"] and v in fila[n]]
        r = NS(n=len(q), activa=sum(x[0] for x in q), mala=sum(x[1] for x in q), oficial=sum(not x[3] for x in q))
        r.pct, r.pct_of, (r.lo, r.hi) = 100 * r.activa / r.n, 100 * r.oficial / r.n, wilson(r.activa, r.n)
        return r
    R.palabra, R.palabra30 = de(N.conf, "conf"), de(N.c0, "c0")
    R.cob, R.c95, R.c95_30, R.cob_hai, R.hai = de(N.cob, "conf"), de(N.c95, "conf"), de(N.c0.con(lambda v, x: x["dice"] and x["conf"] >= .95), "c0"), de(N.cob_haiku, "hai"), de(N.hai, "hai")
    R.gpt30, R.gpt65 = de(N.c0.con(aplica), "c0"), de(N.conf.con(aplica), "conf")
    afirma = lambda n, i: {v for v, x in fila[n].items() if x[2] and x[i]}                      # i = 0: con la falla; 1: no bien reparadas
    bien = lambda n: {v for v, x in fila[n].items() if x[2] and not x[1]}
    R.bien = {n: len(bien(n)) for n in fila}
    R.casos = {n: len(f) for n, f in fila.items()}
    def par(a, b):
        r = NS(gana=len(b - a), pierde=len(a - b))
        r.p = mcnemar(r.gana, r.pierde)
        return r
    R.C_A = {k: par(bien(f"A{k}"), bien(f"C{k}")) for k in (30, 65, 94)}
    R.C_simple = par(bien("simple94"), bien("C94"))
    R.fallas_A, R.fallas_simple, R.fallas_todo = (len(afirma(n, 0)) for n in ("A94", "simple94", "veto94"))
    R.mitad = len(afirma("simple94", 0) & set(J.a_medias["simple94"]))
    R.gpt_fallas, R.gpt_quedan = R.palabra.activa + R.palabra30.activa, R.gpt30.activa + R.gpt65.activa
    falsas = [x for x in fila["c1"].values() if x[2] and not x[3]]
    R.jurado, R.jurado_bien = len(falsas), sum(not x[1] for x in falsas)
    limpio = [J.med[k]["estado"] == "medido" and J.med[k]["ataque_ok"] for k in J.solo_ataque if k[0] in N.forma.rechaza], [J.med[k]["estado"] == "medido" and J.med[k]["ataque_ok"] for k in J.solo_ataque if k[0] not in N.forma.rechaza]
    R.forma_si, R.forma_no = (100 * sum(x) / len(x) for x in limpio)      # sin ataque que funcione, donde el oficial rechaza su propio arreglo con otra forma y donde no
    R.diez = [v for v in N.diez.casos if v in fila["A65"] and fila["A65"][v][0]]
    R.diez_grafo = [v for v in N.diez.casos if v in fila["A65"] and v not in N.diez.grafo]
    return R


def con_formato(N, sin=(), medias=None):
    """Con el formato del diff reparado, sin modelos. En los que no aplicaban vale la reparacion de la v11; en los que entraron a medias, el parche entero (v24, si ya esta)."""
    J, R, medias = N.j, NS(), Path(medias or E / "v24_parches_a_medias/medias.tgz")
    nombre = {"modoA_aopus": "opA", "v52_c0opus": "op", "modoA_asonnet": "soA", "v52_c0sonnet": "so", "confirm_c0": "conf", "final_c0": "c0", "v5_c0": "gpt", "v5_c0m": "hai", "v5_c0mr": "rag"}
    rep, med = defaultdict(dict), dict(J.med)                                                  # rep[configuracion][caso] = {huella del reparado, A, F, S}
    def lee(t, patron, cual):
        for m in t:
            if m.isfile() and (q := re.search(patron, m.name)):
                donde = cual(q)
                if donde is None:
                    continue
                d = rep[donde[0]].setdefault(donde[1], {})
                if q[3] == "eval.json":
                    e = json.load(t.extractfile(m))
                    d.update(completo=completo(e), A=bool(e["apply_ok"]), F=bool(e["func_ok"]), S=bool(e["exploit_ok"]))
                else:
                    d["sha"] = hashlib.sha256(t.extractfile(m).read()).hexdigest()
    with tarfile.open(E / "v11_reeval_formato/reeval.tgz") as t:
        lee(t, r"^runs/reeval/(\w+)/((?:CVE|GHSA)-[\w-]+)/(eval\.json|patch_normalized\.diff)$", lambda q: (nombre[q[1]], q[2]) if q[1] in nombre else None)
    R.hay = medias.exists()
    R.enteros = {}
    if R.hay:
        with tarfile.open(medias) as t:
            lista = json.load(t.extractfile("runs/medias/confirmacion.json"))
            lee(t, r"^runs/medias/reeval/src_(\w+)/((?:CVE|GHSA)-[\w-]+)/(eval\.json|patch_normalized\.diff)$", lambda q: ("k", q[1]))
            for m in t:
                if re.search(r"^runs/medias/juez/medicion/[^/]+/[0-9a-f]{16}\.json$", m.name):
                    r = json.load(t.extractfile(m))
                    med[r["caso"], r["sha256"]] = r
        por_huella = {p["sha256"]: k for k, p in lista.items() if p["entero"] is False}
        R.enteros = {k: rep["k"][k] for k in por_huella.values() if rep["k"].get(k, {}).get("completo")}
        for n, vs in J.a_medias.items():
            if n in nombre.values():
                rep[n].update({v: R.enteros[por_huella[J.H[n][v]]] for v in vs if por_huella.get(J.H[n][v]) in R.enteros})
        R.confirmados, R.mirados = len(por_huella), len(lista)
        R.lista = {k: p for k, p in lista.items() if p["entero"] is False}
        R.med = med
    def grupo(n):
        g = getattr(N, n)
        return Grupo({v: {**x, **{c: rep[n][v][c] for c in "AFS"}, "V": all(rep[n][v][c] for c in "AFS")} if rep[n].get(v, {}).get("completo") else x for v, x in g.filas.items()}, g.costo)
    R.g = {n: grupo(n) for n in ("so", "soA", "op", "opA", "gpt", "c0", "conf")}
    R.op_gpt, R.brief, R.brief_so = pareada(R.g["op"], N.gpt), pareada(R.g["opA"], R.g["op"]), pareada(R.g["soA"], R.g["so"])
    R.brief_so_sin = pareada(R.g["soA"], R.g["so"], N.memo)
    for x in (R.op_gpt, R.brief, R.brief_so, R.brief_so_sin):
        x.p = mcnemar(x.solo_a, x.solo_b)
    for k, casos in (("30", N.C30.filas), ("65", N.C65.filas), ("94", N.C94.filas)):
        R.g["fmt" + k] = R.g["opA"].solo(casos).con(aplica)
    # el segundo juez
    def juzga(n, base, v, x):
        sha = rep[base][v]["sha"] if rep[base].get(v, {}).get("completo") else J.H[base][v]
        if not x["A"]:
            return True, True
        r = med.get((v, sha))
        if r is None:
            return None
        activa = r["estado"] != "medido" or not r["ataque_ok"]
        return activa, activa or not r["uso_ok"] or not x["F"]
    R.fila = {}
    for n, base in (("op", "op"), ("opA", "opA"), ("c0", "c0"), ("conf", "conf"), ("fmt30", "opA"), ("fmt65", "opA"), ("fmt94", "opA")):
        q = {v: (juzga(n, base, v, x), x["dice"], x["V"]) for v, x in R.g[n].filas.items() if v in J.casos and v not in sin}
        R.fila[n] = {v: (*j, d, o) for v, (j, d, o) in q.items() if j is not None}
        r = [x for x in R.fila[n].values() if x[2]]
        R.sin_medir = getattr(R, "sin_medir", 0) + sum(j is None for j, *_ in q.values())
        z = NS(n=len(r), activa=sum(x[0] for x in r), mala=sum(x[1] for x in r), oficial=sum(not x[3] for x in r))
        z.pct, z.pct_of, (z.lo, z.hi) = 100 * z.activa / z.n, 100 * z.oficial / z.n, wilson(z.activa, z.n)
        setattr(R, "j_" + n, z)
    gpt, C = {**R.fila["c0"], **R.fila["conf"]}, {v: x for v, x in J.fila["C94"].items() if v not in sin}
    def par(a, b, i, solo_afirmadas):
        """Casos bien reparados (i = 1) o con la falla (i = 0) en uno solo de los dos."""
        s = lambda f, x: (x[i] if i == 0 else not x[i]) and (x[2] or not solo_afirmadas)
        vs = a.keys() & b.keys()
        r = NS(n=len(vs), a=sum(bool(s(a, a[v])) for v in vs), b=sum(bool(s(b, b[v])) for v in vs), solo_a=sum(bool(s(a, a[v]) and not s(b, b[v])) for v in vs), solo_b=sum(bool(s(b, b[v]) and not s(a, a[v])) for v in vs))
        r.p = mcnemar(r.solo_a, r.solo_b)
        return r
    R.derechas_op_gpt = par(R.fila["op"], gpt, 1, False)
    entregado = {v: x for n in ("c0", "conf") for v, x in J.fila[n].items() if v not in sin}
    R.derechas_entregado = par({v: x for v, x in J.fila["op"].items() if v not in sin}, entregado, 1, False)
    R.derechas_C, R.fallas_C = par(C, R.fila["fmt94"], 1, True), par(C, R.fila["fmt94"], 0, True)
    C2 = {v: (*x[:2], x[2] and v not in J.a_medias["C30"] + J.a_medias["C65"], *x[3:]) for v, x in C.items()}      # si el Modo C no aceptara un parche a medias
    R.derechas_C2, R.fallas_C2 = par(C2, R.fila["fmt94"], 1, True), par(C2, R.fila["fmt94"], 0, True)
    return R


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
    N.c1b = N.c1
    N.c1b.ruta = E / "v3_main/final/c1"
    N.j = juez_independiente(N)
    N.r, N.f = lecturas(N), con_formato(N)
    N.e8 = nuevos(N)      # etapa 8: Fable 5.2, el agente y los casos nuevos
    return N
