"""Huellas del fix oficial (prereg/decisiones_memoria.txt). Paso 1 de 2: necesita git y red hacia GitHub.

Para cada caso baja el commit del fix y su padre (el codigo vulnerable) y anota:
  - los nombres que DEFINE el fix en .py que no son de prueba y que no existen en el repositorio vulnerable ni en la
    biblioteca estandar de Python;
  - las frases del fix (5 palabras seguidas en cadenas o comentarios) que no estan en el repositorio vulnerable;
  - los nombres nuevos que usan las pruebas del fix;
  - lo mismo, con la misma funcion, para el parche de cada modelo.
Reanudable: escribe un JSON por caso en <salida>/ y salta los que ya estan.

uso: python huellas_extraer.py <casos.csv> <salida> <carpeta_de_trabajo> [--ids ids.txt] [--segundos 160] modelo=plantilla ...
     la plantilla es la ruta del parche con {id}, p. ej.  fable=.../c0fable/{id}/patch.diff"""
import ast, csv, io, json, os, re, shutil, subprocess, sys, sysconfig, time, tokenize, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
WORD = re.compile(r"[a-z0-9']+")
TEST = re.compile(r"(^|/)(tests?|testing|testsuite)(/|\.py$)|(^|/)tests?_[^/]*$|_tests?\.py$|(^|/)conftest\.py$", re.I)
N = 5
sys.setrecursionlimit(20000)

def git(d, *a, check=True, inp=None):
    p = subprocess.run(["git", "-C", str(d), *a], capture_output=True, input=inp)
    if check and p.returncode: raise RuntimeError(p.stderr.decode(errors="replace")[-300:])
    return p.stdout

def stdlib_vocab(cache):
    if cache.exists(): return set(json.loads(cache.read_text()))
    v = set(dir(__builtins__) if not isinstance(__builtins__, dict) else __builtins__)
    for r, _, fs in os.walk(sysconfig.get_paths()["stdlib"]):
        if "site-packages" in r or "dist-packages" in r or "/test" in r: continue
        for f in fs:
            if f.endswith(".py"): v |= set(IDENT.findall((Path(r) / f).read_text(errors="replace")))
    cache.write_text(json.dumps(sorted(v))); return v

def compuesto(n):
    s = n.strip("_")
    return bool(re.search(r"[A-Za-z0-9]_[A-Za-z0-9]", s) or re.search(r"[a-z0-9][A-Z]", s))

def definidos(src, added):
    """{nombre: tipo} definidos en las lineas agregadas. Tipos: funcion, clase, parametro, atributo, global, local."""
    out = {}
    def put(n, t):
        orden = ["funcion", "clase", "parametro", "atributo", "global", "local"]
        if n not in out or orden.index(t) < orden.index(out[n]): out[n] = t
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError, RecursionError):
        for i, l in enumerate(src.splitlines(), 1):
            if i not in added: continue
            m = re.match(r"\s*(?:async\s+)?def\s+(\w+)\s*\((.*)", l)
            if m:
                put(m[1], "funcion")
                for p in re.findall(r"(?:^|,)\s*\*{0,2}([A-Za-z_]\w*)", m[2]): put(p, "parametro")
            m = re.match(r"\s*class\s+(\w+)", l)
            if m: put(m[1], "clase")
            for p in re.findall(r"\bself\.(\w+)\s*(?::[^=]+)?=(?!=)", l): put(p, "atributo")
            m = re.match(r"(\s*)([A-Za-z_]\w*)\s*(?::[^=]+)?=(?!=)", l)
            if m: put(m[2], "local" if m[1] else "global")
        return out, False
    def walk(node, fn):
        for ch in ast.iter_child_nodes(node):
            inside = fn
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if ch.lineno in added: put(ch.name, "funcion")
                a = ch.args
                for x in a.posonlyargs + a.args + a.kwonlyargs + [y for y in (a.vararg, a.kwarg) if y]:
                    if x.lineno in added: put(x.arg, "parametro")
                inside = True
            elif isinstance(ch, ast.ClassDef):
                if ch.lineno in added: put(ch.name, "clase")
                inside = False
            elif isinstance(ch, ast.Lambda): inside = True
            elif isinstance(ch, ast.Name) and isinstance(ch.ctx, ast.Store) and ch.lineno in added:
                put(ch.id, "local" if fn else "global")
            elif isinstance(ch, ast.Attribute) and isinstance(ch.ctx, ast.Store) and ch.end_lineno in added:
                put(ch.attr, "atributo")
            walk(ch, inside)
    walk(tree, False)
    return out, True

def frases(src, added):
    """5-gramas de palabras dentro de una misma cadena o bloque de comentarios, solo de lineas agregadas."""
    seg, last = [], None
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except (tokenize.TokenError, SyntaxError, IndentationError, ValueError):
        toks = None
    if toks is None:
        for i, l in enumerate(src.splitlines(), 1):
            if i in added:
                for m in re.findall(r"#(.*)$|\"([^\"]*)\"|'([^']*)'", l): seg.append(" ".join(m))
    else:
        for t in toks:
            if t.type == tokenize.COMMENT and t.start[0] in added:
                if last is not None and t.start[0] == last + 1: seg[-1] += " " + t.string.lstrip("#")
                else: seg.append(t.string.lstrip("#"))
                last = t.start[0]
            elif t.type == tokenize.STRING:
                ls = [l for k, l in enumerate(t.string.splitlines()) if t.start[0] + k in added]
                if ls: seg.append(re.sub(r"^[rbuRBUfF]{0,2}['\"]+|['\"]+$", "", " ".join(ls)))
    out = set()
    for s in seg:
        w = WORD.findall(s.lower())
        for i in range(len(w) - N + 1):
            g = w[i:i + N]
            if sum(len(x) > 2 and not x.isdigit() for x in g) >= 3: out.add(" ".join(g))
    return out

def agregadas(diff):
    """{archivo: set(lineas agregadas, numeradas en la version nueva)} de un diff -U0 de git."""
    out, f = {}, None
    for l in diff.splitlines():
        if l.startswith("+++ "): f = l[6:].strip() if l[4:6] == "b/" else None
        m = re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", l)
        if m and f:
            a, n = int(m[1]), int(m[2]) if m[2] is not None else 1
            out.setdefault(f, set()).update(range(a, a + n))
    return out

def analizar(files, texto, vocab_repo, blob, std):
    """files: {ruta: (texto nuevo, lineas agregadas)} -> nombres nuevos por tipo, identificadores nuevos, frases nuevas."""
    defs, usados, fr, ok = {}, set(), set(), True
    for p, (src, add) in files.items():
        d, parsed = definidos(src, add); ok &= parsed
        orden = ["funcion", "clase", "parametro", "atributo", "global", "local"]
        for n, t in d.items():
            if n not in defs or orden.index(t) < orden.index(defs[n]): defs[n] = t
        ls = src.splitlines()
        for i in add:
            if 0 < i <= len(ls): usados |= set(IDENT.findall(ls[i - 1]))
        fr |= frases(src, add)
    val = lambda n: len(n) >= 5 and not n.startswith("__") and not n.lower().startswith("test") and n not in vocab_repo and n not in std
    return dict(definidos={n: t for n, t in sorted(defs.items()) if val(n)}, compuestos=sorted(n for n in defs if val(n) and compuesto(n)),
                identificadores=sorted(n for n in usados if len(n) >= 5 and n not in vocab_repo),
                frases=sorted(g for g in fr if " " + g + " " not in blob), analizado_con_ast=ok)

def caso(vid, url, sha, work, std, modelos):
    d = work / "repo"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    git(d, "init", "-q"); git(d, "config", "core.autocrlf", "false")
    git(d, "fetch", "-q", "--depth", "2", url, sha)
    fix = git(d, "rev-parse", "FETCH_HEAD").decode().strip(); vul = git(d, "rev-parse", "FETCH_HEAD^1").decode().strip()
    git(d, "checkout", "-q", "-f", vul)
    vocab, partes = set(), []
    for r, ds, fs in os.walk(d):
        ds[:] = [x for x in ds if x != ".git"]
        for f in fs:
            p = Path(r) / f
            if p.is_symlink() or not p.is_file() or p.stat().st_size > 5_000_000: continue
            b = p.read_bytes()
            if b"\0" in b[:4000]: continue
            t = b.decode("utf-8", "replace"); vocab |= set(IDENT.findall(t)); partes.append(" ".join(WORD.findall(t.lower())))
    blob = " " + " \n ".join(partes) + " "
    ag = agregadas(git(d, "diff", "-U0", "--no-renames", "--no-color", vul, fix).decode("utf-8", "replace"))
    show = lambda p: git(d, "show", f"{fix}:{p}", check=False).decode("utf-8", "replace")
    todos = list(ag); src = [p for p in todos if not TEST.search(p)]; tst = [p for p in todos if TEST.search(p) and p.endswith(".py")]
    out = dict(id=vid, fix=fix, vulnerable=vul, archivos_fix=src, archivos_prueba=tst,
               fix_oficial=analizar({p: (show(p), ag[p]) for p in src if p.endswith(".py")}, None, vocab, blob, std))
    usa = set()
    for p in tst:
        ls = show(p).splitlines()
        for i in ag[p]:
            if 0 < i <= len(ls): usa |= set(IDENT.findall(ls[i - 1]))
    out["pruebas_usan"] = sorted(n for n in usa if n in out["fix_oficial"]["definidos"])
    out["modelos"] = {}
    for m, tpl in modelos.items():
        f = Path(tpl.format(id=vid))
        if not f.exists(): out["modelos"][m] = None; continue
        diff = f.read_bytes(); how = "sin_parche"; files = {}
        if diff.strip():
            how = "texto"
            for args in (["apply", "--whitespace=nowarn"], ["apply", "--whitespace=nowarn", "--recount", "-C1", "--ignore-whitespace"]):
                if subprocess.run(["git", "-C", str(d), *args, "-"], input=diff, capture_output=True).returncode == 0: how = "aplicado"; break
            if how == "aplicado":
                git(d, "add", "-A", "-N")
                a2 = agregadas(git(d, "diff", "-U0", "--no-renames", "--no-color").decode("utf-8", "replace"))
                for p, add in a2.items():
                    if p.endswith(".py") and not TEST.search(p) and (d / p).exists(): files[p] = ((d / p).read_text(errors="replace"), add)
            else:
                cur = None; buf = {}
                for l in diff.decode("utf-8", "replace").splitlines():
                    if l.startswith("+++ "): cur = l[4:].strip(); cur = cur[2:] if cur.startswith("b/") else cur
                    elif l.startswith("+") and cur: buf.setdefault(cur, []).append(l[1:])
                files = {p: ("\n".join(v), set(range(1, len(v) + 1))) for p, v in buf.items() if p.endswith(".py") and not TEST.search(p)}
            git(d, "reset", "-q", "--hard", vul); git(d, "clean", "-qfdx")
        out["modelos"][m] = dict(como=how, **analizar(files, None, vocab, blob, std))
    shutil.rmtree(d, ignore_errors=True)
    return out

def main():
    a = sys.argv[1:]; opt = {}
    for k in ("--ids", "--segundos"):
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    rows = list(csv.DictReader(open(a[0], encoding="utf-8-sig"))); out, work = Path(a[1]), Path(a[2])
    modelos = dict(x.split("=", 1) for x in a[3:])
    out.mkdir(parents=True, exist_ok=True); work.mkdir(parents=True, exist_ok=True)
    ids = {x.strip() for x in open(opt["--ids"]) if x.strip()} if "--ids" in opt else None
    std = stdlib_vocab(work / "stdlib.json"); t0 = time.time(); lim = float(opt.get("--segundos", 1e9)); err = []
    pend = [r for r in rows if (ids is None or r["vuln_id"] in ids) and not (out / f"{r['vuln_id']}.json").exists()]
    for r in pend:
        if time.time() - t0 > lim: break
        try:
            j = caso(r["vuln_id"], r["repo_url"], r["fix_commit"], work, std, modelos)
            tmp = out / f"{r['vuln_id']}.tmp"; tmp.write_text(json.dumps(j, indent=1, ensure_ascii=False)); tmp.rename(out / f"{r['vuln_id']}.json")
        except Exception as e: err.append((r["vuln_id"], repr(e)[:200]))
    print(f"hechos {len(list(out.glob('*.json')))}; quedaban {len(pend)}; errores {err}; python {sys.version.split()[0]}; {time.time()-t0:.0f} s")
if __name__ == "__main__": main()
