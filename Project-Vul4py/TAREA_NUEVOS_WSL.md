> **Ya no se usa (2026-12-22).** Los casos nuevos se corren en la PC de escritorio con `preparar_nuevos.sh` y `run_nuevos_v2.sh` (prereg/decisiones_casos_nuevos.txt, adenda 6). No lances `run_nuevos.sh`.

# Tarea para Claude Code: correr el pipeline y el agente en los casos nuevos (prereg/decisiones_casos_nuevos.txt, adenda 4)

Solo cuando la construccion v3 haya terminado (runs/build_nuevos3.log en el paso 6/6 y sin procesos de build_environment).
REPO = /mnt/c/Users/THINKPAD/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py. Trabaja en ~/vul4py con `source .venv/bin/activate`.
Reglas: no modifiques scripts; no toques REPO salvo el informe; sin sudo; una sola corrida a la vez.

1. Ids validos: busca en runs/preflight_nuevos3 la lista de casos que pasaron el control del oraculo (la que escribe preflight.py,
   p. ej. main_ids.txt). Luego `python REPO/experiments/v16_casos_nuevos/seleccion_30.py <esa_lista> runs/preflight_nuevos3/nuevos30_ids.txt`.
   Si salen menos de 30, detente y dilo en el informe (hay que construir mas casos del sorteo).
2. Copia: `cp REPO/code/scripts/run_nuevos.sh scripts/`, `cp REPO/experiments/v13_fable/completo/models_v53.json .`,
   `mkdir -p runs/adv_nuevos && cp REPO/experiments/v16_casos_nuevos/adv_nuevos/*.json runs/adv_nuevos/`.
   Comprueba el sha256 de run_nuevos.sh contra la adenda 4.
3. Antes de lanzar, verifica (solo leer, con --help) que multiagent.py, modo_c_pocs.py, modo_c_loop_v3.py y agente_cc.py aceptan
   las opciones que usa run_nuevos.sh (--workspaces, --session, --baseline, --coverage-check). Si alguna no existe, detente y explicalo.
4. Lanza: `nohup bash scripts/run_nuevos.sh runs/preflight_nuevos3/nuevos30_ids.txt > /dev/null 2>&1 &`.
   Si sale con codigo 3 (limite del plan), relanzalo cuando el plan se renueve; salta lo ya hecho.
5. Informe corto en REPO/experiments/v16_casos_nuevos/informe_nuevos.md: ids elegidos, comandos, errores. Al final avisa que
   ~/nuevos.tgz esta listo para copiarlo a REPO/experiments/v16_casos_nuevos/.
