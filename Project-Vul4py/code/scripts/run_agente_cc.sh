#!/usr/bin/env bash
# Linea base: Claude Code como agente con Fable 5.2 (prereg/decisiones_agente_cc.txt).
# uso (en la instancia):  cd ~/vul4py && nohup bash scripts/run_agente_cc.sh runs/preflight/agente_piloto5_ids.txt > /dev/null 2>&1 &
# Relanzar con el mismo comando continua donde quedo (salta los casos con agent.json y los parches ya evaluados).
set -u
cd ~/vul4py || exit 1
IDS="${1:?falta el archivo de ids}"
PY=.venv/bin/python; LOG=runs/agente_cc.log
mkdir -p runs/agente runs/servicio
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
[ "$(sha256sum scripts/agente_cc.py | cut -d' ' -f1)" = "52369d17b09637f796af9d8c3267fb3a2ce7aea89eba3cfacf0cd3aea6221813" ] || { say "agente_cc.py cambio, me detengo"; exit 1; }
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
say "inicio: agente ccfable, ids $IDS"
$PY scripts/agente_cc.py probe >> "$LOG" 2>&1 || { say "probe fallo: las herramientas no son las esperadas; no se corre nada"; exit 1; }
$PY scripts/agente_cc.py gen --ids-file "$IDS" >> "$LOG" 2>&1; RC=$?
say "gen rc=$RC (0 = termino; 3 = limite del plan: relanzar; 1 = herramientas o entrada)"
flock runs/servicio/.lock $PY scripts/agente_cc.py eval >> "$LOG" 2>&1
$PY scripts/agente_cc.py resumen >> "$LOG" 2>&1
tar czf ~/agente_cc.tgz --exclude='runs/agente/_baseline' runs/agente "$LOG" 2>/dev/null
say "fin: ~/agente_cc.tgz (gen rc=$RC)"
