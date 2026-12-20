# Informe: reconstruccion de los casos nuevos con dependencias de prueba (adenda 1)

Fecha: 2026-12-20. Maquina: WSL2 Ubuntu. Trabajo en ~/vul4py. No se modifico ningun script de ~/vul4py/scripts.

## Pasos y comandos

1. `pgrep -af "build_environment|scan_wrapper"` -> vacio (no corria ninguna construccion).
2. `cp REPO/code/scripts/deps_prueba.py ~/vul4py/scripts/`; `sha256sum` = `f0baf2c6e9c59fef3b990bc8b799dd14e5036656c5149ecc99e17d4f37c7f802`, **coincide** con la adenda 1.
3. `mkdir -p dataset/meta_overrides_sin_deps` y se movieron los `dataset/meta_overrides/<id>.json` con id en `nuevos_lote1.csv`:
   **13 overrides movidos**; quedan los 91 de los casos originales. **No** se borraron los `.venv` de `workspaces_nuevos` (opcional; hay ~927 GB libres).
   Se conservan `workspaces_nuevos/scan_report*.tsv` y `runs/build_nuevos.log`.
4. `nohup python scripts/prepare_robust.py --csv dataset/nuevos_lote1.csv --workspace-root workspaces_nuevos2 --jobs 4 > runs/prepare_nuevos2.log 2>&1`
   -> OK=42, ERROR=3 por cortes de red de GitHub (`curl 56 Connection reset by peer`, `early EOF`): CVE-2026-48705 (MONAI), CVE-2026-73262 (prowler), CVE-2026-111063 (aiohttp).
   Reintento: se borraron solo esas 3 carpetas incompletas y se repitio el mismo comando con `--jobs 2` (el script salta los casos existentes)
   -> `runs/prepare_nuevos2_reintento.log`: OK=3, SKIP=42, ERROR=0. **45/45 preparados** (en la primera construccion fueron 44).
   Nota: `workspaces_nuevos2/prepare_summary.tsv` quedo sobrescrito por el reintento. Luego `touch workspaces_nuevos2/prepare_done`.
5. `python scripts/deps_prueba.py --workspaces workspaces_nuevos2 --overrides dataset/meta_overrides --dry-run` (`runs/deps_prueba_dryrun.log`) y despues sin `--dry-run`
   (`runs/deps_prueba.log`): **escritos 45, con override previo 0**. Se comprobo que los 45 `meta.json` tienen exactamente los `install_cmds` del override
   (`apply_overrides` reporta applied=37: los 8 sin hallazgos quedan con `pip install -e .`, igual que el valor por defecto).
6. `CSV=dataset/nuevos_lote1.csv WS=workspaces_nuevos2 PREFLIGHT_DIR=runs/preflight_nuevos2 nohup bash scripts/build_environment.sh "$(nproc)" 3 > runs/build_nuevos2.log 2>&1 &`
   El primer intento salio enseguida con "Activate the virtual environment first"; se relanzo tras `source .venv/bin/activate`.
   Corriendo desde 2026-12-20T18:45Z (12 jobs, 3 rondas). No se vigilo.

## Aviso: conflicto con la restriccion global pytest<9

`build_environment.sh` exporta `PIP_CONSTRAINT` con `pytest<9`, y `vul4py.py` ejecuta cada `install_cmd` con `check=True`.
`deps_prueba.py` solo quita la restriccion cuando la *minversion* de pytest es >= 9 (`pytest9=True`, solo CVE-2026-119286), pero varios
grupos de dependencias fijan pytest 9 directamente. En esos casos el `pip install <grupo>` deberia fallar por resolucion imposible y el caso
quedaria INFRA_BROKEN en la instalacion (en 119286 el `pip install` del grupo va antes de la linea `PIP_CONSTRAINT= pip install 'pytest>=9'`):

| caso | requisito |
|---|---|
| CVE-2026-105748 | pytest~=9.0.3 |
| CVE-2026-112936 | pytest>=9.0.3 |
| CVE-2026-114137 | pytest==9.* |
| CVE-2026-114386 | pytest>=9.0.3 |
| CVE-2026-119286 | pytest>=9.1,<10 |
| CVE-2026-71428 | pytest>=9.0.2, <10.0.0 |
| CVE-2026-73262 | pytest==9.0.3 |
| GHSA-f858-585q-v7xp | pytest>=9.0.2 |

No se corrigio (la tarea prohibe tocar scripts y el sha256 esta fijado en la adenda). Hay que confirmarlo en `runs/build_nuevos2.log` /
`setup_*_2.log`; si se confirma, arreglarlo requiere una adenda nueva (p. ej., tratar un pin de pytest>=9 en grupos o extras como `pytest9=True`).
Tambien pueden fallar los extras o archivos de requisitos que fijen pytest 9 (no se revisaron uno por uno).

## Salida de deps_prueba (por caso)

Formato: extras / grupos PEP 735 / archivos de requisitos / plugins por configuracion / pytest9.
Sin ningun hallazgo (8): CVE-2026-132276, CVE-2026-142652, CVE-2026-58659, CVE-2026-59885, CVE-2026-67435, CVE-2026-69138, CVE-2026-75515, GHSA-3w55-933p-8pv5.

```
CVE-2026-105748: extras=[] grupos=['dprint-py==0.53.1.0', 'fastapi>=0.115', 'uvicorn>=0.30', 'prek>=0.3.10', 'tach>=0.34.0,<1', 'coverage~=7.6', 'pytest~=9.0.3', 'pytest-cov>=6.1.1', 'pytest-dependency~=0.6', 'pytest-durations~=1.6.1', 'pytest-xdist~=3.3', 'ipykernel~=6.29', 'ipywidgets~=8.1', 'nbqa~=1.9', 'python-semantic-release~=7.32', 'matplotlib>=3.10.9'] requisitos=[] plugins=[] pytest9=False
CVE-2026-107377: extras=[] grupos=['email-validator>=2.2', 'hypothesis>=6.136.6', 'hypothesis-jsonschema>=0.23.1', 'inline-snapshot>=0.34.2', 'jsonschema>=4.24', 'lxml>=5.3', 'msgspec>=0.18', 'pytest>=8.3.4', 'pytest-cov>=5', 'pytest-mock>=3.14', 'pytest-timeout>=2.4', 'pytest-xdist>=3.3.1', 'time-machine>=3.1', 'trustme>=1.2.1', 'watchfiles>=1.1'] requisitos=[] plugins=[] pytest9=False
CVE-2026-108258: extras=['test', 'dev'] grupos=[] requisitos=[] plugins=['pytest-xdist'] pytest9=False
CVE-2026-111057: extras=['dev'] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-111063: extras=[] grupos=[] requisitos=['requirements/test-common-base.txt', 'requirements/test-common.txt', 'requirements/test-ft.txt', 'requirements/test-mobile.txt', 'requirements/test.txt', 'requirements/dev.txt'] plugins=['pytest-cov', 'pytest-xdist'] pytest9=False
CVE-2026-112936: extras=[] grupos=['covdefaults>=2.3', 'diff-cover>=10.2', "exceptiongroup>=1.2; python_version<'3.11'", 'pytest>=9.0.3', 'pytest-asyncio>=1.3', 'pytest-cov>=7.1', 'pytest-mock>=3.15.1', 'pytest-randomly>=3.16', 'pytest-timeout>=2.4', 'virtualenv>=21.2'] requisitos=[] plugins=[] pytest9=False
CVE-2026-113718: extras=[] grupos=['coverage-enable-subprocess>=1', 'packaging>=26.3', 'pytest>=8.4.2', 'pytest-env>=1.1.5', "pytest-freezer>=0.4.8; platform_python_implementation=='PyPy' or platform_python_implementation=='GraalVM' or platform_python_implementation=='RustPython' or (platform_python_implementation=='CPython' and sys_platform=='win32' and python_version>='3.13')", 'pytest-mock>=3.15.1', 'pytest-randomly>=4.0.1', 'pytest-rerunfailures>=16.0.1', 'pytest-timeout>=2.4', 'pytest-xdist>=3.8', 'setuptools>=82.0.1', "time-machine>=2.19; platform_python_implementation=='CPython'", "tomli>=2.4.1; python_version<'3.11'"] requisitos=[] plugins=[] pytest9=False
CVE-2026-114134: extras=[] grupos=['pre-commit', 'pytest>=7', 'pytest-xdist>=3.0.2'] requisitos=[] plugins=[] pytest9=False
CVE-2026-114137: extras=[] grupos=['dj-database-url>=3.1.0', 'importlib-metadata<10.0', 'pytest==9.*', 'pytest-cov==7.*', 'pytest-django>=4.5.2,<5'] requisitos=[] plugins=[] pytest9=False
CVE-2026-114140: extras=['test'] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-114386: extras=[] grupos=['anyio>=4.11.0', 'trio>=0.34.0', 'asgi-lifespan>=2.1.0', 'httpx>=0.27', 'devtools>=0.12.2', 'coverage[toml]>=7.10.7', 'dirty-equals>=0.9.0', 'duckduckgo-search>=7.0.0', 'pydocket>=0.20.2', 'exa-py>=2.0.0', 'tavily-python>=0.5.0', 'markdownify>=1.2', 'inline-snapshot>=0.32.5', 'pytest>=9.0.3', 'pytest-codspeed>=4.1.1', 'pytest-examples>=0.0.18', 'pytest-mock>=3.14.0', 'pytest-pretty>=1.3.0', 'boto3-stubs[bedrock-runtime]>=1.42.63', 'pytest-xdist>=3.6.1', 'pytest-split>=0.11.0', 'pip>=26.1', 'genai-prices>=0.1.0', 'brotli>=1.2.0', 'opentelemetry-instrumentation-logging>=0.63b0', 'fastmcp>=3.3.0,<5', "beartype>=0.23.0rc2; python_version >= '3.15'", 'mcp-types>=2.0.0', 'blockbuster>=1.5.28,<1.6', 'sqlparse>=0.6.0', 'nest-asyncio>=1.6.0', 'azure-identity>=1.25.3', 'mongomock-motor>=0.0.36', 'redis>=8.1.0', 'cassetter>=0.13.0', 'hypothesis>=6.153.2'] requisitos=[] plugins=[] pytest9=False
CVE-2026-114603: extras=[] grupos=['tox', 'tox-uv>=1', 'pre-commit', 'datamodel-code-generator[http]', 'datamodel-code-generator[ruff]', 'towncrier'] requisitos=['dev-requirements.txt'] plugins=[] pytest9=False
CVE-2026-114610: extras=['dev', 'test'] grupos=[] requisitos=[] plugins=['pytest-cov'] pytest9=False
CVE-2026-116579: extras=['dev'] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-117601: extras=['tests'] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-119286: extras=[] grupos=['anyio>=4.15,<5', 'pytest>=9.1,<10', 'pytest-benchmark>=5.3,<6', 'pytest-cov>=7.1,<8', 'pytest-describe>=3.2,<4', 'pytest-timeout>=2.4,<3', 'pytest-codspeed>=5', 'tox>=4.64,<5'] requisitos=[] plugins=[] pytest9=True
CVE-2026-123369: extras=['dev'] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-132276: extras=[] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-141546: extras=['dev'] grupos=['httpx2>=2.12.0', 'pytest-asyncio>=0.25.0', 'pytest-playwright>=0.8.0'] requisitos=[] plugins=[] pytest9=False
CVE-2026-141547: extras=[] grupos=['pdm[pytest]', 'pytest-cov', 'pytest-xdist>=1.31.0', 'pytest-rerunfailures>=10.2', 'pytest-httpserver>=1.0.6'] requisitos=[] plugins=[] pytest9=False
CVE-2026-141557: extras=[] grupos=[] requisitos=['requirements-test.txt'] plugins=[] pytest9=False
CVE-2026-142652: extras=[] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-16796: extras=[] grupos=['httpx>=0.28.1', 'moto>=5.1.6', 'mypy>=1.16.1', 'pre-commit>=4.2.0', 'pytest>=8.4.1', 'pytest-asyncio>=0.24.0', 'pytest-cov>=6.0.0', 'pytest-order>=1.3.0', 'pytest-rerunfailures>=15.0', 'ruff>=0.12.0', 'websockets>=14.1', 'wheel>=0.45.1', 'strands-agents>=1.20.0', 'strands-agents-evals>=0.1.0', 'langchain>=1.0.0', 'langgraph>=1.0.0', 'langchain-mcp-adapters>=0.1.0', 'a2a-sdk[http-server]>=0.3,<1.0', 'ag-ui-protocol>=0.1.10', 'mcp-proxy-for-aws>=0.1.0'] requisitos=[] plugins=[] pytest9=False
CVE-2026-48705: extras=['testing'] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-58659: extras=[] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-59885: extras=[] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-67424: extras=['dev'] grupos=[] requisitos=[] plugins=['pytest-cov'] pytest9=False
CVE-2026-67435: extras=[] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-68520: extras=[] grupos=['codespell', 'fonttools>=4.43.0', 'gprof2dot', 'matplotlib', "memray>=1.19.2; platform_system != 'Windows'", 'memory-profiler', 'numpy>=1.22.2', 'pillow>=10.0.1', 'pre-commit', 'pyinstrument>=5.1.2', 'pyright', 'pytest', 'requirements-parser', 'reuse', 'rstcheck', 'ruff', 'selenium', 'semgrep', 'setuptools>=65.5.1', 'sphinx', 'sphinx_rtd_theme', 'webdriver-manager'] requisitos=['dev-requirements.txt'] plugins=[] pytest9=False
CVE-2026-69138: extras=[] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-69148: extras=[] grupos=['mlflow-test-plugin', 'skills', 'psutil', 'pyspark', 'opentelemetry-exporter-otlp-proto-grpc', 'opentelemetry-exporter-otlp-proto-http'] requisitos=['requirements/test-requirements.txt', 'requirements/dev-requirements.txt'] plugins=[] pytest9=False
CVE-2026-71428: extras=[] grupos=['coverage>=7.13.3, <8.0.0', 'freezegun>=1.5.5, <2.0.0', 'grpcio>=1.78.0, <2.0.0', 'pip-licenses>=5.0.0, <6.0.0', 'mypy>=1.19.1, <2.0.0', 'pydantic>=2.12.5, <3.0.0', 'pytest>=9.0.2, <10.0.0', 'pytest-cov>=7.0.0, <8.0.0', 'pytest-mock>=3.15.1, <4.0.0', 'pytest-xdist>=3.8.0, <4.0.0', 'types-click>=7.1.8, <8.0.0', 'types-Markdown>=3.10.0.20251106, <4.0.0', 'types-requests>=2.32.4.20260107, <3.0.0', 'types-tabulate>=0.9.0.20241207, <1.0.0', 'unstructured-pytesseract>=0.3.15, <1.0.0', 'weaviate-client>=4.20.1, <5.0.0', 'pytest-benchmark>=5.2.3', 'pre-commit>=4.5.1, <5.0.0'] requisitos=[] plugins=[] pytest9=False
CVE-2026-73262: extras=[] grupos=['bandit==1.8.3', 'black==26.3.1', 'coverage==7.6.12', 'docker==7.1.0', 'filelock==3.20.3', 'flake8==7.1.2', 'freezegun==1.5.1', 'mock==5.2.0', 'moto[all]==5.1.11', 'openapi-schema-validator==0.6.3', 'openapi-spec-validator==0.7.1', 'prek==0.3.9', 'pylint==3.3.4', 'pytest==9.0.3', 'pytest-cov==6.0.0', 'pytest-env==1.1.5', 'pytest-randomly==3.16.0', 'pytest-xdist==3.6.1', 'vulture==2.14'] requisitos=[] plugins=[] pytest9=False
CVE-2026-73557: extras=[] grupos=[] requisitos=['requirements/dev.txt'] plugins=[] pytest9=False
CVE-2026-75515: extras=[] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-77359: extras=['test'] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-77387: extras=['dev'] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-86049: extras=['test'] grupos=[] requisitos=[] plugins=[] pytest9=False
CVE-2026-92164: extras=[] grupos=['setuptools >=77.0.0', 'versioningit >=2.0.0,<4', 'pytest >=8.4.0', 'pytest-cov', 'pytest-trio', 'requests-mock', 'coverage[toml]', 'freezegun >=1.5.0'] requisitos=[] plugins=[] pytest9=False
CVE-2026-97688: extras=[] grupos=['anyio[trio]>=4.8.0', 'h2>=4.1.0', 'httpx>=0.28.1', 'hypercorn>=0.15.0', 'pysocks>=1.7.1', 'pytest>=8.3.4', 'pytest-socket>=0.7.0', 'pytest-timeout>=2.3.1', 'quart>=0.20.0', 'quart-trio>=0.12.0', 'trio>=0.27.0', 'cryptography>=44.0.2', 'idna>=3.10', 'pyopenssl>=25.0.0', 'trustme>=1.2.1'] requisitos=[] plugins=[] pytest9=False
GHSA-23mf-xhv8-69c2: extras=['test'] grupos=[] requisitos=['test-requirements.txt', 'requirements-dev.txt'] plugins=['pytest-cov'] pytest9=False
GHSA-3w55-933p-8pv5: extras=[] grupos=[] requisitos=[] plugins=[] pytest9=False
GHSA-9q47-3cm2-2rp8: extras=['test'] grupos=[] requisitos=[] plugins=[] pytest9=False
GHSA-f858-585q-v7xp: extras=[] grupos=['ruff>=0.15.5', 'numpy>=2.2.6', 'pytest>=9.0.2', 'httpx>=0.28.0', 'playwright>=1.58.0', 'pytest-playwright>=0.7.2', 'pytest-xdist>=3.8.0', 'maturin>=1.12.6', 'pytest-codspeed>=5,<6', 'pytest-randomly>=4.0.1'] requisitos=[] plugins=[] pytest9=False
GHSA-v853-p72q-4cfw: extras=[] grupos=['ruff', 'tox', 'tox-uv', 'hypothesis', 'pytest', 'pytest-asyncio', 'pytest-cov', 'pytest-sugar', 'python-dotenv'] requisitos=[] plugins=[] pytest9=False
escritos 45, con override previo 0
```

## Adenda 2 (2026-12-20, TAREA_DEPS2_WSL.md)

1. Se detuvo la construccion v1 (lanzada 18:45Z; iba por el primer scan, sin `scan_report*.tsv`):
   `pkill -f build_environment.sh; pkill -f scan_wrapper.py; pkill -f "workspaces_nuevos2/.*/.venv/bin/python"` -> `pgrep -af "build_environment|scan_wrapper"` vacio.
2. `cp REPO/code/scripts/deps_prueba.py ~/vul4py/scripts/`; sha256 `27ff07283a83cff5b0b962f0ff3e4b497ea87addf5b78089c31cd9f90271c81b`, **coincide** con la adenda 2.
3. 45 overrides v1 movidos a `dataset/meta_overrides_deps_v1/`; quedan los 91 originales.
4. `python scripts/deps_prueba.py --workspaces workspaces_nuevos2 --overrides dataset/meta_overrides` (`runs/deps_prueba_v2.log`): escritos 45, override previo 0.
   - Los 8 casos de la adenda 2 salen con `pytest9=True`. En todos, cada comando de instalacion lleva `PIP_CONSTRAINT=` **salvo el primero**,
     `python -m pip install -U pip wheel` (el script no lo prefija; no instala pytest, asi que no importa), y el ultimo es `PIP_CONSTRAINT= pip install 'pytest>=9'`.
   - **Otros 5 casos** tambien salen con `pytest9=True`, porque fijan pytest 9 en extras o archivos de requisitos (v1 tambien los habria roto):
     CVE-2026-111063 (requirements, pytest==9.0.3), CVE-2026-69148 (pytest==9.0.2), CVE-2026-68520 (pytest==9.1.1),
     CVE-2026-114603 (pytest==9.0.3), CVE-2026-123369 (extra dev, pytest==9.1.1). En total 13 con pytest9=True; son los 13 overrides que cambian entre v1 y v2.
5. Revision (solo lectura) de si se instala pytest despues de `install_cmds` con la restriccion:
   - `vul4py.py:create_and_install` hace un arranque `python -m pip install -U pip setuptools wheel; python -m pip install -U pytest` **antes** de
     `install_cmds` (con `PIP_CONSTRAINT` -> pytest 8.x); despues `install_cmds` lo sube a >=9. **No hay ninguna instalacion de pytest despues de `install_cmds`.**
   - `scan_wrapper.py` no instala nada (solo `postinstall.snapshot` y libera venvs). `run_in_venv` hereda el entorno y no reimpone la restriccion.
     En las rondas, el reescaneo repite la misma secuencia (`wipe_all_venvs` + `create_and_install`).
   - Conclusion: no se espera que los 13 casos sigan fallando por la restriccion de pytest.
6. Limpieza: no habia `scan_report*.tsv` (se creo `workspaces_nuevos2/_interrumpida_v1/` vacio); se borraron 6 `.venv` que quedaban;
   `runs/build_nuevos2.log` -> `runs/build_nuevos2_v1_interrumpida.log`. Siguen `prepare_done` y los 45 clones. Los checkouts tocados por el scan
   interrumpido se restauran solos: `_scan_one_cve` hace `wipe_all_venvs` y `_restore_target` (`git checkout HEAD -- .` + `git clean -fdx`) al empezar cada caso.
7. Relanzada a las 19:53Z con el mismo comando (`runs/build_nuevos2.log`). Al minuto: paso apply_overrides y empezo el scan (12 workers).
   **apply_overrides dio applied=13, no 37**: los `meta.json` ya tenian los install_cmds v1 y solo cambiaron los 13 con pytest9=True.
   Se comprobo que los 45 `meta.json` tienen exactamente los install_cmds de los overrides v2. No se vigilo la construccion.

## Adenda 3 y 3b (2026-12-20, TAREA_DEPS3_WSL.md)

1. Se detuvo la construccion v2 durante la ronda 1 (auto_skip ya habia aplicado 22 overrides):
   `pkill -f build_environment.sh; pkill -f scan_wrapper.py; pkill -f auto_skip.py; pkill -f "workspaces_nuevos2/.*/.venv/bin/python"` -> `pgrep` vacio.
   Se conservan `workspaces_nuevos2/scan_report.tsv` y `scan_report_round0.tsv` (ronda 0 v2: OK=4, UNEXPECTED=36, INFRA_BROKEN=4, NON_ORACLE=1).
2. Se copio deps_prueba.py v3 (sha256 `2f22334b…62dea2`, coincide con la adenda 3). Al leerlo se vieron dos fallos en la regla (6):
   solo leia `requires-python` de pyproject.toml, y comparaba contra X.Y.0. Se corrigieron en la **adenda 3b**: se copio la v3 final,
   sha256 `8a9f439d52865e33f03ef5fbb8a41f51b381ee4f2956e4e77a068522826fcfea`, **coincide**. Los overrides se generaron con la v3 final.
3. 45 overrides movidos a `dataset/meta_overrides_deps_v2/` (v2 + auto_skip; 22 llevan deselecciones de auto_skip). Quedan los 91 originales.
4. Comprobaciones (solo lectura), las tres se cumplen:
   a) `vul4py.py:create_and_install` toma `meta["python_version"]` (`_get_requested_python_version`, error si falta) y `ensure_python_interpreter`
      crea `<tools>/pyenvs/pyXY` con micromamba (conda-forge, `python=X.Y pip`); el venv se recrea si su version no coincide. `scan_wrapper.py` envuelve
      la misma funcion. `micromamba create --dry-run` resuelve python 3.12.16, 3.13.18 y 3.14.11. `apply_overrides.py` copia cualquier clave de `set`.
   b) `vul4py.py:run_functional` ejecuta `meta["functional_test_cmd_base"]` (+ `--junitxml` y los `baseline_test_files`).
   c) `auto_skip.py` lee el comando actual de `meta.json`, `strip_sandbox` solo quita sus propios `--deselect`, y `append_deselects` **agrega** al final
      `--deselect`/`--ignore`, asi que `--continue-on-collection-errors` se conserva. Escribe solo `set.<campo>` (y `drop.baseline_test_files`) sin borrar
      `install_cmds` ni `python_version` del override.
5. `nohup python scripts/prepare_robust.py --csv dataset/nuevos_lote1.csv --workspace-root workspaces_nuevos3 --jobs 4 > runs/prepare_nuevos3.log 2>&1`
   -> OK=45, ERROR=0 (sin fallos de red, sin reintento). `touch workspaces_nuevos3/prepare_done`.
6. `python scripts/deps_prueba.py --workspaces workspaces_nuevos3 --overrides dataset/meta_overrides` (`runs/deps_prueba_v3.log`): escritos 45, override previo 0.
   Los 45 tienen `python_version` y `functional_test_cmd_base` con `--continue-on-collection-errors`; siguen 13 con pytest9=True.
   **Version de Python: 3.11 -> 43 casos; 3.13 -> 2 casos** (CVE-2026-141546 y GHSA-v853-p72q-4cfw, `requires-python >=3.13`); ninguno con 3.12 ni 3.14.
   Comprobacion aparte: de los 43 con 3.11, 2 no declaran version (CVE-2026-142652, CVE-2026-58659) y 1 tiene un `python_requires` que no se puede
   leer sin ejecutar setup.py (CVE-2026-117601, `'>={}'.format(MIN_PYTHON_VERSION)`, con `MIN_PYTHON_VERSION = "3.10.0"`); el respaldo 3.11 es
   correcto en los tres. El resto declara una version que admite 3.11.
7. `CSV=dataset/nuevos_lote1.csv WS=workspaces_nuevos3 PREFLIGHT_DIR=runs/preflight_nuevos3 nohup bash scripts/build_environment.sh "$(nproc)" 3 > runs/build_nuevos3.log 2>&1 &`
   lanzada a las 22:33Z. Al minuto: apply_overrides `applied=45 skipped=91`, scan iniciado con 12 workers; los 45 `meta.json` coinciden con los overrides v3.
   No se vigilo la construccion.

Errores: ninguno en esta adenda (solo los dos fallos de la regla (6), corregidos en la 3b antes de generar overrides).
