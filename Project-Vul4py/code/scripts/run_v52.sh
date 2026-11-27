#!/usr/bin/env bash
# v5.2: cadena de corridas en la instancia (prereg/decisiones_v5_2.txt). Sin llamadas de API de pago:
# los tres modelos van por el plan de Claude (Claude Code).
#
# Uso, dentro de tmux y desde cualquier carpeta:
#     bash ~/vul4py/scripts/run_v52.sh                 # todas las etapas, en orden
#     bash ~/vul4py/scripts/run_v52.sh a0 puerta       # solo las etapas que se nombren
# Etapas:
#     a0      Parte A, C0 en los 5 casos lentos: a0sonnet, a0opus
#     puerta  puerta técnica (scripts/v52_gate.py); si no pasa, la cadena se detiene aquí
#     b       Parte B, los 95 casos con C0 + pista de cobertura: c0sonnet, c0opus
#     ag      Parte A, C0g en los 5 casos lentos: aghaiku, agsonnet, agopus
# Se puede volver a lanzar con la misma orden: lo ya congelado y evaluado no se repite.
# Códigos de salida: 0 = terminó; 1 = la revisión previa falló (no corrió nada); 2 = la puerta técnica no
# pasó; 3 = Claude Code perdió la sesión o el plan siguió en su límite (iniciar sesión o esperar, y relanzar).
ROOT="${VUL4PY_ROOT:-$HOME/vul4py}"
cd "$ROOT" || { echo "[v52] no existe $ROOT"; exit 1; }
if [ -z "${V52_TEST:-}" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate || { echo "[v52] no se pudo activar .venv"; exit 1; }
fi
set -u
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2

MA="${V52_MULTIAGENT:-python scripts/multiagent.py}"      # V52_* solo se usan en las pruebas locales
IDS95="${V52_IDS95:-runs/preflight/v5_ids.txt}"
HARD="runs/preflight/hard5_ids.txt"
BASE="${V52_BASELINE:-runs/v5/_baseline}"
RUNS_A="runs/v52_hard"
RUNS_B="runs/v52"
MODELS="models_v52.json"
LIMIT_WAIT=600
LOG="runs/v52_cadena.log"
SONNET="claudecode:claude-sonnet-5-5"
OPUS="claudecode:claude-opus-5-5"
HAIKU="claudecode:claude-haiku-5-5"

mkdir -p runs
say() { echo "[v52 $(date -u +%Y-%m-%dT%H:%M:%SZ)] $*" | tee -a "$LOG"; }

STAGES="$*"
[ -n "$STAGES" ] || STAGES="a0 puerta b ag"
for s in $STAGES; do
  case "$s" in a0|puerta|b|ag) ;; *) echo "[v52] etapa desconocida: $s (a0, puerta, b, ag)"; exit 1 ;; esac
done

# ---------------------------------------------------------------- revisión previa (no llama a ningún modelo)
check_md5() {  # check_md5 <archivo> <md5 esperado>
  local got; got=$(md5sum "$1" 2>/dev/null | cut -d' ' -f1)
  [ "$got" = "$2" ] || { say "[!] $1: md5 ${got:-no existe}, se esperaba $2"; return 1; }
}

preflight() {
  local bad=0
  if pgrep -f "python[0-9.]* +[^ ]*scripts/multiagent\.py" >/dev/null 2>&1; then
    say "[!] ya hay un multiagent.py corriendo; nunca dos a la vez"; return 1
  fi
  if [ -z "${V52_TEST:-}" ]; then
    check_md5 scripts/multiagent.py 86b7c03704917bbd36e90bf599c9b0a2 || bad=1
    check_md5 scripts/v51_context.py c28dc70e74c24fed319f71821f7bbb2c || bad=1
    check_md5 scripts/fa_metrics.py b1ad2f963a16f6e33acd83a49772c167 || bad=1
    check_md5 scripts/protocols.py 3b66e683c96635b78b4d51f775694a1f || bad=1
    local eh; eh=$(sha256sum scripts/eval_harness.py 2>/dev/null | cut -d' ' -f1)
    [ "$eh" = "af97432b765da580f3d358b26d1bb28fc6a93ee644391ca83d04313f1a2f0a9b" ] \
      || { say "[!] scripts/eval_harness.py: sha256 distinto del de v5"; bad=1; }
    case "$(sha256sum "$IDS95" 2>/dev/null | cut -d' ' -f1)" in
      24106120*) ;; *) say "[!] $IDS95 no es la lista de 95 casos de v5"; bad=1 ;; esac
  fi
  [ -f scripts/v52_gate.py ] || { say "[!] falta scripts/v52_gate.py"; bad=1; }
  [ -f "$HARD" ] || { say "[!] falta $HARD"; bad=1; }
  [ "$(grep -c . "$HARD" 2>/dev/null)" = "5" ] || { say "[!] $HARD debe tener 5 casos"; bad=1; }
  local id
  for id in $(cat "$HARD" 2>/dev/null); do
    grep -qx "$id" "$IDS95" || { say "[!] $id no está en $IDS95"; bad=1; }
  done
  for id in $(cat "$IDS95" 2>/dev/null); do
    [ -f "$BASE/$id/env_check.json" ] || { say "[!] falta el control del oráculo de $id en $BASE"; bad=1; }
  done
  [ "$bad" = 0 ] || return 1

  # models_v52.json: el models.json de la instancia con esfuerzo high en Sonnet y Opus (decisiones: models_file)
  local mout
  mout=$(python - "$MODELS" <<'PY'
import hashlib, json, sys
src = json.load(open("models.json", encoding="utf-8"))
out = json.loads(json.dumps(src))
for spec in ("claudecode:claude-sonnet-5-5", "claudecode:claude-opus-5-5"):
    if spec not in out:
        sys.exit(f"[v52] models.json no tiene {spec}")
    out[spec]["reasoning_effort"] = "high"
if out.get("claudecode:claude-haiku-5-5", {}).get("reasoning_effort") != "high":
    sys.exit("[v52] se esperaba claudecode:claude-haiku-5-5 con reasoning_effort high en models.json")
text = json.dumps(out, indent=2, ensure_ascii=False) + "\n"
open(sys.argv[1], "w", encoding="utf-8").write(text)
changed = sorted(k for k in out if out[k] != src[k])
print("[v52] models.json md5", hashlib.md5(open("models.json", "rb").read()).hexdigest(),
      "->", sys.argv[1], "sha256", hashlib.sha256(text.encode()).hexdigest(), "cambian:", ", ".join(changed) or "nada")
PY
  ) || { say "[!] no se pudo generar $MODELS: $mout"; return 1; }
  echo "$mout" | tee -a "$LOG"
  df -h . | tail -1 | awk '{print "[v52] disco: " $4 " libres de " $2}' | tee -a "$LOG"
  local free_kb; free_kb=$(df -Pk . | tail -1 | awk '{print $4}')
  [ "${free_kb:-0}" -ge 2000000 ] || { say "[!] quedan menos de 2 GB libres en el disco"; return 1; }

  if [ -z "${V52_TEST:-}" ]; then      # una llamada mínima por modelo: comprueba la sesión de Claude Code
    say "comprobando la sesión de Claude Code (una llamada mínima por modelo)"
    local out; out=$($MA --models-file "$MODELS" --ping "$SONNET,$OPUS,$HAIKU" 2>&1)
    echo "$out" | tee -a "$LOG"
    local okc; okc=$(echo "$out" | grep -c "^claudecode:.* 200 ")
    [ "$okc" = "3" ] || { say "[!] Claude Code no respondió con los tres modelos: entra con 'claude', luego /login, y relanza"; return 3; }
  fi
  return 0
}

# ---------------------------------------------------------------- una corrida
copy_baseline() {  # copy_baseline <carpeta de corridas> <archivo de ids>
  local runs="$1" ids="$2" id
  mkdir -p "$runs/_baseline"
  for id in $(cat "$ids"); do
    [ -d "$runs/_baseline/$id" ] || cp -r "$BASE/$id" "$runs/_baseline/$id"
  done
  [ -f "$runs/decisiones_v5_2.txt" ] || cp runs/v52_pkg/v52_instancia/decisiones_v5_2.txt "$runs/" 2>/dev/null || true
}

run_arm() {  # run_arm <carpeta> <ids> <brazo> <preset> <modelo> [opciones extra]
  local runs="$1" ids="$2" agent="$3" preset="$4" model="$5"; shift 5
  say ">>> $runs/$agent: preset $preset, $model $*"
  # shellcheck disable=SC2086
  $MA --preset "$preset" --ids-file "$ids" --runs "$runs" --agent "$agent" --repairers "$model" \
      --session v5 --models-file "$MODELS" --claudecode-limit-wait "$LIMIT_WAIT" "$@" ${V52_EXTRA:-} \
      2>&1 | tee -a "$runs/console.log"
  local rc=${PIPESTATUS[0]}
  say "<<< $runs/$agent terminó con código $rc"
  if [ "$rc" = 3 ]; then
    say "[!] Claude Code perdió la sesión o el plan siguió en su límite. Nada quedó dañado: revisa la sesión"
    say "    (claude, luego /login) o espera el reinicio del límite, y relanza: bash scripts/run_v52.sh $STAGES"
    exit 3
  fi
  return 0
}

# ---------------------------------------------------------------- cadena
say "=== cadena v5.2: etapas [$STAGES] ==="
preflight; rc=$?
[ "$rc" = 0 ] || { say "[!] la revisión previa falló (código $rc): no se corrió nada"; exit "$rc"; }

for s in $STAGES; do
  case "$s" in
    a0)
      copy_baseline "$RUNS_A" "$HARD"
      run_arm "$RUNS_A" "$HARD" a0sonnet c0 "$SONNET"
      run_arm "$RUNS_A" "$HARD" a0opus c0 "$OPUS"
      ;;
    puerta)
      python scripts/v52_gate.py --runs "$RUNS_A" --expect 5 a0sonnet a0opus 2>&1 | tee -a "$LOG"
      if [ "${PIPESTATUS[0]}" != 0 ]; then
        say "[!] la puerta técnica no pasó: la cadena se detiene aquí y espera revisión"
        exit 2
      fi
      ;;
    b)
      copy_baseline "$RUNS_B" "$IDS95"
      run_arm "$RUNS_B" "$IDS95" c0sonnet c0 "$SONNET" --coverage-check 1
      run_arm "$RUNS_B" "$IDS95" c0opus c0 "$OPUS" --coverage-check 1
      ;;
    ag)
      copy_baseline "$RUNS_A" "$HARD"
      run_arm "$RUNS_A" "$HARD" aghaiku c0g "$HAIKU"
      run_arm "$RUNS_A" "$HARD" agsonnet c0g "$SONNET"
      run_arm "$RUNS_A" "$HARD" agopus c0g "$OPUS"
      ;;
  esac
done
say "=== [fin v52] etapas [$STAGES] terminadas ==="
