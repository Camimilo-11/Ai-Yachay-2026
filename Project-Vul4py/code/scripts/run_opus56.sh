#!/usr/bin/env bash
# C0 y Modo C v3 con Claude Opus 5.6 como reparador en los 65 casos de confirmacion (prereg/decisiones_opus56.txt).
# Igual que c0fable (v5.3) y cfable3_65, cambiando solo el modelo. Empaqueta ~/opus56.tgz al final.
# Relanzar el mismo comando salta lo que ya esta hecho.
# uso (en la instancia):  cd ~/vul4py && nohup bash scripts/run_opus56.sh > /dev/null 2>&1 &
# avance:  tail -f ~/vul4py/runs/opus56.log
# Codigos: 0 termino; 1 la revision previa fallo; 3 sesion o limite del plan (relanzar); 4 C0 quedo con errores de API
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
set -u
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
LOG=runs/opus56.log; RUNS=runs/v56; AG=c0opus56; LAG=copus56_65; MODEL=claudecode:claude-opus-5-6
IDS=runs/preflight/confirm65_ids.txt; BASE=runs/v5/_baseline; MODELS=models_v56.json; POCS=runs/modoC_pocs65
mkdir -p "$RUNS/_baseline" runs/modoC3 runs/servicio
say() { echo "[opus56 $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
sha() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio o falta"; exit 1; }; }
[ "$(md5sum scripts/multiagent.py | cut -d' ' -f1)" = 86b7c03704917bbd36e90bf599c9b0a2 ] || { say "[!] multiagent.py cambio"; exit 1; }
sha scripts/multiagent_limite.py 7ca0934bc409df620a5ca50f7d7819842bbb8b7fc4b4aac92ca353577528d849
sha scripts/eval_harness.py af97432b765da580f3d358b26d1bb28fc6a93ee644391ca83d04313f1a2f0a9b
sha scripts/patch_fix.py 607e9f64ba8afab2502c0795e6357bc5b442c02823e94e2fe13b8f64c8c805ac
sha scripts/modo_b.py e2fedff3ddce6bb67c3d3ab562236b2647bbf6061ad36c27f35a79bf6035c6bd
sha scripts/modo_c_loop.py c65dcc9dc05c3454d5df418038948ba4a8b0a5dc5677a174f228190b1420513b
sha scripts/modo_c_loop_v3.py 979015df947cd8b3604f60ba400dc2ece870e9786f630a891d24500ae7e86175
sha scripts/reeval_normalizado.py e9282ef397aa96191e934abf3a891867f62bcf620361a1f4e332a74e1e663219
sha scripts/tokens_por_llamada.py bc39facb065a682120c57256803a9a184986627c6725a812a8b7421d85d6c55c
sha scripts/resumen_formato.py a19519452d618c52eaaa905874b1e8f9c346a3a266bdc850d839cfb731ec8bec
sha models_v53.json d67be263181ff54616388a2a2a7a80bcfd1f6a809ccbfac3687f2999b3b60d39
[ "$(tr -d '\r' < "$IDS" | sort | sha256sum | cut -d' ' -f1)" = aa24d77e306b3f866d8911fc096e567009024d68d8bea3176f849d1d99308897 ] || { say "[!] $IDS no es la lista de los 65"; exit 1; }
[ -d "$POCS" ] || { say "[!] falta $POCS"; exit 1; }
if pgrep -f "multiagent|modo_b.py|modo_c_loop|modo_c_pocs|modo_c_servicio.py|eval_harness.py|run_agent.py|agente_cc.py" > /dev/null; then
  say "[!] hay otra corrida activa"; exit 1
fi
exec 9>runs/servicio/.lock
flock -n 9 || { say "[!] el candado de parches esta tomado"; exit 1; }
python - <<'PY' | tee -a "$LOG"
import hashlib, json
m = json.load(open("models_v53.json"))
m["claudecode:claude-opus-5-6"] = {"context": 1000000, "max_output": 16384, "reasoning_effort": "high",
                                   "price_in": 4.0, "price_out": 20.0}
t = json.dumps(m, indent=2, ensure_ascii=False) + "\n"
open("models_v56.json", "w").write(t)
print("[opus56] models_v56.json = models_v53.json + claudecode:claude-opus-5-6 (high, 4/20); sha256",
      hashlib.sha256(t.encode()).hexdigest())
PY
[ -f "$MODELS" ] || exit 1
say "Claude Code $(claude --version); comprobando Opus 5.6"
out=$(python scripts/multiagent.py --models-file "$MODELS" --ping "$MODEL" 2>&1); echo "$out" | tee -a "$LOG"
echo "$out" | grep -q "^claudecode:.* 200 " || { say "[!] Claude Code no respondio con Opus 5.6"; exit 3; }
for id in $(tr -d '\r' < "$IDS"); do [ -d "$RUNS/_baseline/$id" ] || cp -r "$BASE/$id" "$RUNS/_baseline/$id"; done

say "1/3 C0 con pista de cobertura, 65 casos, agente $AG"
python scripts/multiagent_limite.py --preset c0 --ids-file "$IDS" --runs "$RUNS" --agent "$AG" --repairers "$MODEL" \
    --session v5 --models-file "$MODELS" --claudecode-limit-wait 600 --coverage-check 1 >> "$LOG" 2>&1
rc=$?; say "C0 termino con codigo $rc"
[ "$rc" = 0 ] || exit 3
python - "$RUNS/$AG" "$IDS" <<'PY' >> "$LOG" || { say "[!] C0 incompleto por errores de API: no sigo con el Modo C, avisar antes de rehacer"; exit 4; }
import json, sys
from collections import Counter
from pathlib import Path
src, ids = Path(sys.argv[1]), Path(sys.argv[2]).read_text().split()
bad, served = [], Counter()
def walk(x, out):
    if isinstance(x, dict):
        if x.get("model_reported"):
            out.add(x["model_reported"])
        for v in x.values():
            walk(v, out)
    elif isinstance(x, list):
        for v in x:
            walk(v, out)
for v in ids:
    f = src / v / "llm_response.json"
    if not f.exists():
        bad.append((v, "sin respuesta")); continue
    j = json.loads(f.read_text())
    st = j.get("stages") or {}
    st = st.values() if isinstance(st, dict) else st
    if "API" in (j.get("incomplete_reason") or "") or any((s or {}).get("status") == "error" for s in st):
        bad.append((v, "error de API"))
    s = set(); walk(j, s)
    served[" | ".join(sorted(s)) or "no informado"] += 1
print("[opus56] modelo que respondio en C0 (casos):", dict(served))
print("[opus56] casos con problema de API:", bad)
sys.exit(1 if bad else 0)
PY
python scripts/reeval_normalizado.py --src "$RUNS" --agents "$AG" >> "$LOG" 2>&1
python scripts/resumen_formato.py --runs "$RUNS" --agente "$AG" --salida "$RUNS/resumen_$AG" >> "$LOG" 2>&1
python scripts/tokens_por_llamada.py --runs "$RUNS" --agentes "$AG" --precios claude-opus-5-6=4:20 --salida "$RUNS/tokens_$AG" >> "$LOG" 2>&1

say "2/3 Modo C v3, 65 casos, agente $LAG"
python scripts/modo_c_loop_v3.py --ids-file "$IDS" --pocs "$POCS" --from-runs "$RUNS" --from-agent "$AG" \
    --runs runs/modoC3 --agent "$LAG" --model "$MODEL" --models-file "$MODELS" >> "$LOG" 2>&1
rc=$?; say "Modo C termino con codigo $rc"
[ "$rc" = 0 ] || exit 3

say "3/3 empaquetando"
tar czf ~/opus56.tgz "$RUNS"/experiment_*.json "$RUNS/$AG" "$RUNS"/resumen_* "$RUNS"/tokens_* runs/reeval/v56_$AG \
    runs/reeval/reeval_v56_$AG.csv runs/modoC3/${LAG}* "$LOG" "$MODELS" 2>> "$LOG"
sha256sum ~/opus56.tgz | tee -a "$LOG"; say "FIN: listo ~/opus56.tgz (ya puedes apagar la instancia)"
