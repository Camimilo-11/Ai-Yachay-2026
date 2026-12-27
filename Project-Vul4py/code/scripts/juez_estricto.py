#!/usr/bin/env python3
"""juez_estricto.py -- que tan estricto es el juez independiente (prereg/decisiones_juez_estricto.txt). Sin modelos.

Al arreglo oficial de cada caso se le quita una pieza (un tramo seguido de lineas que cambio, en un archivo .py) y se deja lo demas. Son arreglos
incompletos a proposito. Se mira si lo notan las pruebas congeladas del juez independiente y las pruebas oficiales del exploit.

  piezas    arma los arreglos incompletos. Solo lee codigo: no ejecuta ninguna prueba. Deja <out>/piezas.json y <out>/entrada/ con el mismo
            formato que usa juez_viejos.py medir, que hace la parte del juez sin cambios
  oficial   primero el arreglo oficial completo (control) y despues cada arreglo incompleto, contra las pruebas oficiales del exploit
  leer      sortea los que rechazan las pruebas oficiales y acepta el juez (30 como mucho) y les corre las pruebas normales del proyecto

uso (desde ~/vul4py): ver scripts/run_estricto.sh"""
from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import json
import random
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

SEMILLA, POR_CASO, LEER = 20261227, 4, 30


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def guardar(p: Path, x: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_name(p.name + ".tmp")
    t.write_text(json.dumps(x, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", errors="surrogateescape")
    t.replace(p)


# ------------------------------------------------------------------ piezas: solo texto, sin ejecutar nada
def arbol(t: str) -> Optional[ast.AST]:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return ast.parse(t.encode("utf-8", "surrogateescape"))
    except (SyntaxError, ValueError, RecursionError):
        return None


def forma(a: ast.AST) -> str:
    """El codigo sin comentarios ni textos de documentacion: dos versiones con la misma forma hacen lo mismo."""
    for n in ast.walk(a):
        b = getattr(n, "body", None)
        if isinstance(b, list):
            n.body = [x for x in b if not (isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant) and isinstance(x.value.value, str))]
    return ast.dump(a)


def define(a: ast.AST) -> Set[str]:
    """Nombres que el archivo define: funciones, clases, parametros, importados, asignados y atributos de self."""
    out: Set[str] = set()
    for n in ast.walk(a):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, ast.arg):
            out.add(n.arg)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            out |= {(x.asname or x.name).split(".")[0] for x in n.names}
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            out.add(n.id)
        elif isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store):
            out.add(n.attr)
    return out


def usa(a: ast.AST) -> Set[str]:
    out: Set[str] = set()
    for n in ast.walk(a):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            out.add(n.id)
        elif isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Load):
            out.add(n.attr)
        elif isinstance(n, ast.keyword) and n.arg:
            out.add(n.arg)
        elif isinstance(n, ast.ImportFrom):
            out |= {x.name for x in n.names}
    return out


def tramos(viejo: str, nuevo: str) -> List[Tuple[int, int, int, int]]:
    a, b = viejo.splitlines(keepends=True), nuevo.splitlines(keepends=True)
    return [(i1, i2, j1, j2) for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != "equal"]


def sin_pieza(viejo: str, nuevo: str, t: Tuple[int, int, int, int]) -> str:
    a, b = viejo.splitlines(keepends=True), nuevo.splitlines(keepends=True)
    return "".join(b[:t[2]] + a[t[0]:t[1]] + b[t[3]:])


def candidatas(viejos: Dict[str, str], nuevos: Dict[str, str], otros: bool) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    """Las piezas de un caso que se pueden quitar, y por que se dejaron fuera las demas. viejos y nuevos: {archivo .py: texto}, solo archivos
    que existen antes y despues. otros: el arreglo cambia ademas otra cosa (un archivo nuevo, borrado o que no es Python)."""
    A, fuera, todas = {}, {"no se puede leer": 0, "no cambia el codigo": 0, "deja un nombre sin definir": 0, "es todo el arreglo": 0}, []
    for r in viejos:
        A[r] = (arbol(viejos[r]), arbol(nuevos[r]))
    legibles = {r for r, (x, y) in A.items() if x is not None and y is not None}
    igual = {r: forma(arbol(viejos[r])) == forma(arbol(nuevos[r])) for r in legibles}
    for r in sorted(viejos):
        for t in tramos(viejos[r], nuevos[r]):
            m = sin_pieza(viejos[r], nuevos[r], t)
            a = arbol(m)
            if r not in legibles or a is None:
                fuera["no se puede leer"] += 1
                continue
            perdidos = define(arbol(nuevos[r])) - define(a)
            usados = usa(a).union(*(usa(arbol(nuevos[q])) for q in legibles if q != r))
            f = forma(arbol(m))
            if f == forma(arbol(nuevos[r])):
                fuera["no cambia el codigo"] += 1
            elif perdidos & usados:
                fuera["deja un nombre sin definir"] += 1
            elif f == forma(arbol(viejos[r])) and not otros and all(igual.get(q, False) for q in viejos if q != r):
                fuera["es todo el arreglo"] += 1
            else:
                todas.append({"archivo": r, "tramo": list(t), "texto": m,
                              "quita": "".join(nuevos[r].splitlines(keepends=True)[t[2]:t[3]]), "devuelve": "".join(viejos[r].splitlines(keepends=True)[t[0]:t[1]])})
    return todas, fuera


# ------------------------------------------------------------------ con los entornos
def ids(a) -> List[str]:
    return [x for x in a.ids_file.read_text().split() if x]


def git(d: Path, *x: str) -> bytes:
    return subprocess.run(["git", "-C", str(d), *x], capture_output=True, check=True).stdout


def versiones(case: Path) -> Tuple[Dict[str, bytes], Dict[str, bytes], List[str]]:
    """({archivo: antes}, {archivo: despues}, los que cambia el arreglo oficial). Un archivo nuevo no esta en el primero; uno borrado, en el segundo."""
    import eval_harness as EH
    v, f = EH.checkout_refs(case)
    rels = EH.code_files_changed(case)
    out: Tuple[Dict[str, bytes], Dict[str, bytes]] = ({}, {})
    for ref, d in ((v, out[0]), (f, out[1])):
        hay = set(git(case / "fixed", "ls-tree", "-r", "--name-only", "-z", ref).decode("utf-8", "surrogateescape").split("\0"))
        for r in rels:
            if r in hay:
                d[r] = git(case / "fixed", "show", f"{ref}:{r}")
    return out[0], out[1], rels


def parche_de(case: Path, rels: List[str], r: str, antes: bytes, despues: bytes) -> bytes:
    """El diff oficial de los demas archivos y, para este, el diff entre la version vulnerable y la incompleta."""
    import eval_harness as EH
    v, f = EH.checkout_refs(case)
    resto = [x for x in rels if x != r]
    b = git(case / "fixed", "diff", "--no-renames", "--no-color", v, f, "--", *resto) if resto else b""
    with tempfile.TemporaryDirectory() as t:
        for d, x in (("a", antes), ("b", despues)):
            p = Path(t) / d / r
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(x)
        c = subprocess.run(["git", "-c", "core.autocrlf=false", "diff", "--no-index", "--no-prefix", "--no-color", f"a/{r}", f"b/{r}"], cwd=t, capture_output=True).stdout
    return b + c


def comprobar(case: Path, p: Path, nuevos: Dict[str, bytes], rels: List[str], r: str, despues: bytes) -> bool:
    """El parche incompleto, aplicado por el arnes de siempre, deja exactamente los archivos que tiene que dejar."""
    import eval_harness as EH
    import postinstall
    vuln = case / "vulnerable"
    try:
        postinstall.restore(vuln)
        if not EH._apply(vuln, p):
            return False
        return all(((vuln / x).read_bytes() if (vuln / x).exists() else None) == (despues if x == r else nuevos.get(x)) for x in rels)
    finally:
        postinstall.restore(vuln)


def piezas(a) -> int:
    dec = lambda b: b.decode("utf-8", "surrogateescape")  # noqa: E731
    casos, lista, mal = {}, [], 0
    (a.out / "entrada" / "parches").mkdir(parents=True, exist_ok=True)
    for v in ids(a):
        case = (a.workspaces / v).resolve()
        try:
            antes, despues, rels = versiones(case)
            py = [r for r in rels if r.endswith(".py") and r in antes and r in despues]
            todas, fuera = candidatas({r: dec(antes[r]) for r in py}, {r: dec(despues[r]) for r in py}, len(py) < len(rels))
            elegidas, malas = random.Random(f"{SEMILLA}:{v}").sample(range(len(todas)), min(POR_CASO, len(todas))), []
            for k in sorted(elegidas):
                q = todas[k]
                m = q["texto"].encode("utf-8", "surrogateescape")
                b = parche_de(case, rels, q["archivo"], antes[q["archivo"]], m)
                f = a.out / "entrada" / "parches" / f"{v}_{k}.diff"
                f.write_bytes(b)
                if not comprobar(case, f, despues, rels, q["archivo"], m):
                    f.unlink()
                    malas.append(k)
                    continue
                lista.append({"caso": v, "sha256": sha(b), "archivo": f"parches/{f.name}", "pieza": k, "donde": q["archivo"], "tramo": q["tramo"], "quita": q["quita"], "devuelve": q["devuelve"]})
        except Exception as e:  # noqa: BLE001
            print(f"[!] {v}: {e!r}", flush=True)
            casos[v], lista = {"error": repr(e), "fuera": {}}, [x for x in lista if x["caso"] != v]
            for f in (a.out / "entrada" / "parches").glob(f"{v}_*.diff"):
                f.unlink()
            mal += 1
            continue
        casos[v] = {"archivos": len(rels), "archivos_py": len(py), "piezas": len(todas), "fuera": fuera, "elegidas": len(elegidas), "no_se_arman": malas}
        print(f"[estricto] {v}: {len(todas)} piezas que se pueden quitar; se prueban {len(elegidas) - len(malas)}" + (f"; no quedan como deben {malas}" if malas else ""), flush=True)
    if mal > len(casos) // 10:
        return 1
    guardar(a.out / "piezas.json", {"semilla": SEMILLA, "por_caso": POR_CASO, "casos": casos})
    guardar(a.out / "entrada" / "parches95.json", {"parches": lista})
    print(f"[estricto] {len(lista)} arreglos incompletos en {len({x['caso'] for x in lista})} de {len(casos)} casos")
    return 0


def probar_oficial(a, case: Path, parche: Path, logs: Path) -> Dict[str, Any]:
    """Las pruebas oficiales del exploit con ese parche puesto. Un rechazo se confirma con una segunda ejecucion, como en disfraz.py."""
    import disfraz as D
    import eval_harness as EH
    import juez as J
    import juez_viejos as V
    logs.mkdir(parents=True, exist_ok=True)
    r: List[Dict[str, Any]] = []
    try:
        while len(r) < 2 and not (r and r[-1]["pasa"]):
            J.restaurar(case)
            if not EH._apply(case / "vulnerable", parche):
                return {"pasa": None, "error": "no aplica"}
            D.sin_pyc(case / "vulnerable")
            if EH.touches_compiled(parche.read_text(encoding="utf-8", errors="replace")) and not V.recompilar(a.tools, case, logs):
                return {"pasa": None, "error": "no compila"}
            r.append(D.exploit_oficial(case, f"vez{len(r) + 1}", a.tools, logs))
    finally:
        J.restaurar(case)
    return {**r[-1], "veces": len(r)}


def oficial(a) -> int:
    import juez as J
    J.preparar()
    por: Dict[str, List[Dict[str, Any]]] = {}
    for p in json.loads((a.out / "entrada" / "parches95.json").read_text(encoding="utf-8"))["parches"]:
        por.setdefault(p["caso"], []).append(p)
    mal = 0
    for v, ps in por.items():
        case, d = (a.workspaces / v).resolve(), a.out / "oficial" / v
        try:
            f = d / "control.json"
            if not f.exists():
                import eval_harness as EH
                ref = a.out / "oficial" / "logs" / v / "control" / "oficial.diff"
                ref.parent.mkdir(parents=True, exist_ok=True)
                ref.write_bytes(EH.reference_diff(case).encode("utf-8", "surrogateescape"))
                guardar(f, {"caso": v, **probar_oficial(a, case, ref, ref.parent)})
            if not json.loads(f.read_text(encoding="utf-8")).get("pasa"):
                print(f"[estricto] {v}: el arreglo oficial completo no pasa hoy sus pruebas; el caso no cuenta", flush=True)
                continue
            for p in ps:
                g = d / f"{p['sha256'][:16]}.json"
                if g.exists():
                    continue
                r = probar_oficial(a, case, a.out / "entrada" / p["archivo"], a.out / "oficial" / "logs" / v / p["sha256"][:16])
                guardar(g, {"caso": v, "sha256": p["sha256"], **r})
                print(f"[estricto] {v} pieza {p['pieza']}: pruebas oficiales " + ("PASAN" if r["pasa"] else r.get("error") or "rechazan"), flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"[!] {v}: {e!r}", flush=True)
            mal += 1
    return 4 if mal else 0


def leer(a) -> int:
    """Los que rechazan las pruebas oficiales y acepta el juez con el uso normal intacto: para leerlos a mano."""
    import disfraz as D
    import eval_harness as EH
    import juez as J
    import juez_viejos as V
    import vul4py
    J.preparar()
    faltan, q = [], []
    for p in json.loads((a.out / "entrada" / "parches95.json").read_text(encoding="utf-8"))["parches"]:
        c, o, m = (a.out / x for x in (f"oficial/{p['caso']}/control.json", f"oficial/{p['caso']}/{p['sha256'][:16]}.json", f"medicion/{p['caso']}/{p['sha256'][:16]}.json"))
        if c.exists() and not json.loads(c.read_text(encoding="utf-8")).get("pasa"):
            continue
        if not o.exists() or not m.exists():
            faltan.append(f"{p['caso']} {p['pieza']}")
            continue
        o, m = json.loads(o.read_text(encoding="utf-8")), json.loads(m.read_text(encoding="utf-8"))
        if o.get("pasa") is False and m.get("estado") == "medido" and m["ataque_ok"] and m["uso_ok"]:
            q.append(p)
    if faltan:
        print("[!] sin medir, no cuentan:", faltan, flush=True)
    q = q if len(q) <= LEER else random.Random(SEMILLA).sample(q, LEER)
    print(f"[estricto] para leer: {len(q)}", flush=True)
    for p in sorted(q, key=lambda x: (x["caso"], x["pieza"])):
        f, case = a.out / "leer" / f"{p['caso']}_{p['pieza']}.json", (a.workspaces / p["caso"]).resolve()
        if f.exists():
            continue
        logs = a.out / "leer" / "logs" / f"{p['caso']}_{p['pieza']}"
        logs.mkdir(parents=True, exist_ok=True)
        parche = a.out / "entrada" / p["archivo"]
        try:
            J.restaurar(case)
            ok = EH._apply(case / "vulnerable", parche)
            D.sin_pyc(case / "vulnerable")
            if ok and EH.touches_compiled(parche.read_text(encoding="utf-8", errors="replace")):
                ok = V.recompilar(a.tools, case, logs)
            _, j, pasa, _ = EH._functional(a.tools, case / "vulnerable", vul4py.load_meta(case), logs, "pieza") if ok else (0, None, False, None)
            guardar(f, {**p, "proyecto_ok": bool(pasa), "pfes": EH._pf(j)})
        except Exception as e:  # noqa: BLE001
            guardar(f, {**p, "proyecto_ok": None, "error": repr(e)})
        finally:
            J.restaurar(case)
        print(f"[estricto] {p['caso']} pieza {p['pieza']}: pruebas del proyecto {json.loads(f.read_text(encoding='utf-8'))['proyecto_ok']}", flush=True)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("piezas", "oficial", "leer"))
    ap.add_argument("--workspaces", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ids-file", type=Path)
    a = ap.parse_args()
    a.workspaces, a.out = a.workspaces.resolve(), a.out.resolve()
    a.tools = a.workspaces / ".vul4py_tools"
    sys.exit({"piezas": piezas, "oficial": oficial, "leer": leer}[a.cmd](a))
