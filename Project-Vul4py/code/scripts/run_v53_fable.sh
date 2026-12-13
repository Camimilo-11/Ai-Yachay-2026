#!/usr/bin/env bash
# v5.3 (prereg/decisiones_v5_3_fable.txt): Claude Fable 5.2 como reparador en C0 + pista de cobertura, los 95
# casos de v5, igual que c0opus y c0sonnet de v5.2; despues la reevaluacion solo de formato, VRR/FAR y tokens.
# Va por el plan de Claude (Claude Code). Espera el candado de los parches: puede lanzarse mientras corre FAR2.
# uso (en la instancia, dentro de tmux):   bash ~/vul4py/scripts/run_v53_fable.sh
# avance:  tail -f ~/vul4py/runs/v53_cadena.log
# Codigos: 0 termino; 1 la revision previa fallo; 3 Claude Code sin sesion, sin acceso a Fable o en su limite.
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
set -u
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
LOG=runs/v53_cadena.log; RUNS=runs/v53; AG=c0fable; MODEL=claudecode:claude-fable-5-2
IDS=runs/preflight/v5_ids.txt; BASE=runs/v5/_baseline; MODELS=models_v53.json
mkdir -p "$RUNS" runs/servicio
say() { echo "[v53 $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
md5() { [ "$(md5sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio"; exit 1; }; }
sha() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio"; exit 1; }; }
md5 scripts/multiagent.py 86b7c03704917bbd36e90bf599c9b0a2
md5 scripts/v51_context.py c28dc70e74c24fed319f71821f7bbb2c
md5 scripts/fa_metrics.py b1ad2f963a16f6e33acd83a49772c167
md5 scripts/protocols.py 3b66e683c96635b78b4d51f775694a1f
sha scripts/eval_harness.py af97432b765da580f3d358b26d1bb28fc6a93ee644391ca83d04313f1a2f0a9b
sha scripts/patch_fix.py 607e9f64ba8afab2502c0795e6357bc5b442c02823e94e2fe13b8f64c8c805ac
sha scripts/reeval_normalizado.py e9282ef397aa96191e934abf3a891867f62bcf620361a1f4e332a74e1e663219
sha scripts/tokens_por_llamada.py bc39facb065a682120c57256803a9a184986627c6725a812a8b7421d85d6c55c
sha scripts/resumen_formato.py a19519452d618c52eaaa905874b1e8f9c346a3a266bdc850d839cfb731ec8bec
case "$(sha256sum "$IDS" | cut -d' ' -f1)" in 24106120*) ;; *) say "[!] $IDS no es la lista de v5"; exit 1 ;; esac
[ -f models_v52.json ] || { say "[!] falta models_v52.json (lo genero run_v52.sh)"; exit 1; }
python - <<'PY' | tee -a "$LOG" || exit 1
import hashlib, json
m = json.load(open("models_v52.json"))
m["claudecode:claude-fable-5-2"] = {"context": 1000000, "max_output": 16384, "reasoning_effort": "high",
                                    "price_in": 8.0, "price_out": 40.0}
t = json.dumps(m, indent=2, ensure_ascii=False) + "\n"
open("models_v53.json", "w").write(t)
print("[v53] models_v53.json = models_v52.json + claudecode:claude-fable-5-2 (high, 8/40); sha256",
      hashlib.sha256(t.encode()).hexdigest())
PY
say "comprobando Claude Code con Fable 5.2 (una llamada minima)"
out=$(python scripts/multiagent.py --models-file "$MODELS" --ping "$MODEL" 2>&1); echo "$out" | tee -a "$LOG"
echo "$out" | grep -q "^claudecode:.* 200 " || { say "[!] Claude Code no respondio con Fable 5.2: revisa la sesion (claude, /login) o si tu plan incluye Fable"; exit 3; }
mkdir -p "$RUNS/_baseline"
for id in $(cat "$IDS"); do [ -d "$RUNS/_baseline/$id" ] || cp -r "$BASE/$id" "$RUNS/_baseline/$id"; done
say "esperando el candado de parches (si FAR2 corre, empieza al terminar)"
flock runs/servicio/.lock python scripts/multiagent.py --preset c0 --ids-file "$IDS" --runs "$RUNS" --agent "$AG" \
    --repairers "$MODEL" --session v5 --models-file "$MODELS" --claudecode-limit-wait 600 --coverage-check 1 \
    2>&1 | tee -a "$RUNS/console.log"
rc=${PIPESTATUS[0]}; say "c0fable termino con codigo $rc"
[ "$rc" = 3 ] && { say "[!] sesion o limite del plan; relanza el mismo comando (lo congelado no se repite)"; exit 3; }
say "reevaluacion solo de formato de los parches que no aplicaron"
flock runs/servicio/.lock python scripts/reeval_normalizado.py --src "$RUNS" --agents "$AG" >> "$LOG" 2>&1
python scripts/resumen_formato.py --runs "$RUNS" --agente "$AG" --salida "$RUNS/resumen_$AG" | tee -a "$LOG"
python scripts/tokens_por_llamada.py --runs "$RUNS" --agentes "$AG" --precios claude-fable-5-2=8:40 \
    --salida "$RUNS/tokens_$AG" | tee -a "$LOG"
tar czf ~/v53_fable.tgz "$RUNS"/experiment_*.json "$RUNS/$AG" "$RUNS"/resumen_* "$RUNS"/tokens_* "$RUNS/console.log" \
    runs/reeval/v53_$AG runs/reeval/reeval_v53_$AG.csv "$LOG" models_v53.json 2>/dev/null
sha256sum ~/v53_fable.tgz | tee -a "$LOG"; say "listo ~/v53_fable.tgz"
