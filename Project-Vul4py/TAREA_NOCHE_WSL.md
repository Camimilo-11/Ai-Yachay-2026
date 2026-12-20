# Tarea para Claude Code (noche del 20 de diciembre de 2026): preparar WSL2 y construir los casos nuevos

Trabajas dentro de Ubuntu (WSL2) en la PC de Camilo. El repo de Windows se ve en
`/mnt/c/Users/THINKPAD/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py` (lo llamo REPO). Trabaja en `~/vul4py`
(disco de Linux, mas rapido), nunca dentro de /mnt/c. Camilo esta durmiendo: no hay nadie para responder preguntas.

## Reglas

- No hagas commits, push ni cambios en REPO, salvo escribir el informe final en `REPO/experiments/v16_casos_nuevos/informe_wsl.md`.
- No modifiques ningun script de `code/scripts/` en su copia de `~/vul4py/scripts/`. Si algo falla por WSL, anota el error y la causa probable en el informe; si una correccion es imprescindible, hazla con una variable de entorno o un archivo nuevo, y anotala.
- No uses claves de API ni llames a ningun modelo: esta tarea no los necesita.
- No borres nada fuera de `~/vul4py`. No uses sudo (Camilo ya instalo los paquetes del sistema).
- Corridas largas con `nohup`, nunca dos construcciones a la vez.

## Pasos

1. Comprueba lo instalado: `python3.12 --version`, `git --version`, `gcc --version`, `df -h ~` (hacen falta unos 100 GB libres). Si falta algo, anotalo en el informe y detente.
2. Clona Vul4Py en el commit del paper:
   `git clone https://github.com/tabudz/vul4py ~/vul4py && git -C ~/vul4py checkout f80f861012cb7b7cfeca7323be51d33e72eaf8f3`
3. Copia el codigo del proyecto encima: `cp -r REPO/code/scripts/* ~/vul4py/scripts/`, `cp -r REPO/code/dataset/* ~/vul4py/dataset/`, `cp REPO/code/models.json ~/vul4py/`.
4. Entorno: `cd ~/vul4py && python3.12 -m venv .venv && source .venv/bin/activate && python -m pip install -U pip openai "uv==0.11.32" && python -m pip install -r REPO/code/requirements.txt`.
5. Prueba con 3 casos: crea `dataset/nuevos_prueba3.csv` con la cabecera y las 3 primeras filas de `dataset/nuevos_lote1.csv`, y corre
   `CSV=dataset/nuevos_prueba3.csv WS=workspaces_prueba PREFLIGHT_DIR=runs/preflight_prueba bash scripts/build_environment.sh "$(nproc)" 3 2>&1 | tee runs/build_prueba.log`
   (puede tardar 1-2 h). Revisa `workspaces_prueba/scan_report.tsv` y el informe del control del oraculo en `runs/preflight_prueba/`.
6. Decide:
   - Si el script corre de principio a fin (aunque algun caso salga no OK por el propio caso), lanza los 45:
     `CSV=dataset/nuevos_lote1.csv WS=workspaces_nuevos PREFLIGHT_DIR=runs/preflight_nuevos nohup bash scripts/build_environment.sh "$(nproc)" 3 > runs/build_nuevos.log 2>&1 &`
   - Si el script se cae por algo de WSL (no por un caso concreto), no lances los 45: documenta el error.
7. Escribe el informe en `REPO/experiments/v16_casos_nuevos/informe_wsl.md`: que se instalo y con que versiones, resultado de la prueba de 3 casos (OK / no OK por caso y por que), si se lanzaron los 45 y con que comando, errores y cualquier correccion hecha. Corto y concreto.
