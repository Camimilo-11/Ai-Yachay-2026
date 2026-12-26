#!/usr/bin/env bash
# After the escalation loop: manual rescans, oracle control on every OK case, oracle repair, report.
set -uo pipefail
cd /home/claude/src/full
PY=.tvenv/bin/python
B=/home/claude/src/vul4py
export VUL4PY_TOOLS_ROOT=/home/claude/src/full/ws/.vul4py_tools
export PIP_CONSTRAINT=/home/claude/src/full/ws/pip_constraints.txt
export UV_NO_CACHE=1   # (PIP_NO_CACHE_DIR=1 crashes the pip 18 of Python 3.6 venvs)
export SANDBOX_DESELECT_FILE=/home/claude/src/full/sandbox_deselect.json
stamp() { date +%H:%M:%S; }

echo "[$(stamp)] waiting for FIXLOOP DONE"
until grep -q "FIXLOOP DONE" logs/fixloop6.log 2>/dev/null; do sleep 60; done
while pgrep -f "driver.py oracle" >/dev/null; do sleep 30; done

# Cases fixed by hand while the loop ran (listed one per line in manual_rescan.txt)
if [ -s manual_rescan.txt ]; then
  M=$(grep -v '^#' manual_rescan.txt | sort -u | paste -sd,)
  echo "[$(stamp)] manual rescan: $M"
  $PY $B/scripts/apply_overrides.py --workspaces ws | tail -1
  $PY driver.py scan --round m1 --jobs 2 --only "$M"
fi

echo "[$(stamp)] oracle control on OK cases without a verdict for their latest scan"
$PY driver.py oracle --pending --jobs 2

echo "[$(stamp)] oracle repair"
rm -f oracle_runs/oracle_repaired.txt
$PY $B/scripts/oracle_repair.py --runs oracle_runs --workspaces ws
if [ -s oracle_runs/oracle_repaired.txt ]; then
  R=$(paste -sd, oracle_runs/oracle_repaired.txt)
  echo "[$(stamp)] oracle control again on the repaired cases: $R"
  $PY driver.py oracle --only "$R" --jobs 2
fi

$PY report.py -v
echo "[$(stamp)] AFTERLOOP DONE"
