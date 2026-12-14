#!/usr/bin/env bash
# Modo B "original" de Fable 5.2, sin normalizador de formato (prereg/decisiones_modo_b_fable.txt, adenda 1): los 6 casos
# en que el normalizador intervino. modo_b.py sin cambios; CVE-2024-47164 continua su registro desde la ronda 1.
# uso (en la instancia):  nohup bash ~/vul4py/scripts/run_modo_b_fable_orig.sh > /dev/null 2>&1 &
# avance:  tail -f ~/vul4py/runs/modoB/bfable_orig.log
cd ~/vul4py || exit 1
PY=.venv/bin/python
LOG=runs/modoB/bfable_orig.log
mkdir -p runs/modoB runs/servicio
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
sha() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "$1 cambio, me detengo"; exit 1; }; }
sha scripts/modo_b.py e2fedff3ddce6bb67c3d3ab562236b2647bbf6061ad36c27f35a79bf6035c6bd
sha scripts/prep_modo_b_fable_orig.py d834328025ed776ff763418183c34502632e80f56d567c1d4fe5cb0b93a48131
[ "$(grep -c . runs/preflight/fable_orig6_ids.txt 2>/dev/null)" = 6 ] || { say "falta runs/preflight/fable_orig6_ids.txt (6 casos)"; exit 1; }
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
[ -d runs/modoB/bfable_orig/CVE-2024-47164 ] || $PY scripts/prep_modo_b_fable_orig.py | tee -a "$LOG" || exit 1
say "inicio: modo B original (sin normalizador), Fable 5.2, 6 casos, agente bfable_orig"
flock runs/servicio/.lock $PY scripts/modo_b.py --ids-file runs/preflight/fable_orig6_ids.txt \
  --from-runs runs/v53 --from-agent c0fable --agent bfable_orig --model claudecode:claude-fable-5-2 \
  --models-file models_v53.json --max-fix 2 >> "$LOG" 2>&1
say "modo_b.py termino con codigo $? (0 = termino; 3 = sesion o limite: relanza, lo hecho se conserva)"
tar czf ~/modoB_fable_orig.tgz runs/modoB/bfable_orig runs/modoB/bfable_orig_r* runs/modoB/bfable_orig_summary.json "$LOG" 2>/dev/null
sha256sum ~/modoB_fable_orig.tgz | tee -a "$LOG"; say "listo ~/modoB_fable_orig.tgz"
