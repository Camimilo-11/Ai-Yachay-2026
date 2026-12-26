#!/usr/bin/env bash
# Second look at the cases first classified as sandbox-limited (logs/fixloop9.log). For the ids given:
# rescan (round m2), up to three auto_skip rounds (b1-b3) for the ones still failing, then the oracle
# control, oracle repair and a re-check, and the report. Resumable per round.
#   bash fixloop11.sh CVE-...,CVE-... [RESCAN_LABEL=m2] [AUTO_SKIP_PREFIX=b]
set -uo pipefail
cd /home/claude/src/full
PY=.tvenv/bin/python
B=/home/claude/src/vul4py
export VUL4PY_TOOLS_ROOT=/home/claude/src/full/ws/.vul4py_tools
export PIP_CONSTRAINT=/home/claude/src/full/ws/pip_constraints.txt
export UV_NO_CACHE=1
export SANDBOX_DESELECT_FILE=/home/claude/src/full/sandbox_deselect.json
export VUL4PY_TEST_TIMEOUT=3600   # gradio's functional suite takes ~31 min here
export SCAN_TIMEOUT=10800
export NO_HEAVY_LOCK=1
IDS="$1"
R0="${2:-m2}"     # label of the rescan round
P="${3:-b}"        # prefix of the auto_skip rounds
stamp() { date +%H:%M:%S; }
last_round() { $PY -c "import json,sys; print(json.load(open('results/'+sys.argv[1]+'.json'))['rounds'][-1].get('round'))" "$1"; }
not_ok() { $PY - "$IDS" <<'EOF'
import json, sys
out = []
for v in sys.argv[1].split(','):
    r = json.load(open(f'results/{v}.json'))['rounds'][-1]
    if r.get('status') != 'OK':
        out.append(v)
print(','.join(out))
EOF
}

TODO=""
for v in $(echo "$IDS" | tr ',' ' '); do
  case "$(last_round "$v")" in "$R0"|"${P}1"|"${P}2"|"${P}3") ;; *) TODO="$TODO,$v";; esac
done
TODO="${TODO#,}"
if [ -n "$TODO" ]; then
  echo "[$(stamp)] rescan $R0: $TODO"
  $PY $B/scripts/apply_overrides.py --workspaces ws | tail -1
  $PY driver.py scan --round "$R0" --jobs 2 --only "$TODO" --timeout "${SCAN_TIMEOUT:-3600}"
fi
for k in 1 2 3; do
  NOK=$(not_ok)
  [ -z "$NOK" ] && break
  NOK=$(for v in $(echo "$NOK" | tr ',' ' '); do
          r=$(last_round "$v"); case "$r" in "$P$k"|"$P$((k+1))"|"${P}3") ;; *) echo "$v";; esac
        done | paste -sd, -)
  [ -z "$NOK" ] && continue
  echo "[$(stamp)] auto_skip round $P$k on $NOK"
  $PY $B/scripts/auto_skip.py --workspaces ws | tail -1
  $PY $B/scripts/apply_overrides.py --workspaces ws | tail -1
  $PY driver.py scan --round "$P$k" --jobs 2 --only "$NOK" --timeout "${SCAN_TIMEOUT:-3600}"
done

echo "[$(stamp)] oracle control on the new OK cases"
$PY driver.py oracle --pending --free-venvs --jobs 2
rm -f oracle_runs/oracle_repaired.txt
$PY $B/scripts/oracle_repair.py --runs oracle_runs --workspaces ws
if [ -s oracle_runs/oracle_repaired.txt ]; then
  $PY driver.py oracle --only "$(paste -sd, oracle_runs/oracle_repaired.txt)" --free-venvs --jobs 2
fi
$PY report.py -v
echo "[$(stamp)] FIXLOOP11 DONE"
