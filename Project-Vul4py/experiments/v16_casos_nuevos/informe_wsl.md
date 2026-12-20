# Informe WSL2: preparación y prueba de 3 casos (20 de diciembre de 2026)

Claude Code ejecutó `TAREA_NOCHE_WSL.md` sin intervención. No hizo commits ni push. En REPO solo escribió este archivo. No modificó ningún script, no usó claves de API y no usó sudo.

## Sistema e instalación

- **Sistema:** Ubuntu 24.04.5 LTS sobre WSL2 (kernel 6.6.114.1-microsoft-standard-WSL2), x86_64, 12 CPU, 13 GiB de RAM y 954 GB libres en `~`.
- **Herramientas del sistema:** Python 3.12.3, git 2.43.0 y gcc 13.3.0.
- **Vul4Py:** clonado en `~/vul4py`, en el commit `f80f861012cb7b7cfeca7323be51d33e72eaf8f3`. Encima se copiaron `code/scripts`, `code/dataset` y `code/models.json`.
- **`.venv` (Python 3.12.3):** pip 26.3.1, openai 3.58.0, uv 0.11.32, anthropic 2.14.0, qdrant-client 1.20.0, fastembed 0.9.1 y matplotlib 3.11.2.
- **Entornos de cada caso:** Vul4Py los crea solo. Bajó micromamba y creó Python 3.11.18. Las pruebas usan pytest 8.4.2, por la restricción `pytest<9`.

## Prueba de 3 casos (`dataset/nuevos_prueba3.csv`)

El comando del paso 5 corrió de principio a fin y llegó a `ENVIRONMENT READY`, sin errores atribuibles a WSL. Resultado: 1 caso OK y 2 UNEXPECTED, con 1 válido para el oráculo.

| Caso | Escaneo | Oráculo | Causa |
|---|---|---|---|
| CVE-2026-77387 (geopy) | OK desde la ronda 2, después de auto_skip | VÁLIDO | Funcionales: 196/0/0/11 en la versión vulnerable y 198/0/0/11 en la corregida. Exploit: 27/1/0/0 en la vulnerable y 28/0/0/0 en la corregida. Quedó en la muestra piloto. |
| CVE-2026-48705 (MONAI) | UNEXPECTED, código de salida -1 en las cuatro corridas | — | La instalación editable de la versión vulnerable falla con `AttributeError: module 'torch.jit' has no attribute 'interface'` (en `monai/networks/nets/dints.py`). pip instala un torch actual, en el que esa API ya no existe. Falta un override de época, con un torch antiguo. Es un problema del caso. |
| CVE-2026-73262 (prowler) | UNEXPECTED, código de salida -1 en las cuatro corridas | — | Las dos versiones se instalan bien, pero las pruebas nunca arrancan. `run_functional` pasa las 2039 rutas de `baseline_test_files` en un único `sh -c` de 221 KB. Linux limita cada argumento a 128 KiB, así que el comando da `OSError: [Errno 7] Argument list too long` y queda en -1. Reproduje el error a mano. Es un límite del kernel Linux, no de WSL, y en una instancia Ubuntu pasaría igual. Es un problema del caso, por el tamaño de su suite. |

Ver:

- `~/vul4py/runs/build_prueba.log`
- `~/vul4py/workspaces_prueba/scan_report.tsv`
- `~/vul4py/runs/preflight_prueba/oracle_report.tsv`
- `~/vul4py/runs/preflight_prueba/environment.txt`

## Los 45 casos

Lanzados, porque el script corrió completo:

```
cd ~/vul4py && source .venv/bin/activate
CSV=dataset/nuevos_lote1.csv WS=workspaces_nuevos PREFLIGHT_DIR=runs/preflight_nuevos nohup bash scripts/build_environment.sh "$(nproc)" 3 > runs/build_nuevos.log 2>&1 &
```

Empezó el 20 de diciembre a las 10:43 UTC, con el PID 9077. Para seguir el avance, mira `~/vul4py/runs/build_nuevos.log`. Al terminar, los resultados quedan en `~/vul4py/runs/preflight_nuevos/`.

## Errores, avisos y correcciones

- **No hice ninguna corrección:** no cambié scripts ni variables de entorno, aparte de las que indicaba la tarea.
- **Suspensión de Windows:** a las 08:19 UTC la PC o WSL se suspendió durante unas 2 h. Los procesos se pausaron y después siguieron sin errores, pero el tiempo real se alargó. Para los 45 casos conviene desactivar la suspensión de Windows mientras dure la construcción.
- **La red es el cuello de botella:** clonar MONAI y prowler tomó unos 30 min. La instalación de MONAI descargó varios GB, entre ellos torch.
- **Casos parecidos a prowler:** es probable que otros casos con suites muy grandes caigan en el mismo límite de 128 KiB. Si se quiere arreglar, hay dos formas, a decidir:
  - Un override que reduzca `baseline_test_files` a directorios en vez de archivos.
  - Un `functional_test_cmd_base` que lea las rutas de un archivo.
- **Casos parecidos a MONAI:** los casos con torch antiguo necesitan un override de época que fije la versión de torch.
