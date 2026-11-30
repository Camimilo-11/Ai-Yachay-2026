#!/usr/bin/env bash
# Piloto de IA local (prereg/decisiones_local.txt): el modo C completo con un modelo en la laptop del autor.
# Requiere el túnel SSH abierto desde la laptop (Ollama visible en localhost:11434 de la instancia).
# Uso:  nohup bash scripts/run_local.sh > runs/local/consola.log 2>&1 &
# Se puede relanzar con la misma orden: lo ya congelado y evaluado no se repite.
ROOT="${VUL4PY_ROOT:-$HOME/vul4py}"
cd "$ROOT" || exit 1
# shellcheck disable=SC1091
source .venv/bin/activate || exit 1
set -u
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
M="ollama:qwen-vul4py"
IDS="runs/local/ids_local3.txt"
W="python scripts/local_ollama.py"
say() { echo "[local $(date -u +%Y-%m-%dT%H:%M:%SZ)] $*"; }

curl -s --max-time 20 http://localhost:11434/api/tags | grep -q '"qwen-vul4py' \
  || { say "[!] no veo qwen-vul4py en localhost:11434: abre el túnel en la laptop y relanza"; exit 2; }
pgrep -f "multiagent.py|modo_a.py|modo_b.py|modo_c_loop.py|modo_c_pocs.py validate" >/dev/null \
  && { say "[!] hay otra corrida aplicando parches; espera a que termine"; exit 1; }

mkdir -p runs/local/modoA/_baseline
for id in $(cat "$IDS"); do [ -d "runs/local/modoA/_baseline/$id" ] || cp -r "runs/v5/_baseline/$id" "runs/local/modoA/_baseline/$id"; done

say ">>> 1/4 pruebas de ataque desde el aviso (modelo local)"
$W scripts/modo_c_pocs.py gen --ids-file "$IDS" --adv-dir runs/local/adv --out runs/local/pocs \
    --model "$M" --models-file models_local.json --concurrency 1 || { say "[!] falló la generación"; exit 3; }
say ">>> 2/4 validación de las pruebas (código vulnerable y arreglo de referencia; solo medición)"
python scripts/modo_c_pocs.py validate --out runs/local/pocs || { say "[!] falló la validación"; exit 3; }
say ">>> 3/4 modo A: parche con la etiqueta congelada de Opus (modelo local)"
$W scripts/modo_a.py --labels runs/modoA_labels --preset c0 --analyst claudecode:claude-opus-5-5 --ids-file "$IDS" \
    --runs runs/local/modoA --agent aqwen --repairers "$M" --coverage-check 1 --session v5 \
    --models-file models_local.json || { say "[!] falló el modo A"; exit 3; }
say ">>> 4/4 ciclo del modo C (modelo local)"
$W scripts/modo_c_loop.py --ids-file "$IDS" --pocs runs/local/pocs --from-runs runs/local/modoA --from-agent aqwen \
    --runs runs/local/modoC --agent cqwen --model "$M" --models-file models_local.json --session v5 \
    || { say "[!] falló el ciclo"; exit 3; }
say "=== [fin local] resumen en runs/local/modoC/cqwen_summary.json"
