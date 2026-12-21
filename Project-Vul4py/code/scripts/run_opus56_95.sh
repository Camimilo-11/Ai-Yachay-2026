#!/usr/bin/env bash
# Completa los 95 casos con Opus 5.6 (prereg/decisiones_opus56.txt, adenda 1): espera a run_opus56.sh (65 casos), lo
# relanza si se detuvo por el limite, y sigue con los 30 de la muestra principal: C0 y Modo C v3. Empaqueta ~/opus56_95.tgz
# Se puede lanzar mientras run_opus56.sh corre. Relanzarlo salta lo ya hecho.
# uso (en la instancia):  cd ~/vul4py && nohup bash scripts/run_opus56_95.sh > /dev/null 2>&1 &
# avance:  tail -f ~/vul4py/runs/opus56.log
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
set -u
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
LOG=runs/opus56.log; RUNS=runs/v56; AG=c0opus56; LAG=copus56_30; MODEL=claudecode:claude-opus-5-6
IDS=runs/preflight/main_ids.txt; BASE=runs/v5/_baseline; MODELS=models_v56.json; POCS=runs/modoC_pocs
mkdir -p runs/servicio
say() { echo "[opus56-95 $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
sha() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio o falta"; exit 1; }; }
exec 8>runs/servicio/.opus56_95.lock
flock -n 8 || { echo "run_opus56_95.sh ya esta corriendo"; exit 1; }
sha scripts/run_opus56.sh 22d728d1a18aeebb38fe0cfc43fb12310e3c5d074e465fee4b2d05434259965c
[ "$(tr -d '\r' < "$IDS" | sort | sha256sum | cut -d' ' -f1)" = eaa2a3c5b28722c02ad32a84d8061f66efe8e01d2ed4013f8bdabc803dd850d2 ] || { say "[!] $IDS no es la lista de los 30"; exit 1; }
[ -d "$POCS" ] || { say "[!] falta $POCS"; exit 1; }
say "esperando a que termine run_opus56.sh (65 casos)"
for intento in 1 2 3 4; do
  while pgrep -f "run_opus56\.sh" > /dev/null; do sleep 60; done
  [ -f runs/modoC3/copus56_65_summary.json ] && break
  [ "$intento" = 4 ] && { say "[!] los 65 no terminaron tras 3 relanzamientos"; exit 3; }
  say "los 65 no estan completos: relanzo run_opus56.sh (intento $intento)"
  bash scripts/run_opus56.sh 8>&- > /dev/null 2>&1; rc=$?
  case "$rc" in 1|4) say "[!] run_opus56.sh salio con codigo $rc: revisar antes de seguir"; exit "$rc" ;; esac
done
exec 9>runs/servicio/.lock
flock 9
[ -f "$RUNS/experiment_$AG.json" ] && [ ! -f "$RUNS/experiment_${AG}_65.json" ] && cp "$RUNS/experiment_$AG.json" "$RUNS/experiment_${AG}_65.json"
for id in $(tr -d '\r' < "$IDS"); do [ -d "$RUNS/_baseline/$id" ] || cp -r "$BASE/$id" "$RUNS/_baseline/$id"; done
say "C0, 30 casos de la muestra principal, agente $AG"
python scripts/multiagent_limite.py --preset c0 --ids-file "$IDS" --runs "$RUNS" --agent "$AG" --repairers "$MODEL" \
    --session v5 --models-file "$MODELS" --claudecode-limit-wait 600 --coverage-check 1 >> "$LOG" 2>&1
rc=$?; say "C0 (30) termino con codigo $rc"
[ "$rc" = 0 ] || exit 3
python - "$RUNS/$AG" "$IDS" <<'PY' >> "$LOG" || { say "[!] C0 (30) con errores de API: no sigo con el Modo C"; exit 4; }
import json, sys
from pathlib import Path
src, bad = Path(sys.argv[1]), []
for v in Path(sys.argv[2]).read_text().split():
    f = src / v / "llm_response.json"
    if not f.exists():
        bad.append((v, "sin respuesta")); continue
    j = json.loads(f.read_text())
    st = j.get("stages") or {}
    st = st.values() if isinstance(st, dict) else st
    if "API" in (j.get("incomplete_reason") or "") or any((s or {}).get("status") == "error" for s in st):
        bad.append((v, "error de API"))
print("[opus56-95] casos con problema de API:", bad)
sys.exit(1 if bad else 0)
PY
python scripts/reeval_normalizado.py --src "$RUNS" --agents "$AG" >> "$LOG" 2>&1
python scripts/resumen_formato.py --runs "$RUNS" --agente "$AG" --salida "$RUNS/resumen95_$AG" >> "$LOG" 2>&1
python scripts/tokens_por_llamada.py --runs "$RUNS" --agentes "$AG" --precios claude-opus-5-6=4:20 --salida "$RUNS/tokens95_$AG" >> "$LOG" 2>&1
say "Modo C v3, 30 casos, agente $LAG"
python scripts/modo_c_loop_v3.py --ids-file "$IDS" --pocs "$POCS" --from-runs "$RUNS" --from-agent "$AG" \
    --runs runs/modoC3 --agent "$LAG" --model "$MODEL" --models-file "$MODELS" >> "$LOG" 2>&1
rc=$?; say "Modo C (30) termino con codigo $rc"
[ "$rc" = 0 ] || exit 3
tar czf ~/opus56_95.tgz "$RUNS"/experiment_*.json "$RUNS/$AG" "$RUNS"/resumen* "$RUNS"/tokens* runs/reeval/v56_$AG \
    runs/reeval/reeval_v56_$AG.csv runs/modoC3/copus56_* "$LOG" "$MODELS" 2>> "$LOG"
sha256sum ~/opus56_95.tgz | tee -a "$LOG"; say "FIN DE LOS 95: listo ~/opus56_95.tgz (ya puedes apagar la instancia)"
