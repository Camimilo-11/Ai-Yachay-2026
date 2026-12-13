#!/usr/bin/env bash
# Reevaluacion solo de formato (prereg/decisiones_reeval_formato.txt, adenda 1) de las rondas congeladas del Modo B y
# del Modo C de Opus: mismo reeval_normalizado.py y patch_fix.py que v11, sin llamadas a modelos. La ronda 0 de esos
# modos es el Modo A, que ya se reevaluo en v11; el Modo C v3 ya normalizaba y no se repite.
# uso (en la instancia):  nohup bash ~/vul4py/scripts/run_reeval_bc.sh > /dev/null 2>&1 &
# avance:  tail -f ~/vul4py/runs/reeval_bc.log
set -u
cd ~/vul4py || exit 1
PY=.venv/bin/python
LOG=runs/reeval_bc.log
mkdir -p runs/reeval runs/servicio
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
check() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "$1 cambio, me detengo"; exit 1; }; }
check scripts/patch_fix.py 607e9f64ba8afab2502c0795e6357bc5b442c02823e94e2fe13b8f64c8c805ac
check scripts/reeval_normalizado.py e9282ef397aa96191e934abf3a891867f62bcf620361a1f4e332a74e1e663219
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
say "inicio: reevaluacion de formato del Modo B y el Modo C (Opus)"
for pair in "runs/modoB:bopus_r1,bopus_r2,bopus65_r1,bopus65_r2" "runs/modoC:copus_r1,copus_r2" \
            "runs/modoC65:copus_r1,copus_r2" "runs/modoC2:copus2_r1,copus2_r2" \
            "runs/modoCg:copus_r1,copus_r2" "runs/modoCt:copus_r1,copus_r2"; do
  SRC=${pair%%:*}; AG=""
  for g in $(echo ${pair##*:} | tr ',' ' '); do [ -d "$SRC/$g" ] && AG="$AG,$g"; done
  AG=${AG#,}
  [ -n "$AG" ] || { say "salto $SRC (sin carpetas)"; continue; }
  say "$SRC: $AG"
  flock runs/servicio/.lock $PY scripts/reeval_normalizado.py --src "$SRC" --agents "$AG" >> "$LOG" 2>&1 || say "error en $SRC"
done
tar czf ~/reeval_bc.tgz runs/reeval/reeval_modoB_* runs/reeval/reeval_modoC* runs/reeval/modoB_* runs/reeval/modoC* "$LOG" 2>/dev/null
sha256sum ~/reeval_bc.tgz | tee -a "$LOG"
say "listo ~/reeval_bc.tgz"
