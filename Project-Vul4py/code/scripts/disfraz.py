#!/usr/bin/env python3
"""disfraz.py -- el arreglo oficial con otra forma (prereg/decisiones_juez.txt, parte 1). No usa modelos.

Toma el arreglo oficial de un caso y lo reescribe sin cambiar lo que hace: los nombres que el arreglo invento reciben otro
nombre y los mensajes de error y de log que agrego pasan a mayusculas. Si el juez oficial rechaza ese arreglo, esta exigiendo
una forma que nadie le dijo al modelo. Modos:
  control    los mismos archivos pasados por ast.unparse, sin tocar nombres ni mensajes (comprueba que reescribir no rompe)
  nombres    solo los nombres nuevos      mensajes   solo los mensajes nuevos      ambos      las dos cosas
Nombre nuevo: funcion, clase, metodo, parametro, constante de modulo o de clase, o atributo de self que define el arreglo y que no
aparece en ningun archivo del repositorio vulnerable. No se renombra lo que puede pertenecer a otra biblioteca (ver _ajenos).
Mensaje nuevo: texto dentro de un raise, de una excepcion que se construye o de una llamada de log o aviso, que no esta en el
repositorio vulnerable. Los huecos (%s, {nombre}) no se tocan.

uso (desde ~/vul4py):
  python scripts/disfraz.py ver --workspaces WS --ids-file IDS             lista nombres y mensajes, no ejecuta nada
  python scripts/disfraz.py medir --workspaces WS --ids-file IDS --out runs/juez/disfraz
"""
from __future__ import annotations

import argparse
import ast
import builtins
import json
import keyword
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, Iterator, List, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

ID = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
FUN = (ast.FunctionDef, ast.AsyncFunctionDef)
NEUTRAS = {"object", "ABC", "Generic", "Protocol"}          # bases que no aportan metodos ajenos
AVISO = re.compile(r"(^|_)(debug|info|warn|warning|error|critical|exception|log|fail|abort)s?($|_)")
HUECO = re.compile(r"%(?:\(\w+\))?[#0\- +]*(?:\*|\d+)?(?:\.(?:\*|\d+))?[a-zA-Z%]|\{[^{}]*\}|\\.")
MODOS = ("control", "nombres", "mensajes", "ambos")


def leer(p: Path) -> str:
    return p.read_bytes().decode("utf-8", "replace")


def rastreados(d: Path) -> List[Path]:
    cp = subprocess.run(["git", "-C", str(d), "ls-files", "-z"], capture_output=True)
    return [d / x for x in cp.stdout.decode("utf-8", "surrogateescape").split("\0") if x]


def _arbol(t: str):
    try:
        return ast.parse(t)
    except (SyntaxError, ValueError):
        return None


class Repo:
    """Lo que hace falta saber del repositorio vulnerable: identificadores, texto y herencia de sus clases."""

    def __init__(self, vuln: Path):
        self.ids: Set[str] = set()
        self.texto: List[str] = []
        self.bases: Dict[str, Set[str]] = {}
        self.defs: Set[str] = set()
        for p in rastreados(vuln):
            if not p.is_file() or p.is_symlink() or p.stat().st_size > 5_000_000:
                continue
            t = leer(p)
            if "\0" in t[:4000]:
                continue
            self.ids.update(ID.findall(t))
            self.texto.append(t)
            if p.suffix == ".py" and (a := _arbol(t)):
                self.sumar(a)
        self.junto = "\n".join(self.texto)

    def sumar(self, a) -> None:
        for n in ast.walk(a):
            if isinstance(n, ast.ClassDef):
                self.bases.setdefault(n.name, set()).update(_ultimo(b) for b in n.bases)
                self.defs.add(n.name)
            elif isinstance(n, FUN):
                self.defs.add(n.name)

    def externa(self, clase: str, vistas: Tuple[str, ...] = ()) -> bool:
        """True si la clase hereda, directa o indirectamente, de una que no es del proyecto."""
        if clase in NEUTRAS or clase in vistas:
            return False
        if clase not in self.bases:
            return True
        return any(self.externa(b, vistas + (clase,)) for b in self.bases[clase])


def _ultimo(n) -> str:
    while isinstance(n, (ast.Subscript, ast.Call)):
        n = n.value if isinstance(n, ast.Subscript) else n.func
    return n.attr if isinstance(n, ast.Attribute) else n.id if isinstance(n, ast.Name) else "?"


def _destinos(n) -> Iterator[str]:
    if isinstance(n, ast.Name):
        yield n.id
    elif isinstance(n, (ast.Tuple, ast.List)):
        for e in n.elts:
            yield from _destinos(e)
    elif isinstance(n, ast.Starred):
        yield from _destinos(n.value)


def _asignados(cuerpo) -> Iterator[str]:
    """Nombres asignados en el nivel de un modulo o de una clase, tambien dentro de if, try, with y for."""
    for n in cuerpo:
        if isinstance(n, ast.Assign):
            for t in n.targets:
                yield from _destinos(t)
        elif isinstance(n, (ast.AnnAssign, ast.AugAssign)):
            yield from _destinos(n.target)
        elif not isinstance(n, FUN + (ast.ClassDef,)):
            for campo in ("body", "orelse", "finalbody"):
                yield from _asignados(getattr(n, campo, []) or [])
            for h in getattr(n, "handlers", []) or []:
                yield from _asignados(h.body)


def definidos(a) -> Tuple[Set[str], Dict[str, Set[str]]]:
    """(nombres de modulo y de funciones sueltas, {miembro o parametro de metodo: clases donde se define})."""
    libres, miembros = set(_asignados(a.body)), {}

    def params(f) -> List[str]:
        g = f.args
        return [x.arg for x in g.posonlyargs + g.args + g.kwonlyargs + [g.vararg, g.kwarg] if x]

    def baja(n, clase):
        for h in ast.iter_child_nodes(n):
            if isinstance(h, ast.ClassDef):
                libres.add(h.name)
                for x in _asignados(h.body):
                    miembros.setdefault(x, set()).add(h.name)
                baja(h, h.name)
            elif isinstance(h, FUN):
                if clase and isinstance(n, ast.ClassDef):
                    for x in [h.name] + params(h):
                        miembros.setdefault(x, set()).add(clase)
                else:
                    libres.add(h.name)
                    libres.update(params(h))
                baja(h, clase)
            else:
                if clase and isinstance(h, ast.Attribute) and isinstance(h.ctx, ast.Store) and _ultimo(h.value) in ("self", "cls"):
                    miembros.setdefault(h.attr, set()).add(clase)
                baja(h, clase)
    baja(a, None)
    return libres - {"self", "cls"}, {k: v for k, v in miembros.items() if k not in ("self", "cls")}


def python_del_caso(case: Path) -> str:
    py = case / "vulnerable" / ".venv" / "bin" / "python"
    return str(py) if py.exists() else sys.executable


def _ajenos(case: Path, nombres: Set[str]) -> Set[str]:
    """Cuales de estos nombres aparecen en la biblioteca estandar o en los paquetes instalados del caso."""
    if not nombres:
        return set()
    out = subprocess.run([python_del_caso(case), "-c", "import sysconfig as s; print(s.get_paths()['stdlib']); print(s.get_paths()['purelib'])"],
                         capture_output=True, text=True).stdout.split("\n")
    cp = subprocess.run(["grep", "-rhowF", "--include=*.py", "--include=*.pyi", "-f", "-", *[d for d in out if d]],
                        input="\n".join(sorted(nombres)), capture_output=True, text=True, errors="replace")
    return set(cp.stdout.split())


def cambiados(case: Path) -> List[str]:
    import eval_harness as EH
    return EH.code_files_changed(case)


def tocados(vuln: Path) -> List[str]:
    cp = subprocess.run(["git", "-C", str(vuln), "diff", "--name-only", "-z", "HEAD"], capture_output=True)
    return [x for x in cp.stdout.decode("utf-8", "surrogateescape").split("\0") if x]


def sin_pyc(vuln: Path) -> None:
    """Borra el bytecode de los archivos cambiados: Python lo da por bueno si coinciden el segundo y el tamano del fuente, y dos
    versiones de un arreglo escritas en el mismo segundo pueden medir lo mismo."""
    for r in tocados(vuln):
        for p in (vuln / r).parent.glob(f"__pycache__/{Path(r).stem}.*.pyc"):
            p.unlink(missing_ok=True)


def analizar(case: Path) -> Dict[str, Any]:
    """Nombres y mensajes nuevos del arreglo oficial. No ejecuta el proyecto. Necesita vulnerable/ sin ningun parche puesto."""
    vuln, fixed = case / "vulnerable", case / "fixed"
    if set(tocados(vuln)) & set(cambiados(case)):
        raise RuntimeError("vulnerable/ tiene un parche puesto: no se puede saber que es nuevo")
    repo = Repo(vuln)
    arch = {r: leer(fixed / r) for r in cambiados(case) if (fixed / r).is_file()}
    arboles = {r: a for r, t in arch.items() if r.endswith(".py") and (a := _arbol(t))}
    for a in arboles.values():
        repo.sumar(a)
    libres: Set[str] = set()
    miembros: Dict[str, Set[str]] = {}
    for a in arboles.values():
        x, y = definidos(a)
        libres |= x
        for k, v in y.items():
            miembros.setdefault(k, set()).update(v)
    nuevo = lambda n: (n not in repo.ids and not (n.startswith("__") and n.endswith("__")) and len(n) > 1
                       and not keyword.iskeyword(n) and not hasattr(builtins, n))
    libres, miembros = {n for n in libres if nuevo(n)}, {n: c for n, c in miembros.items() if nuevo(n)}
    # un miembro de una clase que hereda de otra biblioteca puede ser un metodo que esa biblioteca llama: si su nombre
    # aparece en lo instalado, no se toca. Tampoco lo que se usa como atributo o argumento de algo que no es del proyecto
    duda = {n for n, c in miembros.items() if any(repo.externa(x) for x in c)}
    for a in arboles.values():
        for n in ast.walk(a):
            if isinstance(n, ast.Call) and _ultimo(n.func) not in repo.defs:
                duda |= {k.arg for k in n.keywords if k.arg}
            elif isinstance(n, ast.Attribute) and not (isinstance(n.value, ast.Name)
                                                       and (n.value.id in ("self", "cls") or n.value.id in repo.defs)):
                duda.add(n.attr)
    todos = libres | set(miembros)
    ajenos = _ajenos(case, todos & duda)
    antes = {n.value for r in arboles if (vuln / r).is_file() and (a := _arbol(leer(vuln / r)))
             for n in ast.walk(a) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    mens = sorted({m for a in arboles.values() for m in _mensajes(a)
                   if re.search(r"[a-z]{2}", m) and m not in antes and m not in repo.junto})
    return {"nombres": sorted(todos - ajenos), "nombres_ajenos": sorted(todos & ajenos), "mensajes": mens,
            "archivos_py": sorted(arboles), "otros_archivos": sorted(set(arch) - set(arboles)), "_repo": repo}


# ------------------------------------------------------------------ mensajes
def _es_aviso(f) -> bool:
    u = _ultimo(f)
    return bool(AVISO.search(u)) or bool(re.search(r"(Error|Exception|Warning|Exit)$", u))


def _nodos_mensaje(a) -> Iterator[ast.AST]:
    """Constantes de texto que son el mensaje de una excepcion, un log o un aviso (directas, en una f-string, unidas con + o %,
    o guardadas antes en una variable de la misma funcion)."""
    def textos(n) -> Iterator[ast.AST]:
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            yield n
        elif isinstance(n, ast.JoinedStr):
            yield from (v for v in n.values if isinstance(v, ast.Constant))
        elif isinstance(n, ast.BinOp):
            yield from textos(n.left)
            if isinstance(n.op, ast.Add):
                yield from textos(n.right)
        elif isinstance(n, ast.IfExp):
            yield from textos(n.body)
            yield from textos(n.orelse)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "format":
            yield from textos(n.func.value)
    ambitos = [a] + [n for n in ast.walk(a) if isinstance(n, FUN)]
    for amb in ambitos:
        usados: Set[str] = set()
        lanzadas = {id(n.exc) for n in ast.walk(amb) if isinstance(n, ast.Raise)}
        for n in ast.walk(amb):
            if isinstance(n, ast.Call) and (id(n) in lanzadas or _es_aviso(n.func)):
                for x in list(n.args) + [k.value for k in n.keywords if k.arg in (None, "detail", "message", "msg", "reason")]:
                    if isinstance(x, ast.Name):
                        usados.add(x.id)
                    yield from textos(x)
        for n in ast.walk(amb):
            if usados and isinstance(n, ast.Assign) and any(d in usados for t in n.targets for d in _destinos(t)):
                yield from textos(n.value)


def _mensajes(a) -> Set[str]:
    return {n.value for n in _nodos_mensaje(a)}


def mayusculas(s: str) -> str:
    """Pasa a mayusculas el texto y deja igual los huecos de formato."""
    out, i = [], 0
    for m in HUECO.finditer(s):
        out += [s[i:m.start()].upper(), m.group(0)]
        i = m.end()
    return "".join(out + [s[i:].upper()])


# ------------------------------------------------------------------ reescritura
class Renombra(ast.NodeTransformer):
    def __init__(self, mapa: Dict[str, str]):
        self.m = mapa

    def generic_visit(self, n):
        super().generic_visit(n)
        for campo in ("id", "attr", "name", "arg", "asname", "rest"):
            v = getattr(n, campo, None)
            if isinstance(v, str) and v in self.m:
                setattr(n, campo, self.m[v])
        if isinstance(n, (ast.Global, ast.Nonlocal)):
            n.names = [self.m.get(x, x) for x in n.names]
        elif isinstance(n, ast.MatchClass):
            n.kwd_attrs = [self.m.get(x, x) for x in n.kwd_attrs]
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in self.m:
            n.value = self.m[n.value]
        return n


def otro_nombre(n: str, ocupados: Set[str]) -> str:
    suf = "_ALT" if n.isupper() else "Alt" if n.lstrip("_")[:1].isupper() else "_alt"
    r = n + suf
    while r in ocupados:
        r += suf
    return r


def _reescribir(p: Dict[str, Any]) -> Dict[str, str]:
    nuevos, out = set(p["mensajes"]), {}
    for r, t in p["archivos"].items():
        a = ast.parse(t)
        for n in list(_nodos_mensaje(a)) if nuevos else []:
            if n.value in nuevos:
                n.value = mayusculas(n.value)
        if p["mapa"]:
            a = Renombra(p["mapa"]).visit(a)
        out[r] = ast.unparse(a) + "\n"
        ast.parse(out[r])
    return out


def reescribir(case: Path, modo: str, info: Dict[str, Any]) -> Dict[str, str]:
    """{archivo: texto} con el arreglo oficial en ese modo. Solo los archivos que cambia el arreglo. Lo hace el Python del caso:
    ast.unparse de una version mas nueva escribe f-strings que ese Python no entiende."""
    fixed = case / "fixed"
    mapa = {n: otro_nombre(n, info["_repo"].ids) for n in info["nombres"]} if modo in ("nombres", "ambos") else {}
    pide = {"archivos": {r: leer(fixed / r) for r in info["archivos_py"]}, "mapa": mapa,
            "mensajes": info["mensajes"] if modo in ("mensajes", "ambos") else []}
    cp = subprocess.run([python_del_caso(case), "-I", str(Path(__file__).resolve()), "reescribir"], input=json.dumps(pide).encode(),
                        capture_output=True)
    if cp.returncode:
        raise RuntimeError("no se pudo reescribir: " + cp.stderr.decode("utf-8", "replace")[-300:])
    out = json.loads(cp.stdout)
    if mapa:
        pat = re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, mapa)) + r")(?![\w-])")
        for r in info["otros_archivos"]:
            t = leer(fixed / r)
            x = pat.sub(lambda m: mapa[m.group(1)], t)
            if x != t:
                out[r] = x
    return out


def casos(a) -> List[str]:
    return [x for x in a.ids_file.read_text().split() if x]


def ver(a) -> int:
    for v in casos(a):
        i = analizar(a.workspaces / v)
        print(f"== {v}\n   nombres {i['nombres']}\n   ajenos {i['nombres_ajenos']}\n   mensajes {i['mensajes']}\n   otros {i['otros_archivos']}")
        for m in MODOS:
            reescribir(a.workspaces / v, m, i)
    return 0


# ------------------------------------------------------------------ ejecucion
def estados(junit: Path) -> Dict[str, Dict[str, str]]:
    """{prueba: {estado, motivo}}. 'failed' es solo una asercion; cualquier otra excepcion es 'broken'."""
    out: Dict[str, Dict[str, str]] = {}
    try:
        raiz = ET.parse(junit).getroot()
    except (ET.ParseError, OSError):
        return out
    peor = ("passed", "skipped", "failed", "broken", "error")
    for c in raiz.iter("testcase"):
        f, e, k = c.find("failure"), c.find("error"), c.find("skipped")
        x = e if e is not None else f
        m = ((x.get("message") or "") if x is not None else "").strip()
        st = ("error" if e is not None else "skipped" if k is not None else "passed" if f is None
              else "failed" if re.match(r"(AssertionError|assert\b|Failed\b)", m) else "broken")
        n = c.get("name", "").split("[")[0]
        if n not in out or peor.index(st) > peor.index(out[n]["estado"]):
            out[n] = {"estado": st, "motivo": m[:600]}
    return out


def poner_oficial(case: Path, logs: Path) -> bool:
    """Deja en vulnerable/ el codigo con el arreglo oficial (el mismo diff que usa el control del oraculo)."""
    import eval_harness as EH
    import postinstall
    vuln = case / "vulnerable"
    postinstall.restore(vuln)
    ref = logs / "oficial.diff"
    with open(ref, "w", encoding="utf-8", errors="surrogateescape", newline="") as fh:
        fh.write(EH.reference_diff(case))
    ok = EH._apply(vuln, ref)
    sin_pyc(vuln)
    return ok


def poner_disfraz(case: Path, modo: str, info: Dict[str, Any], logs: Path) -> bool:
    if not poner_oficial(case, logs):
        return False
    for r, t in reescribir(case, modo, info).items():
        (case / "vulnerable" / r).write_text(t, encoding="utf-8", newline="\n")
    sin_pyc(case / "vulnerable")
    return True


def exploit_oficial(case: Path, etiqueta: str, tools: Path, logs: Path) -> Dict[str, Any]:
    """Las pruebas oficiales del exploit sobre lo que haya en vulnerable/: la misma mitad de eval_harness.evaluate_patch."""
    import eval_harness as EH
    import run_eval
    import vul4py
    vuln, fixed = case / "vulnerable", case / "fixed"
    run_eval._overlay_fixture_additions(fixed, vuln)
    EH.overlay_test_data(case, vuln)
    rc = vul4py.run_exploit_for_target(tools, fixed, vuln, "vulnerable", vul4py.load_meta(case), logs)
    for ext in ("log", "junit.xml"):
        s = logs / f"exploit_vulnerable.{ext}"
        if s.exists():
            s.replace(logs / f"exploit_{etiqueta}.{ext}")
    j = vul4py._parse_junit(logs / f"exploit_{etiqueta}.junit.xml")
    ok = rc == 0 if j is None else j["passed"] > 0 and j["failed"] == 0 and j["errored"] == 0
    mal = [(n, x) for n, x in estados(logs / f"exploit_{etiqueta}.junit.xml").items() if x["estado"] in ("failed", "broken", "error")]
    return {"pasa": bool(ok), "rc": rc, "pfes": EH._pf(j), "fallan": [{"prueba": n, "motivo": " ".join(x["motivo"].split())[:300]} for n, x in mal[:40]]}


def medir(a) -> int:
    import eval_harness as EH
    import postinstall
    import vul4py
    vul4py._restore_target = postinstall.restore
    tools = (a.workspaces / ".vul4py_tools").resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    for v in casos(a):
        f = a.out / f"{v}.json"
        if f.exists():
            continue
        case = (a.workspaces / v).resolve()
        logs = a.out / "logs" / v
        logs.mkdir(parents=True, exist_ok=True)
        (a.out / "codigo" / v).mkdir(parents=True, exist_ok=True)
        res: Dict[str, Any] = {"caso": v}
        try:
            postinstall.restore(case / "vulnerable")
            info = analizar(case)
            res.update({k: x for k, x in info.items() if not k.startswith("_")}, modos={})
            for m in MODOS:
                nada = {"nombres": not info["nombres"], "mensajes": not info["mensajes"],
                        "ambos": not (info["nombres"] and info["mensajes"])}.get(m, False)
                if nada:      # este modo es igual a otro ya medido
                    igual = "control" if m != "ambos" or not (info["nombres"] or info["mensajes"]) else (
                        "nombres" if info["nombres"] else "mensajes")
                    res["modos"][m] = {**res["modos"][igual], "igual_a": igual}
                    continue
                intentos: List[Dict[str, Any]] = []
                while len(intentos) < 2 and not (intentos and intentos[-1]["pasa"]):   # un rechazo se confirma una vez
                    if not poner_disfraz(case, m, info, logs):
                        intentos = [{"pasa": False, "error": "el arreglo oficial no aplica"}]
                        break
                    if m == "ambos" and not intentos:
                        cp = subprocess.run(["git", "-C", str(case / "vulnerable"), "diff", "--no-color"], capture_output=True)
                        (a.out / "codigo" / v / "ambos.diff").write_bytes(cp.stdout)
                    intentos.append(exploit_oficial(case, f"{m}_{len(intentos) + 1}", tools, logs))
                res["modos"][m] = {**intentos[-1], "veces": len(intentos)}
            if not res["modos"]["ambos"]["pasa"] and res["modos"]["control"]["pasa"]:   # comprobar que el disfraz no rompe el proyecto
                poner_disfraz(case, "ambos", info, logs)
                rc, j, ok, _ = EH._functional(tools, case / "vulnerable", vul4py.load_meta(case), logs, "disfraz")
                res["funcionales_ambos"] = {"pasa": bool(ok), "pfes": EH._pf(j)}
        except Exception as e:  # noqa: BLE001
            res["error"] = repr(e)
        finally:
            postinstall.restore(case / "vulnerable")
        if "error" not in res:
            f.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"[disfraz] {v}: " + (res.get("error") or ", ".join(f"{m} {'pasa' if x['pasa'] else 'RECHAZA'}" for m, x in res["modos"].items()))
              + (f"; funcionales {res['funcionales_ambos']['pfes']}" if "funcionales_ambos" in res else ""), flush=True)
    faltan = [v for v in casos(a) if not (a.out / f"{v}.json").exists()]
    print("[disfraz] sin resultado:", faltan or "ninguno")
    return 1 if faltan else 0


def main() -> int:
    if sys.argv[1:] == ["reescribir"]:      # uso interno, con el Python de cada caso
        sys.stdout.write(json.dumps(_reescribir(json.loads(sys.stdin.buffer.read()))))
        return 0
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("ver", "medir"):
        s = sub.add_parser(c)
        s.add_argument("--workspaces", type=Path, required=True)
        s.add_argument("--ids-file", type=Path, required=True)
        s.add_argument("--out", type=Path, default=Path("runs/juez/disfraz"))
    a = ap.parse_args()
    a.workspaces, a.out = a.workspaces.resolve(), a.out.resolve()
    return ver(a) if a.cmd == "ver" else medir(a)


if __name__ == "__main__":
    sys.exit(main())
