#!/usr/bin/env bash
# Sandbox escalation loop, v6: resumable after a machine restart (every step skips what is done).
#   1. finish the era redo (round e0b)        2. keep or revert era per case (revert_era.py)
#   3. three auto_skip rounds (a1..a3), each over the cases still failing that it has not scanned yet
set -uo pipefail
cd /home/claude/src/full
PY=.tvenv/bin/python
B=/home/claude/src/vul4py
export VUL4PY_TOOLS_ROOT=/home/claude/src/full/ws/.vul4py_tools
export PIP_CONSTRAINT=/home/claude/src/full/ws/pip_constraints.txt
export UV_NO_CACHE=1   # (PIP_NO_CACHE_DIR=1 crashes the pip 18 of Python 3.6 venvs)
export SANDBOX_DESELECT_FILE=/home/claude/src/full/sandbox_deselect.json
stamp() { date +%H:%M:%S; }
count() { echo "$1" | tr ',' '\n' | grep -c .; }
# cases of list $1 (all not-OK cases when empty) whose latest round is not $2
todo() { $PY - "$1" "$2" <<'EOF'
import json, glob, sys
ids = [i for i in sys.argv[1].split(',') if i]
out = []
for p in sorted(glob.glob('results/*.json')):
    r = json.load(open(p)); last = r['rounds'][-1]
    if ids and r['vuln_id'] not in ids:
        continue
    if not ids and last.get('status') == 'OK':
        continue
    # a listed case is done once it has that round anywhere (era may have been reverted since);
    # an unlisted (not-OK) case is due when its latest round is another one
    # (rounds a1 < a2 < a3: a case already scanned in a later round is not due for an earlier one)
    later = {'a1': ('a1', 'a2', 'a3'), 'a2': ('a2', 'a3'), 'a3': ('a3',)}.get(sys.argv[2], (sys.argv[2],))
    done = any(x.get('round') == sys.argv[2] for x in r['rounds']) if ids else last.get('round') in later
    if not done:
        out.append(r['vuln_id'])
print(','.join(out))
EOF
}

P=$(todo "$(grep -v '^#' era_redo.txt | paste -sd,),CVE-2024-47874" e0b)
if [ -n "$P" ]; then
  echo "[$(stamp)] era redo, remaining: $P"
  $PY driver.py scan --round e0b --jobs 2 --only "$P"
fi

echo "[$(stamp)] era kept or reverted, per case"
$PY revert_era.py

for k in 1 2 3; do
  NOK=$(todo "" "a$k")
  [ -z "$NOK" ] && continue
  echo "[$(stamp)] auto_skip round a$k on $(count "$NOK") cases"
  $PY $B/scripts/auto_skip.py --workspaces ws | tail -1
  $PY $B/scripts/apply_overrides.py --workspaces ws | tail -1
  $PY driver.py scan --round a$k --jobs 2 --only "$NOK"
done

echo "[$(stamp)] status after escalation"
$PY driver.py status
echo "[$(stamp)] FIXLOOP DONE"
