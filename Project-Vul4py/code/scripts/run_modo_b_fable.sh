#!/usr/bin/env bash
# Modo B con Fable 5.2 en los 14 casos que fallo en C0 (prereg/decisiones_modo_b_fable.txt). Ronda 0 = parche congelado
# de c0fable (runs/v53), hasta 2 correcciones con la retroalimentacion del oraculo, formato reparado en cada ronda.
# uso (en la instancia):  nohup bash ~/vul4py/scripts/run_modo_b_fable.sh > /dev/null 2>&1 &
# avance:  tail -f ~/vul4py/runs/modoB/bfable14.log
cd ~/vul4py || exit 1
PY=.venv/bin/python
LOG=runs/modoB/bfable14.log
mkdir -p runs/modoB runs/servicio
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
sha() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "$1 cambio, me detengo"; exit 1; }; }
sha scripts/modo_b.py e2fedff3ddce6bb67c3d3ab562236b2647bbf6061ad36c27f35a79bf6035c6bd
sha scripts/modo_b_fable.py ec5b2ac1d8ee189275d54888379830d010c03afdaa3fd4f19be254b0bf553308
sha scripts/patch_fix.py 607e9f64ba8afab2502c0795e6357bc5b442c02823e94e2fe13b8f64c8c805ac
for f in runs/preflight/fable_fallos14_ids.txt models_v53.json; do [ -e "$f" ] || { say "falta $f"; exit 1; }; done
[ "$(grep -c . runs/preflight/fable_fallos14_ids.txt)" = 14 ] || { say "la lista debe tener 14 casos"; exit 1; }
[ -d runs/v53/c0fable ] || { say "falta runs/v53/c0fable"; exit 1; }
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
say "inicio: modo B, Fable 5.2, 14 casos fallados en C0, agente bfable14"
flock runs/servicio/.lock $PY scripts/modo_b_fable.py --ids-file runs/preflight/fable_fallos14_ids.txt \
  --from-runs runs/v53 --from-agent c0fable --agent bfable14 --model claudecode:claude-fable-5-2 \
  --models-file models_v53.json --max-fix 2 >> "$LOG" 2>&1
say "modo_b_fable.py termino con codigo $? (0 = termino; 3 = sesion o limite del plan: relanza, las rondas hechas se conservan)"
tar czf ~/modoB_fable14.tgz runs/modoB/bfable14 runs/modoB/bfable14_r* runs/modoB/bfable14_summary.json "$LOG" 2>/dev/null
sha256sum ~/modoB_fable14.tgz | tee -a "$LOG"; say "listo ~/modoB_fable14.tgz"
