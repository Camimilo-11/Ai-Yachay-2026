# Tarea para Claude Code: corregir la regla de pytest 9 y relanzar (prereg/decisiones_casos_nuevos.txt, adenda 2)

REPO = /mnt/c/Users/THINKPAD/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py. Trabaja en ~/vul4py con `source .venv/bin/activate`.
Mismas reglas que TAREA_DEPS_WSL.md: no modifiques scripts de ~/vul4py/scripts salvo copiar el nuevo deps_prueba.py; sin modelos ni claves;
sin sudo; una sola construccion a la vez; nohup.

1. Deten la construccion en curso: `pkill -f build_environment.sh; pkill -f scan_wrapper.py; pkill -f "workspaces_nuevos2/.*/.venv/bin/python"`,
   y comprueba con `pgrep -af "build_environment|scan_wrapper"` que no queda nada.
2. Copia `REPO/code/scripts/deps_prueba.py` a `~/vul4py/scripts/` y comprueba su sha256 contra la adenda 2.
3. Mueve los 45 overrides v1 de los casos nuevos (`dataset/meta_overrides/<id>.json` con id en `dataset/nuevos_lote1.csv`) a
   `dataset/meta_overrides_deps_v1/`. Los 91 originales no se tocan.
4. `python scripts/deps_prueba.py --workspaces workspaces_nuevos2 --overrides dataset/meta_overrides` (sin dry-run). Comprueba que los 8 casos
   de la adenda 2 salen con pytest9=True y que sus install_cmds empiezan con `PIP_CONSTRAINT=`.
5. Revisa (solo leer) si vul4py.py o scan_wrapper.py instalan pytest despues de install_cmds con la restriccion (por ejemplo un `pip install pytest`
   aparte). Anotalo en el informe; si lo hace, no cambies nada y avisa en el informe que esos 8 casos podrian seguir fallando.
6. Limpia la construccion interrumpida: mueve `workspaces_nuevos2/scan_report*.tsv` (si existen) a `workspaces_nuevos2/_interrumpida_v1/`,
   borra los entornos `rm -rf workspaces_nuevos2/*/vulnerable/.venv workspaces_nuevos2/*/fixed/.venv` y mueve `runs/build_nuevos2.log` a
   `runs/build_nuevos2_v1_interrumpida.log`. No borres prepare_done ni los clones.
7. Relanza: `CSV=dataset/nuevos_lote1.csv WS=workspaces_nuevos2 PREFLIGHT_DIR=runs/preflight_nuevos2 nohup bash scripts/build_environment.sh "$(nproc)" 3 > runs/build_nuevos2.log 2>&1 &`
   y comprueba al minuto que paso apply_overrides (applied deberia ser 37, como antes: los 8 sin hallazgos no cambian) y empezo el scan.
8. Agrega al final de `REPO/experiments/v16_casos_nuevos/informe_deps.md` una seccion "Adenda 2" con lo hecho y lo del paso 5. No vigiles la construccion.
