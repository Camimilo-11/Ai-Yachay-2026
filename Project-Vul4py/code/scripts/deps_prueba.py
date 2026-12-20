#!/usr/bin/env python3
"""deps_prueba.py -- dependencias de prueba declaradas por el proyecto, para los casos nuevos
(prereg/decisiones_casos_nuevos.txt, adenda 1).

Misma regla general que la reparacion [doctor:deps] de los 100 casos originales (code/docs/README_multiagent.md:
"`pip install -e .` misses the test dependencies"), limitada a lo que el propio proyecto declara, igual para todos los
casos y sin mirar resultados de modelos:
  1. extras de prueba: [project.optional-dependencies] o setup.cfg [options.extras_require] (o claves en setup.py)
     llamados test, tests, testing, dev, develop o development -> pip install -e '.[...]'
  2. grupos de dependencias PEP 735 ([dependency-groups]) con esos mismos nombres -> sus paquetes
  3. archivos de requisitos de prueba o desarrollo (requirements*test*.txt, test-requirements*.txt,
     requirements-dev*.txt, dev-requirements*.txt, requirements/test*.txt, requirements/dev*.txt, tests/requirements*.txt)
  4. plugins de pytest que exige su configuracion: required_plugins y las opciones de addopts --cov (pytest-cov),
     -n/--numprocesses/--dist (pytest-xdist), --timeout (pytest-timeout), --asyncio-mode (pytest-asyncio)
  5. si el proyecto exige pytest 9 (minversion >= 9, o un pin de pytest >= 9 en los extras, grupos o archivos de
     requisitos que se instalan), todos sus comandos de instalacion corren sin la restriccion global pytest<9 y al
     final se instala pytest>=9 (adenda 2: en la version 1 solo se miraba minversion)
Adenda 3 (v3), tres reglas generales mas, iguales para todos los casos:
  6. version de Python: la mas baja de 3.11, 3.12, 3.13 y 3.14 cuya ultima version de parche acepte el
     requires-python del proyecto (pyproject.toml, o python_requires de setup.cfg o setup.py) (antes,
     todos con 3.11); sin requires-python o si ninguna cumple, 3.11 como antes
  7. los comandos de dependencias de prueba (todo lo que va despues de la instalacion base) no detienen el caso si
     fallan: un paquete de desarrollo que no esta en PyPI o no compila ya no tumba la instalacion (si un grupo
     falla junto se instala paquete por paquete; si los extras fallan se instala el paquete sin extras); la
     instalacion base (pip install -e .) sigue siendo obligatoria
  8. las pruebas funcionales corren con --continue-on-collection-errors: un archivo de prueba que no se puede
     importar ya no aborta toda la sesion de pytest (las pruebas del exploit no cambian)
Lee la version corregida del caso (fixed/). Escribe dataset/meta_overrides/<caso>.json con install_cmds y un _note
con lo encontrado; no toca un override existente (los casos nuevos no tienen). Solo lee y escribe JSON.

uso:  python scripts/deps_prueba.py --workspaces workspaces_nuevos --overrides dataset/meta_overrides [--dry-run]
"""
import argparse
import configparser
import glob
import json
import re
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python < 3.11
    import tomli as tomllib  # type: ignore

NAMES = {"test", "tests", "testing", "dev", "develop", "development"}
REQ_GLOBS = ["requirements*test*.txt", "test-requirements*.txt", "test_requirements*.txt", "requirements-dev*.txt",
             "requirements_dev*.txt", "dev-requirements*.txt", "requirements/test*.txt", "requirements/dev*.txt",
             "tests/requirements*.txt", "test/requirements*.txt"]
# pytest con limite inferior >= 9: pytest==9.*, pytest>=9.0.2, pytest~=9.0, pytest===9.0.3 (no pytest-cov, no pytest>=8)
PIN9 = re.compile(r"^\s*pytest\s*(\[[^\]]*\])?\s*(==|>=|~=|===)\s*(9|[1-9]\d)(\b|\.)", re.I)
FLAG_PLUGINS = [(r"(^|\s)--cov(=|\s|$)", "pytest-cov"), (r"(^|\s)(-n\s|-n\d|--numprocesses|--dist(=|\s))", "pytest-xdist"),
                (r"(^|\s)--timeout(=|\s)", "pytest-timeout"), (r"(^|\s)--asyncio-mode", "pytest-asyncio")]


def load_toml(p: Path) -> dict:
    try:
        return tomllib.loads(p.read_text(encoding="utf-8", errors="replace"))
    except Exception:  # noqa: BLE001
        return {}


def ini(p: Path) -> configparser.ConfigParser:
    c = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        c.read_string(p.read_text(encoding="utf-8", errors="replace"))
    except Exception:  # noqa: BLE001
        pass
    return c


def pytest_config(root: Path, pyproject: dict) -> dict:
    """addopts, required_plugins y minversion de la configuracion de pytest que pytest leeria."""
    out = {"addopts": "", "required_plugins": [], "minversion": ""}
    sources = []
    for name, sec in (("pytest.ini", "pytest"), (".pytest.ini", "pytest")):
        if (root / name).exists():
            sources.append(dict(ini(root / name)[sec]) if ini(root / name).has_section(sec) else {})
            break
    t = pyproject.get("tool", {}).get("pytest", {})
    if not sources and isinstance(t.get("ini_options"), dict):
        sources.append(t["ini_options"])
    if not sources and isinstance(t, dict) and t and "ini_options" not in t:
        sources.append(t)
    for name, sec in (("tox.ini", "pytest"), ("setup.cfg", "tool:pytest")):
        if not sources and (root / name).exists():
            c = ini(root / name)
            if c.has_section(sec):
                sources.append(dict(c[sec]))
    if sources:
        s = sources[0]
        ad = s.get("addopts", "")
        out["addopts"] = " ".join(ad) if isinstance(ad, list) else str(ad)
        rp = s.get("required_plugins", [])
        out["required_plugins"] = rp if isinstance(rp, list) else str(rp).split()
        out["minversion"] = str(s.get("minversion", ""))
    return out


def find(root: Path) -> dict:
    py = load_toml(root / "pyproject.toml") if (root / "pyproject.toml").exists() else {}
    extras, pkgs, reqs, plugins = [], [], [], []
    for k in (py.get("project", {}).get("optional-dependencies") or {}):
        if k.lower() in NAMES:
            extras.append(k)
    if (root / "setup.cfg").exists():
        c = ini(root / "setup.cfg")
        if c.has_section("options.extras_require"):
            extras += [k for k in c["options.extras_require"] if k.lower() in NAMES and k not in extras]
    if (root / "setup.py").exists():
        s = (root / "setup.py").read_text(encoding="utf-8", errors="replace")
        if "extras_require" in s:
            for k in sorted(NAMES):
                if re.search(r"""['"]%s['"]\s*:""" % k, s) and k not in extras:
                    extras.append(k)
    groups = py.get("dependency-groups") or {}
    for k, v in groups.items():
        if k.lower() in NAMES and isinstance(v, list):
            pkgs += [x for x in v if isinstance(x, str)]
    for g in REQ_GLOBS:
        for f in sorted(glob.glob(str(root / g))):
            r = str(Path(f).relative_to(root))
            if r not in reqs:
                reqs.append(r)
    cfg = pytest_config(root, py)
    plugins += [p for p in cfg["required_plugins"] if p and not p.startswith("#")]
    for pat, plug in FLAG_PLUGINS:
        if re.search(pat, " " + cfg["addopts"] + " ") and plug not in plugins:
            plugins.append(plug)
    mv = re.match(r"\s*(\d+)", cfg["minversion"] or "")
    declared = list(pkgs)
    opt = py.get("project", {}).get("optional-dependencies") or {}
    for k in extras:
        declared += [x for x in (opt.get(k) or []) if isinstance(x, str)]
    for r in reqs:
        try:
            declared += (root / r).read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:  # noqa: BLE001
            pass
    if (root / "setup.cfg").exists():
        c = ini(root / "setup.cfg")
        if c.has_section("options.extras_require"):
            for k in extras:
                declared += c["options.extras_require"].get(k, "").splitlines()
    pin9 = any(PIN9.search(x.split("#")[0]) for x in declared)
    return {"extras": extras, "group_pkgs": pkgs, "requirements": reqs, "plugins": plugins,
            "pytest9": bool((mv and int(mv.group(1)) >= 9) or pin9)}


PYS = ["3.11", "3.12", "3.13", "3.14"]


def python_version(root: Path) -> str:
    py = load_toml(root / "pyproject.toml") if (root / "pyproject.toml").exists() else {}
    rp = (py.get("project") or {}).get("requires-python")
    if not rp and (root / "setup.cfg").exists():
        c = ini(root / "setup.cfg")
        if c.has_section("options"):
            rp = c["options"].get("python_requires")
    if not rp and (root / "setup.py").exists():
        m = re.search(r"""python_requires\s*=\s*['"]([^'"]+)['"]""",
                      (root / "setup.py").read_text(encoding="utf-8", errors="replace"))
        rp = m.group(1) if m else None
    if not rp:
        return "3.11"
    try:
        from packaging.specifiers import SpecifierSet
        spec = SpecifierSet(rp)
    except Exception:  # noqa: BLE001
        return "3.11"
    for v in PYS:
        if spec.contains(v + ".99", prereleases=True):  # cualquier parche de la serie (>=3.13.2 -> 3.13)
            return v
    return "3.11"


def q(s: str) -> str:
    return "'" + s.replace("'", "'\"'\"'") + "'"


def commands(d: dict) -> list:
    pre = "PIP_CONSTRAINT= " if d["pytest9"] else ""
    cmds = ["python -m pip install -U pip wheel",
            pre + "pip install -e " + (q(".[" + ",".join(d["extras"]) + "]") if d["extras"] else ".")]
    opt = " || echo '[deps_prueba] dependencia opcional no instalada'"
    if d["extras"]:  # si los extras no instalan, al menos la instalacion base
        cmds[1] = cmds[1] + " || " + pre + "pip install -e ."
    cmds += [pre + "pip install -r " + q(r) + opt for r in d["requirements"]]
    extra = d["group_pkgs"] + d["plugins"]
    if extra:  # todos juntos; si fallan, uno por uno, para que un paquete roto no se lleve a los demas
        one = "; ".join(pre + "pip install " + q(x) + opt for x in extra)
        cmds.append(pre + "pip install " + " ".join(q(x) for x in extra) + " || { " + one + "; }")
    if d["pytest9"]:
        cmds.append("PIP_CONSTRAINT= pip install 'pytest>=9'" + opt)
    return cmds


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspaces", type=Path, required=True)
    ap.add_argument("--overrides", type=Path, required=True)
    ap.add_argument("--only", help="ids separados por coma")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    only = set(a.only.split(",")) if a.only else None
    n_new = n_skip = 0
    for case in sorted(p for p in a.workspaces.iterdir() if (p / "meta.json").exists()):
        if only and case.name not in only:
            continue
        out = a.overrides / f"{case.name}.json"
        if out.exists():
            n_skip += 1
            print(f"[deps] {case.name}: ya tiene override, no se toca")
            continue
        d = find(case / "fixed")
        note = ("[deps_prueba] dependencias de prueba declaradas por el proyecto: extras=%s grupos=%s requisitos=%s "
                "plugins=%s pytest9=%s" % (d["extras"], d["group_pkgs"], d["requirements"], d["plugins"], d["pytest9"]))
        pyv = python_version(case / "fixed")
        meta = json.loads((case / "meta.json").read_text(encoding="utf-8"))
        fcmd = meta.get("functional_test_cmd_base") or "pytest -q"
        if "--continue-on-collection-errors" not in fcmd:
            fcmd = fcmd + " --continue-on-collection-errors"
        note += " python=%s" % pyv
        body = {"_note": note, "set": {"install_cmds": commands(d), "python_version": pyv,
                                       "functional_test_cmd_base": fcmd}}
        print(f"[deps] {case.name}: {note}")
        if not a.dry_run:
            out.write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")
        n_new += 1
    print(f"[deps] {'(dry-run) ' if a.dry_run else ''}escritos {n_new}, con override previo {n_skip}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
