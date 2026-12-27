"""v27: compara la segunda lectura de los 31 parches con la primera. Escrito antes de la segunda lectura (prereg/decisiones_segunda_lectura.txt).

    python analisis_segunda_lectura.py            lee respuestas.json y escribe resultados_segunda_lectura.md
    python analisis_segunda_lectura.py --probar   lo comprueba con respuestas inventadas, sin tocar nada
"""
import json, random, re, sys
from collections import Counter, defaultdict
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SEMILLA, VECES = 20261228, 10_000
CATEGORIAS = ("sigue", "menos", "otro", "forma")
NOMBRE = {"sigue": "la falla sigue", "menos": "cierra menos", "otro": "otro cambio", "forma": "solo la forma", "otra": "ninguna de estas", "nose": "no lo sé"}
MD = {"forma": "forma", "otro cambio": "otro", "cierra menos": "menos", "incompleto": "sigue"}
# casos en que el paper dice la respuesta (el de pydash y los seis de picklescan) o que pide la prueba oficial (kedro y remarshal)
NOMBRADOS = {"CVE-2024-9701", "CVE-2023-47163", "CVE-2023-26145", "GHSA-4r9r-ch6f-vxmx", "GHSA-3vg9-h568-4w9m", "GHSA-3gf5-cxq9-w223", "CVE-2025-10157", "CVE-2025-1716", "CVE-2025-1944"}


def primera(parches):
    """La primera lectura, sacada de v23_juez_viejos/lectura_desacuerdos.md: la tabla de la seccion 2 (20 al azar) y los 11 de la seccion 4.
    Devuelve la categoria de cada parche y los que son de los 20 al azar."""
    texto = (AQUI.parent / "v23_juez_viejos/lectura_desacuerdos.md").read_text(encoding="utf-8")
    s2 = texto[texto.index("\n## 2."):texto.index("\n## 3.")]
    s4 = texto[texto.index("\n## 4."):texto.index("\n## Qué significa")]
    r = {}
    for l in s2.split("\n"):
        c = [x.strip(" *") for x in l.strip("| ").split("|")]
        if re.match(r"(CVE|GHSA)-", c[0]):
            q = [p["id"] for p in parches if p["caso"] == c[0] and p["id"].startswith(c[1])]
            assert len(q) == 1, l
            r[q[0]] = MD[c[-1]]
    azar = set(r)
    for v in re.findall(r"(?:CVE|GHSA)-[\w-]+", "\n".join(l.split("|")[1] for l in s4.split("\n") if l.startswith("| ") and re.search(r"(CVE|GHSA)-", l))):
        q = [p["id"] for p in parches if p["caso"] == v]
        assert len(q) == 1 and q[0] not in r, v
        r[q[0]] = "sigue"
    assert set(r) == {p["id"] for p in parches} and Counter(r.values()) == {"sigue": 12, "forma": 11, "menos": 6, "otro": 2}, Counter(r.values())
    assert len(azar) == 20
    return r, azar


def wilson(k, n, z=1.959964):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * (p * (1 - p) / n + z * z / (4 * n * n)) ** .5 / d
    return f"{k} ({100 * p:.0f} %, {100 * (c - h):.0f}-{100 * (c + h):.0f})"


def kappa(a, b):
    """Kappa de Cohen. Si los dos usan una sola categoria, no se puede calcular."""
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in ca) / n / n
    return None if pe == 1 else (po - pe) / (1 - pe)


def acuerdo(pares):
    """pares = [(caso, primera, segunda)]. Porcentaje de acuerdo y kappa, con intervalos que remuestrean casos enteros."""
    por = defaultdict(list)
    for v, a, b in pares:
        por[v].append((a, b))
    casos, rnd, po, ks = sorted(por), random.Random(SEMILLA), [], []
    for _ in range(VECES):
        m = [x for v in rnd.choices(casos, k=len(casos)) for x in por[v]]
        po.append(100 * sum(a == b for a, b in m) / len(m))
        k = kappa(*zip(*m))
        if k is not None:
            ks.append(k)
    def ic(x):
        x = sorted(x)
        return x[int(.025 * len(x))], x[min(len(x) - 1, int(.975 * len(x)))]
    a, b = zip(*[(x, y) for _, x, y in pares])
    n = sum(x == y for x, y in zip(a, b))
    return dict(n=len(a), igual=n, pct=100 * n / len(a), ic=ic(po), kappa=kappa(a, b), kic=ic(ks) if ks else None)


def abierta(c):
    return "sigue" if c == "sigue" else "nose" if c == "nose" else "cerrada"


def compara(parches, uno, dos, campo="respuesta", solo=lambda p, r: True):
    q = [(p, dos[p["id"]]) for p in parches if solo(p, dos[p["id"]])]
    if not q:
        return None
    return {n: acuerdo([(p["caso"], f(uno[p["id"]]), f(r[campo])) for p, r in q]) for n, f in (("principal", abierta), ("motivo", lambda c: c))}


def texto(x):
    k = "no se puede calcular" if x["kappa"] is None else f"{x['kappa']:.2f} ({x['kic'][0]:.2f} a {x['kic'][1]:.2f})"
    return f"{x['igual']} de {x['n']} | {x['pct']:.1f} % ({x['ic'][0]:.1f}-{x['ic'][1]:.1f}) | {k}"


def informe(parches, uno, dos, azar, explicados=()):
    L = ["# Segunda lectura de los 31 parches (v27)", "", "Generado por `analisis_segunda_lectura.py`. Intervalos del 95 % remuestreando casos.", "",
         "| Qué se compara | Iguales | Acuerdo | Kappa de Cohen |", "|---|---|---|---|"]
    filas = [("Los 31", "respuesta", lambda p, r: True), ("Sin los «no lo sé»", "respuesta", lambda p, r: r["respuesta"] != "nose"),
             ("Con la primera respuesta que dio", "primera", lambda p, r: True), ("Sin los 9 que comenta el paper", "respuesta", lambda p, r: p["caso"] not in NOMBRADOS),
             ("Solo los que marcó «seguro»", "respuesta", lambda p, r: r.get("duda") == "seguro")]
    if explicados:
        filas.append((f"Sin los {len(explicados)} que pidió explicar en el chat", "respuesta", lambda p, r: p["pos"] not in explicados))
    R = {}
    for t, campo, f in filas:
        R[t] = c = compara(parches, uno, dos, campo, f)
        if c:
            L += [f"| {t}: ¿sigue la falla? | {texto(c['principal'])} |", f"| {t}: el motivo (4 categorías) | {texto(c['motivo'])} |"]
    L += ["", "## Tabla cruzada", "", "| Primera lectura \\ segunda | " + " | ".join(NOMBRE.values()) + " |", "|---|" + "---|" * len(NOMBRE)]
    for a in CATEGORIAS:
        L.append(f"| {NOMBRE[a]} | " + " | ".join(str(sum(uno[p['id']] == a and dos[p['id']]["respuesta"] == b for p in parches)) for b in NOMBRE) + " |")
    L += ["", "## Las cifras del paper con cada lectura", "", "Entre paréntesis, el porcentaje y el intervalo de Wilson del 95 %.", "",
          "| Parches | Lectura | Pide algo que no es la falla (forma u otro cambio) | Cierra menos | La falla sigue | Ninguna de estas | No lo sé |", "|---|---|---|---|---|---|---|"]
    for g, ids in (("20 desacuerdos al azar", azar), ("11 de GPT-6.2 Sol con la falla activa", set(uno) - azar)):
        for t, de in (("primera", lambda i: uno[i]), ("segunda", lambda i: dos[i]["respuesta"])):
            n = Counter(de(i) for i in ids)
            L.append(f"| {g} | {t} | " + " | ".join(wilson(k, len(ids)) for k in (n["forma"] + n["otro"], n["menos"], n["sigue"], n["otra"], n["nose"])) + " |")
    L += ["", "## Donde no coinciden", "", "| Parche | Caso | Primera | Segunda | Seguridad | Su motivo |", "|---|---|---|---|---|---|"]
    for p in parches:
        r = dos[p["id"]]
        if r["respuesta"] != uno[p["id"]]:
            L.append(f"| {p['pos']} | {p['caso']} | {NOMBRE[uno[p['id']]]} | {NOMBRE[r['respuesta']]} | {r.get('duda') or '-'} | {(r.get('nota') or '-').replace('|', '/').replace(chr(10), ' ')} |")
    P = R["Los 31"]["principal"]["pct"]
    L += ["", "## Regla escrita antes", "", f"Acuerdo en la pregunta principal: {P:.1f} %. " + ("Es 80 % o más: el paper da el acuerdo y mantiene las cifras de la primera lectura." if P >= 80 else "Es menos de 80 %: el paper da las cifras de las dos lecturas y no solo la primera.")]
    return "\n".join(L) + "\n", R


def probar(parches, uno, azar):
    igual = {i: dict(respuesta=c, primera=c, duda="seguro", nota="x") for i, c in uno.items()}
    t, R = informe(parches, uno, igual, azar)
    assert t.count("| 13 (65 %, 43-82) | 6 (30 %, 15-52) | 1 (5 %, 1-24) | 0 (0 %, 0-16) | 0 (0 %, 0-16) |") == 2 and t.count("| 11 (100 %, 74-100) |") == 2
    assert R["Los 31"]["principal"]["kappa"] == 1 and R["Los 31"]["motivo"]["igual"] == 31
    ids = [p["id"] for p in parches]
    dos = {i: dict(igual[i]) for i in ids}
    cambiados = [i for i in ids if uno[i] == "forma"][:3] + [i for i in ids if uno[i] == "sigue"][:2]
    for i in cambiados[:3]: dos[i]["respuesta"] = "menos"
    for i in cambiados[3:]: dos[i]["respuesta"] = "nose"
    t, R = informe(parches, uno, dos, azar, {1, 2})
    assert R["Sin los 2 que pidió explicar en el chat"]["principal"]["n"] == 29
    assert R["Los 31"]["motivo"]["igual"] == 26 and R["Los 31"]["principal"]["igual"] == 29 and R["Sin los «no lo sé»"]["principal"]["igual"] == 29 == R["Sin los «no lo sé»"]["principal"]["n"]
    assert R["Sin los 9 que comenta el paper"]["principal"]["n"] == 22 and t.count("\n| ") > 20
    assert abs(kappa(list("aaaaabbbbb"), list("aaaabbbbba")) - .6) < 1e-9 and kappa(list("aa"), list("aa")) is None
    print(t); print("OK: el análisis funciona con respuestas inventadas")


if __name__ == "__main__":
    parches = json.loads((AQUI / "parches.json").read_text(encoding="utf-8")); uno, azar = primera(parches)
    if "--probar" in sys.argv:
        probar(parches, uno, azar)
    else:
        dos = {r["id"]: r for r in json.loads((AQUI / "respuestas.json").read_text(encoding="utf-8"))}
        falta = [p["pos"] for p in parches if not (dos.get(p["id"]) or {}).get("respuesta")]
        if falta:
            sys.exit(f"Faltan respuestas en los parches {falta}")
        x = AQUI / "explicados.txt"  # numeros de los parches que pidio explicar en el chat, uno por linea; puede no existir
        t, _ = informe(parches, uno, dos, azar, {int(l) for l in x.read_text().split()} if x.exists() else ())
        (AQUI / "resultados_segunda_lectura.md").write_text(t, encoding="utf-8", newline="\n"); print(t)
