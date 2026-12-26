#!/usr/bin/env python3
"""doctor.py -- derive the test environment a Vul4Py case needs, from the case's own files.

The public benchmark builds every case with `pip install -e .` on Python 3.11. Most failures in
the scan are therefore the project's *test* dependencies (pytest plugins named in addopts,
packages imported by conftest.py, test extras, requirements-test files) or an era mismatch
(a 2017-2022 project, or its test suite, run against 2026 versions of Python, pytest and libs).

analyze(case)      -> what the case's own files declare, unioned over vulnerable/ and fixed/
plan(case, level)  -> meta.json fields for an escalation level:
    deps   test dependencies added on top of the benchmark's install commands, latest versions
    era    same set, resolved with `uv --exclude-newer <fix date + 30 d>` on the newest CPython
           the project supported at the time (dependency versions of the fix's era)
Nothing here touches the oracle: test files, test commands and expectations are unchanged.
"""
from __future__ import annotations

import ast
import configparser
import datetime as dt
import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None

STDLIB = set(getattr(sys, "stdlib_module_names", ())) | {"__future__", "typing_extensions"}

IMPORT_TO_DIST = {
    "yaml": "PyYAML", "PIL": "Pillow", "dateutil": "python-dateutil", "OpenSSL": "pyOpenSSL",
    "jwt": "PyJWT", "Crypto": "pycryptodome", "Cryptodome": "pycryptodomex", "bs4": "beautifulsoup4",
    "sklearn": "scikit-learn", "attr": "attrs", "magic": "python-magic", "dns": "dnspython",
    "git": "GitPython", "serial": "pyserial", "zmq": "pyzmq", "cv2": "opencv-python-headless",
    "nacl": "PyNaCl", "jose": "python-jose", "multipart": "python-multipart",
    "socketio": "python-socketio", "engineio": "python-engineio", "slugify": "python-slugify",
    "kafka": "kafka-python",   # the PyPI "kafka" is an abandoned 2017 fork (self.async no longer parses)
    "dotenv": "python-dotenv", "markdown": "Markdown", "socks": "PySocks", "psycopg2": "psycopg2-binary",
    "MySQLdb": "mysqlclient", "ephemeral_port_reserve": "ephemeral-port-reserve",
    "google": "protobuf", "requests_mock": "requests-mock", "pytest_httpserver": "pytest-httpserver",
    "pytest_mock": "pytest-mock", "pytest_asyncio": "pytest-asyncio", "pytest_lazyfixture": "pytest-lazy-fixture",
    "pytest_httpx": "pytest-httpx", "pytest_benchmark": "pytest-benchmark", "pytest_django": "pytest-django",
    "pytest_timeout": "pytest-timeout", "pytest_twisted": "pytest-twisted", "pytest_trio": "pytest-trio",
    "pytest_localserver": "pytest-localserver", "pytest_subtests": "pytest-subtests",
    "pytest_codspeed": "pytest-codspeed", "inline_snapshot": "inline-snapshot", "dirty_equals": "dirty-equals",
    "pytest_examples": "pytest-examples", "_pytest": "", "pytest": "", "pkg_resources": "setuptools",
    "setuptools": "", "pip": "", "wheel": "", "jinja2": "Jinja2", "markupsafe": "MarkupSafe",
    "werkzeug": "Werkzeug", "flask": "Flask", "sqlalchemy": "SQLAlchemy", "django": "Django",
    "ruamel": "ruamel.yaml", "lxml": "lxml", "docutils": "docutils", "tomli_w": "tomli-w",
    "importlib_metadata": "importlib-metadata", "importlib_resources": "importlib-resources",
    "backports": "", "mock": "mock", "nose": "nose", "Levenshtein": "python-Levenshtein",
    "fs": "fs", "boto3": "boto3", "moto": "moto", "skimage": "scikit-image", "matplotlib": "matplotlib",
    "smart_open": "smart-open", "huggingface_hub": "huggingface-hub", "starlette": "starlette",
    "pydantic_settings": "pydantic-settings", "opentelemetry": "opentelemetry-api",
}

ADDOPT_PLUGINS = [
    (re.compile(r"^--cov"), "pytest-cov"), (re.compile(r"^--no-cov"), "pytest-cov"),
    (re.compile(r"^(-n|--numprocesses|--dist|--maxprocesses)"), "pytest-xdist"),
    (re.compile(r"^--force-sugar"), "pytest-sugar"), (re.compile(r"^--timeout"), "pytest-timeout"),
    (re.compile(r"^--benchmark"), "pytest-benchmark"), (re.compile(r"^--reruns"), "pytest-rerunfailures"),
    (re.compile(r"^--doctest-repr"), "pytest-doctest-custom"),
    (re.compile(r"^--mypy"), "pytest-mypy"), (re.compile(r"^--flake8"), "pytest-flake8"),
    (re.compile(r"^-p\s*no:"), None), (re.compile(r"^--html"), "pytest-html"),
    (re.compile(r"^--randomly"), "pytest-randomly"), (re.compile(r"^--doctest-glob|^--doctest-modules"), None),
    (re.compile(r"^--isort"), "pytest-isort"), (re.compile(r"^--black"), "pytest-black"),
    (re.compile(r"^--snapshot"), "syrupy"), (re.compile(r"^--inline-snapshot"), "inline-snapshot"),
    (re.compile(r"^--codspeed"), "pytest-codspeed"), (re.compile(r"^--ds="), "pytest-django"),
]
INI_KEY_PLUGINS = {"asyncio_mode": "pytest-asyncio", "asyncio_default_fixture_loop_scope": "pytest-asyncio",
                   "timeout": "pytest-timeout", "DJANGO_SETTINGS_MODULE": "pytest-django",
                   "django_find_project": "pytest-django", "env": "pytest-env", "trio_mode": "pytest-trio",
                   "mock_use_standalone_module": "pytest-mock", "httpserver_listen_address": "pytest-httpserver",
                   "flakes-ignore": "pytest-flakes", "anyio_backend": "anyio"}
TEST_EXTRAS = ("test", "tests", "testing", "test-dev", "tests-dev", "dev-test")
DEV_EXTRAS = ("dev", "develop", "development", "ci", "all")
REQ_GLOBS = ["requirements*test*.txt", "test*requirements*.txt", "requirements-dev*.txt", "dev-requirements*.txt",
             "requirements/test*.txt", "requirements/dev*.txt", "requirements/*test*.txt",
             "requirements/ci*.txt", "tests/requirements*.txt", "test/requirements*.txt",
             "requirements_test*.txt", "requirements_dev*.txt", "ci/requirements*.txt"]


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        return ""


def pytest_config(tree: Path) -> Dict[str, str]:
    """Merged [pytest] options from pytest.ini, tox.ini, setup.cfg, pyproject.toml."""
    out: Dict[str, str] = {}
    for name, section in (("pytest.ini", "pytest"), ("tox.ini", "pytest"), ("setup.cfg", "tool:pytest")):
        p = tree / name
        if p.exists():
            cp = configparser.RawConfigParser(strict=False)
            try:
                cp.read_string(_read(p))
                if cp.has_section(section):
                    for k, v in cp.items(section):
                        out.setdefault(k, v)
            except Exception:  # noqa: BLE001
                pass
    pp = tree / "pyproject.toml"
    if pp.exists() and tomllib:
        try:
            d = tomllib.loads(_read(pp))
            ini = d.get("tool", {}).get("pytest", {}).get("ini_options", {})
            for k, v in ini.items():
                out.setdefault(k, " ".join(v) if isinstance(v, list) else str(v))
        except Exception:  # noqa: BLE001
            pass
    return out


def plugins_from_config(cfg: Dict[str, str]) -> Set[str]:
    found: Set[str] = set()
    try:
        toks = shlex.split(cfg.get("addopts", "").replace("\n", " "))
    except ValueError:
        toks = cfg.get("addopts", "").split()
    for i, t in enumerate(toks):
        for rx, plug in ADDOPT_PLUGINS:
            if rx.search(t) and plug:
                found.add(plug)
        if t == "-p" and i + 1 < len(toks) and not toks[i + 1].startswith("no:"):
            mod = toks[i + 1].split(".")[0]
            found.add(IMPORT_TO_DIST.get(mod, mod.replace("_", "-")))
    for k in cfg:
        if k in INI_KEY_PLUGINS:
            found.add(INI_KEY_PLUGINS[k])
    for req in re.split(r"[\s,]+", cfg.get("required_plugins", "")):
        if req.strip():
            found.add(req.strip())
    return found


def extras_declared(tree: Path) -> Dict[str, List[str]]:
    extras: Dict[str, List[str]] = {}
    pp = tree / "pyproject.toml"
    if pp.exists() and tomllib:
        try:
            d = tomllib.loads(_read(pp))
            for k, v in (d.get("project", {}).get("optional-dependencies", {}) or {}).items():
                extras[k] = list(v)
            for k, v in (d.get("dependency-groups", {}) or {}).items():
                extras["group:" + k] = [x for x in v if isinstance(x, str)]
            for k, v in (d.get("tool", {}).get("pdm", {}).get("dev-dependencies", {}) or {}).items():
                extras["group:" + k] = [x for x in v if isinstance(x, str)]
            poetry = d.get("tool", {}).get("poetry", {})
            for k, v in (poetry.get("group", {}) or {}).items():
                deps = v.get("dependencies", {})
                extras["group:" + k] = [n for n in deps if n.lower() != "python"]
            if poetry.get("dev-dependencies"):
                extras["group:dev"] = [n for n in poetry["dev-dependencies"] if n.lower() != "python"]
        except Exception:  # noqa: BLE001
            pass
    sc = tree / "setup.cfg"
    if sc.exists():
        cp = configparser.RawConfigParser(strict=False)
        try:
            cp.read_string(_read(sc))
            if cp.has_section("options.extras_require"):
                for k, v in cp.items("options.extras_require"):
                    extras.setdefault(k, [x.strip() for x in v.splitlines() if x.strip()])
        except Exception:  # noqa: BLE001
            pass
    sp = tree / "setup.py"
    if sp.exists():
        try:
            mod = ast.parse(_read(sp))
            names = {}
            for node in ast.walk(mod):
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                    names[node.targets[0].id] = node.value
            for node in ast.walk(mod):
                if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) == "setup":
                    for kw in node.keywords:
                        val = names.get(kw.value.id) if isinstance(kw.value, ast.Name) else kw.value
                        if kw.arg == "extras_require" and isinstance(val, ast.Dict):
                            for k, v in zip(val.keys, val.values):
                                if isinstance(k, ast.Constant):
                                    vv = names.get(v.id) if isinstance(v, ast.Name) else v
                                    extras.setdefault(str(k.value), [e.value for e in getattr(vv, "elts", [])
                                                                     if isinstance(e, ast.Constant)])
                        if kw.arg == "tests_require":
                            extras.setdefault("tests_require", [e.value for e in getattr(val, "elts", [])
                                                                if isinstance(e, ast.Constant)])
        except Exception:  # noqa: BLE001
            pass
    return extras


def own_packages(tree: Path) -> Set[str]:
    own = {"tests", "test", "testing", "conftest"}
    for base in (tree, tree / "src", tree / "python", tree / "lib"):
        if base.is_dir():
            for p in base.iterdir():
                if p.is_dir() and (p / "__init__.py").exists():
                    own.add(p.name)
                elif p.suffix == ".py":
                    own.add(p.stem)
    return own


def imports_of(files: List[Path]) -> Set[str]:
    mods: Set[str] = set()
    for f in files:
        try:
            tree = ast.parse(_read(f))
        except Exception:  # noqa: BLE001
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    mods.add(a.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods.add(node.module.split(".")[0])
    return mods


def test_files(tree: Path, meta: dict) -> List[Path]:
    files = [tree / f for f in meta.get("baseline_test_files", []) + meta.get("new_test_files", [])]
    files += list(tree.rglob("conftest.py"))
    return [f for f in files if f.exists() and ".venv" not in f.parts]


def req_files(tree: Path) -> List[str]:
    out: List[str] = []
    root_req = tree / "requirements.txt"     # some projects keep their test tools there (starlette)
    if root_req.is_file() and re.search(r"(?im)^\s*(pytest|httpx|trio|coverage)\b", _read(root_req)):
        out.append("requirements.txt")
    for g in REQ_GLOBS:
        for p in sorted(tree.glob(g)):
            rel = str(p.relative_to(tree))
            if p.is_file() and rel not in out and not re.search(r"doc|lint|typing|mypy|release", rel, re.I):
                out.append(rel)
    return out


def local_modules(tree: Path, depth: int = 3) -> Set[str]:
    """Names a test can import from the checkout itself (tests/utils.py as `utils`, examples/ as
    `examples`): never PyPI distributions, even when PyPI has a package with that name."""
    out: Set[str] = set()
    base = len(tree.parts)
    for p in tree.rglob("*"):
        rel = p.parts[base:]
        if len(rel) > depth or any(x in (".venv", ".git", "node_modules") for x in rel):
            continue
        if p.is_dir():
            out.add(p.name)
        elif p.suffix == ".py":
            out.add(p.stem)
    return out


def analyze(case: Path) -> dict:
    meta = json.loads((case / "meta.json").read_text())
    res = {"extras": {}, "req_files": [], "plugins": set(), "imports": set(), "own": set()}
    for ver in ("vulnerable", "fixed"):
        tree = case / ver
        cfg = pytest_config(tree)
        res["plugins"] |= plugins_from_config(cfg)
        for k, v in extras_declared(tree).items():
            res["extras"].setdefault(k, v)
        for r in req_files(tree):
            if r not in res["req_files"]:
                res["req_files"].append(r)
        res["own"] |= own_packages(tree) | local_modules(tree)
        res["imports"] |= imports_of(test_files(tree, meta))
        # Libraries the FIX itself imports (often optional, inside try/except ImportError: e.g.
        # libnmap falls back to the stdlib parser when defusedxml is missing, so the fixed version
        # only behaves as fixed if defusedxml is installed).
        if ver == "fixed":
            res["imports"] |= imports_of([tree / f for f in meta.get("new_code_files", []) if (tree / f).exists()])
    third = sorted(m for m in res["imports"] if m not in STDLIB and m not in res["own"]
                   and not m.startswith("_"))
    dists = sorted({IMPORT_TO_DIST.get(m, m) for m in third} - {""})
    return {"extras": res["extras"], "req_files": res["req_files"],
            "plugins": sorted(res["plugins"]), "test_imports": third, "test_import_dists": dists}


def era_python(case: Path, prof: Optional[dict]) -> str:
    """Newest CPython <= 3.11 the project supported when the fix landed."""
    vers = [f"3.{m}" for m in range(6, 12)]
    maxc = (prof or {}).get("max_classifier") or ""
    year = int(((prof or {}).get("fix_date") or "2025")[:4])
    by_year = {2017: "3.6", 2018: "3.7", 2019: "3.7", 2020: "3.8", 2021: "3.9", 2022: "3.10"}
    cand = by_year.get(year, "3.11") if year < 2023 else "3.11"
    if maxc in vers and vers.index(maxc) < vers.index(cand):
        cand = maxc
    return cand


def era_date(prof: Optional[dict]) -> str:
    # dependencies as of the fix commit + a margin (30 days by default; ERA_MARGIN_DAYS=1 for the cases
    # where a release in that window already breaks the old test suite)
    d = dt.date.fromisoformat((prof or {}).get("fix_date") or "2025-12-31")
    return (d + dt.timedelta(days=int(os.environ.get("ERA_MARGIN_DAYS", "30")))).isoformat()


def _pip_line(pkgs: List[str]) -> List[str]:
    # one package per command so a wrong dist name cannot block the others
    return [f"python -m pip install {shlex.quote(p)} || echo 'doctor: could not install {p}'" for p in pkgs]


PIP_INSTALL = re.compile(r"(?:\bpython3? -m pip|(?<![\w./-])pip3?) install\b")


BUILD_BACKENDS = ["setuptools", "wheel", "setuptools-scm", "hatchling", "hatch-vcs", "hatch-fancy-pypi-readme",
                  "flit-core", "poetry-core", "pdm-backend", "setuptools-rust", "maturin", "scikit-build-core"]
BUILD_EXEMPT_UNTIL = "2026-11-19T00:00:00Z"


def uvify(cmd: str, uv: str) -> str:
    """Turn every `pip install` in a shell command into the dated uv equivalent."""
    if re.search(r"(?:--index-url|--extra-index-url|\s-i\s)", cmd) or not PIP_INSTALL.search(cmd):
        return cmd   # extra indexes (e.g. PyTorch CPU wheels) publish no upload dates; exact pins anyway
    out = PIP_INSTALL.sub(uv, cmd).replace(" --force-reinstall", " --reinstall")
    if re.search(r"\s(?:-e|--editable)\s", out):
        # uv installs the project and its dated deps non-editable; then the benchmark's own pip command
        # (same environment variables and flags) links the checkout, without touching the deps
        linked = PIP_INSTALL.sub(lambda m: m.group(0) + " --no-deps", cmd)
        out = re.sub(r"\s(?:-e|--editable)\s", " ", out) + " && " + linked
    return out


def plan(case: Path, level: str, prof: Optional[dict] = None, base_cmds: Optional[List[str]] = None,
         curated: bool = False) -> dict:
    a = analyze(case)
    test_extras = [e for e in a["extras"] if e.lower() in TEST_EXTRAS]
    dev_extras = [e for e in a["extras"] if e.lower() in DEV_EXTRAS]
    use_extras = [e for e in (test_extras or dev_extras[:1]) if not e.startswith("group:")
                  and e != "tests_require"]
    group_pkgs: List[str] = []
    for e, deps in a["extras"].items():
        if e.startswith("group:") and any(t in e.lower() for t in ("test", "dev")):
            group_pkgs += [d for d in deps if isinstance(d, str)]
    group_pkgs += a["extras"].get("tests_require", [])
    extra_pkgs = sorted(set(a["plugins"]) | set(a["test_import_dists"]) | set(group_pkgs))
    target = "." + (f"[{','.join(use_extras)}]" if use_extras else "")
    base = list(base_cmds or ["python -m pip install -U pip wheel", "pip install -e ."])
    if level == "deps":
        cmds = [c for c in base if not re.fullmatch(r"pip install -e \.", c.strip())]
        cmds.append(f"pip install -e {shlex.quote(target)}")
        for r in a["req_files"]:
            cmds.append(f"if [ -f {shlex.quote(r)} ]; then python -m pip install -r {shlex.quote(r)} "
                        f"|| echo 'doctor: {r} failed'; fi")
        cmds += _pip_line(extra_pkgs)
        cmds.append("pip install -e . --no-deps")  # the project itself always wins over a PyPI copy
        return {"install_cmds": cmds, "_doctor": {"level": level, **a}}
    if level == "era":
        date = era_date(prof)
        py = era_python(case, prof)
        # uv comes from the outer environment (the repository's .venv, on PATH after the case venv):
        # it has no wheels for Python 3.6/3.7, but it can install INTO those interpreters.
        # Build backends are exempt from the date (uv would otherwise need setuptools>=40.8 from 2017);
        # setuptools itself is then pinned to the date for runtime (pkg_resources, distutils shims).
        # --no-config: a project's own [tool.uv] settings (e.g. resolution = "lowest-direct") never apply
        dated = (f"uv pip install --no-config --python \"$VIRTUAL_ENV/bin/python\" --exclude-newer {date}T00:00:00Z "
                 f"--constraint \"$PIP_CONSTRAINT\"")
        uv = dated + "".join(f" --exclude-newer-package {b}={BUILD_EXEMPT_UNTIL}" for b in BUILD_BACKENDS)
        reqs = " ".join(f"$( [ -f {shlex.quote(r)} ] && echo '-r {r}' )" for r in a["req_files"])
        # pip accepts pre-releases a dependency pins exactly (betterproto==2.0.0b6); uv only on request
        extras = [f"{uv} {shlex.quote(p)} || {uv} --prerelease=allow {shlex.quote(p)} "
                  f"|| echo 'doctor: era could not install {p}'" for p in extra_pkgs]
        # Editable installs of legacy setup.py projects need setuptools>=64 (PEP 660), which old
        # interpreters cannot run: dependencies are resolved by uv non-editable, then pip links the
        # checkout in place (`setup.py develop` on old setuptools).
        tail = [f"{dated} --reinstall-package setuptools setuptools || echo 'doctor: era setuptools'",
                "python -m pip install --no-deps -e ."]
        if curated:
            # The benchmark's own install commands stay (pins, extra indexes, build steps), each pip
            # install resolved as of the same date; missing test deps are added one by one.
            # (the benchmark's commands already install and link the project: no extra `-e .` here, it
            # would drop flags such as AIOHTTP_NO_EXTENSIONS=1)
            cmds = ["python -m pip install -U pip"] + [uvify(c, uv) for c in base]
            if reqs:
                cmds += [f"{uv} {reqs} || echo 'doctor: era requirements failed'"]
            cmds += extras + tail[:1]
            py = None   # curated cases keep the benchmark's interpreter
        else:
            # ERA_PIN_PYTEST=1: also take pytest itself back to the date (uv keeps the newer pytest the
            # venv bootstrap installed); for suites whose pytest config needs the old pytest
            pin = " --reinstall-package pytest" if os.environ.get("ERA_PIN_PYTEST") == "1" else ""
            core = f"{uv}{pin} --upgrade {shlex.quote(target)} pytest {reqs}".strip()
            cmds = ["python -m pip install -U pip",
                    f"{core} || {core.replace(' --upgrade ', ' --prerelease=allow --upgrade ', 1)} || {uv} --upgrade . pytest",
                    *extras, *tail]
        out = {"install_cmds": cmds, "_doctor": {"level": level, "exclude_newer": date, "python": py,
                                                  "curated": curated, **a}}
        if py:
            out["python_version"] = py
        return out
    raise ValueError(level)


if __name__ == "__main__":
    case = Path(sys.argv[1])
    prof = None
    pj = Path(__file__).resolve().parent / "dissect.json"
    if pj.exists():
        prof = {r["vuln_id"]: r for r in json.loads(pj.read_text())}.get(case.name)
    print(json.dumps({"analysis": analyze(case),
                      "deps": plan(case, "deps", prof)["install_cmds"],
                      "era": plan(case, "era", prof)}, indent=1, default=list))
