#!/usr/bin/env bash
# Juez independiente en los 24 casos nuevos (prereg/decisiones_juez.txt). Dos fases, en la PC donde corrieron los casos:
#   pruebas   (1) el arreglo oficial disfrazado contra las pruebas oficiales, sin modelos; (2) Opus 5.6 escribe las pruebas del juez y
#             cada una se comprueba; (3) las pruebas finales se congelan en experiments/v21_juez/pruebas. Aqui no se abre ningun parche.
#   medir     solo si las pruebas congeladas ya estan en GitHub: se ejecutan contra el parche de cada sistema, sin modelos.
# uso (WSL):  cd ~/vul4py && nohup bash scripts/run_juez.sh pruebas > /dev/null 2>&1 &        (despues, igual con medir)
# como va:    bash ~/vul4py/scripts/run_juez.sh avance          Relanzarlo salta lo que ya esta hecho.
# Codigos: 0 termino; 1 la revision previa fallo; 3 sin sesion de Claude; 4 un paso fallo
set -uo pipefail
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
WS=workspaces_nuevos3; OUT=runs/juez; IDS=runs/nuevos_ids.txt; LOG=runs/juez.log; MODELOS=models_juez.json; OPUS=claudecode:claude-opus-5-6
for r in "${REPO:-}" /mnt/c/Users/*/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py; do [ -n "$r" ] && [ -d "$r/experiments" ] && REPO="$r" && break; done
DEST="${REPO:-/no}/experiments/v21_juez"
mkdir -p runs/servicio "$OUT"
say() { echo "[juez $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
n() { find "$OUT/$1" -maxdepth "$2" -name "$3" 2> /dev/null | wc -l; }
exec 9>> runs/servicio/.lock

if [ "${1:-}" = avance ]; then
  grep "^\[juez 20\|^\[!\]" "$LOG" 2> /dev/null | tail -5
  echo "de $(wc -l < "$IDS") casos: disfraz $(n disfraz 1 '*.json') | pruebas escritas $(n casos 2 juez.json) | medidos $(n medicion 2 '*.json') de $((3 * $(wc -l < "$IDS")))"
  if flock -n 9; then echo "NO esta corriendo"; else echo "esta corriendo"; fi
  exit 0
fi
FASE="${1:-}"; [ "$FASE" = pruebas ] || [ "$FASE" = medir ] || { echo "uso: run_juez.sh pruebas | medir | avance"; exit 1; }
flock -n 9 || { echo "ya hay una corrida activa"; exit 1; }
sha() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio o falta"; exit 1; }; }
[ "$(md5sum scripts/multiagent.py | cut -d' ' -f1)" = 86b7c03704917bbd36e90bf599c9b0a2 ] || { say "[!] multiagent.py cambio"; exit 1; }
sha scripts/multiagent_limite.py 7ca0934bc409df620a5ca50f7d7819842bbb8b7fc4b4aac92ca353577528d849
sha scripts/eval_harness.py af97432b765da580f3d358b26d1bb28fc6a93ee644391ca83d04313f1a2f0a9b
sha scripts/modo_c_pocs.py 001078e878929101f834ac5a714152e5228384927698db065ee13fb1c4d2515b
sha scripts/disfraz.py 85672a6a3618377e393e1996e9928d448e3ac7ce1205b3215a92e6cb81cf9932
sha scripts/juez.py d4a7243c3ce1950bfd4680ebbb0229d86ff6e90e23d6eb1bdf76cb3e9ab0bb16
sha scripts/juez_util.py 7c186ceaaf9fcf846528c1e8afdb4f31cea2ae2a644104fff27dbe9e8bd9dc62
sha models_v53.json d67be263181ff54616388a2a2a7a80bcfd1f6a809ccbfac3687f2999b3b60d39
[ -d "$DEST" ] || { say "[!] no encuentro $DEST: haz Pull en GitHub Desktop, o define REPO"; exit 1; }
[ -s "$IDS" ] && [ -d runs/adv_nuevos ] && [ -d runs/nuevos_modoC3/cfable3_nuevos ] || { say "[!] faltan los resultados de los casos nuevos en esta maquina"; exit 1; }
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2 DISABLE_AUTOUPDATER=1
juez() { python scripts/juez.py "$1" --ids-file "$IDS" --workspaces "$WS" --out "$OUT" --adv-dir runs/adv_nuevos --model "$OPUS" --models-file "$MODELOS" --destino "$DEST/pruebas"; }

if [ "$FASE" = medir ]; then
  F=experiments/v21_juez/pruebas/congelado.json
  [ -s "$OUT/congelado/congelado.json" ] || { say "[!] primero corre la fase pruebas"; exit 1; }
  aqui=$(sha256sum < "$OUT/congelado/congelado.json"); en_github=$(git -c safe.directory='*' -C "$REPO" show "origin/main:./$F" 2> /dev/null | tr -d '\r' | sha256sum)
  [ "$aqui" = "$en_github" ] || { say "[!] las pruebas congeladas no estan en GitHub: haz commit y push de experiments/v21_juez, y relanza"; exit 1; }
  say "1/2 las pruebas congeladas ya estan en GitHub; las ejecuto contra los parches de los tres sistemas"
  juez medir >> "$LOG" 2>&1 || { say "[!] la medicion fallo; relanza el mismo comando"; exit 4; }
  say "2/2 empaquetando"
  cp "$LOG" "$OUT/registro.txt"
  tar czf ~/juez.tgz "$OUT" 2>> "$LOG" && cp ~/juez.tgz "$DEST/juez.tgz" || { say "[!] no pude empaquetar"; exit 4; }
  say "FIN DEL JUEZ: haz commit y push de experiments/v21_juez/juez.tgz ($(sha256sum ~/juez.tgz | cut -c1-16)...)"
  exit 0
fi

marca() { DESDE=$(wc -c < "$LOG"); }
sin_sesion() { grep -qiE "not logged in|token was rejected|run /login|invalid bearer|token has expired" <(tail -c +$((DESDE + 1)) "$LOG" | tail -8); }
paso() {  # paso <nombre> <comando...>: repite mientras el plan este en su limite o no responda (codigo 3), hasta 7 dias
  local que="$1" i rc; shift
  for i in $(seq 1 336); do
    marca; "$@" >> "$LOG" 2>&1; rc=$?
    [ "$rc" = 3 ] || return "$rc"
    sin_sesion && { say "[!] Claude Code no tiene sesion: abre claude, usa /login y relanza este script"; exit 3; }
    say "$que: limite del plan o sin respuesta; espero 30 minutos y sigo (espera $i)"; sleep "${ESPERA_S:-1800}"
  done
  say "[!] $que: 7 dias esperando"; exit 3
}
ping_() {  # 0 = responde Opus 5.6; 5 = responde otro modelo o no hay Claude Code; 3 = limite, sin sesion o sin red
  local out; out=$(python scripts/multiagent_limite.py --models-file "$MODELOS" --ping "$OPUS" 2>&1); echo "$out"
  grep -q "^claudecode:.* 200 .*answered by claude-opus-5-6;" <<< "$out" && return 0
  grep -qE "^claudecode:.* 200 |is not installed|did not start" <<< "$out" && return 5
  return 3
}

python - "$MODELOS" <<'PY' || exit 1
import json, sys
m = json.load(open("models_v53.json"))
m["claudecode:claude-opus-5-6"] = {"context": 1000000, "max_output": 16384, "reasoning_effort": "high", "price_in": 4.0, "price_out": 20.0}
open(sys.argv[1], "w").write(json.dumps(m, indent=2, ensure_ascii=False) + "\n")
PY
say "1/4 el arreglo oficial disfrazado contra las pruebas oficiales, $(wc -l < "$IDS") casos (sin modelos)"
python scripts/disfraz.py medir --workspaces "$WS" --ids-file "$IDS" --out "$OUT/disfraz" >> "$LOG" 2>&1 || say "[!] algun caso quedo sin disfraz (ver $LOG); sus pruebas se comprueban solo con el arreglo oficial"

say "2/4 Claude Code $(claude --version 2>&1 | head -1); comprobando Opus 5.6"
paso "Opus 5.6" ping_ || { say "[!] Claude Code no responde con Opus 5.6: actualizalo con  claude update  y relanza"; exit 1; }
say "3/4 pruebas del juez, $(wc -l < "$IDS") casos"
for k in 1 2 3; do
  paso "Pruebas del juez" juez pruebas; rc=$?
  [ "$rc" = 2 ] || break
  [ "$k" = 3 ] && { say "[!] siguen los errores de API; los casos sin pruebas quedan como no medibles"; rc=0; break; }
  say "hubo errores de API; repito solo eso"; sleep "${PAUSA_S:-120}"
done
[ "$rc" = 0 ] || { say "[!] la fase de pruebas fallo con codigo $rc; relanza el mismo comando"; exit 4; }
say "4/4 congelando las pruebas"
juez congelar 2>&1 | tee -a "$LOG"; [ "${PIPESTATUS[0]}" = 0 ] || { say "[!] no pude congelar"; exit 4; }
mkdir -p "$DEST/disfraz" && cp "$OUT"/disfraz/*.json "$DEST/disfraz/"
say "PRUEBAS LISTAS: haz commit y push de experiments/v21_juez. Despues:  cd ~/vul4py && nohup bash scripts/run_juez.sh medir > /dev/null 2>&1 &"
