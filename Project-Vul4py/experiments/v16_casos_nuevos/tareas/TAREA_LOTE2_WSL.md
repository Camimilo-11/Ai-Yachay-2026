> **Los pasos 7 a 10 ya no se usan (2026-12-22).** Los casos nuevos se corren en la PC de escritorio con `preparar_nuevos.sh` y `run_nuevos_v2.sh` (prereg/decisiones_casos_nuevos.txt, adenda 6). No lances `run_nuevos.sh`.

# Tarea para Claude Code: construir el lote 2 de casos nuevos (prereg/decisiones_casos_nuevos.txt, adenda 5)

Solo cuando la construccion del lote 1 haya terminado (runs/build_nuevos3.log en el paso 6/6 y `pgrep -af build_environment` vacio).
REPO = /mnt/c/Users/THINKPAD/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py. Trabaja en ~/vul4py con `source .venv/bin/activate`.
Reglas: no modifiques ningun script; sin modelos ni claves; sin sudo; una sola construccion a la vez; nohup; no vigiles la construccion al final.

1. Espacio en disco: guarda `workspaces_nuevos/scan_report*.tsv` y `workspaces_nuevos2/scan_report*.tsv` en `runs/reportes_v1_v2/`
   (con prefijo v1_ y v2_), y luego borra `workspaces_nuevos` y `workspaces_nuevos2` (construcciones v1 y v2, ya no se usan).
   No toques `workspaces_nuevos3`. Anota `df -h /` antes y despues.
2. Copia `REPO/code/dataset/nuevos_lote2.csv` a `dataset/` y comprueba su sha256 contra la adenda 5. Comprueba que
   `scripts/deps_prueba.py` sigue siendo el v3 final (sha256 8a9f439d52865e33f03ef5fbb8a41f51b381ee4f2956e4e77a068522826fcfea).
3. Clona: `nohup python scripts/prepare_robust.py --csv dataset/nuevos_lote2.csv --workspace-root workspaces_nuevos3b --jobs 4 > runs/prepare_nuevos3b.log 2>&1`;
   si algun caso falla por red, borra solo su carpeta incompleta y repite con `--jobs 2`. Luego `touch workspaces_nuevos3b/prepare_done`.
4. `python scripts/deps_prueba.py --workspaces workspaces_nuevos3b --overrides dataset/meta_overrides` y revisa que cada override
   nuevo tenga python_version y functional_test_cmd_base. Los overrides del lote 1 no se tocan.
5. Lanza: `CSV=dataset/nuevos_lote2.csv WS=workspaces_nuevos3b PREFLIGHT_DIR=runs/preflight_nuevos3b nohup bash scripts/build_environment.sh "$(nproc)" 3 > runs/build_nuevos3b.log 2>&1 &`
   y comprueba al minuto que paso apply_overrides y empezo el scan.
6. Informe en REPO/experiments/v16_casos_nuevos/informe_lote2.md: espacio liberado, casos clonados, overrides por version de Python, errores.

Despues de la construccion (otra sesion, cuando build_nuevos3b.log llegue al paso 6/6):
7. Ids validos de ambos lotes: une las listas de casos que pasaron el control en runs/preflight_nuevos3 y runs/preflight_nuevos3b
   en runs/ids_ok_nuevos.txt y corre `python REPO/experiments/v16_casos_nuevos/seleccion_30.py runs/ids_ok_nuevos.txt runs/preflight_nuevos3/nuevos30_ids.txt`.
8. Para cada id elegido que este en workspaces_nuevos3b: `ln -s ~/vul4py/workspaces_nuevos3b/<id> workspaces_nuevos3/<id>`
   (enlace simbolico; no muevas carpetas, los .venv usan rutas absolutas). Copia tambien lo que el control del oraculo de esos casos
   haya dejado en runs/preflight_nuevos3b/_baseline/<id> a runs/preflight_nuevos3/_baseline/ si run_nuevos.sh lo necesita (lee el script para saberlo).
9. Verifica sin modelos (solo leer codigo) que multiagent.py, modo_c_pocs.py, modo_c_loop_v3.py y agente_cc.py funcionan con un caso
   enlazado (que no copian el arbol de workspaces sin seguir enlaces). Si no, detente y explicalo en el informe.
10. Sigue con TAREA_NUEVOS_WSL.md desde el paso 2, con el archivo de ids del paso 7. Si salen menos de 30, segun la adenda 5 se corre
   igual con todos los validos.
