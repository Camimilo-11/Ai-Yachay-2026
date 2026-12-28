#!/usr/bin/env python3
"""entorno_sistema.py -- el sistema arma su propio entorno, como una persona que llega nueva al proyecto (prereg/decisiones_entorno.txt, parte 2).

  armar    por caso, el modelo lee la documentacion y la configuracion del proyecto en la version vulnerable y escribe una receta: version de
           Python, ordenes de instalacion y como correr las pruebas. La receta se ejecuta desde cero; el modelo recibe lo que paso y la corrige,
           hasta VUELTAS recetas. Queda la que mas pruebas pasa. Las pruebas que ya fallan sin haber tocado nada se apartan.
  estado   una linea por caso

Lo que el modelo NO recibe: el aviso, el arreglo oficial, las pruebas del arreglo, ni nada de como se armo el caso a mano. Solo se le dice en que
archivos esta el codigo que se va a cambiar, lo mismo que ya sabe el que repara. No tiene herramientas: escribe la receta y este script la ejecuta,
con una carpeta personal aparte y sin claves en el entorno.

Comprobaciones mecanicas, sin mirar la version corregida: el proyecto se usa desde esta copia y no desde una publicada; no cambia ningun archivo
del proyecto; corre y pasa al menos una prueba.

uso (desde ~/vul4py): ver scripts/run_entorno.sh. Codigos: 0 termino; 2 hubo errores de API (relanzar); 3 limite del plan o sin sesion"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

SCHEMA = "fa-entorno-sistema/1"
VUELTAS, LECTURAS = 6, 2                    # recetas que se ejecutan y veces que puede pedir mas archivos
MINUTOS, SEG_PRUEBAS, SEG_ORDEN = 15, 1200, 1800   # lo que se le pide, lo que se le deja, y el tope de cada orden de instalacion
REPETICIONES = 2                            # errores de API: cuantas veces se vuelve a intentar un caso
PYTHONS = ("3.9", "3.10", "3.11", "3.12", "3.13", "3.14")
TOPE_TEXTO, TOPE_ARCHIVO = 110_000, 12_000

SYSTEM = (
    "You are a software engineer who has just cloned a Python project you have never worked on. Your job is to set up a working "
    "development environment, so that the project's own tests run against the source code in this folder. You cannot run commands "
    "yourself: you write a recipe, it is executed exactly as written in a clean copy, and you are told what happened.")

USER = """The project is checked out at one commit. Nothing is installed yet.

The code that will be changed later is in:
{donde}

What is in the repository:
{arbol}

{docs}

The machine: Linux (Ubuntu), {cpu} CPUs, {ram} GB of memory. There is no root access (no sudo, no apt), no Docker, no GPU, no browser and no
database server or other service. pip, uv, git, gcc and g++ are available, and PyPI can be reached. Python versions you can choose: {pythons}.

Write the recipe as one JSON object in a ```json block:
{{
  "python_version": "3.12",
  "install_cmds": ["first command", "second command"],
  "test_cmd": "python -m pytest -q",
  "test_paths": ["tests"],
  "notes": "one or two sentences"
}}

Rules:
- install_cmds run in order with /bin/sh, each one from the root of the repository. A new, empty virtual environment for that Python version is
  already active in .venv (VIRTUAL_ENV is set, and it has pip and pytest). With uv, use `uv pip install --python "$VIRTUAL_ENV/bin/python" ...`
  or `uv sync --active`.
- Install the project from this folder in editable (development) mode, so that later changes to its source take effect without installing again.
  Never install a published version of the project itself.
- Do not change files that git tracks. Do not use paths outside the repository. Download only through pip or uv.
- test_cmd is a pytest command WITHOUT paths; options and environment variables are fine (for example `FOO=1 python -m pytest -q -n 4`). It runs
  from the root of the repository, with the paths in test_paths added at the end.
- test_paths are the test files or folders to run. They must include the tests for the code that will be changed. Use the project's whole test
  suite if it can finish in {minutos} minutes on this machine; otherwise, the part of it closest to that code.
- Leave out tests that need the network, a service, a browser or a GPU with pytest options (-m, -k, --ignore, --deselect).

If you need to read other files first, answer instead with {{"read": ["path", "..."]}} in a ```json block: at most 8 files, and you can do it
{lecturas} times.
"""

VUELTA = """{resultado}

Nobody has changed the project's code yet, so a test that fails now fails because of the environment or because it was already broken. If a better
environment would make more tests run or pass, answer with the complete new recipe in a ```json block (all the fields, not only what changes). If
what is left cannot be fixed on this machine, answer with {{"done": true}} in a ```json block: the tests that still fail will be set aside and the
best recipe so far will be used. Recipes left: {quedan}.
"""

LEIDO = """{archivos}

Now answer with the recipe{otra}."""


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def guardar(p: Path, x: Any) -> None:
    t = p.with_name(p.name + ".tmp")
    t.write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")
    t.replace(p)


# ------------------------------------------------------------------ lo que ve el modelo
def git_archivos(vuln: Path) -> List[str]:
    q = subprocess.run(["git", "-C", str(vuln), "ls-files", "-z"], capture_output=True, check=True)
    return sorted(x for x in q.stdout.decode("utf-8", "replace").split("\0") if x)


def es_prueba(p: str) -> bool:
    b = p.rsplit("/", 1)[-1]
    return b.endswith(".py") and (b.startswith("test_") or b.endswith("_test.py") or b in ("tests.py", "test.py"))


def arbol(fs: List[str]) -> str:
    L = ["Files at the root: " + ", ".join(f for f in fs if "/" not in f)[:2500]]
    c = Counter("/".join(f.split("/")[:k]) for f in fs for k in (1, 2) if f.count("/") >= k)
    L.append("Folders (files inside): " + ", ".join(f"{d}/ ({n})" for d, n in sorted(c.items()))[:6000])
    t = Counter(f.rsplit("/", 1)[0] if "/" in f else "." for f in fs if es_prueba(f))
    L.append("Folders with test files (test files directly inside): " + ", ".join(f"{d}/ ({n})" for d, n in sorted(t.items()))[:6000])
    return "\n".join(L)


CONFIG = ("pyproject.toml", "setup.cfg", "setup.py", "tox.ini", "noxfile.py", "pytest.ini", "makefile", "justfile", "taskfile.yml", "conftest.py",
          ".python-version", "environment.yml", "environment.yaml", ".gitmodules", "hatch.toml", "pixi.toml")
GUIA = re.compile(r"(agents|claude|contributing|contribute|develop|development|developing|developer|hacking|testing|install|installing)[\w-]*\.(md|rst|txt)$")
REQ = re.compile(r"[\w.-]*requirements[\w.-]*\.(txt|in)$")
CI = re.compile(r"\b(pytest|tox|nox|hatch|make |uv run|unittest)\b")


def orden(p: str, vuln: Path, cerca: set) -> Optional[int]:
    """Que archivos se le mandan y en que orden (None: no se manda). `cerca` son las carpetas que contienen el codigo que se va a cambiar."""
    b, d = p.rsplit("/", 1)[-1].lower(), p.rsplit("/", 1)[0] if "/" in p else ""
    raiz, alla = d == "", d in cerca
    if b in CONFIG:
        return 0 if raiz else 1 if alla else 7 if p.count("/") <= 2 and b in ("pyproject.toml", "conftest.py", "setup.py") else None
    if GUIA.match(b) and p.count("/") <= 2:
        return 2 if raiz or alla else 5
    if p.startswith((".github/workflows/", ".circleci/")) and b.endswith((".yml", ".yaml")) or b == ".gitlab-ci.yml":
        try:
            t = (vuln / p).read_text(errors="replace")
        except OSError:
            return None
        return None if not CI.search(t) else 3 if re.search(r"test|\bci\b|master|main|check|python|unit", b) else 8
    if (REQ.match(b) or "/requirements/" in f"/{p}" and b.endswith((".txt", ".in"))) and p.count("/") <= 3:
        return 4 if raiz or alla or p.count("/") == 1 else 6
    if b.startswith("readme") and (raiz or alla):
        return 5
    return None


def recorta(t: str, tope: int) -> str:
    return t if len(t) <= tope else t[:int(tope * .75)] + f"\n[... {len(t) - tope} characters omitted ...]\n" + t[-int(tope * .25):]


def lee(vuln: Path, p: str, tope: int = TOPE_ARCHIVO) -> str:
    f = (vuln / p).resolve()
    if not str(f).startswith(str(vuln.resolve()) + os.sep) or ".git" in Path(p).parts or ".venv" in Path(p).parts:
        return f"--- FILE: {p} ---\n[not a file of this repository]\n--- END FILE ---"
    if not f.is_file():
        return f"--- FILE: {p} ---\n[{'it is a folder: ' + ', '.join(sorted(x.name for x in f.iterdir())[:80]) if f.is_dir() else 'it does not exist'}]\n--- END FILE ---"
    return f"--- FILE: {p} ---\n{recorta(f.read_text(encoding='utf-8', errors='replace').rstrip(), tope)}\n--- END FILE ---"


def material(vuln: Path, donde: List[str]) -> Dict[str, Any]:
    fs = git_archivos(vuln)
    cerca = {"/".join(f.split("/")[:k]) for f in donde for k in range(1, f.count("/") + 1)}
    cola = sorted(((o, p.count("/"), p) for p in fs for o in [orden(p, vuln, cerca)] if o is not None))
    partes, usados, total = [], [], 0
    for _, _, p in cola:
        t = lee(vuln, p, 6000 if p.lower().rsplit("/", 1)[-1].startswith("readme") else TOPE_ARCHIVO)
        if total + len(t) > TOPE_TEXTO:
            continue
        partes.append(t)
        usados.append(p)
        total += len(t)
    ram = int(re.search(r"MemTotal:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) // 1024 ** 2
    return {"texto": USER.format(donde="\n".join(f"- {p}" for p in donde), arbol=arbol(fs), docs="\n\n".join(partes), cpu=os.cpu_count(), ram=ram,
                                 pythons=", ".join(PYTHONS), minutos=MINUTOS, lecturas=LECTURAS), "archivos": usados}


# ------------------------------------------------------------------ la receta
_ORDEN = r"(?:^|[;&|(`\n]|\bthen\b|\bdo\b|\belse\b|\bxargs\b|\bexec\b)\s*(?:[A-Za-z_]\w*=\S*\s+)*(?:env\s+)?"      # donde empieza una orden: `pip install docker` no es la orden docker
PROHIBIDO = [(re.compile(x), m) for x, m in (
    (_ORDEN + r"(?:sudo|su|apt|apt-get|aptitude|dnf|yum|pacman|apk|brew|snap|conda|mamba|micromamba)\b(?![-.])", "there is no root access and no system package manager"),
    (_ORDEN + r"(?:docker|podman|docker-compose|systemctl|service)\b(?![-.])", "there is no Docker and there are no services"),
    (_ORDEN + r"(?:curl|wget|aria2c)\b(?![-.])", "downloads are allowed only through pip or uv"),
    (_ORDEN + r"git\s+(?!(?:(?:-c|-C)\s+\S+\s+)*(?:submodule|config|tag|lfs)\b)", "with git, only `git submodule`, `git config`, `git tag` and `git lfs` are allowed"),
    (_ORDEN + r"(?:rm|mv|kill|pkill|killall|crontab|ssh|scp|chown|reboot|shutdown)\b(?![-.])", "this command is not allowed"),
    (r"(?:^|[\s=\"'(:>])/(?:home|mnt|root|etc|var|opt|media|srv)\b", "paths outside the repository are not allowed"),
    (r"(?:^|[\s=\"'(:/>])\.\.(?:/|\s|$)", "paths outside the repository are not allowed"))]


def normal(n: str) -> str:
    return re.sub(r"[-_.]+", "-", n).lower()


def nombres_propios(vuln: Path) -> set:
    """Con que nombre se publica el proyecto (o cada uno de sus paquetes): esos no se instalan de PyPI."""
    out = set()
    for p in git_archivos(vuln):
        b = p.rsplit("/", 1)[-1]
        if b not in ("pyproject.toml", "setup.cfg", "setup.py") or p.count("/") > 3 or es_prueba(p) or "/tests/" in f"/{p}":
            continue
        t = (vuln / p).read_text(encoding="utf-8", errors="replace")
        rx = r"^\s*name\s*=\s*[\"']([\w.-]+)[\"']" if b == "pyproject.toml" else r"^\s*name\s*=\s*([\w.-]+)\s*$" if b == "setup.cfg" else r"\bname\s*=\s*[\"']([\w.-]+)[\"']"
        corte = re.split(r"^\[(?!project\]|tool\.poetry\])", t, flags=re.M)[0] if b == "pyproject.toml" and t.lstrip().startswith("[project]") else t
        if b == "pyproject.toml":
            m = re.search(r"^\[(?:project|tool\.poetry)\]\s*$(.*?)(?=^\[|\Z)", t, flags=re.M | re.S)
            corte = m[1] if m else ""
        out |= {normal(x) for x in re.findall(rx, corte, flags=re.M)}
    return out


def rechazo(cmd: str, propios: set) -> Optional[str]:
    for rx, m in PROHIBIDO:
        if rx.search(cmd):
            return m
    if re.search(r"\b(pip|uv)\b.*\b(install|add)\b", cmd):
        try:
            tk = shlex.split(cmd, comments=True)
        except ValueError:
            return "the quotes do not match"
        for i, t in enumerate(tk):
            u = re.search(r"(?:git\+|https?://)\S*/([\w.-]+?)(?:\.git)?(?:[@#]\S*)?$", t)
            if u and normal(u[1]) in propios:
                return "it installs the project itself from the network instead of this folder"
            m = re.match(r"([A-Za-z0-9][\w.-]*)(\[[^\]]*\])?\s*(@.*|[<>=!~;].*)?$", t)
            if m and normal(m[1]) in propios and not t.startswith(("-", ".", "/")) and (i == 0 or tk[i - 1] not in (
                    "-e", "--editable", "--extra", "--group", "--package", "--only-group", "--no-emit-package", "--python", "-p", "-o", "--extra-index-url", "-C", "cd", "--project", "--directory")) \
                    and any(x in ("install", "add") for x in tk[:i]):
                return f"it installs the published version of the project itself ({m[1]}) instead of this folder"
    return None


def leer_respuesta(md: str) -> Optional[Dict[str, Any]]:
    c = re.findall(r"```(?:json)?\s*\n(.*?)```", md or "", flags=re.S) or re.findall(r"(\{.*\})", md or "", flags=re.S)
    for t in reversed(c):
        try:
            x = json.loads(t)
        except ValueError:
            continue
        if isinstance(x, dict):
            return x
    return None


def revisar_receta(r: Dict[str, Any], vuln: Path, propios: set) -> List[str]:
    mal = []
    if str(r.get("python_version")) not in PYTHONS:
        mal.append(f"python_version must be one of {', '.join(PYTHONS)}")
    ic = r.get("install_cmds")
    if not isinstance(ic, list) or not ic or len(ic) > 25 or not all(isinstance(x, str) and x.strip() for x in ic):
        mal.append("install_cmds must be a list of 1 to 25 commands")
    else:
        mal += [f"command {i} was not run ({m}): {x[:200]}" for i, x in enumerate(ic, 1) for m in [rechazo(x, propios)] if m]
    tc = r.get("test_cmd")
    if not isinstance(tc, str) or not re.match(r"\s*([A-Za-z_]\w*=(\"[^\"]*\"|'[^']*'|\S*)\s+)*(python3?\s+(-\S+(\s+[^-\s]\S*)?\s+)*?-m\s+)?pytest(\s|$)", tc) or re.search(r"[;&|`\n]|\$\(", re.sub(r"'[^']*'|\"[^\"]*\"", "", tc)):
        mal.append("test_cmd must be a single pytest command such as `python -m pytest -q`, without paths, `cd`, `uv run`, tox or other commands")
    elif rechazo(tc, set()):
        mal.append(f"test_cmd: {rechazo(tc, set())}")
    tp = r.get("test_paths")
    if not isinstance(tp, list) or not tp or not all(isinstance(x, str) for x in tp):
        mal.append("test_paths must be a list of files or folders")
    else:
        fuera = [x for x in tp if x.startswith("/") or ".." in Path(x).parts or not (vuln / x).exists()]
        if fuera:
            mal.append(f"these test_paths do not exist in the repository: {', '.join(fuera)[:400]}")
        if any(re.search(r"[\s;&|$`'\"]", x) for x in tp):
            mal.append("test_paths cannot contain spaces or special characters")
    return mal


# ------------------------------------------------------------------ ejecutarla
def limpiar(vuln: Path, commit: str) -> None:
    """Deja la copia como recien clonada: archivos, submodulos, ramas, etiquetas y configuracion de git. Algunos proyectos crean ramas al prepararse."""
    g = lambda *x, **k: subprocess.run(["git", "-C", str(vuln), *x], capture_output=True, text=True, **k)
    logs = vuln.parent / "logs"
    logs.mkdir(exist_ok=True)
    refs = lambda: dict(x.split(" ") for x in g("for-each-ref", "--format=%(refname) %(objectname)").stdout.splitlines())
    if not (logs / "git_al_clonar.json").exists():
        guardar(logs / "git_al_clonar.json", {"refs": refs(), "config": (vuln / ".git" / "config").read_text()})
    antes = json.loads((logs / "git_al_clonar.json").read_text())
    shutil.rmtree(vuln / ".venv", ignore_errors=True)
    g("submodule", "deinit", "-f", "--all")
    g("checkout", "-f", "--detach", commit)
    g("clean", "-ffdx")
    ahora = refs()
    cambios = [f"delete {x}" for x in ahora if x not in antes["refs"]] + [f"update {x} {o}" for x, o in antes["refs"].items() if ahora.get(x) != o and x != "refs/remotes/origin/HEAD"]
    if cambios:
        g("update-ref", "--stdin", input="\n".join(cambios) + "\n")
    (vuln / ".git" / "config").write_text(antes["config"])
    (logs / "postinstall_vulnerable.tar").unlink(missing_ok=True)


def copias_en_site(vuln: Path, donde: List[str]) -> List[str]:
    """Los archivos que se van a cambiar que estan copiados en site-packages: el proyecto se instalo como copia y las pruebas no verian el cambio."""
    sitio = next(iter((vuln / ".venv" / "lib").glob("python*/site-packages")), None)
    out = []
    for p in donde if sitio else []:
        f, partes = vuln / p, p.split("/")
        for i in range(len(partes)):
            q = sitio / "/".join(partes[i:])
            if q.is_file() and not q.is_symlink() and q.resolve() != f.resolve() and q.read_bytes() == f.read_bytes():
                out.append(p)
                break
    return out


def salida(log: Path, case: Path) -> str:
    """Lo que escribio la orden, sin el encabezado del arnes ni rutas de esta maquina (llevan el identificador del aviso)."""
    t = log.read_text(errors="replace") if log.exists() else ""
    t = t.split("STDOUT:\n", 1)[-1]
    t = "\n".join(x for x in t.splitlines() if not re.match(r"(VENV_PY|VENV_PYTEST|GCC_BIN)=|\[exit -?\d+\]$", x))
    return sin_rutas(t, case).strip()


def sin_rutas(t: str, case: Path) -> str:
    for a, b in ((case / "vulnerable", "/repo"), (case / "personal", "/home/dev"), (case, "/work")):
        t = t.replace(str(a), b)
    return t.replace(".vul4py_tools/pyenvs", ".python")


def casos_junit(j: Path) -> List[Dict[str, str]]:
    try:
        r = ET.parse(j).getroot()
    except (ET.ParseError, OSError):
        return []
    out = []
    for c in r.iter("testcase"):
        f = c.find("failure") if c.find("failure") is not None else c.find("error")
        if f is None:
            continue
        m, t = " ".join((f.get("message") or "").split()), (f.text or "").strip()
        if not m or m.startswith(("collection failure", "failed on setup", "failed on teardown")):      # ahi el motivo esta en la ultima linea E de la traza
            m = next((x[2:].strip() for x in reversed(t.splitlines()) if x.startswith("E ")), m or t[-200:])
        out.append({"id": f"{c.get('classname', '')}::{c.get('name', '')}".strip(":"), "que": m[:260], "texto": t[-1100:]})
    return out


def ejecutar(a, V, v: str, receta: Dict[str, Any], commit: str, meta0: Dict[str, Any], donde: List[str]) -> Dict[str, Any]:
    """Deja vulnerable/ recien instalado con esta receta y corre las pruebas del proyecto. No mira la version corregida."""
    import postinstall
    case = (a.workspaces / v).resolve()
    vuln, logs, t0 = case / "vulnerable", case / "logs", time.time()
    logs.mkdir(exist_ok=True)
    for x in list(logs.glob("setup_vulnerable_*")) + list(logs.glob("functional_vulnerable.*")):
        x.unlink()
    limpiar(vuln, commit)
    shutil.rmtree(case / "personal", ignore_errors=True)
    (case / "personal").mkdir()
    meta = {**meta0, "python_version": str(receta["python_version"]), "install_cmds": receta["install_cmds"],
            "functional_test_cmd_base": receta["test_cmd"].strip(), "baseline_test_files": receta["test_paths"]}
    guardar(case / "meta.json", meta)
    r: Dict[str, Any] = {"instalo": False, "toco": [], "copias": 0, "pruebas": None}
    try:
        V.create_and_install(a.tools, vuln, meta, logs)
        r["instalo"] = True
    except Exception as e:  # noqa: BLE001
        n = len(list(logs.glob("setup_vulnerable_*.log")))
        f = logs / f"setup_vulnerable_{n - 1}.log" if n else logs / "bootstrap_vulnerable.log"
        tope = "[TIMEOUT after" in f.read_text(errors="replace")[:3000] if f.exists() else False
        r.update(orden=n, seg_instalar=round(time.time() - t0), tope=tope, error=(salida(f, case) or sin_rutas(str(e), case))[-5000:])
        return r
    r["seg_instalar"] = round(time.time() - t0)
    st = subprocess.run(["git", "-C", str(vuln), "status", "--porcelain", "--untracked-files=no", "--ignore-submodules=dirty"], capture_output=True, text=True).stdout
    r["toco"] = [x[3:] for x in st.splitlines()][:20]
    if subprocess.run(["git", "-C", str(vuln), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() != commit:
        r["toco"].append("(the commands moved the repository to another commit)")
    if r["toco"]:
        return r
    c = copias_en_site(vuln, donde)
    r["copias"], r["copias_ejemplo"] = len(c), c[:5]
    if c:
        return r
    postinstall.snapshot(vuln, logs)
    r["pruebas"] = correr_pruebas(a, V, vuln, meta, logs)
    return r


def correr_pruebas(a, V, vuln: Path, meta: Dict[str, Any], logs: Path) -> Dict[str, Any]:
    t0 = time.time()
    rc = V.run_functional(a.tools, vuln, meta, logs, timeout=SEG_PRUEBAS)
    j = V._parse_junit(logs / "functional_vulnerable.junit.xml")
    x: Dict[str, Any] = {"rc": rc, "seg": round(time.time() - t0)}
    if j is None:
        x["salida"] = salida(logs / "functional_vulnerable.log", vuln.parent)[-5000:]
        return x
    x.update({k: j[k] for k in ("passed", "failed", "errored", "skipped")})
    x["fallan"] = [{k: sin_rutas(y, vuln.parent) for k, y in c.items()} for c in casos_junit(logs / "functional_vulnerable.junit.xml")]
    return x


def cuenta(r: Optional[Dict[str, Any]]) -> tuple:
    """Para elegir la mejor receta: mas pruebas que pasan; si empatan, menos que fallan."""
    p = (r or {}).get("pruebas") or {}
    return (p.get("passed", -1), -(p.get("failed", 0) + p.get("errored", 0)))


def contar(r: Dict[str, Any]) -> str:
    """El resultado en palabras, para el modelo."""
    if r.get("mal"):
        return "Your recipe was NOT executed, because it breaks the rules:\n" + "\n".join(f"- {x}" for x in r["mal"])
    L = ["Your recipe was executed in a clean copy of the repository. This is what happened:\n"]
    if not r["instalo"]:
        que = f"Installation command {r['orden']} " + (f"was stopped after {SEG_ORDEN // 60} minutes" if r.get("tope") else "failed") if r["orden"] else "The virtual environment could not be prepared"
        return "\n".join(L + [f"{que}. End of its output:\n\n{r['error']}"])
    L.append(f"The installation finished ({r['seg_instalar']} seconds).")
    if r["toco"]:
        return "\n".join(L + ["But the commands changed files that git tracks, and that is not allowed: " + ", ".join(r["toco"]) + ". The tests were not run."])
    if r["copias"]:
        return "\n".join(L + [f"But the project was installed as a copy: {', '.join(r['copias_ejemplo'][:3])} is also in site-packages, and the tests would import that copy and not see later "
                              "changes to the source. The tests were not run. Install the project in editable mode."])
    p = r["pruebas"]
    if "passed" not in p:
        que = f"The test run was stopped after {SEG_PRUEBAS // 60} minutes." if p["rc"] == 124 else "None of the test_paths could be run." if p["rc"] == 999 else f"The test run ended with exit code {p['rc']} and without a report."
        return "\n".join(L + [que + " End of the output:", "", p.get("salida", "")])
    L.append(f"Tests: {p['passed']} passed, {p['failed']} failed, {p['errored']} errors, {p['skipped']} skipped, in {p['seg']} seconds.")
    if p["fallan"]:
        g: Dict[str, List[Dict[str, str]]] = {}
        for c in p["fallan"]:
            g.setdefault(re.sub(r"0x[0-9a-f]+|\d{3,}|/tmp/\S+", "*", c["que"]), []).append(c)
        orden_ = sorted(g.items(), key=lambda kv: -len(kv[1]))
        L.append("\nWhat fails, grouped by message:")
        L += [f"- {len(cs)} x {q}\n    for example {cs[0]['id']}" for q, cs in orden_[:15]]
        if len(orden_) > 15:
            L.append(f"- and {len(orden_) - 15} other messages")
        L.append("\nDetail of the first ones:")
        L += [f"{cs[0]['id']}\n" + "\n".join("    " + x for x in cs[0]["texto"].splitlines()[-18:]) for _, cs in orden_[:4]]
    return "\n".join(L)


def cerrar(a, V, v: str, rec: Dict[str, Any], commit: str, meta0: Dict[str, Any]) -> None:
    """Se queda con la mejor receta y aparta lo que falla sin haber tocado nada, hasta 3 veces."""
    from auto_skip import append_deselects, collect_failing
    case = (a.workspaces / v).resolve()
    vuln, logs = case / "vulnerable", case / "logs"
    hechas = [x for x in rec["vueltas"] if "receta" in x and not x["resultado"].get("mal")]
    mejor = max(hechas, key=lambda x: (cuenta(x["resultado"]), x["n"]), default=None)
    rec.update(logrado=False, motivo="", elegida=None, apartadas=[], cerrado=utc())
    if mejor is None or cuenta(mejor["resultado"])[0] < 1:
        rec["motivo"] = "ninguna receta llego a pasar una prueba"
        return
    r = mejor["resultado"] if mejor is hechas[-1] else ejecutar(a, V, v, mejor["receta"], commit, meta0, rec["donde"])
    meta = json.loads((case / "meta.json").read_text())
    base, ap, p = meta["functional_test_cmd_base"], [], r["pruebas"] or {}
    import postinstall
    for _ in range(4):
        if "passed" not in p or p["passed"] < 1:
            rec["motivo"] = "al repetir la receta elegida las pruebas ya no corren"
            return
        if not p["failed"] + p["errored"]:
            break
        nuevas = [x for x in collect_failing(logs / "functional_vulnerable.junit.xml", vuln) if x not in ap]
        if not nuevas:
            rec["motivo"] = "hay pruebas que fallan y no se pueden apartar por su nombre"
            return
        ap += nuevas
        meta["functional_test_cmd_base"] = append_deselects(base, ap)
        guardar(case / "meta.json", meta)
        postinstall.restore(vuln)
        p = correr_pruebas(a, V, vuln, meta, logs)
    else:
        rec["motivo"] = "siguen fallando pruebas despues de apartarlas tres veces"
        return
    rec.update(logrado=True, elegida=mejor["n"], apartadas=sorted(ap), pasan=p["passed"], seg_pruebas=p["seg"], cerrado=utc(),
               orden_pruebas=meta["functional_test_cmd_base"], carpetas=meta["baseline_test_files"], python=meta["python_version"])


def personal(V, donde: Path) -> None:
    """Las ordenes de la receta y las pruebas corren con una carpeta personal aparte y con tope de tiempo."""
    antes = V.run_in_venv

    def corre(tools_root, cmd, proj_dir, logfile, check, extra_pythonpath=None, timeout=None):
        casa = Path(proj_dir).resolve().parent / "personal"
        casa.mkdir(exist_ok=True)
        c = shlex.quote(str(casa))
        return antes(tools_root, f"export HOME={c} XDG_CONFIG_HOME={c}/.config XDG_CACHE_HOME={c}/.cache; unset XDG_DATA_HOME PIP_CONSTRAINT; {cmd}",
                     proj_dir, logfile, check, extra_pythonpath=extra_pythonpath, timeout=timeout or SEG_ORDEN)
    V.run_in_venv = corre


async def armar(a) -> int:
    import multiagent_limite  # noqa: F401  (agrega a multiagent las frases actuales del limite del plan)
    import eval_harness  # noqa: F401  (con VUL4PY_CLEAN_ENV=1, las ordenes corren sin claves en el entorno)
    import multiagent as M
    import niveles
    import postinstall
    import vul4py as V
    V._restore_target = postinstall.restore
    personal(V, a.workspaces)
    niveles.cuidar(M, a.out.parent / "otro_modelo.jsonl", "entorno_sistema")
    margs = M.build_parser().parse_args(["--analyst", a.model, "--repairers", a.model, "--models-file", str(a.models_file), "--claudecode-limit-wait", "600", "--timeout", "1800"])
    model = M.parse_model(a.model, json.loads(a.models_file.read_text()), margs.max_tokens)
    ctx = M.Ctx(margs, {"analyst": model, "repairers": [], "jurors": []})
    fallo = 0
    for v in [x for x in a.ids_file.read_text().split() if x]:
        out = a.out / v
        rp = out / "record.json"
        rec = json.loads(rp.read_text()) if rp.exists() else None
        if rec and rec.get("cerrado"):
            continue
        case = (a.workspaces / v).resolve()
        vuln = case / "vulnerable"
        base = case / "meta_base.json"
        if not base.exists():
            shutil.copy(case / "meta.json", base)
        meta0 = json.loads(base.read_text())
        commit = subprocess.run(["git", "-C", str(vuln), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() if rec is None else rec["commit"]
        out.mkdir(parents=True, exist_ok=True)
        if rec is None:
            limpiar(vuln, commit)
            donde = M.context_files(case, meta0, True)          # los mismos archivos que ya conoce el que repara
            m = material(vuln, donde)
            rec = {"schema": SCHEMA, "caso": v, "modelo": model.spec, "commit": commit, "donde": donde, "archivos_enviados": m["archivos"], "textos_sha256": sha((SYSTEM + USER + VUELTA + LEIDO).encode()),
                   "vueltas": [], "stages": {}, "empezo": utc()}
            (out / "material.txt").write_text(m["texto"], encoding="utf-8")
            guardar(rp, rec)
        propios = nombres_propios(vuln)
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": (out / "material.txt").read_text(encoding="utf-8")}]
        for x in rec["vueltas"]:
            msgs += [{"role": "assistant", "content": (out / f"r{x['n']}.md").read_text(encoding="utf-8")}, {"role": "user", "content": x["mensaje"]}]
        while not rec.get("listo"):
            n = len(rec["vueltas"]) + 1
            recetas, lecturas = sum("receta" in x for x in rec["vueltas"]), sum("leyo" in x for x in rec["vueltas"])
            if recetas >= VUELTAS or n > VUELTAS + LECTURAS + 2:
                rec["listo"] = "se acabaron las vueltas"
                break
            if (out / f"r{n}.md").exists():
                md = (out / f"r{n}.md").read_text(encoding="utf-8")
            else:
                M.log(f"  E  entorno/{v}: vuelta {n} -> {model.spec}")
                md = await M._ask(ctx, rec, f"r{n}", "analyst", model, msgs, out)
                if md is None:
                    e = rec["stages"][f"r{n}"]["error"]
                    rec["errores_api"] = rec.get("errores_api", 0) + 1
                    if niveles.FILTRO in e or rec["errores_api"] > REPETICIONES:     # no se mide: no es que el sistema no pudiera
                        rec.update(cerrado=utc(), logrado=False, sin_medir=True, motivo=f"error de API: {e[:200]}", apartadas=[])
                    else:
                        fallo = 2
                    guardar(rp, rec)
                    break
            x = leer_respuesta(md) or {}
            y: Dict[str, Any] = {"n": n, "utc": utc()}
            if x.get("done") is True and recetas:
                rec["listo"] = "el modelo la dio por terminada"
                guardar(rp, rec)
                break
            if isinstance(x.get("read"), list) and lecturas < LECTURAS:
                y["leyo"] = [str(p) for p in x["read"]][:8]
                y["mensaje"] = LEIDO.format(archivos="\n\n".join(lee(vuln, p) for p in y["leyo"]) or "[no files]", otra="" if lecturas + 1 >= LECTURAS else ", or ask for more files once")
            else:
                y["receta"] = x
                mal = revisar_receta(x, vuln, propios)
                res = {"mal": mal} if mal else ejecutar(a, V, v, x, commit, meta0, rec["donde"])
                y["resultado"] = res
                y["mensaje"] = VUELTA.format(resultado=contar(res), quedan=VUELTAS - recetas - 1)
                p = res.get("pruebas") or {}
                if p.get("fallan"):
                    p["fallan"] = p["fallan"][:30]          # el total esta en failed y errored
                M.log(f"[entorno] {v} receta {recetas + 1}: " + ("no permitida" if mal else "no instala" if not res["instalo"] else "toco archivos" if res["toco"] else "quedo como copia" if res["copias"]
                      else f"{p.get('passed')} pasan, {p.get('failed')} fallan, {p.get('errored')} con error" if "passed" in p else f"las pruebas no terminan (codigo {p.get('rc')})"))
                if p.get("passed", 0) > 0 and not p.get("failed") and not p.get("errored"):
                    rec["listo"] = "todas las pruebas pasan"
            rec["vueltas"].append(y)
            guardar(rp, rec)
            msgs += [{"role": "assistant", "content": md}, {"role": "user", "content": y["mensaje"]}]
        if not rec.get("listo"):
            continue            # error de API: se sigue al relanzar
        cerrar(a, V, v, rec, commit, meta0)
        st = rec["stages"].values()
        rec.update(llamadas=len(st), input_tokens=sum(s.get("input_tokens") or 0 for s in st), output_tokens=sum(s.get("output_tokens") or 0 for s in st),
                   usd_equivalente=round(sum(s.get("api_equivalent_usd") or 0 for s in st), 4))
        guardar(rp, rec)
        M.log(f"[entorno] {v}: " + (f"LOGRADO, pasan {rec['pasan']} pruebas y se apartan {len(rec['apartadas'])}" if rec["logrado"] else f"NO logrado: {rec['motivo']}") + f" ({rec['listo']})")
    return fallo


def estado(a) -> int:
    for f in sorted(a.out.glob("*/record.json")):
        r = json.loads(f.read_text())
        n = sum("receta" in x for x in r["vueltas"])
        print(f"{r['caso']}: " + ("en curso" if not r.get("cerrado") else f"logrado, {r['pasan']} pruebas, {len(r['apartadas'])} apartadas" if r["logrado"] else f"no logrado ({r['motivo']})") + f"; {n} recetas")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("armar", "estado"))
    ap.add_argument("--ids-file", type=Path)
    ap.add_argument("--workspaces", type=Path, default=HERE.parent / "workspaces_sistema")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--model", default="claudecode:claude-fable-5-2")
    ap.add_argument("--models-file", type=Path)
    a = ap.parse_args()
    a.workspaces, a.out = a.workspaces.resolve(), a.out.resolve()
    a.tools = a.workspaces / ".vul4py_tools"
    sys.exit(asyncio.run(armar(a)) if a.cmd == "armar" else estado(a))
