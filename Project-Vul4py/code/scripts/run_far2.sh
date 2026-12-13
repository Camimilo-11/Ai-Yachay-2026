#!/usr/bin/env bash
# FAR2 (prereg/decisiones_far2.txt): tests de exploit oficiales relajados. Sin llamadas a modelos.
# uso (en la instancia, desde cualquier carpeta):
#   bash ~/vul4py/scripts/run_far2.sh extraer     # material para relajar -> ~/far2_fuente.tgz (minutos)
#   nohup bash ~/vul4py/scripts/run_far2.sh control > /dev/null 2>&1 &   # tras copiar dataset/exploit_relaxed
#   nohup bash ~/vul4py/scripts/run_far2.sh reeval  > /dev/null 2>&1 &   # tras revisar runs/far2/control.csv
# avance:  tail -f ~/vul4py/runs/far2.log
set -u
cd ~/vul4py || exit 1
PY=.venv/bin/python
LOG=runs/far2.log
mkdir -p runs/far2 runs/servicio
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
check() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "$1 cambio, me detengo"; exit 1; }; }
check scripts/far2_extraer.py 0fa7829c2b78554964b2e9ff138d437aa8d23517f11511ef8affd406fcf485a0
check scripts/far2_eval.py 5c9504c76e3942b6141c85570c3f0646e4544918113e415e470c5b48750d368f
FASE=${1:-}
case "$FASE" in
  extraer)
    say "inicio: extraer material"
    $PY scripts/far2_extraer.py >> "$LOG" 2>&1 || { say "error en extraer"; exit 1; }
    tar czf ~/far2_fuente.tgz far2
    sha256sum ~/far2_fuente.tgz | tee -a "$LOG"
    say "listo ~/far2_fuente.tgz" ;;
  control|reeval)
    [ -d dataset/exploit_relaxed ] || { say "falta dataset/exploit_relaxed"; exit 1; }
    if pgrep -f "modo_b.py|modo_c_loop|modo_c_pocs|modo_c_servicio.py|run_agent.py|reeval_normalizado|far2_eval.py" > /dev/null; then
      say "otra corrida esta activa, me detengo"; exit 1
    fi
    export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
    say "inicio: $FASE (relajados sha256 $(cd dataset/exploit_relaxed && find . -type f | sort | xargs sha256sum | sha256sum | cut -c1-16))"
    flock runs/servicio/.lock $PY scripts/far2_eval.py "$FASE" >> "$LOG" 2>&1 || say "error en $FASE"
    tar czf ~/far2_$FASE.tgz runs/far2/*.csv runs/far2/*.json runs/far2/_baseline "$LOG" 2>/dev/null
    sha256sum ~/far2_$FASE.tgz | tee -a "$LOG"
    say "listo ~/far2_$FASE.tgz" ;;
  *) echo "uso: run_far2.sh extraer|control|reeval"; exit 1 ;;
esac
