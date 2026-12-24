# Tarea para Claude Code: reconstruir los casos nuevos con las dependencias de prueba (prereg/decisiones_casos_nuevos.txt, adenda 1)

Trabajas en Ubuntu (WSL2). REPO = /mnt/c/Users/THINKPAD/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py. Trabaja en ~/vul4py.
Reglas: no modifiques ningun script de ~/vul4py/scripts (solo copias el nuevo); no toques REPO salvo el informe final; sin claves
de API ni modelos; sin sudo; nunca dos construcciones a la vez; corridas largas con nohup.

1. Comprueba que no corre ninguna construccion: `pgrep -af "build_environment|scan_wrapper"` debe salir vacio.
2. Copia el script nuevo: `cp REPO/code/scripts/deps_prueba.py ~/vul4py/scripts/` y comprueba su sha256 contra la adenda 1 del prereg.
3. Guarda aparte lo de la primera construccion (no borres nada de esto):
   - `mkdir -p ~/vul4py/dataset/meta_overrides_sin_deps` y mueve ahi los overrides de los casos nuevos: los archivos
     `dataset/meta_overrides/<id>.json` cuyo id este en `dataset/nuevos_lote1.csv`. Los 91 de los casos originales no se tocan.
   - Para ahorrar disco puedes borrar los entornos virtuales de la primera construccion: `rm -rf ~/vul4py/workspaces_nuevos/*/*/.venv`.
     Deja los informes `workspaces_nuevos/scan_report*.tsv` y el log `runs/build_nuevos.log`.
4. Prepara un espacio nuevo con el mismo paso 1 del script (clonado):
   `cd ~/vul4py && source .venv/bin/activate && mkdir -p workspaces_nuevos2 && nohup python scripts/prepare_robust.py --csv dataset/nuevos_lote1.csv --workspace-root workspaces_nuevos2 --jobs 4 > runs/prepare_nuevos2.log 2>&1`
   (tarda; espera a que termine) y luego `touch workspaces_nuevos2/prepare_done`.
5. Genera las dependencias: primero `python scripts/deps_prueba.py --workspaces workspaces_nuevos2 --overrides dataset/meta_overrides --dry-run`, revisa la salida, y luego sin `--dry-run`.
6. Lanza la construccion (salta el clonado por prepare_done):
   `CSV=dataset/nuevos_lote1.csv WS=workspaces_nuevos2 PREFLIGHT_DIR=runs/preflight_nuevos2 nohup bash scripts/build_environment.sh "$(nproc)" 3 > runs/build_nuevos2.log 2>&1 &`
7. No vigiles la construccion. Escribe el informe en `REPO/experiments/v16_casos_nuevos/informe_deps.md`: comando de cada paso,
   la salida de deps_prueba (que encontro por caso), cuantos overrides se movieron y cualquier error. Corto.
