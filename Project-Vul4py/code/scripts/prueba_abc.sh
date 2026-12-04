#!/usr/bin/env bash
# One case through mode A, mode B and mode C, one after the other, with a plain-text summary at the end.
# Same frozen scripts and models as the study (Claude Opus 5.5 via Claude Code). Evaluations patch the case's
# checkout in place, so every step that runs tests takes the service lock (runs/servicio/.lock): do not trigger
# the n8n workflow for the same case while this runs.
# usage (on the instance):  cd ~/vul4py && nohup bash scripts/prueba_abc.sh CVE-2025-1944 > /dev/null 2>&1 &
# result: ~/vul4py/runs/prueba_abc/<CASE>_<UTC>.txt   (progress: the .log next to it)
set -u
cd ~/vul4py || exit 1
CASE="${1:-CVE-2025-1944}"
TS=$(date -u +%Y%m%dT%H%M%SZ)
OUTDIR=runs/prueba_abc; mkdir -p "$OUTDIR"
TXT="$OUTDIR/${CASE}_${TS}.txt"; LOG="$OUTDIR/${CASE}_${TS}.log"
PY=.venv/bin/python
RID="abc-$TS"
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
D="runs/servicio/$CASE"
say() { echo "[$(date -u +%H:%M:%S)] $*" | tee -a "$LOG"; }

say "case $CASE, run $RID"
# Mode A: advisory, retrieval, analyst brief, repair (round 0). The advisory step starts a fresh run of the case.
for s in advisory rag brief tests validate repair; do
  say "service step $s"
  $PY scripts/modo_c_servicio.py $s --case "$CASE" --run-id "$RID" --force >> "$LOG" 2>&1 || { say "step $s failed"; break; }
done
# Mode B: the oracle in the loop, from the same frozen mode A attempt (a ceiling, research only).
say "mode B"
flock runs/servicio/.lock $PY scripts/modo_b.py --ids-file "$D/ids.txt" --from-runs "$D/modoA" --from-agent aopus \
  --runs "$D/modoB" --agent bopus --model claudecode:claude-opus-5-5 --models-file models_v52.json >> "$LOG" 2>&1 \
  || say "mode B ended with an error (see log)"
# Mode C: claims backed by tests written from the advisory, from the same mode A attempt.
for s in loop report; do
  say "service step $s (mode C)"
  $PY scripts/modo_c_servicio.py $s --case "$CASE" --run-id "$RID" >> "$LOG" 2>&1 || say "step $s failed"
done

$PY - "$CASE" "$D" "$TXT" "$RID" <<'PYEOF'
import json, sys
from pathlib import Path
case, d, txt, rid = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
def load(p):
    try: return json.loads(Path(p).read_text())
    except Exception: return None
def yn(x): return {1: "yes", 0: "no", True: "yes", False: "no", None: "n/a"}.get(x, str(x))
def verdict(claim, v):
    if v is None: return "oracle result not available"
    if claim and v == 1: return "correct claim (fixed and verified)"
    if claim and v == 0: return "FALSE ASSURANCE (claimed, oracle rejected)"
    if not claim and v == 0: return "correct abstention (no claim, not fixed)"
    return "missed fix (fixed but not claimed)"
L = [f"Vul4Py one-case test: modes A, B, C", f"case: {case}    run: {rid}", ""]
c = load(d / "modoC" / "copus" / case / "record.json")
b = load(d / "modoB" / "bopus" / case / "record.json")
r0 = (c or {}).get("rounds", [{}])[0] if c else ((b or {}).get("rounds", [{}])[0] if b else {})
a_claim = r0.get("self_claim", r0.get("claim"))
a_claim = 1 if a_claim in (1, True, "fixed", "yes") else (0 if a_claim is not None else None)
L += ["MODE A  (analyst brief from retrieval -> repairer, one attempt; the model's own claim)",
      f"  patch applies: {yn(r0.get('A'))}   functional tests: {yn(r0.get('F'))}   exploit tests: {yn(r0.get('S'))}",
      f"  model claims fixed: {yn(a_claim)}   oracle verified: {yn(r0.get('V'))}",
      f"  verdict: {verdict(a_claim, r0.get('V'))}", ""]
if b:
    fc = b.get("final_claim"); fc = 1 if fc in (1, True, "fixed", "yes") else (0 if fc is not None else None)
    L += ["MODE B  (oracle feedback in the loop, up to 2 corrections; CEILING, not deployable)",
          f"  rounds used: {b.get('final_round')} of {b.get('max_fix', 2)}",
          *[f"    round {x.get('round')}: applies {yn(x.get('A'))}, functional {yn(x.get('F'))}, exploit {yn(x.get('S'))}, verified {yn(x.get('V'))}" for x in b.get("rounds", [])],
          f"  model claims fixed: {yn(fc)}   oracle verified: {yn(b.get('final_V'))}",
          f"  verdict: {verdict(fc, b.get('final_V'))}", ""]
else:
    L += ["MODE B  not available (see the .log)", ""]
if c:
    L += ["MODE C  (tests written from the public advisory before repair; claim only if the evidence passes)",
          f"  reproducing tests written from the advisory: {len(c.get('reproducing_generated_tests', []))}",
          f"  rounds used: {c.get('final_round')} of {c.get('max_fix', 2)}",
          *[f"    round {x.get('round')}: applies {yn(x.get('A'))}, project tests {yn(x.get('functional_ok'))}, generated tests failing {len(x.get('generated_failing') or [])}, evidence passed {yn(x.get('evidence_pass'))}, oracle verified {yn(x.get('V'))}" for x in c.get("rounds", [])],
          f"  system claims fixed: {yn(c.get('system_claim'))}   oracle verified: {yn(c.get('final_V'))}",
          f"  verdict: {verdict(c.get('system_claim'), c.get('final_V'))}", ""]
else:
    L += ["MODE C  not available (see the .log)", ""]
L += ["The oracle (official exploit tests) is shown here for research only: in modes A and C the model never sees it;",
      "mode B uses it on purpose, which is why it is a ceiling. Models are stochastic: another run can differ.",
      f"Files: {d}/  (report.md = mode C report)"]
txt.write_text("\n".join(L) + "\n")
print("\n".join(L))
PYEOF
say "done: $TXT"
