# Tarea para Claude Code: reglas v3 y reconstruccion limpia (prereg/decisiones_casos_nuevos.txt, adenda 3)

REPO = /mnt/c/Users/THINKPAD/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py. Trabaja en ~/vul4py con `source .venv/bin/activate`.
Reglas: no modifiques scripts de ~/vul4py/scripts salvo copiar el nuevo deps_prueba.py; sin modelos ni claves; sin sudo; una sola
construccion a la vez; nohup; no vigiles la construccion al final.

1. Deten la construccion v2: `pkill -f build_environment.sh; pkill -f scan_wrapper.py; pkill -f auto_skip.py; pkill -f "workspaces_nuevos2/.*/.venv/bin/python"`
   y comprueba con `pgrep -af "build_environment|scan_wrapper|auto_skip"` que no queda nada. Guarda `workspaces_nuevos2/scan_report*.tsv` (no los borres).
2. Copia `REPO/code/scripts/deps_prueba.py` a `~/vul4py/scripts/` y comprueba su sha256 contra la adenda 3.
3. Mueve los overrides de los casos nuevos (`dataset/meta_overrides/<id>.json` con id en `dataset/nuevos_lote1.csv`, v2 y los que haya
   escrito auto_skip) a `dataset/meta_overrides_deps_v2/`. Los 91 originales no se tocan.
4. Comprueba (solo leer) tres cosas y anotalas en el informe:
   a) que vul4py.py / scan_wrapper.py usan `python_version` de meta.json para crear el entorno, y que el gestor de interpretes puede crear 3.12, 3.13 y 3.14;
   b) que `functional_test_cmd_base` de meta.json es lo que se ejecuta para las pruebas funcionales;
   c) como escribe auto_skip.py sus deselecciones: que conserve `--continue-on-collection-errors` al agregar `--deselect`.
   Si a), b) o c) no se cumple, detente y explicalo en el informe sin lanzar nada.
5. Clona en limpio: `nohup python scripts/prepare_robust.py --csv dataset/nuevos_lote1.csv --workspace-root workspaces_nuevos3 --jobs 4 > runs/prepare_nuevos3.log 2>&1`;
   si algun caso falla por red, borra solo su carpeta incompleta y repite con `--jobs 2`. Luego `touch workspaces_nuevos3/prepare_done`.
6. `python scripts/deps_prueba.py --workspaces workspaces_nuevos3 --overrides dataset/meta_overrides` y revisa que cada override tenga python_version y functional_test_cmd_base.
7. Lanza: `CSV=dataset/nuevos_lote1.csv WS=workspaces_nuevos3 PREFLIGHT_DIR=runs/preflight_nuevos3 nohup bash scripts/build_environment.sh "$(nproc)" 3 > runs/build_nuevos3.log 2>&1 &`
   y comprueba al minuto que paso apply_overrides y empezo el scan.
8. Agrega una seccion "Adenda 3" a `REPO/experiments/v16_casos_nuevos/informe_deps.md`: lo del paso 4, cuantos casos quedan con cada version de Python, y errores.
