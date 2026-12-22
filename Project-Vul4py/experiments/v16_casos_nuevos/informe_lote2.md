# Informe: construccion del lote 2 de casos nuevos (adenda 5, TAREA_LOTE2_WSL.md pasos 1-6)

Fechas: 2026-12-21/22. WSL2 Ubuntu, ~/vul4py con `.venv`. No se modifico ningun script.

## Condicion previa
La construccion del lote 1 (`runs/build_nuevos3.log`) llego al paso 6/6 a las 2026-12-21T20:59Z y `pgrep -af build_environment` quedo vacio
(se espero a que terminara antes de empezar; solo se adelanto la comprobacion de hashes y la copia del CSV).
Resultado del lote 1: rondas OK 4 -> 10 -> 11 -> 12; final `scan OK: 12, oracle-valid: 11` (`runs/preflight_nuevos3/oracle_report.tsv`).

## 1. Espacio en disco
- Guardados en `runs/reportes_v1_v2/`: `v1_scan_report.tsv`, `v1_scan_report_round0.tsv`, `v1_scan_report_round1.tsv`,
  `v2_scan_report.tsv`, `v2_scan_report_round0.tsv` (`_interrumpida_v1/` de v2 estaba vacio).
- Se comprobo que nada en `workspaces_nuevos3`, `runs` ni `dataset` enlaza a las carpetas viejas; luego `rm -rf workspaces_nuevos workspaces_nuevos2`.
- `df -h /` antes: **98G usados, 858G libres**; despues: **34G usados, 923G libres** (~64 GB liberados).
- **Error:** no se pudieron borrar `workspaces_nuevos{,2}/CVE-2026-86049/{vulnerable,fixed}/node_modules` (~9.6 MB por carpeta):
  pertenecen a **root** (los creo la instalacion de ese caso) y la regla es sin sudo. Quedan `workspaces_nuevos/` y `workspaces_nuevos2/` solo con eso.
  Se borran con `sudo rm -rf ~/vul4py/workspaces_nuevos ~/vul4py/workspaces_nuevos2`.
  Nota: `workspaces_nuevos3/CVE-2026-86049` tiene tambien 1100 archivos de root en `node_modules`; no afecta al lote 2.

## 2. Archivos
- `cp REPO/code/dataset/nuevos_lote2.csv dataset/`: sha256 `5eb95da84dd1f7c7f6cee8146e8cc2d773d40818da0bf3f6106f24843a99e20f`, **coincide** con la adenda 5.
  47 casos, sin ids repetidos, ninguno en el lote 1, ninguno con override previo.
- `scripts/deps_prueba.py` sigue siendo el v3 final: sha256 `8a9f439d…6fcfea`, **coincide**.

## 3. Clonado
- `nohup python scripts/prepare_robust.py --csv dataset/nuevos_lote2.csv --workspace-root workspaces_nuevos3b --jobs 4 > runs/prepare_nuevos3b.log 2>&1`
  -> OK=45, ERROR=2 por red (`curl 56 Connection reset by peer`, `early EOF`): CVE-2026-133968 (MONAILabel), CVE-2026-15925 (snowflake-connector-python).
- Se borraron solo esas 2 carpetas incompletas y se repitio con `--jobs 2` (`runs/prepare_nuevos3b_reintento.log`): OK=2, SKIP=45, ERROR=0.
- **47/47 casos clonados**. `touch workspaces_nuevos3b/prepare_done`. (`workspaces_nuevos3b/prepare_summary.tsv` quedo con el resumen del reintento.)

## 4. Overrides
- `python scripts/deps_prueba.py --workspaces workspaces_nuevos3b --overrides dataset/meta_overrides` (`runs/deps_prueba_lote2.log`): escritos 47, override previo 0.
- Los 47 tienen `python_version` y `functional_test_cmd_base` con `--continue-on-collection-errors`. 10 con pytest9=True.
- Los 136 overrides anteriores (91 originales + 45 del lote 1) quedan identicos (md5 antes/despues); total 183.
- **Por version de Python:** 3.11 -> 42; 3.12 -> 4 (CVE-2026-115875, CVE-2026-77419, CVE-2026-77331, CVE-2026-77604, todos `requires-python >=3.12`);
  3.13 -> 0; 3.14 -> 1 (CVE-2026-81513, `requires-python >=3.14`).

## 5. Construccion
- `CSV=dataset/nuevos_lote2.csv WS=workspaces_nuevos3b PREFLIGHT_DIR=runs/preflight_nuevos3b nohup bash scripts/build_environment.sh "$(nproc)" 3 > runs/build_nuevos3b.log 2>&1 &`
  lanzada a las 2026-12-22T00:02Z. Al minuto: apply_overrides `applied=47 skipped=136 total=183` (los 136 no tienen caso en workspaces_nuevos3b),
  scan iniciado con 12 workers; los 47 `meta.json` coinciden con sus overrides. No se vigilo.

## Errores
- 2 clones fallidos por red, resueltos en el reintento.
- `node_modules` de root en CVE-2026-86049 que no se pudieron borrar sin sudo (19 MB en total).
