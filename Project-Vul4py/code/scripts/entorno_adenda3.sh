#!/usr/bin/env bash
# Adenda 3 de la v28 (prereg/decisiones_entorno_adenda3.txt). Se corre cuando run_entorno.sh correr ya termino y algun caso se cayo en la etapa de entorno.
#   1. comprueba que no haya otra corrida y que la adenda este en GitHub
#   2. termina la etapa de entorno de esos casos con entorno_adenda3.py: entorno_sistema.py sin cambios y un borrado que no deja restos. Las respuestas del modelo
#      que ya estan guardadas no se piden otra vez
#   3. sigue con run_entorno.sh correr, sin cambios: salta lo hecho, corre el pipeline de esos casos, mide y empaqueta de nuevo
# uso (WSL):  cd ~/vul4py && (nohup bash scripts/entorno_adenda3.sh > /dev/null 2>&1 < /dev/null &)        como va:  bash ~/vul4py/scripts/run_entorno.sh avance
# Codigos: 0 lo de run_entorno.sh; 1 la revision previa fallo; 3 sin sesion de Claude; 4 un paso fallo
set -uo pipefail
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
WSS="${WSS:-workspaces_sistema}"; R=runs/ent; LOG=runs/ent.log; IDS=runs/ent_ids_N1.txt
for r in "${REPO:-}" /mnt/c/Users/*/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py; do [ -n "$r" ] && [ -d "$r/experiments" ] && REPO="$r" && break; done
mkdir -p runs/servicio
say() { echo "[ent $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
exec 9>> runs/servicio/.lock
flock -n 9 || { echo "hay una corrida activa: espera a que termine"; exit 1; }
if pgrep -f "multiagent|modo_b.py|modo_c_pocs|preflight.py|juez.py|juez_estricto.py|niveles.py|entorno_sistema.py|entorno_adenda3.py" > /dev/null; then say "[!] hay otra corrida activa"; exit 1; fi
en_github() { git -c safe.directory='*' -C "$REPO" show "origin/main:./$1" 2> /dev/null | tr -d '\r' | sha256sum; }
for x in prereg/decisiones_entorno_adenda3.txt code/scripts/entorno_adenda3.py code/scripts/entorno_adenda3.sh; do
  [ -s "$REPO/$x" ] && [ "$(en_github "$x")" = "$(tr -d '\r' < "$REPO/$x" | sha256sum)" ] || { say "[!] $x no esta en GitHub, o la copia de esta PC es otra: haz Pull en GitHub Desktop"; exit 1; }
done
[ "$(sha256sum < scripts/entorno_adenda3.py)" = "$(en_github code/scripts/entorno_adenda3.py)" ] || { say "[!] scripts/entorno_adenda3.py no es el de GitHub: copialo otra vez"; exit 1; }
[ "$(sha256sum scripts/entorno_sistema.py | cut -d' ' -f1)" = 0343e836576951117e0848d0c3f0451528e609ee845e31aa6441cde89ae4c106 ] || { say "[!] entorno_sistema.py cambio"; exit 1; }
[ -s "$IDS" ] || { say "[!] falta $IDS: primero corre run_entorno.sh correr"; exit 1; }

# lo mismo que fija run_entorno.sh antes de esta etapa
[ -x "$HOME/vul4py/herramientas/micromamba" ] && export VUL4PY_MAMBA_EXE="${VUL4PY_MAMBA_EXE:-$HOME/vul4py/herramientas/micromamba}"
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2 DISABLE_AUTOUPDATER=1 UV_NO_CACHE=1 PIP_NO_CACHE_DIR=1 VUL4PY_TEST_TIMEOUT=1800
abierto() { ! grep -q '"cerrado"' "$R/entorno/$1/record.json" 2> /dev/null; }
sin_sesion() { grep -qiE "not logged in|token was rejected|run /login|invalid bearer|token has expired" <(tail -c +$((DESDE + 1)) "$LOG" | tail -8); }

FALTAN=$(for v in $(cat "$IDS"); do abierto "$v" && echo "$v"; done)
say "adenda 3: etapa de entorno sin terminar en: $(echo ${FALTAN:-ninguno})"
for v in $FALTAN; do
  echo "$v" > runs/ent_un_caso.txt; export ENT_CASO="$v"; api=0
  for i in $(seq 1 336); do
    DESDE=$(wc -c < "$LOG")
    env -u PIP_CONSTRAINT python scripts/entorno_adenda3.py armar --workspaces "$WSS" --out "$R/entorno" --model claudecode:claude-fable-5-2 --models-file models_v53.json --ids-file runs/ent_un_caso.txt >> "$LOG" 2>&1; rc=$?
    case "$rc" in
      0) break;;
      2) api=$((api + 1)); [ "$api" -lt 3 ] || break; say "$v: error de API; lo repito"; sleep "${PAUSA_S:-120}";;
      3) sin_sesion && { say "[!] Claude Code no tiene sesion: abre claude, usa /login y relanza este script"; exit 3; }
         say "$v: limite del plan o sin respuesta; espero 30 minutos y sigo (espera $i)"; sleep "${ESPERA_S:-1800}";;
      *) say "[!] $v: la etapa de entorno se cayo otra vez (codigo $rc)"; break;;
    esac
  done
done
QUEDAN=$(for v in $FALTAN; do abierto "$v" && echo "$v"; done)
[ -z "$QUEDAN" ] || { say "[!] sigue sin terminar: $(echo $QUEDAN). No sigo; pega esto en el chat"; exit 4; }
python scripts/entorno_sistema.py estado --out "$R/entorno" 2>&1 | tee -a "$LOG"
say "adenda 3: etapa de entorno completa; sigo con run_entorno.sh correr"
exec bash scripts/run_entorno.sh correr
