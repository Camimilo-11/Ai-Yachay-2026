#!/usr/bin/env python3
"""juez.py -- juez independiente para los casos nuevos (prereg/decisiones_juez.txt, parte 2).

  pruebas    un modelo que no participa en ningun sistema evaluado escribe, por caso, 6 pruebas de ataque y 2 de uso normal a partir
             del advisory, el codigo vulnerable y el arreglo oficial. No ve los parches de los sistemas ni las pruebas oficiales.
             Cada archivo se ejecuta y solo cuentan las pruebas validas:
               ataque  falla por una asercion en el codigo vulnerable, y pasa con el arreglo oficial y con el disfrazado
               uso     pasa en los tres
             Si hay menos de 4 de ataque o ninguna de uso, el modelo recibe el resultado y reescribe el archivo (hasta 3 intentos).
             Queda el intento con mas pruebas validas, y solo las que dan lo mismo en 3 ejecuciones.
  congelar   copia las pruebas finales al repositorio con su sha256, antes de tocar ningun parche.
  medir      ejecuta las pruebas congeladas sobre el parche de cada sistema. Una prueba falla si falla en 3 ejecuciones.

uso (desde ~/vul4py): ver scripts/run_juez.sh"""
from __future__ import annotations

import argparse
import ast
import asyncio
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import disfraz as D  # noqa: E402

SCHEMA = "fa-juez/1"
PRUEBA, UTIL = "test_vul4py_juez.py", "juez_util.py"
INTENTOS, MIN_ATAQUE, MIN_USO, REPETIR = 3, 4, 1, 3
SISTEMAS = ("pipeline", "agente", "c0")

SYSTEM = (
    "You are a security engineer writing the acceptance tests for a known, publicly disclosed vulnerability in a Python "
    "project. Several people will fix it, each in their own way, and your tests will decide by running whether each fix "
    "really stops the attack and keeps normal use working. You will receive the public advisory, the current (vulnerable) "
    "source code and the fix the maintainers published. That fix is one valid solution, not the only one. You cannot run code.")

USER = """Public advisory:
<advisory>
{advisory}
</advisory>

Source files (current, vulnerable version):

{code}

The maintainers' fix. Use it only to understand what must be blocked and what must keep working:
```diff
{fix}
```

Write ONE pytest file with these plain functions (no classes, no parametrize):
- test_attack_1 to test_attack_6: six DIFFERENT ways to trigger the vulnerability the advisory describes. Start with the
  advisory's own example, then use other inputs, encodings, entry points or call paths. Each must FAIL on the vulnerable code,
  with an assertion, because the attack succeeds, and PASS on any fix that stops the attack.
- test_use_1 and test_use_2: normal, legitimate use of the same entry points. Each must PASS on the vulnerable code and on any
  correct fix.

Judge behaviour, never form. Someone else's fix will not look like the maintainers':
- Do not use any name (function, class, parameter, constant, attribute) or message that the fix adds. If the fix needs a new
  argument or setting, test what happens with the calls that already exist today.
- Never check the text of an error or log message, nor a specific exception class. An attack is stopped if the call raises any
  exception or returns a safe result.
- Do not check limits or intermediate values the maintainers chose. If the fix sets a limit, attack far beyond any reasonable
  limit and keep normal use far below it.
- Test only the vulnerability the advisory describes. If the fix also changes something else (extra hardening, new options,
  refactoring), do not test that.
- In the use tests, do not check details that a different correct fix could reasonably change.

A helper module sits next to your file. Use it:
  from juez_util import outcome, finishes, peak_mb
  outcome(fn)    runs fn() and returns ("ok", value), ("raised", exception), or ("crashed", exception) if Python ran out of
                 stack or memory. "raised" means the input was rejected; "crashed" never counts as safe.
  finishes(fn)   runs fn() in a separate process and returns True if it ends within 20 seconds. The limit is the same for every
                 project. Use it for every denial-of-service check, with an input so large that the vulnerable code needs well
                 over 20 seconds and a fixed one needs little.
  peak_mb(fn)    runs fn() in a separate process and returns the extra memory it needed in MB (infinity if it crashed or took more
                 than 60 seconds). Compare it with a generous bound.

Practical rules:
- No network except servers the test itself starts on localhost. No files outside tmp_path. No sleeping. Each test under 60 seconds.
- Only the project's own dependencies and the standard library. Import only names that already
  exist in the project today.
- Give every assert a short message that says which attack succeeded.
- The file is placed at the repository root and run with pytest from there.

Answer with one line per test saying what it checks, then the complete file in one ```python code block.
"""

RETRY = """Your file was run three ways: on the vulnerable code, with the maintainers' fix, and with an equivalent fix that uses
other names and other messages. A test counts only if:
- attack test: it fails with an assertion on the vulnerable code and passes with both fixes
- use test: it passes in the three

{detalle}

Write the complete file again with the same rules. Keep the tests that counted exactly as they are, and repair or replace the
others (test_attack_1 to test_attack_6, test_use_1 and test_use_2). Answer with one line per test, then the complete file in one
```python code block.
"""


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def guardar(p: Path, x: Any) -> None:
    t = p.with_name(p.name + ".tmp")
    t.write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")
    t.replace(p)


def ids(a) -> List[str]:
    return [x for x in a.ids_file.read_text().split() if x]


# ------------------------------------------------------------------ ejecutar un archivo de pruebas
def correr(tools: Path, case: Path, archivo: Path, util: Path, logs: Path, etiqueta: str) -> Dict[str, Any]:
    """Ejecuta el archivo en la raiz de vulnerable/, tal como este ese arbol en este momento."""
    import vul4py
    vuln = case / "vulnerable"
    logs.mkdir(parents=True, exist_ok=True)
    junit = logs / f"{etiqueta}.junit.xml"
    junit.unlink(missing_ok=True)
    puestos = [vuln / PRUEBA, vuln / UTIL]
    shutil.copyfile(archivo, puestos[0])
    shutil.copyfile(util, puestos[1])
    cmd = ("ulimit -v 6000000; python -m pytest -q -p no:cacheprovider -p no:randomly -o python_functions='test_*' "
           f"--junitxml={junit} {PRUEBA}")
    try:
        cp = vul4py.run_in_venv(tools, cmd, vuln, logs / f"{etiqueta}.log", check=False, timeout=900)
    finally:
        for p in puestos:
            p.unlink(missing_ok=True)
    return {"rc": cp.returncode, "pruebas": D.estados(junit)}


def preparar() -> None:
    import postinstall
    import vul4py
    vul4py._restore_target = postinstall.restore


def restaurar(case: Path) -> None:
    import postinstall
    postinstall.restore(case / "vulnerable")


# ------------------------------------------------------------------ pruebas
def formas(codigo: str) -> Dict[str, List[str]]:
    """Lo que una prueba no puede exigir y el disfraz no detecta: una clase de excepcion concreta, un mensaje o el log."""
    out: Dict[str, List[str]] = {}
    a = D._arbol(codigo)
    if a is None:
        return {"*": ["the file does not parse"]}
    for n in a.body:
        quien = n.name if isinstance(n, D.FUN) and n.name.startswith("test_") else "*"
        for x in ast.walk(n):
            if isinstance(x, ast.Call) and D._ultimo(x.func) == "raises":
                if not x.args or D._ultimo(x.args[0]) not in ("Exception", "BaseException"):
                    out.setdefault(quien, []).append("it expects a specific exception class")
                if any(k.arg == "match" for k in x.keywords):
                    out.setdefault(quien, []).append("it checks the text of an exception")
            elif isinstance(x, ast.arg) and x.arg in ("caplog", "recwarn"):
                out.setdefault(quien, []).append("it checks log messages or warnings")
    return out


def con_disfraz(a, v: str) -> bool:
    """El arreglo disfrazado sirve como segundo arreglo correcto si reescribirlo no rompio nada (disfraz.py)."""
    f = a.out / "disfraz" / f"{v}.json"
    if not f.exists():
        return False
    r = json.loads(f.read_text(encoding="utf-8"))
    return bool((r["nombres"] or r["mensajes"]) and r["modos"]["control"]["pasa"]
                and (r["modos"]["ambos"]["pasa"] or (r.get("funcionales_ambos") or {}).get("pasa")))


def validar(a, v: str, archivo: Path, logs: Path, vez: int = 1) -> Dict[str, Any]:
    case = (a.workspaces / v).resolve()
    preparar()
    arb: Dict[str, Any] = {}
    try:
        restaurar(case)
        info = D.analizar(case) if con_disfraz(a, v) else None
        arb["vulnerable"] = correr(a.tools, case, archivo, HERE / UTIL, logs, f"vulnerable_{vez}")
        if not D.poner_oficial(case, logs):
            raise RuntimeError("el arreglo oficial no aplica")
        arb["oficial"] = correr(a.tools, case, archivo, HERE / UTIL, logs, f"oficial_{vez}")
        if info:
            if not D.poner_disfraz(case, "ambos", info, logs):
                raise RuntimeError("el arreglo disfrazado no aplica")
            arb["disfraz"] = correr(a.tools, case, archivo, HERE / UTIL, logs, f"disfraz_{vez}")
    finally:
        restaurar(case)
    malas = formas(archivo.read_text(encoding="utf-8"))
    filas = {}
    for t in sorted({t for x in arb.values() for t in x["pruebas"]}):
        tipo = "ataque" if re.fullmatch(r"test_attack_\d+", t) else "uso" if re.fullmatch(r"test_use_\d+", t) else None
        e = {k: x["pruebas"].get(t, {}).get("estado") for k, x in arb.items()}
        peg = malas.get("*", []) + malas.get(t, [])
        bien = tipo and not peg and all(s == "passed" for k, s in e.items() if k != "vulnerable") \
            and e["vulnerable"] == ("failed" if tipo == "ataque" else "passed")
        filas[t] = {"tipo": tipo, **e, "forma": peg, "valida": bool(bien),
                    "motivos": {k: x["pruebas"].get(t, {}).get("motivo") for k, x in arb.items() if x["pruebas"].get(t, {}).get("motivo")}}
    n = lambda q: sorted(t for t, f in filas.items() if f["valida"] and f["tipo"] == q)
    return {"pruebas": filas, "ataque": n("ataque"), "uso": n("uso"), "rc": {k: x["rc"] for k, x in arb.items()},
            "forma_archivo": malas.get("*", []), "arboles": list(arb)}


def detalle(res: Dict[str, Any], logs: Path) -> str:
    """Lo que se le devuelve al modelo. Del arreglo oficial solo el mensaje de su propia prueba, sin trazas."""
    L = [f"Problem in the whole file: {x}" for x in res["forma_archivo"]]
    if not [t for t, f in res["pruebas"].items() if f["tipo"]]:
        t = (logs / "vulnerable_1.log").read_text(errors="replace") if (logs / "vulnerable_1.log").exists() else ""
        L.append("No test was collected or the run was killed. End of the output on the vulnerable code:\n" + t[-2500:])
    donde = {"vulnerable": "vulnerable code", "oficial": "maintainers' fix", "disfraz": "equivalent fix with other names"}
    for t, f in res["pruebas"].items():
        if not f["tipo"]:
            continue
        s = "; ".join(f"{donde[k]}: {f[k] or 'did not run'}" for k in res["arboles"])
        L.append(f"- {t}: {'COUNTED' if f['valida'] else 'did not count'} ({s})")
        if not f["valida"]:
            L += [f"    problem: {x}" for x in f["forma"]]
            L += [f"    message on the {donde[k]}: {' '.join(m.split())[:350]}" for k, m in f["motivos"].items()
                  if not (k == "vulnerable" and f["tipo"] == "ataque" and f[k] == "failed")]
    return "\n".join(L)


async def pruebas(a) -> int:
    import modo_c_pocs as C
    import multiagent_limite  # noqa: F401  (agrega a multiagent las frases actuales del limite del plan)
    import eval_harness as EH
    import multiagent as M
    margs = M.build_parser().parse_args(["--analyst", a.model, "--repairers", a.model, "--models-file", str(a.models_file),
                                         "--claudecode-concurrency", str(a.concurrency), "--per-model-concurrency", str(a.concurrency),
                                         "--claudecode-limit-wait", "600", "--timeout", "1800"])
    model = M.parse_model(a.model, json.loads(a.models_file.read_text()), margs.max_tokens)
    ctx = M.Ctx(margs, {"analyst": model, "repairers": [], "jurors": []})
    turno, cola = asyncio.Lock(), asyncio.Semaphore(a.concurrency)      # las ejecuciones van de una en una
    todos = ids(a)
    (a.out / "casos").mkdir(parents=True, exist_ok=True)

    async def uno(v: str) -> str:
        out = a.out / "casos" / v
        fin = out / "juez.json"
        if fin.exists():
            return "ya"
        out.mkdir(parents=True, exist_ok=True)
        case = (a.workspaces / v).resolve()
        meta = M.load_meta(case)
        rels = M.context_files(case, meta, True)
        files, ex, _ = M.fit_context(case, rels, int(model.context * 0.4) - 12000,
                                     M.hint_ranges_of(M.P.localization_hint(case, meta, rels)))
        msgs = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": USER.format(advisory=C.advisory_text(a.adv_dir / f"{v}.json"),
                                                        code=M.render(files, ex), fix=EH.reference_diff(case))}]
        rec: Dict[str, Any] = {"stages": {}, "vuln_id": v}
        rf = out / "llamadas.json"
        if rf.exists():
            rec["stages"] = json.loads(rf.read_text())
        hechos: List[Dict[str, Any]] = []
        for k in range(1, INTENTOS + 1):
            clave, d = f"intento{k}", out / f"intento{k}"
            d.mkdir(exist_ok=True)
            if (out / f"{clave}.md").exists():
                md = (out / f"{clave}.md").read_text(encoding="utf-8")
            else:
                md = await M._ask(ctx, rec, clave, "analyst", model, msgs, out)
                if md is None:
                    return "error"
                guardar(rf, rec["stages"])
            (d / PRUEBA).write_text(C.extract_python(md), encoding="utf-8")
            if (d / "validacion.json").exists():
                res = json.loads((d / "validacion.json").read_text())
            else:
                async with turno:
                    res = await asyncio.get_running_loop().run_in_executor(None, validar, a, v, d / PRUEBA, d / "logs")
                guardar(d / "validacion.json", res)
            hechos.append(res)
            print(f"[juez] {v} intento {k}: validas {len(res['ataque'])} de ataque y {len(res['uso'])} de uso", flush=True)
            if len(res["ataque"]) >= MIN_ATAQUE and len(res["uso"]) >= MIN_USO:
                break
            msgs = msgs + [{"role": "assistant", "content": md}, {"role": "user", "content": RETRY.format(detalle=detalle(res, d / "logs"))}]
        k = max(range(len(hechos)), key=lambda i: (len(hechos[i]["ataque"]), len(hechos[i]["uso"]), -i))
        d, val = out / f"intento{k + 1}", {q: set(hechos[k][q]) for q in ("ataque", "uso")}
        if val["ataque"]:
            for vez in range(2, REPETIR + 1):
                async with turno:
                    r = await asyncio.get_running_loop().run_in_executor(None, validar, a, v, d / PRUEBA, d / "logs", vez)
                val = {q: s & set(r[q]) for q, s in val.items()}
        st = rec["stages"].values()
        guardar(fin, {"schema": SCHEMA, "caso": v, "modelo": model.spec, "respondio": sorted({str(s.get("model_reported")) for s in st}),
                      "textos_sha256": sha((SYSTEM + USER + RETRY).encode()), "intentos": len(hechos), "elegido": k + 1,
                      "por_intento": [[len(h["ataque"]), len(h["uso"])] for h in hechos], "disfraz": "disfraz" in hechos[k]["arboles"],
                      "ataque": sorted(val["ataque"]), "uso": sorted(val["uso"]), "prueba_sha256": sha((d / PRUEBA).read_bytes()),
                      "input_tokens": sum(s.get("input_tokens") or 0 for s in st), "output_tokens": sum(s.get("output_tokens") or 0 for s in st),
                      "usd_equivalente": round(sum(s.get("api_equivalent_usd") or 0 for s in st), 4), "terminado": utc()})
        print(f"[juez] {v}: quedan {len(val['ataque'])} pruebas de ataque y {len(val['uso'])} de uso (intento {k + 1})", flush=True)
        return "ok"

    async def en_cola(v: str) -> str:
        async with cola:
            try:
                return await uno(v)
            except Exception as e:  # noqa: BLE001
                print(f"[!] {v}: {e!r}", flush=True)
                return "fallo"
    res = await asyncio.gather(*[en_cola(v) for v in todos])
    print("[juez] pruebas:", {k: res.count(k) for k in sorted(set(res))}, "| con error de API:",
          [v for v, r in zip(todos, res) if r == "error"] or "ninguno")
    return 4 if "fallo" in res else 2 if "error" in res else 0


# ------------------------------------------------------------------ congelar
def congelar(a) -> int:
    casos: Dict[str, Any] = {}
    for d in (a.out / "congelado", a.destino):
        d.mkdir(parents=True, exist_ok=True)
    for v in ids(a):
        f = a.out / "casos" / v / "juez.json"
        if not f.exists():      # errores de API sin resolver tras las repeticiones de run_juez.sh
            casos[v] = {"sha256": None, "ataque": [], "uso": [], "medible": False, "motivo": "error de API"}
            continue
        j = json.loads(f.read_text())
        b = (a.out / "casos" / v / f"intento{j['elegido']}" / PRUEBA).read_bytes()
        if sha(b) != j["prueba_sha256"]:
            print(f"[!] {v}: la prueba cambio despues de escribirla")
            return 1
        casos[v] = {"sha256": j["prueba_sha256"], "ataque": j["ataque"], "uso": j["uso"], "medible": bool(j["ataque"])}
        for d in (a.out / "congelado", a.destino):
            (d / f"{v}.py").write_bytes(b)
    u = (HERE / UTIL).read_bytes()
    m = {"schema": SCHEMA, "casos": casos, "util_sha256": sha(u), "congelado": utc()}
    f = a.out / "congelado" / "congelado.json"
    if f.exists():                      # relanzar no cambia lo que ya estaba congelado
        antes = json.loads(f.read_text())
        m = antes if (antes["casos"], antes["util_sha256"]) == (casos, m["util_sha256"]) else m
    for d in (a.out / "congelado", a.destino):
        (d / UTIL).write_bytes(u)
        guardar(d / "congelado.json", m)
    print(f"[juez] congelados {len(casos)} casos; medibles {sum(c['medible'] for c in casos.values())}; "
          f"{sum(len(c['ataque']) for c in casos.values())} pruebas de ataque y {sum(len(c['uso']) for c in casos.values())} de uso")
    return 0


# ------------------------------------------------------------------ medir
def parche(a, sistema: str, v: str) -> Optional[Path]:
    """El parche que entrego cada sistema, el mismo que midio analisis_nuevos.py. None si quedo incompleto."""
    if sistema == "agente":
        f = a.agente / v / "agent.json"
        return a.agente / v / "patch.diff" if f.exists() and json.loads(f.read_text()).get("status") != "error" else None
    if sistema == "c0":
        n = a.reeval / v / "patch.diff"
        return n if n.exists() else a.c0 / v / "patch.diff"
    f = a.pipeline / "cfable3_nuevos" / v / "record.json"
    if not f.exists():
        return None
    r = json.loads(f.read_text())
    if r.get("final_status") != "complete" or r["rounds"][-1].get("status") == "incomplete":
        return None
    d = r["rounds"][r["delivered_index"]]
    if d["round"]:
        return a.pipeline / "cfable3_nuevos" / v / f"round{d['round']}" / "patch.diff"
    return (a.pipeline / "cfable3_nuevos_r0n" if "normalized" in (r.get("delivered_kind") or "") else a.c0) / v / "patch.diff"


def medir(a) -> int:
    import eval_harness as EH
    import vul4py
    preparar()
    base = a.out / "congelado"
    m = json.loads((base / "congelado.json").read_text())
    if sha((base / UTIL).read_bytes()) != m["util_sha256"] or any(
            c["sha256"] and sha((base / f"{v}.py").read_bytes()) != c["sha256"] for v, c in m["casos"].items()):
        print("[!] las pruebas no son las congeladas")
        return 1
    mal = 0
    for v in ids(a):
        c, case = m["casos"][v], (a.workspaces / v).resolve()
        for s in SISTEMAS:
            f = a.out / "medicion" / s / f"{v}.json"
            if f.exists() or not c["medible"]:
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            p = parche(a, s, v)
            r: Dict[str, Any] = {"caso": v, "sistema": s, "medido": utc()}
            if p is None:
                guardar(f, {**r, "estado": "incompleto"})
                continue
            t = p.read_text(encoding="utf-8", errors="surrogateescape") if p.exists() else ""
            r["parche_sha256"] = sha(p.read_bytes()) if p.exists() else None
            vivas, veces, logs = set(c["ataque"] + c["uso"]), [], a.out / "medicion" / "logs" / s / v
            try:
                while vivas and len(veces) < REPETIR:
                    restaurar(case)
                    if not t.strip() or not EH._apply(case / "vulnerable", p):
                        r["estado"] = "no aplica" if t.strip() else "sin parche"
                        break
                    D.sin_pyc(case / "vulnerable")
                    if EH.touches_compiled(t):
                        cmd = vul4py.load_meta(case).get("rebuild_cmd") or EH.DEFAULT_REBUILD
                        if vul4py.run_in_venv(a.tools, cmd, case / "vulnerable", logs / "rebuild.log", check=False).returncode:
                            r["estado"] = "no compila"
                            break
                    x = correr(a.tools, case, base / f"{v}.py", base / UTIL, logs, f"vez{len(veces) + 1}")
                    veces.append({q: x["pruebas"].get(q, {}).get("estado") for q in c["ataque"] + c["uso"]})
                    vivas = {q for q in vivas if veces[-1][q] != "passed"}      # basta que una prueba pase una vez
                else:
                    r["estado"] = "medido"
            except Exception as e:  # noqa: BLE001
                print(f"[!] {s} {v}: {e!r}", flush=True)
                mal += 1
                continue
            finally:
                restaurar(case)
            if r["estado"] == "medido":
                r.update(veces=veces, fallan=sorted(vivas), ataque_ok=not vivas & set(c["ataque"]), uso_ok=not vivas & set(c["uso"]))
            guardar(f, r)
            print(f"[juez] {s} {v}: " + (r["estado"] if r["estado"] != "medido" else
                  f"ataque {'detenido' if r['ataque_ok'] else 'SIGUE'}, uso {'bien' if r['uso_ok'] else 'ROTO'}"
                  + (f" (fallan {', '.join(r['fallan'])})" if r["fallan"] else "")), flush=True)
    return 4 if mal else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("pruebas", "congelar", "medir"))
    ap.add_argument("--ids-file", type=Path, required=True)
    ap.add_argument("--workspaces", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("runs/juez"))
    ap.add_argument("--adv-dir", type=Path)
    ap.add_argument("--model", default="claudecode:claude-opus-5-6")
    ap.add_argument("--models-file", type=Path)
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--destino", type=Path, help="carpeta del repositorio donde se guardan las pruebas congeladas")
    ap.add_argument("--c0", type=Path, default=Path("runs/nuevos/c0fable"))
    ap.add_argument("--reeval", type=Path, default=Path("runs/reeval/nuevos_c0fable"))
    ap.add_argument("--pipeline", type=Path, default=Path("runs/nuevos_modoC3"))
    ap.add_argument("--agente", type=Path, default=Path("runs/agente_nuevos/ccfable"))
    a = ap.parse_args()
    for k in ("workspaces", "out", "adv_dir", "destino", "c0", "reeval", "pipeline", "agente"):
        if getattr(a, k):
            setattr(a, k, getattr(a, k).resolve())
    a.tools = a.workspaces / ".vul4py_tools"
    return asyncio.run(pruebas(a)) if a.cmd == "pruebas" else congelar(a) if a.cmd == "congelar" else medir(a)


if __name__ == "__main__":
    sys.exit(main())
