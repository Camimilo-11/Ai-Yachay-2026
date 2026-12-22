# Informe: construcción del lote 2 de casos nuevos (adenda 5)

**Máquina:** PC de escritorio (no la THINKPAD). Ubuntu 24.04 en WSL2, kernel 6.6.87.2-microsoft-standard-WSL2, 12 CPU, 9 GiB de RAM para WSL
(configurado a 10 GB). REPO = `/mnt/c/Users/camilo/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py`. Trabajo en `~/vul4py`.
Fecha: 2026-12-21. No se usaron modelos ni claves de API, tampoco sudo. No se modificó ningún script.

## Preparación (pasos 1 a 4 de TAREA_NOCHE_WSL.md; los pasos 5 a 7 no se hicieron, como se pidió)

- Instalado: Python 3.12.3, git 2.43.0, gcc 13.3.0, 954 GB libres en `/`.
- Vul4Py clonado en `f80f861012cb7b7cfeca7323be51d33e72eaf8f3`.
- Copiados `code/scripts`, `code/dataset` y `code/models.json`.
- `.venv` con pip 26.3.1, openai, uv 0.11.32 y `code/requirements.txt`.
- **Finales de línea:** la copia de trabajo de REPO en Windows tiene CRLF (57 .py y 24 .sh). Con CRLF, los `.sh` fallan en bash.
  Todos los archivos copiados a `~/vul4py` están ahora en LF: ningún archivo de texto de `scripts/`, `dataset/` ni `models.json`
  contiene `\r`. `git diff --ignore-cr-at-eol` entre la copia de trabajo y HEAD está vacío en `code/`, así que el contenido es
  el mismo.
- **Hashes tras quitar CRLF:**
  - `scripts/deps_prueba.py` (LF): `8a9f439d52865e33f03ef5fbb8a41f51b381ee4f2956e4e77a068522826fcfea`. **Coincide** con la v3 final
    (adenda 3b). Con CRLF daba `f3042394…`.
  - `dataset/nuevos_lote2.csv`: aquí el caso es el contrario. El hash de la adenda 5 (`5eb95da84dd1f7c7f6cee8146e8cc2d773d40818da0bf3f6106f24843a99e20f`)
    es el del archivo **con CRLF**, tal como está en REPO, y **coincide** con él. La copia en LF que se usó da
    `6da52549fabe0de55b08ebe25192642ddf2e4450193add6f48649d17ec484d24`. El contenido es el mismo salvo los finales de línea:
    `diff --strip-trailing-cr` no muestra diferencias. Son 47 casos más la cabecera.

## Lote 2 (pasos 2 a 6 de TAREA_LOTE2_WSL.md)

1. **Paso 1 (espacio):** no aplica en esta PC, porque no existen `workspaces_nuevos` ni `workspaces_nuevos2`. No se liberó espacio.
   `df -h /` antes de clonar: 3.1 GB usados, 953 GB libres. Al lanzar la construcción: 12 GB usados, 944 GB libres.
2. **Comprobaciones:** el CSV y `deps_prueba.py` se comprobaron como se explica arriba.
3. **Clonado:** `prepare_robust.py --jobs 4` dio **OK=47, SKIP=0, ERROR=0** en unos 6 minutos y no hubo que repetir nada.
   Se creó `workspaces_nuevos3b/prepare_done`. Registro: `runs/prepare_nuevos3b.log`.
4. **deps_prueba:** dio "escritos 47, con override previo 0" (registro: `runs/deps_prueba_nuevos3b.log`).
   - Hay 47 overrides nuevos y los 91 del lote 1 no cambiaron.
   - Los 47 tienen `python_version` y `functional_test_cmd_base`. Este último es `pytest -q --continue-on-collection-errors` en todos.
   - Por versión de Python:
     - 3.11: 42 casos.
     - 3.12: 4 casos (CVE-2026-115875, CVE-2026-77331, CVE-2026-77419, CVE-2026-77604).
     - 3.14: 1 caso (CVE-2026-81513).
   - Intérpretes que creó micromamba: 3.11.18, 3.12.16 y 3.14.11.
5. **Construcción:** con **8 trabajos** en lugar de `$(nproc)`, por la poca memoria de esta PC.
   - **Primer intento (19:11Z), fallido.** El paso 2/6 `apply_overrides` dio applied=47, pero el escaneo cayó antes de empezar.
     Vul4Py descarga micromamba de `https://micro.mamba.pm/api/micromamba/linux-64/latest`, que redirige a
     `conda.anaconda.org/conda-forge/linux-64/micromamba-2.10.0-1.tar.bz2`, y ese archivo devuelve **HTTP 404**. Es un fallo de red
     o del servidor, no de WSL ni de ningún caso. Registro: `runs/build_nuevos3b_intento1_micromamba404.log`.
   - **Corrección, sin tocar scripts:** se bajó el binario oficial de micromamba 2.10.0 (la misma versión) de
     `github.com/mamba-org/micromamba-releases` a `~/vul4py/herramientas/micromamba`. Su sha256
     `443d1d661dae658b6759b11202ab3f914678e4a0fff571d27c0d574182d1b520` coincide con el `.sha256` publicado. Vul4Py lo usa con la
     variable `VUL4PY_MAMBA_EXE`, que ya existía.
   - **Segundo intento (19:13Z):**
     `VUL4PY_MAMBA_EXE=$HOME/vul4py/herramientas/micromamba CSV=dataset/nuevos_lote2.csv WS=workspaces_nuevos3b PREFLIGHT_DIR=runs/preflight_nuevos3b nohup bash scripts/build_environment.sh 8 3 > runs/build_nuevos3b.log 2>&1 &`
     Al minuto ya había pasado apply_overrides, había creado los intérpretes y había empezado el escaneo "3/6 scan (8 jobs)" de los
     47 casos. No se siguió vigilando.

## Para la siguiente sesión

- Si hay que relanzar `build_environment.sh` en esta PC (para reanudarlo), exporta antes `VUL4PY_MAMBA_EXE=$HOME/vul4py/herramientas/micromamba`
  mientras micro.mamba.pm siga dando 404.
- **Esta PC no tiene el lote 1** (`workspaces_nuevos3` ni `runs/preflight_nuevos3`). Los pasos 7 y 8 (unir ids y enlazar casos en
  `workspaces_nuevos3`) piden que ambos estén en la misma máquina: hay que traer el lote 1 aquí o llevar el lote 2 a la THINKPAD.
  Los `.venv` usan rutas absolutas bajo `/home/camilo/vul4py`, así que al moverlos habría que reconstruirlos o conservar la misma ruta.
