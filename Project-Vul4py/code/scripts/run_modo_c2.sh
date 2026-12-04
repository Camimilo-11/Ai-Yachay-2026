#!/usr/bin/env bash
# Mode C v2 on the 65 confirmation cases (prereg/decisiones_modo_c_v2.txt). EXPLORATORY.
# Step 1: Opus writes 5 tests per case with the v2 texts (modo_c_pocs_v2.py gen).
# Step 2: the tests are validated on the vulnerable code and with the official fix, only to measure them (validate).
# Step 3: the unchanged Mode C loop (modo_c_loop.py) from the frozen Mode A attempt, agent copus2.
# At the end it packs everything in ~/modoC2.tgz. Re-running skips what is already done.
# usage (on the instance):  cd ~/vul4py && nohup bash scripts/run_modo_c2.sh > /dev/null 2>&1 &
# progress:  tail -f ~/vul4py/runs/modoC2.log
set -u
cd ~/vul4py || exit 1
PY=.venv/bin/python
LOG=runs/modoC2.log
IDS=runs/preflight/confirm65_ids.txt
POCS=runs/modoC2_pocs65
mkdir -p runs/modoC2 runs/servicio
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }

ADV=""
for d in runs/modoC_adv65 runs/adv65 runs/adv modoC_adv65; do
  if [ -d "$d" ] && [ -n "$(ls "$d" 2>/dev/null | head -1)" ]; then ADV=$d; break; fi
done
[ -n "$ADV" ] || { say "advisories of the 65 cases not found (runs/modoC_adv65); copy modoC_adv65.tgz and extract it in ~/vul4py/runs"; exit 1; }
for f in "$IDS" models_v52.json scripts/modo_c_pocs.py scripts/modo_c_pocs_v2.py scripts/modo_c_loop.py; do
  [ -e "$f" ] || { say "missing $f, stopping"; exit 1; }
done
check() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "$1 changed, stopping"; exit 1; }; }
check scripts/modo_c_pocs.py 001078e878929101f834ac5a714152e5228384927698db065ee13fb1c4d2515b
check scripts/modo_c_pocs_v2.py d8022c612651dba0d991d7d35048fe4747a5f6bc03a9910c8609740e056f4cc7
check scripts/modo_c_loop.py c65dcc9dc05c3454d5df418038948ba4a8b0a5dc5677a174f228190b1420513b
check scripts/modo_b.py e2fedff3ddce6bb67c3d3ab562236b2647bbf6061ad36c27f35a79bf6035c6bd
if pgrep -f "modo_b.py|modo_c_loop.py|modo_c_pocs|modo_c_servicio.py|eval_harness.py|run_agent.py" > /dev/null; then
  say "another run is active, stopping:"; pgrep -af "modo_b.py|modo_c_loop.py|modo_c_pocs|modo_c_servicio.py|eval_harness.py|run_agent.py" | tee -a "$LOG"; exit 1
fi
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
say "start: Mode C v2, 65 cases, advisories in $ADV"

say "step 1: generate tests (v2 texts)"
$PY scripts/modo_c_pocs_v2.py gen --ids-file "$IDS" --adv-dir "$ADV" --out "$POCS" \
  --model claudecode:claude-opus-5-5 --models-file models_v52.json >> "$LOG" 2>&1
RC=$?; say "gen exit code $RC"
[ $RC -eq 0 ] || { say "gen did not finish (3 = Claude plan limit or session lost): run this script again"; exit $RC; }

say "step 2: validate the tests (official fix used only to measure them)"
flock runs/servicio/.lock $PY scripts/modo_c_pocs_v2.py validate --out "$POCS" >> "$LOG" 2>&1
say "validate exit code $?"

say "step 3: Mode C loop (unchanged), agent copus2"
flock runs/servicio/.lock $PY scripts/modo_c_loop.py --ids-file "$IDS" --pocs "$POCS" --from-agent aopus \
  --runs runs/modoC2 --agent copus2 --model claudecode:claude-opus-5-5 --models-file models_v52.json >> "$LOG" 2>&1
RC=$?; say "loop exit code $RC (0 = finished; 3 = Claude plan limit or session lost: run this script again)"

tar czf ~/modoC2.tgz "$POCS" runs/modoC2 "$LOG"
sha256sum ~/modoC2.tgz | tee -a "$LOG"
say "packed ~/modoC2.tgz"
