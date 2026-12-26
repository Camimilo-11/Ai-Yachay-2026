"""Revision de las pruebas del juez de la v23 antes de medir. Lee juez95_pruebas.tgz (lo que deja run_juez95.sh pruebas) y no cambia ninguna prueba.

Comprueba que lo descargado es lo que se congelo, cuenta pruebas validas e invalidas por caso, senala lo que hay que leer (pruebas y avisos) y da el
sha256 que se usa en  run_juez95.sh medir. Si algo no cuadra se detiene y no da el sha256.
uso:  python revisar_pruebas.py [--tgz juez95_pruebas.tgz]          copia las pruebas a pruebas/ y escribe revision_pruebas.md
      python revisar_pruebas.py --solo-leer                         lo mismo sin escribir nada
      python revisar_pruebas.py --ver CVE-2025-62727                todo lo de un caso: aviso, arreglo oficial, pruebas y que paso con cada una"""
import ast, hashlib, json, re, sys, tarfile
from collections import Counter
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent
TGZ = Path(sys.argv[sys.argv.index("--tgz")+1]) if "--tgz" in sys.argv else H/"juez95_pruebas.tgz"
TEXTOS, UTIL = "748017213af9b424de9d85846d6d2f9deb92779c3f13dc2594b1cf0cf648062f", "7c186ceaaf9fcf846528c1e8afdb4f31cea2ae2a644104fff27dbe9e8bd9dc62"
MODELO, MIN_ATAQUE = "claude-opus-5-6", 4
DECIDIDOS = {"CVE-2023-29483": "decidido en la adenda 1: el aviso nombra a dnspython entre los paquetes afectados"}
sha = lambda b: hashlib.sha256(b).hexdigest()
repo = lambda u: re.sub(r"\.git$|/$", "", (u or "").lower()).split("github.com/")[-1]


def abrir(ruta, filtro=lambda n: True):
    with tarfile.open(ruta) as t: return {n: t.extractfile(m).read() for m in t if m.isfile() and filtro(n := re.sub(r"^\./", "", m.name))}


def codigo(md):
    """El mismo bloque que toma el juez: el mas largo de la respuesta."""
    b = re.findall(r"```python\s*\n(.*?)```", md, flags=re.S); return max(b, key=len) if b else ""


def aviso(b):
    d = json.loads(b); return (d[0] if d else {}) if isinstance(d, list) else d


# ------------------------------------------------------------------ que se congelo es que llego
def comprobar(P, ids):
    mal = []
    if "pruebas/congelado.json" not in P: return ["no trae pruebas/congelado.json"], {}
    C = json.loads(P["pruebas/congelado.json"]); casos = C["casos"]
    if set(casos) != set(ids): mal.append(f"no son los {len(ids)} casos: sobran {sorted(set(casos)-set(ids))} y faltan {sorted(set(ids)-set(casos))}")
    if not (sha(P.get("pruebas/juez_util.py", b"")) == C["util_sha256"] == UTIL): mal.append("juez_util.py no es el fijado")
    sobran = {n for n in P if n.startswith("pruebas/")} - {"pruebas/congelado.json", "pruebas/juez_util.py"} - {f"pruebas/{v}.py" for v, c in casos.items() if c["sha256"]}
    if sobran: mal.append(f"archivos de mas en pruebas/: {sorted(sobran)}")
    for v, c in casos.items():
        if not c["sha256"]: continue
        j = json.loads(P.get(f"casos/{v}/juez.json", b"{}")); k = j.get("elegido"); val = json.loads(P.get(f"casos/{v}/validacion_intento{k}.json", b"{}"))
        if sha(P.get(f"pruebas/{v}.py", b"")) != c["sha256"]: mal.append(f"{v}: la prueba no es la congelada")
        elif (j.get("prueba_sha256"), j.get("ataque"), j.get("uso")) != (c["sha256"], c["ataque"], c["uso"]): mal.append(f"{v}: el registro del caso no coincide con lo congelado")
        elif sha(codigo(P.get(f"casos/{v}/intento{k}.md", b"").decode("utf-8", "replace")).encode()) != c["sha256"]: mal.append(f"{v}: la prueba no es la que escribio el modelo")
        elif j["textos_sha256"] != TEXTOS: mal.append(f"{v}: se uso otro texto de instrucciones")
        elif not set(c["ataque"]) <= set(val.get("ataque", [])) or not set(c["uso"]) <= set(val.get("uso", [])): mal.append(f"{v}: cuenta una prueba que no paso la comprobacion")
        elif c["medible"] != bool(c["ataque"]): mal.append(f"{v}: mal marcado como medible")
    return mal, casos


# ------------------------------------------------------------------ por que no vale una prueba
def motivo(f, arboles):
    if f["forma"]: return "pide la forma del arreglo"
    v = f["vulnerable"]
    if v is None: return "no se ejecuto"
    if f["tipo"] == "ataque" and v == "passed": return "no reproduce el ataque"
    if v != ("failed" if f["tipo"] == "ataque" else "passed"): return "da error en el codigo vulnerable" if f["tipo"] == "ataque" else "el uso normal ya fallaba"
    if f["oficial"] != "passed": return "la rechaza el arreglo oficial"
    return "la rechaza el arreglo disfrazado" if "disfraz" in arboles and f["disfraz"] != "passed" else "dejo de valer al repetirla"


# ------------------------------------------------------------------ que hay que leer en una prueba valida
def senales(src, dis, con_disfraz):
    """Pistas, no veredictos. Miran el archivo entero, porque las pruebas usan funciones de ayuda."""
    a, out = ast.parse(src), []; ult = lambda n: n.attr if isinstance(n, ast.Attribute) else n.id if isinstance(n, ast.Name) else ""
    segundo = lambda n: isinstance(n, ast.Subscript) and isinstance(n.value, (ast.Name, ast.Call)) and isinstance(n.slice, ast.Constant) and n.slice.value == 1
    ids = {ult(n) for n in ast.walk(a)} | {n.arg for n in ast.walk(a) if isinstance(n, ast.keyword)} | {x.name for n in ast.walk(a) if isinstance(n, (ast.Import, ast.ImportFrom)) for x in n.names}
    txt = [n.value for n in ast.walk(a) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    # lo que el disfraz no puede detectar: nombres que no se cambiaron, o todo si el caso no tuvo disfraz
    for q in sorted(set(dis.get("nombres_ajenos", []) + dis.get("nombres_importados", []) + ([] if con_disfraz else dis.get("nombres", [])))):
        if q in ids or any(re.search(rf"\b{re.escape(q)}\b", t) for t in txt): out.append(f"usa el nombre {q}, que agrega el arreglo oficial")
    if not con_disfraz: out += [f"usa el mensaje \"{m[:40]}\" del arreglo oficial" for m in dis.get("mensajes", []) if len(m) > 8 and any(m.strip() in t for t in txt)]
    for n in ast.walk(a):
        if not isinstance(n, ast.Call): continue
        f = ult(n.func)
        if f == "isinstance" and len(n.args) == 2 and segundo(n.args[0]) and re.search(r"Error|Exception|Warning|Exit", ast.unparse(n.args[1])):
            out.append(f"mira la clase de la excepcion: {ast.unparse(n)[:70]}")
        elif f == "type" and n.args and segundo(n.args[0]): out.append(f"mira la clase de la excepcion: {ast.unparse(n)[:70]}")
        elif f in ("str", "repr") and n.args and segundo(n.args[0]): out.append(f"mira un texto que puede ser el de la excepcion: {ast.unparse(n)[:70]}")
        elif f in ("getsource", "getsourcelines", "signature", "getfullargspec"): out.append(f"mira el codigo o la firma en vez del comportamiento: {f}")
        elif f in ("finishes", "peak_mb") and (len(n.args) > 1 or n.keywords): out.append(f"cambia el limite comun: {ast.unparse(n)[:70]}")
        elif f in ("urlopen", "create_connection", "getaddrinfo"): out.append(f"puede usar la red: {f}")
        elif f in ("run", "Popen", "check_output", "check_call", "system") and re.match(r"(subprocess|os)\.", ast.unparse(n.func)): out.append(f"lanza otro programa: {ast.unparse(n.func)}")
        elif f == "sleep": out.append("espera un tiempo fijo")
    if any(isinstance(n, ast.Compare) and re.search(r"perf_counter|monotonic|time\.time|elapsed", ast.unparse(n)) for n in ast.walk(a)): out.append("mide el tiempo por su cuenta")
    if any(re.search(r"\.py$", t) for t in txt) and re.search(r"read_text|open\(", src): out.append("puede leer el codigo fuente")
    return sorted(set(out))


def oficial(v):
    """El arreglo oficial, de los registros que ya estan en el repositorio."""
    for z, n in (("v22_disfraz95/disfraz95.tgz", f"logs/{v}/oficial.diff"), ("v10_modo_c_v2_v3/modoC2.tgz", f"modoC2_pocs65/{v}/logs/reference.diff"), ("v5_1_context_cwe/registros_v51.tgz", f"_reference/reference/{v}/patch.diff")):
        if (E/z).exists():
            for b in abrir(E/z, lambda q: q.endswith(n)).values(): return b.decode("utf-8", "replace")
    return "(no esta en los registros)"


def ver(v, P, casos):
    d = aviso(P[f"adv/{v}.json"]); c = casos[v]; j = json.loads(P.get(f"casos/{v}/juez.json", b"{}")); k = j.get("elegido")
    print(f"===== {v}: {d.get('summary')}\n\n--- AVISO ({repo(d.get('source_code_location'))})\n{d.get('description')}\n\n--- ARREGLO OFICIAL\n{oficial(v)}\n--- PRUEBAS (intento {k} de {j.get('intentos')})")
    val = json.loads(P.get(f"casos/{v}/validacion_intento{k}.json", b'{"pruebas": {}, "arboles": []}'))
    for t, f in val["pruebas"].items():
        vale = t in c["ataque"] + c["uso"]; print(f"{'VALE   ' if vale else 'NO VALE'} {t}" + ("" if vale or not f["tipo"] else f": {motivo(f, val['arboles'])}"))
        for q, m in f["motivos"].items(): print(f"          {q}: {' '.join(m.split())[:220]}")
    print("\n" + P.get(f"pruebas/{v}.py", b"(sin pruebas)").decode())


# ------------------------------------------------------------------ informe
def main():
    ent = abrir(H/"juez95_entrada.tgz", lambda n: not n.startswith("scripts/") and "/parches" not in n); I = "runs/juez95/entrada/"
    ids = ent[I+"ids.txt"].decode().split(); repos = dict(l.split("\t") for l in ent[I+"repos.tsv"].decode().splitlines())
    if not TGZ.exists(): sys.exit(f"[!] no encuentro {TGZ}")
    P = abrir(TGZ); mal, casos = comprobar(P, ids)
    if mal: print("\n".join(f"[!] {m}" for m in mal)); sys.exit("[!] NO SIRVE PARA MEDIR: lo descargado no es lo que se congelo")
    if "--ver" in sys.argv: return ver(sys.argv[sys.argv.index("--ver")+1], P, casos)
    dis = {Path(n).stem: json.loads(b) for n, b in abrir(E/"v22_disfraz95/disfraz95.tgz", lambda n: re.search(r"/disfraz/[^/]+\.json$", n)).items()}
    leer, filas, por, tot, escritas = {}, [], Counter(), Counter(), 0
    nota = lambda v, orden, t: leer.setdefault(v, []).append((orden, t))
    for v in ids:
        c = casos[v]; j = json.loads(P.get(f"casos/{v}/juez.json", b"{}")); k = j.get("elegido"); val = json.loads(P.get(f"casos/{v}/validacion_intento{k}.json", b'{"pruebas": {}, "arboles": []}'))
        q = {t: f for t, f in val["pruebas"].items() if f["tipo"]}; no = {t: motivo(f, val["arboles"]) for t, f in q.items() if t not in c["ataque"] + c["uso"]}; por.update(no.values())
        n = {t: sum(f["tipo"] == t for f in q.values()) for t in ("ataque", "uso")}; escritas += len(q)
        tot.update(ataque=len(c["ataque"]), uso=len(c["uso"]), medibles=c["medible"], llamadas=j.get("intentos", 0))
        filas.append(f"| {v} | {'si' if c['medible'] else '**no**'} | {len(c['ataque'])} de {n['ataque']} | {len(c['uso'])} de {n['uso']} | {j.get('intentos', '-')} | "
                     f"{'si' if j.get('disfraz') else 'no'} | " + ("; ".join(f"{t}: {m}" for t, m in no.items()) or "-") + " |")
        if not c["medible"]:
            dijo = " ".join(P.get(f"casos/{v}/intento{k}.md", b"").decode("utf-8", "replace").split())[:120]
            nota(v, 0, "no se puede medir: " + (c.get("motivo") or f"ninguna prueba de ataque valida. Lo ultimo que contesto: \"{dijo}\""))
        elif len(c["ataque"]) < MIN_ATAQUE: nota(v, 2, f"pocas pruebas de ataque validas: {len(c['ataque'])}")
        if c["medible"] and not c["uso"]: nota(v, 2, "sin prueba de uso normal")
        if j and j["respondio"] != [MODELO]: nota(v, 1, "respondio tambien otro modelo: " + ", ".join(j["respondio"]))
        if x := [t for t, m in no.items() if m == "dejo de valer al repetirla"]: nota(v, 3, "inestable al repetirla: " + ", ".join(x))
        if c["medible"]:
            for s in senales(P[f"pruebas/{v}.py"].decode("utf-8"), dis.get(v, {}), bool(j.get("disfraz"))): nota(v, 1 if re.search("nombre|mensaje|clase|texto|firma|fuente|limite", s) else 3, s)
    nuevos, av = [v for v in ids if I+f"adv/{v}.json" not in ent], []
    for v in ids:
        b = P.get(f"adv/{v}.json")
        if b is None: nota(v, 0, "falta su aviso"); continue
        if v not in nuevos:
            if b != ent[I+f"adv/{v}.json"]: nota(v, 0, "el aviso no es el que se subio")
            continue
        d = aviso(b); de = d.get("source_code_location")
        pr = [t for t, si in ((f"es de otro caso ({d.get('cve_id')}, {d.get('ghsa_id')})", v not in (d.get("cve_id"), d.get("ghsa_id"))), ("esta retirado", d.get("withdrawn_at")),
                              ("casi no trae texto", len(d.get("description") or "") < 200), (f"es de {repo(de)} y el caso de {repo(repos[v])}", de and repo(de) != repo(repos[v]))) if si]
        for t in pr: nota(v, 1, "aviso: " + t + (f" ({DECIDIDOS[v]})" if v in DECIDIDOS and "el caso de" in t else ""))
        pq = sorted({(x.get("package") or {}).get("name") or "" for x in d.get("vulnerabilities") or []} - {""})
        av.append(f"| {v} | {d.get('ghsa_id')} | {(d.get('summary') or '').replace('|', '/')[:110]} | {', '.join(pq) or '-'} | {len(d.get('description') or '')} | {'; '.join(pr) or '-'} |")
    s = sha(P["pruebas/congelado.json"]); C = json.loads(P["pruebas/congelado.json"]); orden = sorted(leer, key=lambda v: (min(o for o, t in leer[v]), v)); L = []; di = L.append
    di("# Revision de las pruebas del juez de la v23, antes de medir\n\nLa escribe `revisar_pruebas.py`. Ninguna prueba se edita ni se quita a mano: la lectura busca errores del programa.\n")
    di(f"- **Congelado correcto.** {len(casos)} casos, congelados el {C['congelado']}. sha256 de `congelado.json`: `{s}`")
    di(f"- **Casos medibles: {tot['medibles']} de {len(casos)}.** Pruebas validas: {tot['ataque']} de ataque y {tot['uso']} de uso normal, de {escritas} escritas en el intento elegido. Peticiones al modelo: {tot['llamadas']}.")
    di("- Pruebas que no valen: " + (", ".join(f"{n} {m}" for m, n in por.most_common()) or "ninguna") + ".")
    di(f"\n## Que hay que leer ({len(orden)} casos)\n\nEn este orden. Son pistas para leer, no veredictos. Para ver un caso entero: `python revisar_pruebas.py --ver CASO`.\n")
    L += [f"- **{v}**: " + "; ".join(t for o, t in sorted(leer[v], key=lambda x: x[0])) for v in orden] or ["- Nada."]
    di(f"\n## Los {len(nuevos)} avisos que bajo la instancia\n\n| Caso | Aviso | Titulo | Paquetes que nombra | Letras | Revisar |\n|---|---|---|---|---|---|"); L += av
    di("\n## Pruebas por caso\n\n| Caso | Se mide | Ataque | Uso | Intentos | Con disfraz | Que paso con las que no valen |\n|---|---|---|---|---|---|---|"); L += filas; t = "\n".join(L) + "\n"
    if "--solo-leer" not in sys.argv:
        (H/"pruebas").mkdir(exist_ok=True)
        for n, b in P.items():
            if n.startswith("pruebas/"): (H/n).write_bytes(b)
        (H/"revision_pruebas.md").write_text(t, encoding="utf-8", newline="\n")
    print(t.split("\n## Los ")[0] + f"\n\nPara medir, cuando las pruebas esten en GitHub:\n    bash scripts/run_juez95.sh medir {s}")


if __name__ == "__main__":
    main()
