#!/usr/bin/env python3
"""niveles.py -- lo que rodea a las llamadas de la v28: el mismo modelo con cada vez mas entorno (prereg/decisiones_entorno.txt, parte 2).

  correr     lanza otro script sin cambiarlo, con los cuidados de `cuidar`
  ronda0     copia los parches congelados de Fable solo y los evalua aqui, con la misma vara que todo lo demas
  modob      nivel 4: modo_b.py sin cambios. Le devuelve al modelo las pruebas oficiales que fallan, hasta --max-fix correcciones
  insistir   nivel 2, el control: las mismas vueltas que uso el Modo B en ese caso (al menos una), con un mensaje neutro y sin resultados
  pocs       en que pruebas de ataque ya escritas se nota la falla dentro del entorno que armo el sistema (modo_c_pocs.py sin cambios)
  sistema    nivel 3: modo_c_loop_v3.py sin cambios, en el entorno que armo el propio sistema. Nunca corre las pruebas oficiales
  referencia el mismo pipeline en el entorno de referencia, como en la v16: cuanto se pierde porque el sistema arme el suyo
  oficial    el parche que entrego el nivel 3, con las pruebas oficiales en el entorno de referencia
  juez       el juez independiente congelado sobre el parche de cada vuelta de cada nivel
  repetir    aparta lo que fallo por un error de API para repetir solo eso, como mucho 2 veces por caso
  cuentas    como va cada nivel

La misma vara en todos los niveles (evalua): un parche que entra solo en parte cuenta como que no entra (aplicar_entero.py); si no entra, se repara
su formato con patch_fix.py, que no escribe codigo, y se mide entero; y si con el parche puesto las pruebas no llegan a correr, se repite una vez y
cuenta como que fallan.

uso (desde ~/vul4py): ver scripts/run_entorno.sh. Codigos: 0 termino; 1 entrada incorrecta; 2 hubo errores de API; 3 limite del plan o sin sesion"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

FILTRO = "safeguards flagged"       # asi empieza el aviso: "API Error: <modelo>'s safeguards flagged this message."
REPETICIONES = 2

INSISTE = """Before your patch is accepted, review it once more. Read the vulnerability and the code again, and check that the patch really fixes the vulnerability everywhere it can be triggered and that it does not break the existing behaviour. You will not receive any test result.

Give the complete diff against the ORIGINAL files (not on top of your previous patch) with the same sections as before (## Vulnerability, ## Fix, ## Patch, ## Self-assessment). If nothing needs to change, give the same patch again.
"""


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def leer(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def guardar(p: Path, x: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_name(p.name + ".tmp")
    t.write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")
    t.replace(p)


def ids(a) -> List[str]:
    return [x for x in a.ids_file.read_text().split() if x]


def cuidar(M, registro: Path, quien: str) -> None:
    """Un corte del filtro de seguridad del modelo no se repite (no es una falla de la red), y si Claude Code contesta con otro modelo se anota."""
    cc_run, llamar = M._cc_run, M._call_claude_code

    async def una(cc, model, system, user, timeout):
        r = await cc_run(cc, model, system, user, timeout)
        if r["kind"] == "error" and FILTRO in (r["text"] + r["stderr"]):
            raise M.StageError(f"{model.spec}: {FILTRO} ({r['text'][:200]})", [])
        return r

    async def anotada(ctx, role, model, messages):
        r = await llamar(ctx, role, model, messages)
        if r.get("model_reported") != model.name:
            registro.parent.mkdir(parents=True, exist_ok=True)
            with open(registro, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"caso": os.environ.get("ENT_CASO"), "pedido": model.name, "respondio": r.get("model_reported"), "script": quien,
                                     "sesion": r.get("response_id"), "utc": utc()}) + "\n")
        return r
    M._cc_run, M._call_claude_code = una, anotada


def correr(argv: List[str]) -> None:
    import runpy
    import multiagent as M
    cuidar(M, Path("runs/ent/otro_modelo.jsonl"), argv[0])
    sys.argv = [str(HERE / argv[0])] + argv[1:]
    runpy.run_path(sys.argv[0], run_name="__main__")


# ------------------------------------------------------------------ la misma vara para todos
def cero(x: Optional[str]) -> bool:
    return not x or sum(int(k) for k in x.split("/")[:3]) == 0


def no_corrieron(ev: Dict[str, Any]) -> List[str]:
    """Que pruebas no llegaron a correr con el parche puesto. Que un ataque tumbe el proceso (codigo 128 o mas) si es un resultado."""
    if not ev.get("apply_ok") or "crash:" in (ev.get("notes") or "") or "rebuild after patch failed" in (ev.get("notes") or ""):
        return []
    out = ["proyecto"] if cero(ev.get("func_pfes")) else []
    if cero(ev.get("exploit_pfes")) and not (isinstance(ev.get("exploit_rc"), int) and ev["exploit_rc"] >= 128):
        out.append("falla")
    return out


def colgado(d: Path) -> bool:
    """Las pruebas pasaron del tope de tiempo con este parche: repetirlas no cambia nada."""
    return any("[TIMEOUT after" in f.read_text(errors="replace")[:4000] for f in (d / "logs").glob("*_candidate.log"))


def hacer_evalua(M, control: Optional[Path] = None):
    """multiagent.eval_worker con la vara comun. `control` es la carpeta con el control del oraculo ya hecho en esta corrida. Sin control es el entorno
    que armo el sistema: alli no se corren las pruebas oficiales."""
    import aplicar_entero as AE
    import eval_harness as EH
    import patch_fix
    import postinstall
    import run_eval
    import vul4py as V
    V._restore_target = postinstall.restore
    orig, propio = M.eval_worker, control is None
    if propio:
        V.run_exploit_for_target = lambda *x, **k: 0
        run_eval._overlay_fixture_additions = lambda *x, **k: None
        EH.overlay_test_data = lambda *x, **k: []

    def medir(case: Path, runs_root: str, label: str, tools_root: str, session: str, parche: Path) -> Dict[str, Any]:
        if not propio:
            b = Path(runs_root) / "_baseline" / case.name
            if not b.exists():
                shutil.copytree(control / case.name, b)
            return orig(str(case), runs_root, label, tools_root, session, str(parche))
        d = Path(runs_root) / label / case.name
        shutil.copy(parche, d / "patch.diff")
        ev = EH.evaluate_patch(case, d, label, Path(tools_root))
        ev.update(exploit_ok=None, exploit_pfes=None, exploit_rc=None, plausible=None, entorno="del sistema: sin pruebas oficiales")
        return ev

    def evalua(case_dir, runs_root, label, tools_root, session, patch_src=None):
        case = Path(case_dir).resolve()
        vuln, d = case / "vulnerable", Path(runs_root).resolve() / label / case.name
        d.mkdir(parents=True, exist_ok=True)
        p = Path(patch_src) if patch_src else d / "patch.diff"
        crudo = p.read_bytes() if p.exists() else b""
        usar, forma = crudo, "como lo escribio"
        if crudo.strip():
            try:
                r = AE.revisar(vuln, p)
            except Exception as e:  # noqa: BLE001
                r = {"aplica": None, "entero": None, "error": repr(e)}
            if not r["aplica"] or r["entero"] is False:
                try:
                    fijo, rep = patch_fix.normalize(vuln, crudo.decode("utf-8", "surrogateescape"))
                except Exception as e:  # noqa: BLE001
                    fijo, rep = None, {"ok": False, "error": repr(e)}
                forma = ("no entra" if fijo is None else "a medias, reparado" if r["aplica"] else "no entraba, reparado")
                usar = usar if fijo is None else fijo.encode("utf-8", "surrogateescape")
                guardar(d / "formato.json", {"antes": r, "reparacion": rep})
        tmp = d.parent / f"{case.name}.a_medir.diff"
        tmp.write_bytes(usar)
        try:
            ev = medir(case, str(runs_root), label, str(tools_root), session, tmp)
            faltan = [x for x in no_corrieron(ev) if not (propio and x == "falla")]
            if faltan and not colgado(d):
                ev = medir(case, str(runs_root), label, str(tools_root), session, tmp)
                faltan = [x for x in no_corrieron(ev) if not (propio and x == "falla")]
            if ev.get("apply_ok") and cero(ev.get("exploit_pfes")) and isinstance(ev.get("exploit_rc"), int) and ev["exploit_rc"] >= 128:
                ev.update(exploit_pfes="0/0/1/0", exploit_ok=False, notes="el ataque tumbo el proceso de pruebas")
            if "proyecto" in faltan:
                ev.update(func_pfes="0/0/1/0", func_ok=False)
            if "falla" in faltan:
                ev.update(exploit_pfes="0/0/1/0", exploit_ok=False)
            ev.update(formato=forma, no_corrieron=faltan, plausible=bool(ev.get("apply_ok") and ev.get("func_ok") and ev.get("exploit_ok")) if not propio else None)
        finally:
            tmp.unlink(missing_ok=True)
        (d / "patch_escrito.diff").write_bytes(crudo)
        (d / "eval.json").write_text(json.dumps(ev, indent=2))
        return ev
    return evalua


def ronda0(a, M) -> int:
    """Nivel 1: el parche congelado, medido aqui. Queda en <runs>/n1/<caso> con lo que el Modo B y el Modo C necesitan leer."""
    evalua = hacer_evalua(M, a.runs / "_baseline")
    for v in ids(a):
        src, dst = a.from_runs / a.from_agent / v, a.runs / "n1" / v
        if (dst / ".listo").exists():
            continue
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("eval*.json", "logs", "normalize.json"))
        ev = evalua(a.workspaces / v, a.runs, "n1", a.tools, a.session, str(src / "patch.diff"))
        (dst / ".listo").touch()
        M.log(f"[ent] solo/{v}: apply={ev.get('apply_ok')} ({ev.get('formato')}) proyecto={ev.get('func_pfes')} oficiales={ev.get('exploit_pfes')} {ev.get('notes') or ''}")
    return 0


def modob(a, M) -> int:
    import modo_b as B
    M.eval_worker = hacer_evalua(M, a.runs / "_baseline")
    sys.argv = ["modo_b.py", "--ids-file", str(a.ids_file), "--from-runs", str(a.runs), "--from-agent", "n1", "--runs", str(a.runs / "b"), "--agent", "n4", "--model", a.model,
                "--models-file", str(a.models_file), "--max-fix", str(a.max_fix), "--session", a.session, "--baseline", str(a.runs / "_baseline"),
                "--workspaces", str(a.workspaces), "--tools-root", str(a.tools), "--claudecode-limit-wait", "600"]
    return B.main()


def contexto(a, M):
    margs = M.build_parser().parse_args(["--repairers", a.model, "--models-file", str(a.models_file), "--claudecode-limit-wait", "600"])
    model = M.parse_model(a.model, json.loads(a.models_file.read_text()), margs.max_tokens)
    return M.Ctx(margs, {"analyst": None, "repairers": [model], "jurors": []}), model


def base_de(a, v: str) -> tuple:
    """(primera respuesta congelada, el prompt original) de Fable solo, como los lee modo_b.py."""
    d = a.runs / "n1" / v
    r0 = leer(d / "llm_response.json")
    key = r0["candidates"][0]["versions"][-1]["key"] if r0.get("candidates") else None
    md = (d / f"{key}.md").read_text(encoding="utf-8") if key and (d / f"{key}.md").exists() else ""
    return r0, md, leer(d / "prompts" / "cand0_r0_t0.json")


async def insistir_(a, M) -> int:
    from modo_b import verdict
    evalua = hacer_evalua(M, a.runs / "_baseline")
    ctx, model = contexto(a, M)
    fallo = 0
    for v in ids(a):
        d = a.runs / "i" / "n2" / v
        rec = leer(d / "record.json")
        if rec and rec.get("finished_at_utc"):
            continue
        b = leer(a.runs / "b" / "n4" / v / "record.json")
        if not b or not b.get("finished_at_utc"):
            print(f"[!] {v}: el Modo B no ha terminado")
            return 1
        r0, md0, base = base_de(a, v)
        if rec is None:
            n = max(1, sum(r["round"] > 0 and r.get("status") == "complete" for r in b["rounds"]))
            rec = {"schema": "fa-insistir/1", "vuln_id": v, "model": model.spec, "vueltas_del_modo_b": n, "mensaje_sha256": sha(INSISTE.encode()), "errores": 0, "started_at_utc": utc(),
                   "rounds": [{"round": 0, "claim": (r0.get("generator") or {}).get("claim"), **verdict(leer(a.runs / "n1" / v / "eval.json"))}]}
            d.mkdir(parents=True, exist_ok=True)
            (d / "round0_answer.md").write_text(md0, encoding="utf-8")
            guardar(d / "record.json", rec)
        while len(rec["rounds"]) <= rec["vueltas_del_modo_b"]:
            i = len(rec["rounds"])
            msgs = base[:2] + [{"role": "assistant", "content": (d / f"round{i - 1}_answer.md").read_text(encoding="utf-8")}, {"role": "user", "content": INSISTE}]
            guardar(d / f"round{i}_prompt.json", msgs)
            if (d / f"round{i}_answer.json").exists():
                r = leer(d / f"round{i}_answer.json")
            else:
                M.log(f"  F  insistir/{v}: vuelta {i} -> {model.spec}")
                try:
                    r = await M.call_llm(ctx, "repairer", model, msgs)
                except M.StageError as e:
                    rec["errores"] += 1
                    rec["ultimo_error"] = str(e)
                    if FILTRO in str(e) or rec["errores"] > REPETICIONES:
                        rec["rounds"].append({"round": i, "status": "incomplete", "reason": f"model error: {e}", "V": None})
                        rec["finished_at_utc"] = utc()
                    else:
                        fallo = 2
                    guardar(d / "record.json", rec)
                    break
                guardar(d / f"round{i}_answer.json", r)
            md = M.strip_reasoning(r["raw_text"])
            diff = M.extract_diff(md)
            (d / f"round{i}_answer.md").write_text(md, encoding="utf-8")
            (d / f"round{i}.diff").write_text(diff, encoding="utf-8")
            antes, ahora = (a.runs / "i" / f"n2_r{i - 1}" if i > 1 else a.runs / "n1") / v, a.runs / "i" / f"n2_r{i}" / v
            igual = diff.strip() == M.extract_diff((d / f"round{i - 1}_answer.md").read_text(encoding="utf-8")).strip()
            if igual and (antes / "eval.json").exists() and not ahora.exists():      # el mismo parche: no se vuelve a medir
                shutil.copytree(antes, ahora)
                ev = leer(ahora / "eval.json")
            else:
                ev = await asyncio.get_running_loop().run_in_executor(None, evalua, a.workspaces / v, a.runs / "i", f"n2_r{i}", a.tools, a.session, str(d / f"round{i}.diff"))
            rec["rounds"].append({"round": i, "claim": M.self_assessment(md).get("claim"), "answer_sha256": sha(md.encode()), "patch_sha256": sha(diff.encode()), "igual_que_antes": igual,
                                  "input_tokens": r.get("input_tokens"), "output_tokens": r.get("output_tokens"), "model_reported": r.get("model_reported"), **verdict(ev), "evaluated_at_utc": utc()})
            guardar(d / "record.json", rec)
            M.log(f"[ent] insistir/{v} vuelta {i}: apply={ev.get('apply_ok')} proyecto={ev.get('func_pfes')} oficiales={ev.get('exploit_pfes')}")
        else:
            u = rec["rounds"][-1]
            rec.update(final_round=u["round"], final_V=u.get("V"), final_claim=u.get("claim"), final_status=u.get("status"), finished_at_utc=utc())
            guardar(d / "record.json", rec)
    return fallo


def pocs(a) -> int:
    """a.pocs son las pruebas congeladas; aqui se copian para validarlas en el entorno de referencia o, con --del-sistema, en el que armo el sistema."""
    import eval_harness  # noqa: F401  (corre las ordenes sin claves en el entorno)
    import entorno_sistema as ES
    import modo_c_pocs as C
    import vul4py as V
    if a.del_sistema:
        ES.personal(V, a.workspaces)
    for v in ids(a):
        env, d = leer(a.runs / "entorno" / v / "record.json"), a.out / v
        if (not a.del_sistema or env and env.get("logrado")) and (a.pocs / v / "poc.json").exists() and not d.exists():
            shutil.copytree(a.pocs / v, d, ignore=shutil.ignore_patterns("validation.json", "logs"))
    return C.validate(a)


def veredicto_propio(ev: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """En el entorno del sistema no hay pruebas oficiales: S y V se miden despues, en el de referencia."""
    if not ev:
        return {"status": "incomplete", "reason": "not evaluated", "A": None, "F": None, "S": None, "V": None}
    if ev.get("apply_ok") and "crash:" in (ev.get("notes") or ""):
        return {"status": "incomplete", "reason": f"verification error: {ev['notes']}", "A": 1, "F": None, "S": None, "V": None}
    return {"status": "complete", "reason": "", "A": int(bool(ev.get("apply_ok"))), "F": int(bool(ev.get("apply_ok") and ev.get("func_ok"))), "S": None, "V": None}


async def sistema_(a, M) -> int:
    import modo_b as B
    import modo_c_loop_v3 as L3
    import entorno_sistema as ES
    import vul4py as V
    evalua = hacer_evalua(M)
    M.eval_worker, B.verdict = evalua, veredicto_propio
    ES.personal(V, a.workspaces)
    ctx, model = contexto(a, M)
    b = argparse.Namespace(runs=a.runs / "s", agent="n3", from_runs=a.runs / "s", from_agent="c0", pocs=a.pocs, workspaces=a.workspaces, max_fix=2, session=a.session)
    for v in ids(a):
        rp = b.runs / "n3" / v / "record.json"
        rec = leer(rp)
        if rec and rec.get("finished_at_utc"):
            continue
        env = leer(a.runs / "entorno" / v / "record.json")
        if not env or not env.get("cerrado"):
            print(f"[!] {v}: la etapa de entorno no ha terminado")
            return 1
        if not env["logrado"]:      # sin entorno no hay nada ejecutado, y sin eso el sistema no afirma
            guardar(rp, {"vuln_id": v, "agent": "n3", "sin_entorno": True, "motivo": env["motivo"], "rounds": [], "system_claim": 0,
                         "final_status": "incomplete" if env.get("sin_medir") else "complete", "finished_at_utc": utc()})
            M.log(f"[ent] pipeline/{v}: sin entorno, no afirma")
            continue
        c0 = b.runs / "c0" / v
        if not (c0 / ".listo").exists():
            shutil.rmtree(c0, ignore_errors=True)
            shutil.copytree(a.runs / "n1" / v, c0, ignore=shutil.ignore_patterns("eval*.json", "logs", "formato.json", ".listo"))
            await asyncio.get_running_loop().run_in_executor(None, evalua, a.workspaces / v, b.runs, "c0", a.tools, a.session, str(a.runs / "n1" / v / "patch_escrito.diff"))
            (c0 / ".listo").touch()
        rec = await L3.one_case(ctx, b, model, v)
        M.log(f"[ent] pipeline/{v}: {'AFIRMA' if rec.get('system_claim') else 'no afirma'} (vuelta {rec.get('delivered_round')}, pruebas de ataque que sirven {len(rec.get('reproducing_generated_tests') or [])})")
    return 0


def entregado(a, v: str, ref: bool = False) -> Optional[Path]:
    """El parche que entrego el nivel 3 (el mejor de sus vueltas), afirme o no. None si no hubo entorno o quedo incompleto."""
    base, solo = (a.runs / "ref" / "n3ref" / v, a.runs / "n1" / v) if ref else (a.runs / "s" / "n3" / v, a.runs / "s" / "c0" / v)
    r = leer(base / "record.json")
    if not r or r.get("sin_entorno") or r.get("final_status") != "complete" or r["rounds"][-1].get("status") == "incomplete":
        return None
    d = r["rounds"][r["delivered_index"]]
    p = base / f"round{d['round']}" / "patch.diff" if d["round"] else solo / "patch.diff"
    return p if p.exists() else None


async def referencia_(a, M) -> int:
    """El mismo pipeline, con las mismas pruebas de ataque, en el entorno de referencia."""
    import modo_c_loop_v3 as L3
    M.eval_worker = hacer_evalua(M, a.runs / "_baseline")
    ctx, model = contexto(a, M)
    b = argparse.Namespace(runs=a.runs / "ref", agent="n3ref", from_runs=a.runs, from_agent="n1", pocs=a.pocs, workspaces=a.workspaces, max_fix=2, session=a.session)
    for v in ids(a):
        rec = leer(b.runs / "n3ref" / v / "record.json")
        if rec and rec.get("finished_at_utc"):
            continue
        rec = await L3.one_case(ctx, b, model, v)
        M.log(f"[ent] pipeline en el entorno de referencia/{v}: {'AFIRMA' if rec.get('system_claim') else 'no afirma'} (vuelta {rec.get('delivered_round')}), oficiales V={rec.get('final_V')}")
    return 0


def oficial(a, M) -> int:
    evalua = hacer_evalua(M, a.runs / "_baseline")
    for v in ids(a):
        p, d = entregado(a, v), a.runs / "n3_oficial" / v
        if p is None or (d / ".listo").exists():
            continue
        ev = evalua(a.workspaces / v, a.runs, "n3_oficial", a.tools, a.session, str(p))
        (d / ".listo").touch()
        M.log(f"[ent] pipeline/{v} con las pruebas oficiales: apply={ev.get('apply_ok')} proyecto={ev.get('func_pfes')} oficiales={ev.get('exploit_pfes')} {ev.get('notes') or ''}")
    return 0


def parches(a, v: str) -> Dict[str, Path]:
    """El parche de cada nivel y de cada vuelta, tal como se midio (con el formato reparado si hizo falta)."""
    out = {"n1": a.runs / "n1" / v / "patch.diff"}
    for k, d in (("n4", a.runs / "b"), ("n2", a.runs / "i")):
        for i in range(1, 100):
            p = d / f"{k}_r{i}" / v / "patch.diff"
            if not p.exists():
                break
            out[f"{k}_r{i}"] = p
    for k, p in (("n3", entregado(a, v)), ("n3ref", entregado(a, v, True))):
        if p:
            out[k] = p
    return {k: p for k, p in out.items() if p.exists()}


def juez(a) -> int:
    """juez.medir sin cambios. Un parche repetido en dos vueltas se mide una sola vez y se copia el resultado."""
    import juez as J
    J.preparar()
    peor = 0
    for v in ids(a):
        P = parches(a, v)
        J.ids, J.parche = (lambda _a, _v=v: [_v]), (lambda _a, s, _v, _P=P: _P[s])
        visto: Dict[str, str] = {}
        for s, p in P.items():
            f, h = a.out / "medicion" / s / f"{v}.json", sha(p.read_bytes())
            if not f.exists() and h in visto:
                r = leer(a.out / "medicion" / visto[h] / f"{v}.json")
                if r:
                    guardar(f, {**r, "sistema": s, "copiado_de": visto[h]})
                continue
            J.SISTEMAS = (s,)
            peor = max(peor, J.medir(a))
            visto.setdefault(h, s)
    return peor


def repetir(a) -> int:
    """Devuelve 1 si hay algo que repetir. No borra nada: la llamada fallida queda guardada al lado."""
    otra, quedan, filtro = [], [], []
    for v in ids(a):
        if a.que == "c0":
            d = a.from_runs / a.from_agent / v
            j = leer(d / "llm_response.json") or {}
            st = j.get("stages") or {}
            st = list(st.values() if isinstance(st, dict) else st)
            malo = [s for s in st if (s or {}).get("status") == "error"]
            if any(FILTRO in json.dumps(s) for s in malo):
                filtro.append(v)
            elif not j or malo or "API" in (j.get("incomplete_reason") or ""):
                q = a.from_runs / "_apartados_api"
                k = len(list(q.glob(f"{v}__*")))
                if k >= REPETICIONES:
                    quedan.append(v)
                    continue
                q.mkdir(parents=True, exist_ok=True)
                shutil.move(str(d), str(q / f"{v}__{k + 1}")) if d.exists() else (q / f"{v}__{k + 1}").mkdir()
                otra.append(v)
            continue
        d = {"modob": a.runs / "b" / "n4", "sistema": a.runs / "s" / "n3", "referencia": a.runs / "ref" / "n3ref"}[a.que] / v
        r = leer(d / "record.json")
        if not r or not r.get("rounds"):
            continue
        u = r["rounds"][-1]
        if u.get("status") != "incomplete" or not str(u.get("reason", "")).startswith("model error"):
            continue
        if FILTRO in u["reason"]:
            filtro.append(v)
            continue
        k = len(list(d.glob("record_api_*.json")))
        if k >= REPETICIONES:
            quedan.append(v)
            continue
        shutil.copy(d / "record.json", d / f"record_api_{k + 1}.json")
        r["rounds"].pop()
        for c in ("delivered_index", "delivered_round", "delivered_kind", "final_round", "final_V", "final_claim", "final_status", "system_claim", "last_V", "finished_at_utc"):
            r.pop(c, None)
        guardar(d / "record.json", r)
        otra.append(v)
    print(f"[ent] {a.que}: errores de API que se repiten: {otra or 'ninguno'}; sin solucion tras {REPETICIONES} repeticiones: {quedan or 'ninguno'}; cortados por el filtro: {filtro or 'ninguno'}")
    if a.que == "c0" and not otra and a.salida:
        a.salida.write_text("".join(v + "\n" for v in ids(a) if v not in quedan + filtro))
    return 1 if otra else 0


def cuentas(a) -> int:
    n = lambda d, f="record.json", con='"finished_at_utc"': sum(1 for p in d.glob(f"*/{f}") if con in p.read_text(errors="replace")) if d.exists() else 0
    listo = lambda d: len(list(d.glob("*/.listo"))) if d.exists() else 0
    b = a.runs / "b" / "n4"
    vueltas = sum(max(0, len(leer(p)["rounds"]) - 1) for p in b.glob("*/record.json")) if b.exists() else 0
    print(f"1 solo: medidos {listo(a.runs / 'n1')} | 4 Modo B: casos terminados {n(b)}, correcciones hechas {vueltas} | 3 pipeline: entornos {n(a.runs / 'entorno', con=chr(34) + 'cerrado' + chr(34))}, "
          f"casos {n(a.runs / 's' / 'n3')}; en nuestro entorno {n(a.runs / 'ref' / 'n3ref')} | 2 insistir: {n(a.runs / 'i' / 'n2')}")
    return 0


def main() -> int:
    if sys.argv[1:2] == ["correr"]:
        correr(sys.argv[2:])
        return 0
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("ronda0", "modob", "insistir", "pocs", "sistema", "referencia", "oficial", "juez", "repetir", "cuentas"))
    ap.add_argument("--ids-file", type=Path)
    ap.add_argument("--workspaces", type=Path)
    ap.add_argument("--runs", type=Path, default=Path("runs/ent"))
    ap.add_argument("--from-runs", type=Path, default=Path("runs/ent"))
    ap.add_argument("--from-agent", default="c0fable")
    ap.add_argument("--pocs", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--salida", type=Path)
    ap.add_argument("--que", choices=("c0", "modob", "sistema", "referencia"))
    ap.add_argument("--del-sistema", action="store_true")
    ap.add_argument("--model", default="claudecode:claude-fable-5-2")
    ap.add_argument("--models-file", type=Path, default=Path("models_v53.json"))
    ap.add_argument("--max-fix", type=int, default=10)
    ap.add_argument("--session", default="ent")
    a = ap.parse_args()
    for k in ("ids_file", "workspaces", "runs", "from_runs", "pocs", "out", "salida", "models_file"):
        if getattr(a, k):
            setattr(a, k, getattr(a, k).resolve())
    a.tools = a.workspaces / ".vul4py_tools" if a.workspaces else None
    if a.cmd in ("pocs", "juez", "repetir", "cuentas"):
        return {"pocs": pocs, "juez": juez, "repetir": repetir, "cuentas": cuentas}[a.cmd](a)
    import multiagent_limite  # noqa: F401  (agrega a multiagent las frases actuales del limite del plan)
    import multiagent as M
    cuidar(M, a.runs / "otro_modelo.jsonl", a.cmd)
    if a.cmd in ("insistir", "sistema", "referencia"):
        return asyncio.run({"insistir": insistir_, "sistema": sistema_, "referencia": referencia_}[a.cmd](a, M))
    return {"ronda0": ronda0, "modob": modob, "oficial": oficial}[a.cmd](a, M)


if __name__ == "__main__":
    sys.exit(main())
