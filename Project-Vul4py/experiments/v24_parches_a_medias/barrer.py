"""Que parches aplico el arnes solo en parte (prereg/decisiones_parches_a_medias.txt).

El evaluador de Vul4Py, y el nuestro que lo copia, prueba `git apply`, despues `patch -f`, y se queda con el codigo de salida. Si el modelo
conto mal las lineas de un bloque, cualquiera de los dos puede dejar fuera el resto del archivo y salir con 0. Aqui se repite esa receta
sobre los archivos vulnerables reales, que estan en los context.md guardados, y se compara con el mismo parche con las cuentas corregidas,
sin tocar una sola linea de su contenido. Si los archivos no quedan iguales, el parche se aplico a medias.

uso:  python barrer.py      escribe barrido.csv (todos los parches guardados), lista.json (los entregados, que hay que medir enteros) y medias_entrada.tgz
Necesita git y patch. No ejecuta codigo de los proyectos. Tarda 1 minuto."""
import collections, concurrent.futures as cf, csv, gzip, hashlib, io, json, re, subprocess, tarfile, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent
CASO = re.compile(r"(CVE-\d{4}-\d+|GHSA-[0-9a-z]{4}-[0-9a-z]{4}-[0-9a-z]{4})"); CAB = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
V52 = "v6_newer_models_modeA/registros_v52_modoA.tgz:runs"
# configuracion: donde esta el parche que entrego en cada caso. En los lazos se mira ademas que sea el de la ultima ronda (record.json)
ENTREGADOS = {"c0g_principal": "v3_main/final/c0g", "haiku": "v5_rag/main/c0m", "haiku_rag": "v5_rag/main/c0mr", "haiku_2": "v5_1_context_cwe/registros_v51.tgz:v51/c0m51",
              "haiku_rag_2": "v5_1_context_cwe/registros_v51.tgz:v51/c0mr51", "sonnet55_c0": f"{V52}/v52/c0sonnet", "opus55_c0": f"{V52}/v52/c0opus", "sonnet55_modoA": f"{V52}/modoA/asonnet",
              "opus55_modoA": f"{V52}/modoA/aopus", "fable_c0": "v13_fable/v53_fable_completo.tgz:runs/v53/c0fable"}
LAZOS = {"modoB_65": ("v8_modo_b65_diagnostico/modoB65.tgz", "bopus65"), "modoB_principal": ("v7_evidence_loops/registros_modoB.tgz", "bopus"), "modoC_principal": ("v7_evidence_loops/registros_modoC.tgz", "copus"),
         "modoC_no_usados": ("v7_evidence_loops/registros_modoC65.tgz", "copus"), "modoC2_65": ("v10_modo_c_v2_v3/modoC2.tgz", "copus2"), "modoCt_33": ("v7_evidence_loops/registros_modoCt.tgz", "copus"),
         "modoCg_33": ("v7_evidence_loops/registros_modoCg_local.tgz", "copus"), "modoB_fable": ("v13_fable/modoB_fable14.tgz", "bfable14")}


# ------------------------------------------------------------------ lo guardado
def archivos(filtro):
    """(ruta, contenido) de todo lo guardado antes de este experimento, suelto o dentro de un .tgz, cuyo nombre pasa el filtro."""
    for p in sorted(E.rglob("*")):
        if p.is_file() and filtro(p.name) and H not in p.parents: yield p.relative_to(E).as_posix(), p.read_bytes()
    for z in sorted(p for p in E.rglob("*.tgz") if H not in p.parents):
        with tarfile.open(z) as t:
            for m in t:
                if m.isfile() and filtro(m.name.rsplit("/", 1)[-1]): yield f"{z.relative_to(E).as_posix()}:{m.name}", t.extractfile(m).read()


def leer():
    fuentes, parches, donde, dicho, rondas = collections.defaultdict(dict), {}, collections.defaultdict(list), {}, {}
    for n, b in archivos(lambda x: x.endswith(".diff") or x in ("context.md", "eval.json", "record.json")):
        c = CASO.search(n)
        if not c: continue
        if n.endswith("context.md"):
            for f, t in re.findall(r"(?ms)^--- FILE: (.+?) ---\n(.*?)^--- END FILE: \1 ---", b.decode("utf-8", "replace")):
                if fuentes[c[1]].setdefault(f, t) != t: raise SystemExit(f"[!] dos versiones distintas de {f} en {c[1]}")
        elif n.endswith("eval.json"): dicho[n[:-len("eval.json")]] = json.loads(b)
        elif n.endswith("record.json"): rondas[n] = json.loads(b)
        elif b.strip(): h = hashlib.sha256(b).hexdigest(); parches[h] = (c[1], b); donde[h].append(n)
    return fuentes, parches, donde, dicho, rondas


# ------------------------------------------------------------------ el parche
def bloques(d):
    """[(viejo, nuevo, [(cabecera, lineas)])], leyendo cada bloque hasta la cabecera siguiente, sin fiarse de sus cuentas."""
    L, out, i = d.split("\n"), [], 0; nuevo = lambda i: L[i].startswith("--- ") and i+1 < len(L) and L[i+1].startswith("+++ ")
    while i < len(L):
        if nuevo(i): out.append((*(x[4:].split("\t")[0].strip() for x in L[i:i+2]), [])); i += 2
        elif L[i].startswith("@@") and out:
            j = i+1
            while j < len(L) and not L[j].startswith(("@@", "diff --git ")) and not nuevo(j): j += 1
            b = L[i+1:j]
            while b and b[-1] == "": b.pop()
            out[-1][2].append((L[i], b)); i = j
        else: i += 1
    return out


cuentas = lambda b: (sum(not x.startswith(("+", "\\")) for x in b), sum(not x.startswith(("-", "\\")) for x in b))


def corregir(d):
    """El mismo parche con las cuentas de cada bloque recalculadas, y cuantos bloques las traian mal."""
    out, mal = [], 0
    for v, n, H_ in bloques(d):
        out += [f"--- {v}", f"+++ {n}"]; corre = 0
        for h, b in H_:
            m, (o, w) = CAB.match(h), cuentas(b); mal += not m or (int(m[2] or 1), int(m[4] or 1)) != (o, w); a = int(m[1]) if m else 1
            out += [f"@@ -{a},{o} +{max(a+corre, 0)},{w} @@", *(x or " " for x in b)]; corre += w-o
    return "\n".join(out) + "\n", mal


def aplicar(carpeta, parche):
    """La receta de eval_harness._apply, en el mismo orden. Devuelve con que orden entro, o None."""
    for nom, orden in (("git", ["git", "apply"]), ("patch", None), ("git sin espacios", ["git", "apply", "--ignore-whitespace"])):
        for s in (1, 0, 2, 3):
            q = [*orden, f"-p{s}", str(parche)] if orden else ["patch", f"-p{s}", "-i", str(parche), "--no-backup-if-mismatch", "-f"]
            if subprocess.run(q, cwd=carpeta, capture_output=True).returncode == 0: return nom


def montar(w, fuentes, d):
    """Los archivos reales del caso. Los que el contexto no trae se fabrican con las lineas viejas del propio parche."""
    ruta = lambda p: re.sub(r"^[ab]/", "", p); por = collections.defaultdict(list)
    for f, t in fuentes.items(): (w/f).parent.mkdir(parents=True, exist_ok=True); (w/f).write_text(t)
    for v, n, H_ in bloques(d):
        if v != "/dev/null": por[ruta(v)] += H_
    for f, H_ in por.items():
        if (w/f).is_file(): continue
        L = [f"relleno {i} {f}" for i in range(30)]
        for k, (h, b) in enumerate(H_): L += [x[1:] for x in b if not x.startswith(("+", "\\"))] + [f"relleno {k} {i} {f}" for i in range(30)]
        (w/f).parent.mkdir(parents=True, exist_ok=True); (w/f).write_text("\n".join(L) + "\n")


def probar(tarea):
    h, caso, b, fuentes = tarea; d = b.decode("utf-8", "replace")
    if "@@" not in d: return h, dict(resultado="sin bloques", con="", mal=0)
    bien, mal = corregir(d); r = []
    with tempfile.TemporaryDirectory() as t:
        for k, x in (("a", b), ("b", bien.encode())):
            w = Path(t)/k; w.mkdir(); subprocess.run(["git", "init", "-q", "."], cwd=w); montar(w, fuentes, d); p = Path(t)/f"{k}.diff"; p.write_bytes(x)
            r.append((aplicar(w, p), {q.relative_to(w).as_posix(): q.read_bytes() for q in w.rglob("*") if q.is_file() and q.relative_to(w).parts[0] != ".git" and q.suffix not in (".rej", ".orig")}))
    (con, x), (con2, y) = r
    return h, dict(resultado="no aplica" if not con else "a medias" if not con2 or x != y else "entero", con=con or "", mal=mal)


# ------------------------------------------------------------------
def paquete(cosas):
    """medias_entrada.tgz: los parches, la lista y los cuatro scripts que hacen falta en la instancia. Siempre sale igual, byte por byte."""
    cosas = {**cosas, "runs/medias/entrada/lista.json": (H/"lista.json").read_bytes(), **{f"scripts/{f}": (H.parents[1]/"code/scripts"/f).read_bytes() for f in ("aplicar_entero.py", "patch_fix.py", "reeval_normalizado.py", "run_medias.sh")}}
    with open(H/"medias_entrada.tgz", "wb") as g, gzip.GzipFile("", "wb", fileobj=g, mtime=0) as z, tarfile.open(fileobj=z, mode="w") as t:
        for n, b in sorted(cosas.items()): m = tarfile.TarInfo(n); m.size, m.mode = len(b), 0o644; t.addfile(m, io.BytesIO(b))


def main():
    fuentes, parches, donde, dicho, rondas = leer()
    # escrito por un modelo: ni el arreglo oficial, ni lo que ya paso por el reparador de formato (v11 y las rondas "r0n"), ni el agente, cuyo diff lo hace git
    modelo = lambda n: bool(re.search(r"/(patch|patch_initial|cand\w+)\.diff$", n)) and not re.search(r"_reference/|/reeval|_r0n/|runs/agente", n)
    with cf.ProcessPoolExecutor() as ex: R = dict(ex.map(probar, [(h, c, b, fuentes[c]) for h, (c, b) in sorted(parches.items())], chunksize=20))
    # 1) lo que aqui sale contra el apply_ok que registro cada corrida
    igual, otros = 0, collections.Counter()
    for h, l in donde.items():
        for n in l:
            e = dicho.get(n[:-len("patch.diff")]) if n.endswith("/patch.diff") else None
            if not isinstance(e, dict) or "apply_ok" not in e or "environment check failed" in (e.get("notes") or ""): continue
            if bool(e["apply_ok"]) == (R[h]["resultado"] in ("entero", "a medias")): igual += 1
            else: otros[parches[h][0], "arreglo oficial" if "_reference/" in n else "parche"] += 1
    print(f"aplica o no, contra {igual + sum(otros.values())} resultados registrados: coinciden {igual}; no coinciden {dict(otros)}")
    # 2) cuantos
    de_modelo = {h for h in R if any(map(modelo, donde[h]))}; c = collections.Counter(R[h]["resultado"] for h in de_modelo)
    print(f"parches distintos guardados: {len(R)}, {sum(x['resultado'] == 'a medias' for x in R.values())} a medias; escritos por un modelo: {len(de_modelo)} en {len({parches[h][0] for h in de_modelo})} casos: {dict(c)}")
    with open(H/"barrido.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["caso", "sha256", "resultado", "con", "bloques_mal_contados", "de_modelo", "donde"])
        for h, (caso, _) in sorted(parches.items(), key=lambda x: (x[1][0], x[0])): r = R[h]; w.writerow([caso, h, r["resultado"], r["con"], r["mal"], int(h in de_modelo), " | ".join(donde[h])])
    # 3) los entregados
    medias, ent = {h for h in de_modelo if R[h]["resultado"] == "a medias"}, collections.defaultdict(list)
    for s, base in ENTREGADOS.items():
        for h in medias:
            if f"{base}/{parches[h][0]}/patch.diff" in donde[h]: ent[h].append(s)
    inicial = {s: {parches[h][0]: h for h in medias if f"{ENTREGADOS[s]}/{parches[h][0]}/patch.diff" in donde[h]} for s in ("opus55_modoA", "fable_c0")}
    for s, (z, ag) in LAZOS.items():        # si el lazo no corrigio nada, entrego el parche con el que empezo
        for n, r in rondas.items():
            if not n.startswith(z+":") or n.split("/")[-3] != ag or not r.get("rounds"): continue
            u = r["rounds"][-1]; h = u.get("patch_sha256") if u["round"] else inicial["fable_c0" if "fable" in s else "opus55_modoA"].get(r["vuln_id"])
            if h in medias: ent[h].append(s)
    viejo = json.loads((E/"v23_juez_viejos/parches95.json").read_text(encoding="utf-8")); en23 = {p["sha256"] for p in viejo["parches"]}
    for h in ent: ent[h] += [s for s, q in viejo["sistemas"].items() if (q.get(parches[h][0]) or {}).get("sha") == h and s not in ent[h]]     # y quien mas lo entrego segun la v23
    lista = [dict(k=f"p{i:02}", caso=parches[h][0], sha256=h, sistemas=ent[h], v23=h in en23) for i, h in enumerate(sorted(ent, key=lambda h: (parches[h][0], h)), 1)]
    # correcciones del Modo C que solo estan en la instancia: aqui no se pueden mirar, alla se confirman igual que las demas
    solo = [dict(k=f"i{i:02}", caso=p["caso"], sha256=p["sha256"], instancia=p["instancia"], sistemas=[s for s, q in viejo["sistemas"].items() if (q.get(p["caso"]) or {}).get("sha") == p["sha256"]], v23=True)
            for i, p in enumerate((p for p in viejo["parches"] if "instancia" in p), 1)]
    (H/"lista.json").write_text(json.dumps(lista + solo, indent=1) + "\n", encoding="utf-8"); paquete({f"runs/medias/entrada/parches/{p['k']}_{p['caso']}.diff": parches[p["sha256"]][1] for p in lista})
    print(f"a medias: {len(medias)}; entregados en alguna configuracion: {len(lista)} en {len({p['caso'] for p in lista})} casos; de ellos en la v23: {sum(p['v23'] for p in lista)}. Ademas {len(solo)} que solo estan en la instancia")
    for s in dict.fromkeys([*ENTREGADOS, *LAZOS, *viejo["sistemas"]]): q = [p["caso"] for p in lista if s in p["sistemas"]]; print(f"  {s:15} {len(q)}  {', '.join(q)}") if q else None


if __name__ == "__main__": main()
