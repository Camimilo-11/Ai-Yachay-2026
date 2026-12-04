#!/usr/bin/env bash
# Mode B on the 65 confirmation cases, as a diagnosis for a Mode C v2 (prereg/decisiones_modo_b65_diagnostico.txt).
# Same frozen scripts/modo_b.py as the 29-case run; agent bopus65. Takes the service lock, so nothing else that
# runs tests (n8n, another evaluation) can run at the same time. At the end it packs the results in ~/modoB65.tgz.
# usage (on the instance):  cd ~/vul4py && nohup bash scripts/run_modo_b65.sh > /dev/null 2>&1 &
# progress:  tail -f ~/vul4py/runs/modoB/bopus65.log
set -u
cd ~/vul4py || exit 1
PY=.venv/bin/python
LOG=runs/modoB/bopus65.log
mkdir -p runs/modoB runs/servicio
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }

# checks before running
for f in runs/preflight/confirm65_ids.txt models_v52.json scripts/modo_b.py; do
  [ -e "$f" ] || { say "missing $f, stopping"; exit 1; }
done
[ -d runs/modoA/aopus ] || { say "missing runs/modoA/aopus, stopping"; exit 1; }
EXPECTED=e2fedff3ddce6bb67c3d3ab562236b2647bbf6061ad36c27f35a79bf6035c6bd
GOT=$(sha256sum scripts/modo_b.py | cut -d' ' -f1)
[ "$GOT" = "$EXPECTED" ] || { say "scripts/modo_b.py changed (sha256 $GOT), stopping"; exit 1; }
if pgrep -f "modo_b.py|modo_c_loop.py|modo_c_servicio.py|eval_harness.py|run_agent.py" > /dev/null; then
  say "another run is active, stopping:"; pgrep -af "modo_b.py|modo_c_loop.py|modo_c_servicio.py|eval_harness.py|run_agent.py" | tee -a "$LOG"; exit 1
fi

export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
say "start: mode B, 65 confirmation cases, agent bopus65, modo_b.py sha256 $GOT"
flock runs/servicio/.lock $PY scripts/modo_b.py --ids-file runs/preflight/confirm65_ids.txt \
  --from-agent aopus --agent bopus65 --model claudecode:claude-opus-5-5 --models-file models_v52.json >> "$LOG" 2>&1
RC=$?
say "modo_b.py finished with exit code $RC (0 = finished; 3 = Claude Code lost its session or hit the plan limit: run this script again, finished rounds are kept)"

tar czf ~/modoB65.tgz runs/modoB/bopus65 runs/modoB/bopus65_summary.json "$LOG" 2>/dev/null \
  || tar czf ~/modoB65.tgz runs/modoB/bopus65 "$LOG"
sha256sum ~/modoB65.tgz | tee -a "$LOG"
say "packed ~/modoB65.tgz"
