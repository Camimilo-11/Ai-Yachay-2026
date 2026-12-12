#!/usr/bin/env bash
# Re-evaluate the frozen patches that did not apply, after repairing only their format (prereg/decisiones_reeval_formato.txt).
# No model calls. Packs ~/reeval.tgz at the end.
# usage (on the instance):  cd ~/vul4py && nohup bash scripts/run_reeval.sh > /dev/null 2>&1 &
# progress:  tail -f ~/vul4py/runs/reeval.log
set -u
cd ~/vul4py || exit 1
PY=.venv/bin/python
LOG=runs/reeval.log
mkdir -p runs/reeval runs/servicio
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
check() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "$1 changed, stopping"; exit 1; }; }
check scripts/patch_fix.py 607e9f64ba8afab2502c0795e6357bc5b442c02823e94e2fe13b8f64c8c805ac
check scripts/reeval_normalizado.py e9282ef397aa96191e934abf3a891867f62bcf620361a1f4e332a74e1e663219
if pgrep -f "modo_b.py|modo_c_loop|modo_c_pocs|modo_c_servicio.py|eval_harness.py|run_agent.py|reeval_normalizado" > /dev/null; then
  say "another run is active, stopping"; exit 1
fi
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
say "start: re-evaluation of frozen patches that did not apply"
# src:agents pairs; folders that do not exist on this instance are skipped
for pair in "runs/modoA:aopus,asonnet,aopus__initial,asonnet__initial" "runs/v52:c0opus,c0sonnet"             "runs/v5:c0,c0m,c0mr" "runs/final:c0,c0g,c1" "runs/confirm:c0" "runs/v51:c0m,c0mr"; do
  SRC=${pair%%:*}; AG=""
  for g in $(echo ${pair##*:} | tr ',' ' '); do [ -d "$SRC/$g" ] && AG="$AG,$g"; done
  AG=${AG#,}
  [ -n "$AG" ] || { say "skip $SRC (no agent folders)"; continue; }
  say "$SRC: $AG"
  flock runs/servicio/.lock $PY scripts/reeval_normalizado.py --src "$SRC" --agents "$AG" >> "$LOG" 2>&1 || say "error in $SRC"
done
tar czf ~/reeval.tgz runs/reeval "$LOG"
sha256sum ~/reeval.tgz | tee -a "$LOG"
say "packed ~/reeval.tgz"
