#!/usr/bin/env bash
# v5.3, adenda 1 (prereg/decisiones_v5_3_fable.txt): rehace los casos que el limite del plan dejo como error de API.
# 1) espera el candado de parches y lo mantiene hasta el final (FAR2 reeval puede estar corriendo);
# 2) aparta (no borra) en runs/v53/_apartados_limite/ los casos con error de API por el limite;
# 3) vuelve a correr c0fable con multiagent_limite.py, que ahora espera el reinicio del limite (hasta 10 h por vez);
# 4) reevaluacion de formato, resumen y tokens, y empaqueta ~/v53_fable_completo.tgz
# uso (en la instancia):  nohup bash ~/vul4py/scripts/run_v53_reanudar.sh > /dev/null 2>&1 &
# avance:  tail -f ~/vul4py/runs/v53_cadena.log   y   tail -f ~/vul4py/runs/v53/console.log
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
set -u
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
LOG=runs/v53_cadena.log; RUNS=runs/v53; AG=c0fable; MODEL=claudecode:claude-fable-5-2
IDS=runs/preflight/v5_ids.txt; MODELS=models_v53.json; APART=$RUNS/_apartados_limite
say() { echo "[v53 $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
md5() { [ "$(md5sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio"; exit 1; }; }
sha() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio"; exit 1; }; }
md5 scripts/multiagent.py 86b7c03704917bbd36e90bf599c9b0a2
sha scripts/multiagent_limite.py 7ca0934bc409df620a5ca50f7d7819842bbb8b7fc4b4aac92ca353577528d849
sha scripts/reeval_normalizado.py e9282ef397aa96191e934abf3a891867f62bcf620361a1f4e332a74e1e663219
sha scripts/tokens_por_llamada.py bc39facb065a682120c57256803a9a184986627c6725a812a8b7421d85d6c55c
sha scripts/resumen_formato.py a19519452d618c52eaaa905874b1e8f9c346a3a266bdc850d839cfb731ec8bec
[ -f "$MODELS" ] || { say "[!] falta $MODELS"; exit 1; }
exec 9>runs/servicio/.lock
say "reanudar: esperando el candado de parches"
flock 9
say "reanudar: candado tomado"
[ -f "$RUNS/experiment_$AG.json" ] && [ ! -f "$RUNS/experiment_${AG}_parte1.json" ] && cp "$RUNS/experiment_$AG.json" "$RUNS/experiment_${AG}_parte1.json"
python - "$RUNS/$AG" "$APART" <<'PY' | tee -a "$LOG"
import json, shutil, sys
from pathlib import Path
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
dst.mkdir(parents=True, exist_ok=True)
moved = []
for d in sorted(p for p in src.iterdir() if p.is_dir()):
    f = d / "llm_response.json"
    if not f.exists():
        continue
    j = json.loads(f.read_text())
    stages = j.get("stages") or {}
    st = stages.values() if isinstance(stages, dict) else stages
    api_err = j.get("generation_status") != "complete" and "API" in (j.get("incomplete_reason") or "")
    stage_err = any((s or {}).get("status") == "error" for s in st)
    if api_err or stage_err:
        why = "error de API en la generacion" if api_err else "error de API en la llamada de cobertura"
        if (dst / d.name).exists():
            sys.exit(f"[v53] ya existe {dst / d.name}; no se sobrescribe")
        shutil.move(str(d), str(dst / d.name))
        moved.append(f"{d.name}\t{why}")
(dst / "apartados.tsv").write_text("\n".join(moved) + "\n")
print(f"[v53] apartados {len(moved)} casos en {dst} (lista en apartados.tsv)")
PY
say "rehaciendo c0fable con multiagent_limite.py (los casos ya completos se saltan)"
python scripts/multiagent_limite.py --preset c0 --ids-file "$IDS" --runs "$RUNS" --agent "$AG" \
    --repairers "$MODEL" --session v5 --models-file "$MODELS" --claudecode-limit-wait 600 --coverage-check 1 \
    2>&1 | tee -a "$RUNS/console.log"
rc=${PIPESTATUS[0]}; say "c0fable (reanudar) termino con codigo $rc"
[ "$rc" = 3 ] && { say "[!] sesion o limite del plan tras 10 h de espera; relanza este mismo script"; exit 3; }
say "reevaluacion solo de formato"
python scripts/reeval_normalizado.py --src "$RUNS" --agents "$AG" >> "$LOG" 2>&1
python scripts/resumen_formato.py --runs "$RUNS" --agente "$AG" --salida "$RUNS/resumen_$AG" | tee -a "$LOG"
python scripts/tokens_por_llamada.py --runs "$RUNS" --agentes "$AG,_apartados_limite" --precios claude-fable-5-2=8:40 \
    --salida "$RUNS/tokens_$AG" | tee -a "$LOG"
tar czf ~/v53_fable_completo.tgz "$RUNS"/experiment_*.json "$RUNS/$AG" "$APART" "$RUNS"/resumen_* "$RUNS"/tokens_* \
    "$RUNS/console.log" runs/reeval/v53_$AG runs/reeval/reeval_v53_$AG.csv "$LOG" "$MODELS" 2>/dev/null
sha256sum ~/v53_fable_completo.tgz | tee -a "$LOG"; say "listo ~/v53_fable_completo.tgz"
