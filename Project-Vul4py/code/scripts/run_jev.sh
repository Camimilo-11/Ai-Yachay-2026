#!/usr/bin/env bash
# JEV como segundo juez de los parches congelados (prereg/decisiones_jev.txt). Solo lee runs/v5 y runs/v51
# y escribe en runs/jev: no toca ninguna corrida y puede correr mientras otra cadena usa multiagent.py.
#
# Antes, en la misma terminal (la clave no se escribe en ningún archivo ni aparece en pantalla):
#     read -rs TYPESAFE_API_KEY && export TYPESAFE_API_KEY
# Uso, desde cualquier carpeta:
#     bash ~/vul4py/scripts/run_jev.sh              # todas las etapas, en orden
#     bash ~/vul4py/scripts/run_jev.sh sonda        # solo las etapas que se nombren
# Etapas:
#     sonda     comprueba la clave, lista los modelos, una llamada mínima y una prueba de tamaño
#     seco      arma los 388 estados y dice cuánto pesan; no llama a nadie
#     corrida   pregunta a JEV por cada parche (se puede relanzar: no repite lo ya respondido)
#     metricas  el análisis fijado, una sola vez (scripts/jev_metrics.py)
#     paquete   empaqueta runs/jev/cal1 en runs/jev_cal1_resultados.tgz
# Códigos de salida: 0 = terminó; 1 = datos o revisión previa mal (no llamó a nadie); 2 = quedaron llamadas
# con error o la sonda falló; 3 = la clave fue rechazada o la cuenta no tiene crédito.
ROOT="${VUL4PY_ROOT:-$HOME/vul4py}"
cd "$ROOT" || { echo "[jev] no existe $ROOT"; exit 1; }
set -u
OUT="${JEV_OUT:-runs/jev/cal1}"
LOG="runs/jev_cadena.log"
MAXC="${JEV_MAX_STATE_CHARS:-60000}"      # solo se cambia si la sonda rechaza el tamaño (con adenda)
mkdir -p runs
say() { echo "[jev $(date -u +%Y-%m-%dT%H:%M:%SZ)] $*" | tee -a "$LOG"; }

STAGES="$*"
[ -n "$STAGES" ] || STAGES="sonda seco corrida metricas paquete"
for s in $STAGES; do
  case "$s" in sonda|seco|corrida|metricas|paquete) ;;
    *) echo "[jev] etapa desconocida: $s (sonda, seco, corrida, metricas, paquete)"; exit 1 ;; esac
done

# ---------------------------------------------------------------- revisión previa (no llama a nadie)
check_sha() {  # check_sha <archivo> <sha256 esperado>
  local got; got=$(sha256sum "$1" 2>/dev/null | cut -d' ' -f1)
  [ "$got" = "$2" ] || { say "[!] $1: sha256 ${got:-no existe}, se esperaba $2"; return 1; }
}
bad=0
if [ -z "${JEV_TEST:-}" ]; then
  check_sha scripts/jev_judge.py "75784156639ecc1108fe5b81da01dec4add6ed29219a2072dedd1940121b0bf0" || bad=1
  check_sha scripts/jev_metrics.py "fc4dc5fc36c72ceec605ba4c2a33973d131834aa665b30c016a33623b829ab56" || bad=1
  [ "$(md5sum scripts/fa_metrics.py 2>/dev/null | cut -d' ' -f1)" = "b1ad2f963a16f6e33acd83a49772c167" ] \
    || { say "[!] scripts/fa_metrics.py: md5 distinto del de v5"; bad=1; }
fi
for f in runs/v5/results.csv runs/v51/results.csv; do
  [ -f "$f" ] || { say "[!] falta $f"; bad=1; }
done
[ -d workspaces ] || { say "[!] falta la carpeta workspaces"; bad=1; }
[ "$bad" = 0 ] || { say "[!] la revisión previa falló: no se llamó a nadie"; exit 1; }

# Python para JEV: un entorno aparte con el SDK oficial, para no tocar las dependencias de .venv.
# Si esta máquina no puede instalarlo (Python anterior a 3.11), se usa python3 con la misma llamada por HTTP.
JPY=".venv_jev/bin/python"
if ! "$JPY" -c "import typesafe_sdk" 2>/dev/null; then
  if [ -z "${JEV_NO_INSTALL:-}" ] && python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
    say "creando el entorno .venv_jev con typesafe-sdk 0.7.6"
    python3 -m venv .venv_jev >>"$LOG" 2>&1 && "$JPY" -m pip install -q typesafe-sdk==0.7.6 >>"$LOG" 2>&1
  fi
  "$JPY" -c "import typesafe_sdk" 2>/dev/null || { JPY="python3"; say "sin SDK en esta máquina: se usa python3 con la llamada por HTTP"; }
fi
say "=== cadena JEV: etapas [$STAGES], salida $OUT, python $JPY ==="

needs_key() {
  [ -n "${TYPESAFE_API_KEY:-}" ] && return 0
  say "[!] falta la clave en esta terminal. Ejecuta:  read -rs TYPESAFE_API_KEY && export TYPESAFE_API_KEY"
  exit 1
}

for s in $STAGES; do
  case "$s" in
    sonda)
      needs_key
      "$JPY" scripts/jev_judge.py --probe --max-state-chars "$MAXC" 2>&1 | tee -a "$LOG"
      rc=${PIPESTATUS[0]}
      [ "$rc" = 0 ] || { say "[!] la sonda no pasó (código $rc): la cadena se detiene aquí"; exit "$rc"; }
      ;;
    seco)
      "$JPY" scripts/jev_judge.py --dry-run --out "$OUT" --max-state-chars "$MAXC" 2>&1 | tee -a "$LOG"
      rc=${PIPESTATUS[0]}
      [ "$rc" = 0 ] || { say "[!] los datos congelados no pasaron la revisión (código $rc)"; exit "$rc"; }
      ;;
    corrida)
      needs_key
      rc=2
      for try in 1 2 3; do
        say ">>> corrida, lanzamiento $try"
        "$JPY" scripts/jev_judge.py --out "$OUT" --max-state-chars "$MAXC" 2>&1 | tee -a "$LOG"
        rc=${PIPESTATUS[0]}
        say "<<< corrida terminó con código $rc"
        [ "$rc" = 2 ] || break
        sleep "${JEV_RETRY_SLEEP:-60}"
      done
      if [ "$rc" != 0 ]; then
        say "[!] la corrida no terminó limpia (código $rc). Nada quedó dañado: manda este registro antes de seguir"
        exit "$rc"
      fi
      ;;
    metricas)
      "$JPY" scripts/jev_metrics.py --judge "$OUT" 2>&1 | tee -a "$LOG"
      rc=${PIPESTATUS[0]}
      [ "$rc" = 0 ] || { say "[!] el análisis no corrió (código $rc): lee la línea REFUSED de arriba"; exit "$rc"; }
      ;;
    paquete)
      cp -n runs/jev_pkg/jev_instancia/decisiones_jev.txt "$OUT/" 2>/dev/null || true
      cp "$LOG" "$OUT/jev_cadena.log"
      tar czf runs/jev_cal1_resultados.tgz -C "$(dirname "$OUT")" "$(basename "$OUT")"
      say "paquete: runs/jev_cal1_resultados.tgz ($(du -h runs/jev_cal1_resultados.tgz | cut -f1)), sha256 $(sha256sum runs/jev_cal1_resultados.tgz | cut -d' ' -f1)"
      ;;
  esac
done
say "=== [fin jev] etapas [$STAGES] terminadas ==="
