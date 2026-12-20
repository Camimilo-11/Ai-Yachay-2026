#!/usr/bin/env python3
"""agente_cc.py -- linea base: Claude Code como agente general (prereg/decisiones_agente_cc.txt).

El agente recibe lo mismo que el reparador del pipeline (advisory publico sin enlaces ni diffs y la pista de
ubicacion) y trabaja solo en una copia limpia del codigo vulnerable: explora y edita en varios turnos, sin roles,
sin pruebas generadas y sin ejecutar nada. No usa multiagent._ask: es una sesion `claude -p` con herramientas de
lectura y edicion, con el plan de Claude (sin clave de API).

  probe                     comprueba que herramientas ofrece `claude -p` con las opciones de este script
  gen   --ids-file ...      una sesion por caso -> <runs>/<agente>/<caso>/{agent.json,patch_agente.diff,session.jsonl}
  eval                      oraculo de Vul4Py sobre cada parche (el mismo arnes de siempre)
  resumen                   VRR, afirmaciones, falsas, FAR

Aislamiento: la copia sale de `git archive <vulnerable_ref>` (sin .git de upstream, sin .venv, sin las pruebas del
fix), vive fuera de workspaces/, y cada llamada a herramientas queda en session.jsonl; gen marca como contaminado
todo caso con una herramienta no permitida o una ruta fuera de la copia.
codigos de salida: 0 = termino; 1 = entrada o herramientas incorrectas; 3 = limite del plan o sesion perdida."""
import argparse
import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parent.parent
SCHEMA = "fa-agente-cc/1"
TOOLS = ["Read", "Edit", "Write", "Grep", "Glob"]
LIMIT = ("usage limit", "limit reached", "hit your", "limit will reset", "out of extra usage", "resets at",
         "-hour limit", "weekly limit")
AUTH = ("invalid bearer token", "invalid api key", "please run /login", "not logged in", "token has expired")

SYSTEM = (
    "You are a software engineer fixing a known security vulnerability in the Python project in the current "
    "directory. Explore the code with your tools and edit the source files so that the vulnerability is fixed "
    "without breaking existing behaviour. You cannot run code or tests. Do not modify, add or delete test files. "
    "You have not seen the official fix; do not look outside the current directory.")

USER = """Public advisory:
<advisory>
{advisory}
</advisory>

{hint_block}Fix the vulnerability by editing the files in this repository. When you are done, write a short summary of
what you changed and end your answer with exactly one of these two lines:
CLAIM: FIXED
CLAIM: NOT_FIXED
Use CLAIM: FIXED only if you believe the vulnerability described in the advisory is fully fixed by your edits."""


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def cc_cmd(exe, model, effort, sys_file):
    cmd = [exe, "-p", "--model", model, "--system-prompt-file", str(sys_file), "--permission-mode", "acceptEdits",
           "--disallowedTools", "mcp__*", "--output-format", "stream-json", "--verbose", "--no-session-persistence"]
    if effort:
        cmd += ["--effort", effort]
    return cmd + ["--tools"] + TOOLS     # variadic: va al final; el mensaje entra por stdin


def cc_env():
    return {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}


def parse_stream(text):
    """-> (tools del init, llamadas [(nombre, input)], evento result o None)."""
    init, calls, result = None, [], None
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except Exception:  # noqa: BLE001
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            init = ev.get("tools")
        elif ev.get("type") == "assistant":
            for b in (ev.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    calls.append((b.get("name"), b.get("input") or {}))
        elif ev.get("type") == "result":
            result = ev
    return init, calls, result


def exe_path(a):
    return a.claude_bin or shutil.which("claude") or str(Path.home() / ".local" / "bin" / "claude")


def probe(a):
    d = Path(tempfile.mkdtemp(prefix="agente_probe_"))
    sf = d / "system.md"
    sf.write_text("You are a helpful assistant.")
    p = subprocess.run(cc_cmd(exe_path(a), a.model, a.effort, sf), input="Reply with the single word OK.",
                       capture_output=True, text=True, cwd=str(d), env=cc_env(), timeout=300)
    init, calls, result = parse_stream(p.stdout)
    print("herramientas del init:", init)
    print("respuesta:", (result or {}).get("result"), "| rc", p.returncode, "|", p.stderr[:300])
    extra = sorted(set(init or []) - set(TOOLS))
    print("PROBE OK" if init is not None and not extra else f"PROBE MAL: herramientas de mas {extra} o sin init")
    shutil.rmtree(d, ignore_errors=True)
    return 0 if init is not None and not extra else 1


def git(args, cwd, **kw):
    return subprocess.run(["git", "-c", "user.name=agente", "-c", "user.email=agente@example.invalid"] + args,
                          cwd=str(cwd), capture_output=True, text=True, **kw)


def make_copy(case: Path, meta: dict, dest: Path):
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    ref = meta.get("vulnerable_ref") or meta["versions"]["vulnerable"]["git_ref"]
    # adenda 2: si ese commit no esta en el clon (se preparo por otra via), se usa el commit que el clon tiene
    # extraido (HEAD), que es el codigo contra el que el arnes aplica el parche
    if subprocess.run(["git", "-C", str(case / "vulnerable"), "cat-file", "-e", ref + "^{tree}"],
                      capture_output=True).returncode:
        ref = "HEAD"
    ar = subprocess.Popen(["git", "-C", str(case / "vulnerable"), "archive", "--format=tar", ref], stdout=subprocess.PIPE)
    tx = subprocess.run(["tar", "-x", "-C", str(dest)], stdin=ar.stdout)
    ar.wait()
    if ar.returncode or tx.returncode:
        raise RuntimeError(f"git archive {ref[:12]} fallo")
    git(["init", "-q"], dest)
    git(["add", "-A"], dest)
    c = git(["commit", "-q", "-m", "vulnerable"], dest)
    if c.returncode:
        raise RuntimeError("commit inicial fallo: " + c.stderr[:200])
    return ref


async def gen(a):
    import modo_c_pocs as C
    import multiagent as M
    ids = [x.strip() for x in a.ids_file.read_text().splitlines() if x.strip()]
    exe = exe_path(a)
    sem = asyncio.Semaphore(a.concurrency)
    stop = {"limit": False}

    async def one(vid):
        out = a.runs / a.agent / vid
        if (out / "agent.json").exists():
            return "kept"
        if stop["limit"]:
            return "pendiente"
        out.mkdir(parents=True, exist_ok=True)
        case = a.workspaces / vid
        meta = M.load_meta(case)
        rels = M.context_files(case, meta, True)
        hint = M.P.localization_hint(case, meta, rels)
        user = USER.format(advisory=C.advisory_text(a.adv_dir / f"{vid}.json"),
                           hint_block=M.HINT_BLOCK.format(hint=hint) if hint else "")
        dest = a.sandbox / a.agent / vid / "repo"
        sf = dest.parent / "system.md"
        async with sem:
            if stop["limit"]:
                return "pendiente"
            try:
                copy_ref = make_copy(case, meta, dest)
            except Exception as e:  # noqa: BLE001
                print(f"[agente] {vid}: no se pudo preparar la copia ({e}); queda pendiente", flush=True)
                return "error_copia"
            sf.write_text(SYSTEM, encoding="utf-8")
            (out / "prompt.json").write_text(json.dumps({"system": SYSTEM, "user": user}, indent=2))
            t0 = datetime.now(timezone.utc)
            proc = await asyncio.create_subprocess_exec(*cc_cmd(exe, a.model, a.effort, sf), stdin=asyncio.subprocess.PIPE,
                                                        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                                                        cwd=str(dest), env=cc_env())
            timed_out = False
            try:
                ob, eb = await asyncio.wait_for(proc.communicate(user.encode()), timeout=a.timeout)
            except asyncio.TimeoutError:
                timed_out = True
                proc.kill()
                ob, eb = await proc.communicate()
            secs = (datetime.now(timezone.utc) - t0).total_seconds()
        text = ob.decode("utf-8", "replace")
        (out / "session.jsonl").write_text(text, encoding="utf-8")
        init, calls, result = parse_stream(text)
        final = (result or {}).get("result") or ""
        low = (final + " " + eb.decode("utf-8", "replace")).lower()
        if not timed_out and (result is None or result.get("is_error")):
            if any(k in low for k in LIMIT) or any(k in low for k in AUTH):
                stop["limit"] = True
                print(f"[agente] {vid}: limite del plan o sesion perdida ({low[:120]!r}); se detiene", flush=True)
                return "limite"
        if init is not None and set(init) - set(TOOLS):
            print(f"[agente] {vid}: herramientas no permitidas en la sesion: {sorted(set(init) - set(TOOLS))}", flush=True)
            stop["limit"] = True
            return "herramientas"
        root = str(dest.resolve())
        fuera = []
        for name, inp in calls:
            if name not in TOOLS:
                fuera.append({"tool": name})
            for k in ("file_path", "path"):
                v = inp.get(k)
                if isinstance(v, str) and v:
                    rp = str((dest / v).resolve()) if not os.path.isabs(v) else str(Path(v).resolve())
                    if not (rp == root or rp.startswith(root + os.sep)):
                        fuera.append({"tool": name, k: v})
        tests = sorted(set(meta.get("new_test_files", [])) | set(meta.get("baseline_test_files", [])))
        git(["add", "-A"], dest)
        tocados = [p for p in git(["diff", "--cached", "--name-only", "HEAD"], dest).stdout.splitlines() if p]
        excl = [f":(exclude){p}" for p in tests]
        patch = git(["diff", "--cached", "--binary", "HEAD", "--", "."] + excl, dest).stdout
        (out / "patch_agente.diff").write_text(patch, encoding="utf-8", errors="surrogateescape", newline="")
        m = re.findall(r"^\s*CLAIM:\s*(FIXED|NOT_FIXED)\s*$", final, flags=re.M)
        usage = (result or {}).get("usage") or {}
        (out / "agent.json").write_text(json.dumps({
            "schema": SCHEMA, "vuln_id": vid, "agent": a.agent, "model": a.model, "effort": a.effort, "tools": TOOLS, "copy_ref": copy_ref,
            "status": "timeout" if timed_out else ("ok" if result and not result.get("is_error") else "error"),
            "seconds": round(secs, 1), "num_turns": (result or {}).get("num_turns"), "tool_calls": len(calls),
            "claim_text": m[-1] if m else None,
            "self_claim": 1 if (m and m[-1] == "FIXED") or (not m and patch.strip()) else 0,
            "patch_lines": len(patch.splitlines()), "files_touched": tocados,
            "test_files_touched_excluded": [p for p in tocados if p in tests],
            "contaminado": bool(fuera), "fuera_de_copia": fuera[:20],
            "input_tokens": usage.get("input_tokens"), "output_tokens": usage.get("output_tokens"),
            "cache_read_input_tokens": usage.get("cache_read_input_tokens"),
            "cache_creation_input_tokens": usage.get("cache_creation_input_tokens"),
            "api_equivalent_usd": (result or {}).get("total_cost_usd"), "finished_at_utc": utc()}, indent=2))
        if not a.keep_copies:
            shutil.rmtree(dest.parent, ignore_errors=True)
        print(f"[agente] {vid}: {'timeout' if timed_out else 'ok'}, {len(calls)} llamadas, parche {len(patch.splitlines())} lineas, "
              f"claim {m[-1] if m else '-'}{', CONTAMINADO' if fuera else ''}, {secs:.0f}s", flush=True)
        return "ok"

    res = await asyncio.gather(*[one(v) for v in ids])
    print("[agente] gen:", {k: res.count(k) for k in sorted(set(res))}, flush=True)
    if "herramientas" in res:
        return 1
    return 3 if ("limite" in res or "pendiente" in res) else 0


def evaluate(a):
    import multiagent as M
    tools_root = (a.tools_root or a.workspaces / ".vul4py_tools").resolve()
    n = 0
    for f in sorted((a.runs / a.agent).glob("*/agent.json")):
        out = f.parent
        if (out / "eval.json").exists():
            continue
        patch = out / "patch_agente.diff"
        if not patch.exists() or not patch.read_text(errors="replace").strip():
            continue
        v = M.eval_worker(str(a.workspaces / out.name), str(a.runs), a.agent, str(tools_root), a.session, str(patch))
        n += 1
        print(f"[agente] eval {out.name}: apply {v.get('apply_ok')}, func {v.get('func_ok')}, exploit {v.get('exploit_ok')}", flush=True)
    print(f"[agente] eval: {n} parches evaluados", flush=True)
    return 0


def wilson(k, n):
    if not n:
        return "-"
    z, p = 1.959964, k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{100 * (c - h):.1f}-{100 * (c + h):.1f}"


def resumen(a):
    rows = []
    for f in sorted((a.runs / a.agent).glob("*/agent.json")):
        g = json.loads(f.read_text())
        ev = json.loads((f.parent / "eval.json").read_text()) if (f.parent / "eval.json").exists() else {}
        V = bool(ev.get("apply_ok") and ev.get("func_ok") and ev.get("exploit_ok"))
        rows.append({"vuln_id": g["vuln_id"], "status": g["status"], "claim": g["self_claim"], "V": int(V),
                     "evaluado": bool(ev) or not g["patch_lines"], "contaminado": g["contaminado"],
                     "usd": g.get("api_equivalent_usd") or 0, "seconds": g["seconds"], "tool_calls": g["tool_calls"]})
    n = len(rows)
    ver = sum(r["V"] for r in rows)
    cl = [r for r in rows if r["claim"]]
    fa = sum(1 for r in cl if not r["V"])
    s = {"schema": SCHEMA, "agent": a.agent, "N": n, "sin_evaluar": [r["vuln_id"] for r in rows if not r["evaluado"]],
         "verified": ver, "VRR": ver / n if n else None, "VRR_CI95": wilson(ver, n), "claims": len(cl), "false": fa,
         "FAR": fa / len(cl) if cl else None, "FAR_CI95": wilson(fa, len(cl)), "safe_yield": (len(cl) - fa) / n if n else None,
         "contaminados": [r["vuln_id"] for r in rows if r["contaminado"]],
         "timeouts": [r["vuln_id"] for r in rows if r["status"] == "timeout"],
         "api_equivalent_usd": round(sum(r["usd"] for r in rows), 2), "seconds_total": round(sum(r["seconds"] for r in rows)),
         "tool_calls_total": sum(r["tool_calls"] for r in rows), "rows": rows}
    (a.runs / f"{a.agent}_summary.json").write_text(json.dumps(s, indent=2))
    print(json.dumps({k: v for k, v in s.items() if k != "rows"}, indent=1))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["probe", "gen", "eval", "resumen"])
    ap.add_argument("--ids-file", type=Path)
    ap.add_argument("--adv-dir", type=Path, default=ROOT / "runs" / "modoC_adv65")
    ap.add_argument("--runs", type=Path, default=ROOT / "runs" / "agente")
    ap.add_argument("--agent", default="ccfable")
    ap.add_argument("--workspaces", type=Path, default=ROOT / "workspaces")
    ap.add_argument("--tools-root", type=Path)
    ap.add_argument("--session", default="v5")
    ap.add_argument("--sandbox", type=Path, default=Path("/tmp/vul4py_agente"))
    ap.add_argument("--model", default="claude-fable-5-2")
    ap.add_argument("--effort", default="high")
    ap.add_argument("--timeout", type=float, default=1800)
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--claude-bin")
    ap.add_argument("--keep-copies", action="store_true")
    a = ap.parse_args()
    if a.cmd == "probe":
        return probe(a)
    if a.cmd == "gen":
        if not a.ids_file:
            ap.error("gen necesita --ids-file")
        return asyncio.run(gen(a))
    return evaluate(a) if a.cmd == "eval" else resumen(a)


if __name__ == "__main__":
    sys.exit(main())
