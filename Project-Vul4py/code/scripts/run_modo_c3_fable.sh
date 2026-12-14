#!/usr/bin/env bash
# Modo C v3 con Claude Fable 5.2 en los 65 casos de confirmacion (prereg/decisiones_modo_c_fable.txt). EXPLORATORIO.
# Same tests as the original Mode C (runs/modoC_pocs65), same model and judge; only robust patch application and
# best-patch delivery change. Packs ~/modoC3_fable.tgz at the end. Re-running skips finished rounds.
# usage (on the instance):  cd ~/vul4py && nohup bash scripts/run_modo_c3_fable.sh > /dev/null 2>&1 &
# progress:  tail -f ~/vul4py/runs/modoC3_fable.log
set -u
cd ~/vul4py || exit 1
PY=.venv/bin/python
LOG=runs/modoC3_fable.log
IDS=runs/preflight/confirm65_ids.txt
mkdir -p runs/modoC3 runs/servicio
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
for f in "$IDS" models_v53.json runs/v53/c0fable scripts/modo_c_loop.py scripts/modo_c_loop_v3.py scripts/patch_fix.py runs/modoC_pocs65; do
  [ -e "$f" ] || { say "missing $f, stopping"; exit 1; }
done
check() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "$1 changed, stopping"; exit 1; }; }
check scripts/modo_c_loop.py c65dcc9dc05c3454d5df418038948ba4a8b0a5dc5677a174f228190b1420513b
check scripts/modo_c_loop_v3.py 979015df947cd8b3604f60ba400dc2ece870e9786f630a891d24500ae7e86175
check scripts/patch_fix.py 607e9f64ba8afab2502c0795e6357bc5b442c02823e94e2fe13b8f64c8c805ac
check scripts/modo_b.py e2fedff3ddce6bb67c3d3ab562236b2647bbf6061ad36c27f35a79bf6035c6bd
if pgrep -f "modo_b.py|modo_c_loop|modo_c_pocs|modo_c_servicio.py|eval_harness.py|run_agent.py" > /dev/null; then
  say "another run is active, stopping:"; pgrep -af "modo_b.py|modo_c_loop|modo_c_pocs|modo_c_servicio.py|eval_harness.py|run_agent.py" | tee -a "$LOG"; exit 1
fi
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
say "start: Mode C v3 con Fable 5.2, 65 casos, agente cfable3_65"
flock runs/servicio/.lock $PY scripts/modo_c_loop_v3.py --ids-file "$IDS" --pocs runs/modoC_pocs65 --from-runs runs/v53 --from-agent c0fable \
  --runs runs/modoC3 --agent cfable3_65 --model claudecode:claude-fable-5-2 --models-file models_v53.json >> "$LOG" 2>&1
RC=$?; say "loop exit code $RC (0 = finished; 3 = Claude plan limit or session lost: run this script again)"
tar czf ~/modoC3_fable.tgz runs/modoC3/cfable3_65* runs/modoC3/_baseline "$LOG" 2>/dev/null
sha256sum ~/modoC3_fable.tgz | tee -a "$LOG"
say "packed ~/modoC3_fable.tgz"
