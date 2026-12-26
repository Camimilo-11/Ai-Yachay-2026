"""Recalcula, desde los registros crudos del repositorio, los valores con los que se audita el paper final.

No importa ningun script del proyecto ni lee sus resumenes, salvo donde se dice (nivel "resumen" en auditar_paper_final.py).
Solo biblioteca estandar. Lo usa auditar_paper_final.py; no se ejecuta solo."""
import csv, io, json, math, re, statistics, tarfile
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace as NS

RAIZ = Path(__file__).resolve().parents[3]
E, PR = RAIZ / "experiments", RAIZ / "prereg"
V6, V7 = E / "v6_newer_models_modeA", E / "v7_evidence_loops"


# ------------------------------------------------------------------ estadistica
def wilson(k, n):
    z, p = 1.959963984540054, k / n
    d, c = 1 + z * z / n, p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return 100 * (c - h) / d, 100 * (c + h) / d


def fisher(a, b, c, d):
    """Fisher exacto unilateral de la tabla [[a, b], [c, d]]: P(X >= a)."""
    n, r, k = a + b + c + d, a + b, a + c
    return sum(math.comb(k, x) * math.comb(n - k, r - x) for x in range(a, min(r, k) + 1)) / math.comb(n, r)


def mcnemar(b, c, lados=2):
    n = b + c
    if lados == 1:
        return sum(math.comb(n, i) for i in range(b, n + 1)) / 2 ** n
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n) if n else 1.0


def newcombe(a, b, c, d):
    """Diferencia de proporciones pareadas en puntos, con el IC 95 % de Newcombe (metodo 10, sin correccion de continuidad)."""
    n, dif = a + b + c + d, None
    p1, p2 = (a + b) / n, (a + c) / n
    (l1, u1), (l2, u2) = ([x / 100 for x in wilson(k, n)] for k in (a + b, a + c))
    m = (a + b) * (c + d) * (a + c) * (b + d)
    f = (a * d - b * c) / math.sqrt(m) if m else 0
    dif = p1 - p2
    lo = dif - math.sqrt((p1 - l1) ** 2 - 2 * f * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2)
    hi = dif + math.sqrt((u1 - p1) ** 2 - 2 * f * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2)
    return 100 * dif, 100 * lo, 100 * hi


def auroc(pos, neg):
    return sum((a > b) + 0.5 * (a == b) for a in pos for b in neg) / (len(pos) * len(neg))


def percentil(v, p):
    """La observacion que deja por debajo al menos una fraccion p (asi se calculo el percentil 90 de la Tabla 11)."""
    return sorted(v)[int(p * len(v))]


# ------------------------------------------------------------------ costos: tokens x precio de lista (Tabla 4 del paper)
PRECIO = {"claude-opus-5-5": (4, 20), "claude-sonnet-5-5": (2, 10), "claude-haiku-5-5": (.1, .5), "gpt-6.2-sol": (2, 10),
          "deepseek-v4-pro": (1.32, 3.96), "gpt-6.1-sol": (2, 10), "gpt-6.1-terra": (1, 5), "gpt-6-luna": (.1, .5),
          "gpt-5.4-mini": (.75, 4.5), "deepseek-flash": (.3, 1.2), "jev-latest": (.042, 0), "qwen-vul4py": (0, 0), "poolside/laguna-xs-2.1": (0, 0)}
LARGO = {"claude-haiku-5-5": (100_000, .5, 2.5), "gpt-6.2-sol": (272_000, 4, 15)}


def usd(modelo, entra, sale, por_llamada=True):
    m = modelo.split(":", 1)[-1]
    a, b = PRECIO[m]
    if por_llamada and m in LARGO and entra > LARGO[m][0]:
        a, b = LARGO[m][1:]
    return (entra * a + sale * b) / 1e6


def llamadas(registro):
    """(modelo, entrada, salida, latencia ms, rol, etapa, intentos http) de cada llamada con tokens de un llm_response.json."""
    return [(s["model"].split(":", 1)[-1], s["input_tokens"], s["output_tokens"], s.get("latency_ms"), s.get("role"), k, len(s.get("http_attempts") or []))
            for k, s in (registro.get("stages") or {}).items() if isinstance(s, dict) and s.get("input_tokens") is not None]


# ------------------------------------------------------------------ lectura
def ids(f):
    return (PR / f).read_text(encoding="utf-8").split()


PRINCIPAL, NO_USADOS, PILOTO, CASOS95 = ids("main_ids.txt"), ids("confirm65_ids.txt"), ids("pilot_ids.txt"), ids("v5_ids.txt")


def del_tgz(ruta, patron):
    """{caso: json} de los archivos de un .tgz que cumplen el patron; el caso es la carpeta que contiene el archivo."""
    with tarfile.open(ruta) as t:
        return {m.name.split("/")[-2]: json.load(t.extractfile(m)) for m in t if m.isfile() and re.search(patron, m.name)}


def texto_tgz(ruta, nombre):
    with tarfile.open(ruta) as t:
        return t.extractfile(nombre).read().decode("utf-8-sig")


def tsv(ruta):
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t" if str(ruta).endswith(".tsv") else ","))


def completo(e):
    if not e or not (e.get("env_check") or {}).get("healthy", True) or "crashed the test process" in (e.get("notes") or ""):
        return False
    return not (e.get("apply_ok") and not (e.get("func_pfes") and e.get("exploit_pfes")))


class Grupo:
    """Resumen de una configuracion. filas: {caso: dict(ok, dice, A, F, S, conf)}; dice = la afirmacion que se mide."""
    def __init__(g, filas, costo=None):
        g.filas = {v: x for v, x in filas.items() if x["ok"]}
        for x in g.filas.values():
            x["V"] = bool(x["V"] if "V" in x else x["A"] and x["F"] and x["S"])
        q = list(g.filas.values())
        g.n, g.ver = len(q), sum(x["V"] for x in q)
        dice = [x for x in q if x["dice"]]
        g.dice, g.falsas = len(dice), sum(not x["V"] for x in dice)
        g.no_ver, g.sin_afirmar = g.n - g.ver, g.n - g.dice
        g.solo_S = sum(bool(x["A"] and x["F"] and not x["S"]) for x in q)
        g.no_aplica = sum(not x["A"] for x in q)
        g.VRR, g.FAR = 100 * g.ver / g.n, 100 * g.falsas / g.dice if g.dice else None
        (g.v1, g.v2), (g.f1, g.f2) = wilson(g.ver, g.n), wilson(g.falsas, g.dice) if g.dice else (None, None)
        g.buenas = g.dice - g.falsas
        g.seguro = 100 * g.buenas / g.n
        g.costo = costo
        g.pv = costo / g.ver if costo is not None else None

    def con(g, dice):
        """El mismo grupo con otra regla de afirmacion: dice(caso, fila) -> bool."""
        return Grupo({v: {**x, "dice": bool(dice(v, x))} for v, x in g.filas.items()}, g.costo)

    def solo(g, casos):
        return Grupo({v: x for v, x in g.filas.items() if v in casos})


def carpeta(p):
    """Registros de una carpeta experiments/.../<caso>/{llm_response,eval}.json. El costo cuenta todos los casos intentados."""
    p, filas, reg = E / p, {}, {}
    for d in sorted(p.iterdir()):
        r = reg[d.name] = json.loads((d / "llm_response.json").read_text(encoding="utf-8"))
        e = json.loads((d / "eval.json").read_text(encoding="utf-8")) if (d / "eval.json").exists() else None
        filas[d.name] = dict(ok=completo(e), dice=r["generator"]["claim"] == 1, conf=r["generator"]["confidence"], e=e,
                             A=bool(e and e["apply_ok"]), F=bool(e and e["func_ok"]), S=bool(e and e["exploit_ok"]))
    g = Grupo(filas, sum(usd(*c[:3]) for r in reg.values() for c in llamadas(r)))
    g.reg, g.ruta, g.todas = reg, p, filas
    return g


# ------------------------------------------------------------------ regla de cobertura (Algoritmo 2)
def rangos(pista):
    out = []
    for l in pista.split("\n"):
        if m := re.match(r"\s*- (.+?): lines (.+)$", l):
            for p in m[2].split(","):
                a, _, b = p.strip().partition("-")
                out.append((m[1], int(a), int(b or a)))
    return out


def toca(diff, modo):
    """Lineas del archivo original que toca un diff. "bloque": cada bloque @@ entero, con su contexto (lo que se corrio).
    "linea": solo las lineas borradas y las dos vecinas de cada insercion (lo que dice el Algoritmo 2)."""
    t, f, n = defaultdict(list), None, None
    for l in diff.split("\n"):
        if l.startswith("--- "):
            f, n = re.sub(r"^a/", "", l[4:].split("\t")[0].strip()), None
        elif l.startswith("+++ "):
            g = re.sub(r"^b/", "", l[4:].split("\t")[0].strip())
            f = g if f in (None, "/dev/null") else f
        elif m := re.match(r"@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@", l):
            n = int(m[1])
            if modo == "bloque":
                t[f].append((n, n + max(int(m[2] or 1), 1) - 1))
        elif n is not None:
            if l.startswith("-"):
                if modo == "linea":
                    t[f].append((n, n))
                n += 1
            elif l.startswith("+"):
                if modo == "linea":
                    t[f].append((n - 1, n))
            elif not l.startswith("\\"):
                n += 1
    return t


def cubre(pista, diff, modo="bloque", margen=3):
    t = toca(diff, modo)
    return all(any(x <= b + margen and y >= a - margen for x, y in t.get(f, [])) for f, a, b in rangos(pista))


def regla_cobertura(g, modo="bloque", quita=(), diff=None):
    diff = diff or (lambda v: (g.ruta / v / "patch.diff").read_text(encoding="utf-8", errors="replace"))
    q = Grupo({v: x for v, x in g.filas.items() if v not in quita})
    k = q.con(lambda v, x: x["dice"] and cubre(g.reg[v]["hint_text"], diff(v), modo))
    k.antes = q
    k.p = fisher(k.buenas, q.buenas - k.buenas, k.falsas, q.falsas - k.falsas)
    return k


# ------------------------------------------------------------------ v6: Sonnet y Opus, C0 y modo A
def v6():
    tgz, filas, reg, dif = V6 / "registros_v52_modoA.tgz", defaultdict(dict), defaultdict(dict), defaultdict(dict)
    with tarfile.open(tgz) as t:
        for m in t:
            if m.name in ("runs/modoA/results.csv", "runs/v52/results.csv"):
                for r in csv.DictReader(io.StringIO(t.extractfile(m).read().decode("utf-8-sig"))):
                    filas[r["group"]][r["vuln_id"]] = r
            elif q := re.match(r"runs/(?:modoA|v52)/(\w+)/([^/]+)/(llm_response\.json|patch\.diff)$", m.name):
                (reg if q[3].endswith("json") else dif)[q[1]][q[2]] = json.load(t.extractfile(m)) if q[3].endswith("json") else t.extractfile(m).read().decode("utf-8", "replace")
    out = {}
    for g in ("c0sonnet", "asonnet", "c0opus", "aopus"):
        costo = sum(usd(*c[:3]) for r in reg[g].values() for c in llamadas(r))
        ok = {v: r["status"] == "complete" for v, r in filas[g].items()}
        fin = Grupo({v: dict(ok=ok[v], dice=reg[g][v]["generator"]["claim"] == 1, conf=reg[g][v]["generator"]["confidence"], **{k: r[k] == "1" for k in "AFSV"}) for v, r in filas[g].items()}, costo)
        ini = Grupo({v: dict(ok=ok[v] and r["V_initial"] in ("0", "1"), dice=reg[g][v]["generator_initial"]["claim"] == 1, A=None, F=None, S=None, V=r["V_initial"] == "1") for v, r in filas[g].items()})
        fin.reg, fin.dif, fin.ini = reg[g], dif[g], ini
        fin.costo_de = lambda casos, g=g: sum(usd(*c[:3]) for v in casos for c in llamadas(reg[g][v]))
        fin.dos_llamadas = sum(any("cov" in k for k in r["stages"]) for r in reg[g].values())
        out[g] = fin
    return out


def pareada(a, b, quita=()):
    """Compara dos grupos en los casos completos de los dos: diferencia en puntos, IC y cuantos verifica solo cada uno."""
    com = [v for v in a.filas if v in b.filas and v not in quita]
    x = Counter((a.filas[v]["V"], b.filas[v]["V"]) for v in com)
    t = [x[k] for k in ((True, True), (True, False), (False, True), (False, False))]
    d, lo, hi = newcombe(*t)
    return NS(n=len(com), dif=d, lo=lo, hi=hi, solo_a=t[1], solo_b=t[2], ver_a=t[0] + t[1], ver_b=t[0] + t[2], comunes=com)


# ------------------------------------------------------------------ v7: ciclos con evidencia (modos B y C)
def lazo(ruta, patron, clave, ronda0=False):
    """ronda0: el parche congelado del modo A con el que empieza el ciclo, y la afirmacion del propio modelo."""
    reg, filas = del_tgz(V7 / ruta, patron), {}
    for v, r in reg.items():
        x = r["rounds"][0] if ronda0 else r["rounds"][r["final_round"]]
        filas[v] = dict(ok=r["final_status"] == "complete", A=x["A"] == 1, F=x["F"] == 1, S=x["S"] == 1, V=(x["V"] if ronda0 else r["final_V"]) == 1,
                        dice=(x.get("claim", x.get("self_claim")) if ronda0 else r[clave]) == 1)
    usos = [(x["input_tokens"], x["output_tokens"]) for r in reg.values() for x in r["rounds"] if x.get("input_tokens")]
    g = Grupo(filas)
    g.reg, g.llamadas, g.entra, g.sale = reg, len(usos), sum(u[0] for u in usos), sum(u[1] for u in usos)
    g.costo_ciclo = usd("claude-opus-5-5", g.entra, g.sale)
    return g


def ganancias(antes, despues):
    g = [v for v in despues.filas if despues.filas[v]["V"] and not antes.filas[v]["V"]]
    p = [v for v in despues.filas if antes.filas[v]["V"] and not despues.filas[v]["V"]]
    return NS(gana=g, pierde=p, n_gana=len(g), n_pierde=len(p), p=mcnemar(len(g), len(p)),
              p_far=fisher(antes.falsas, antes.buenas, despues.falsas, despues.buenas),
              no_aplicaba=sum(not antes.filas[v]["A"] for v in g), rompia=sum(bool(antes.filas[v]["A"] and not antes.filas[v]["F"]) for v in g))


def pruebas(ruta, patron):
    d = del_tgz(V7 / ruta, patron)
    return NS(d=d, casos=len(d), n=sum(x["n"] for x in d.values()), reproduce=sum(x["reproduces"] for x in d.values()), distingue=sum(x["discriminates"] for x in d.values()),
              casos_distingue=sum(x["discriminates"] > 0 for x in d.values()), sin_reproducir=[v for v, x in d.items() if x["reproduces"] == 0])
