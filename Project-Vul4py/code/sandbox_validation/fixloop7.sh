#!/usr/bin/env bash
# After afterloop.sh: two more auto_skip rounds (a4, a5) for the cases still failing, then the oracle
# control on every new OK case, oracle repair, re-check, report. Resumable.
set -uo pipefail
cd /home/claude/src/full
PY=.tvenv/bin/python
B=/home/claude/src/vul4py
export VUL4PY_TOOLS_ROOT=/home/claude/src/full/ws/.vul4py_tools
export PIP_CONSTRAINT=/home/claude/src/full/ws/pip_constraints.txt
export UV_NO_CACHE=1
export SANDBOX_DESELECT_FILE=/home/claude/src/full/sandbox_deselect.json
stamp() { date +%H:%M:%S; }
count() { echo "$1" | tr ',' '\n' | grep -c .; }
todo() { $PY - "$1" <<'EOF'
import json, glob, sys
later = {'a4': ('a4', 'a5'), 'a5': ('a5',)}[sys.argv[1]]
out = []
for p in sorted(glob.glob('results/*.json')):
    r = json.load(open(p)); last = r['rounds'][-1]
    if last.get('status') != 'OK' and last.get('round') not in later:
        out.append(r['vuln_id'])
print(','.join(out))
EOF
}

echo "[$(stamp)] waiting for AFTERLOOP DONE"
until grep -q "AFTERLOOP DONE" logs/afterloop.log 2>/dev/null; do sleep 60; done

for k in 4 5; do
  NOK=$(todo "a$k")
  [ -z "$NOK" ] && continue
  echo "[$(stamp)] auto_skip round a$k on $(count "$NOK") cases"
  $PY $B/scripts/auto_skip.py --workspaces ws | tail -1
  $PY $B/scripts/apply_overrides.py --workspaces ws | tail -1
  $PY driver.py scan --round a$k --jobs 2 --only "$NOK"
done

echo "[$(stamp)] oracle control on the new OK cases"
$PY driver.py oracle --pending --free-venvs --jobs 2
rm -f oracle_runs/oracle_repaired.txt
$PY $B/scripts/oracle_repair.py --runs oracle_runs --workspaces ws
if [ -s oracle_runs/oracle_repaired.txt ]; then
  $PY driver.py oracle --only "$(paste -sd, oracle_runs/oracle_repaired.txt)" --free-venvs --jobs 2
fi
$PY report.py -v
echo "[$(stamp)] FIXLOOP7 DONE"
