#!/usr/bin/env bash
# RAG modo A en la instancia (prereg/decisiones_modo_a.txt). Se puede lanzar mientras corre v5.2: espera a que
# termine la cadena v5.2 (nunca dos multiagent.py a la vez) y arranca sola.
#
# Uso, dentro de tmux:
#     bash ~/vul4py/scripts/run_modo_a.sh            # asonnet y luego aopus
#     bash ~/vul4py/scripts/run_modo_a.sh asonnet    # solo los brazos que se nombren
# Se puede relanzar con la misma orden: lo ya congelado y evaluado no se repite.
# Códigos de salida: 0 = terminó; 1 = la revisión previa falló (no corrió nada); 3 = Claude Code perdió la sesión
# o el plan siguió en su límite (iniciar sesión o esperar, y relanzar).
ROOT="${VUL4PY_ROOT:-$HOME/vul4py}"
cd "$ROOT" || { echo "[modoA] no existe $ROOT"; exit 1; }
if [ -z "${MODOA_TEST:-}" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate || { echo "[modoA] no se pudo activar .venv"; exit 1; }
fi
set -u
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2

DRIVER="${MODOA_DRIVER:-python scripts/modo_a.py}"
IDS="${MODOA_IDS:-runs/preflight/v5_ids.txt}"
BASE="${MODOA_BASELINE:-runs/v5/_baseline}"
LABELS="runs/modoA_labels"
RUNS="runs/modoA"
MODELS="models_v52.json"
LOG="runs/modoA_cadena.log"
ANALYST="claudecode:claude-opus-5-5"
SONNET="claudecode:claude-sonnet-5-5"
OPUS="claudecode:claude-opus-5-5"
mkdir -p runs
say() { echo "[modoA $(date -u +%Y-%m-%dT%H:%M:%SZ)] $*" | tee -a "$LOG"; }

ARMS="$*"
[ -n "$ARMS" ] || ARMS="asonnet aopus"
for s in $ARMS; do
  case "$s" in asonnet|aopus) ;; *) echo "[modoA] brazo desconocido: $s (asonnet, aopus)"; exit 1 ;; esac
done

# ---------------------------------------------------------------- revisión previa (no llama a ningún modelo)
bad=0
if [ -z "${MODOA_TEST:-}" ]; then
  [ "$(md5sum scripts/multiagent.py | cut -d' ' -f1)" = "86b7c03704917bbd36e90bf599c9b0a2" ] \
    || { say "[!] scripts/multiagent.py no es el congelado de v5"; bad=1; }
  case "$(sha256sum "$IDS" 2>/dev/null | cut -d' ' -f1)" in 24106120*) ;; *) say "[!] $IDS no es la lista de 95 casos"; bad=1 ;; esac
fi
[ -f "$LABELS/labels_manifest.json" ] || { say "[!] faltan las etiquetas congeladas en $LABELS"; bad=1; }
for id in $(cat "$IDS" 2>/dev/null); do
  [ -f "$BASE/$id/env_check.json" ] || { say "[!] falta el control del oráculo de $id en $BASE"; bad=1; }
  [ -f "$LABELS/$id/brief.md" ] || { say "[!] falta la etiqueta de $id"; bad=1; }
done
[ -f "$MODELS" ] || { say "[!] falta $MODELS (lo genera run_v52.sh)"; bad=1; }
[ "$bad" = 0 ] || { say "[!] la revisión previa falló: no se corrió nada"; exit 1; }

# ---------------------------------------------------------------- esperar a v5.2
waited=0
while pgrep -f "run_v52\.sh" >/dev/null 2>&1 || pgrep -f "python[0-9.]* +[^ ]*scripts/(multiagent|modo_a)\.py" >/dev/null 2>&1; do
  [ "$waited" = 0 ] && say "esperando a que termine la cadena v5.2 (se revisa cada 5 minutos)"
  waited=1
  sleep "${MODOA_POLL:-300}"
done
[ "$waited" = 1 ] && say "la cadena v5.2 ya no corre: $(tail -1 runs/v52_cadena.log 2>/dev/null)"

if [ -z "${MODOA_TEST:-}" ]; then      # una llamada mínima por modelo: comprueba la sesión de Claude Code
  out=$(python scripts/multiagent.py --models-file "$MODELS" --ping "$SONNET,$OPUS" 2>&1)
  echo "$out" | tee -a "$LOG"
  [ "$(echo "$out" | grep -c "^claudecode:.* 200 ")" = "2" ] \
    || { say "[!] Claude Code no respondió: entra con 'claude', luego /login, y relanza"; exit 3; }
fi

mkdir -p "$RUNS/_baseline"
for id in $(cat "$IDS"); do [ -d "$RUNS/_baseline/$id" ] || cp -r "$BASE/$id" "$RUNS/_baseline/$id"; done
cp -n runs/modoA_pkg/modoA_instancia/decisiones_modo_a.txt "$RUNS/" 2>/dev/null || true

for arm in $ARMS; do
  case "$arm" in asonnet) model="$SONNET" ;; aopus) model="$OPUS" ;; esac
  say ">>> $RUNS/$arm: modo A, $model, etiquetas de $ANALYST"
  # shellcheck disable=SC2086
  $DRIVER --labels "$LABELS" --preset c0 --analyst "$ANALYST" --ids-file "$IDS" --runs "$RUNS" --agent "$arm" \
      --repairers "$model" --coverage-check 1 --session v5 --models-file "$MODELS" --claudecode-limit-wait 600 \
      ${MODOA_EXTRA:-} 2>&1 | tee -a "$RUNS/console.log"
  rc=${PIPESTATUS[0]}
  say "<<< $RUNS/$arm terminó con código $rc"
  if [ "$rc" = 3 ]; then
    say "[!] Claude Code perdió la sesión o el plan siguió en su límite. Nada quedó dañado: revisa la sesión"
    say "    (claude, luego /login) o espera el reinicio del límite, y relanza: bash scripts/run_modo_a.sh $ARMS"
    exit 3
  fi
done
say "=== [fin modoA] brazos [$ARMS] terminados ==="
