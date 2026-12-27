#!/usr/bin/env bash
# Que tan estricto es el juez independiente (prereg/decisiones_juez_estricto.txt). Sin modelos y sin gastar plan.
#   1 le quita una pieza a cada arreglo oficial (no ejecuta ninguna prueba)   2 el juez independiente, con sus pruebas congeladas
#   3 las pruebas oficiales del exploit   4 las pruebas normales del proyecto en los que hay que leer a mano   5 empaqueta ~/estricto.tgz
# uso (en la instancia, los 94 casos viejos):  cd ~/vul4py && (nohup bash scripts/run_estricto.sh > /dev/null 2>&1 < /dev/null &)
# en la PC (los 24 casos nuevos):              el mismo, con NUEVOS=1. Lo lanza run_mas_modelos.sh al terminar
# como va:                                     bash ~/vul4py/scripts/run_estricto.sh avance          Relanzarlo salta lo que ya esta hecho.
# Con APAGAR=1 la maquina se apaga sola 15 minutos despues de terminar, haya salido bien o mal (en AWS queda parada y deja de gastar horas).
# Codigos: 0 termino; 1 la revision previa fallo; 4 un paso fallo
set -uo pipefail
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
if [ "${NUEVOS:-0}" = 1 ]; then
  WS="${WS:-workspaces_nuevos3}"; OUT="${OUT:-runs/estricto_nuevos}"; IDS="${IDS:-runs/nuevos_ids.txt}"; CONG="${CONG:-runs/juez/congelado}"; TGZ=estricto_nuevos.tgz
  SHA_CONG="${SHA_CONG:-cc690888f6a39fafd8bb932e25b64494b3c07b7850d079f97e18d423d8665428}"; CASOS="${CASOS:-24}"
else
  WS="${WS:-workspaces}"; OUT="${OUT:-runs/estricto}"; IDS="${IDS:-runs/estricto_ids.txt}"; CONG="${CONG:-runs/juez95/congelado}"; TGZ=estricto.tgz
  SHA_CONG="${SHA_CONG:-c27fd1a941112f9b8a54f3a42dc3bb6670ab1e2b5a22f9508f9c62941d711193}"; CASOS="${CASOS:-94}"
fi
LOG="$OUT/registro.txt"; FUERA="${FUERA:-$HOME}"
mkdir -p runs/servicio "$OUT"
say() { echo "[estricto $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
n() { find "$OUT/$1" -mindepth "$2" -maxdepth "$2" -name '*.json' ! -name control.json 2> /dev/null | wc -l; }

if [ "${1:-}" = avance ]; then
  grep "^\[estricto 20\|^\[!\]" "$LOG" 2> /dev/null | tail -5
  echo "arreglos incompletos: $(ls "$OUT/entrada/parches" 2> /dev/null | wc -l) | medidos por el juez $(n medicion 2) | por las pruebas oficiales $(n oficial 2) | por leer $(n leer 1)"
  exec 9>> runs/servicio/.lock
  if flock -n 9; then echo "NO esta corriendo"; else echo "esta corriendo"; fi
  exit 0
fi
if [ "${CON_CANDADO:-0}" != 1 ]; then      # run_mas_modelos.sh ya lo tiene tomado cuando llama a este
  exec 9>> runs/servicio/.lock
  if pgrep -f "multiagent|modo_b.py|modo_c_loop|modo_c_pocs|eval_harness.py|run_agent.py|agente_cc.py|disfraz_viejos.py|juez_viejos.py|juez_estricto.py" > /dev/null; then say "[!] hay otra corrida activa"; exit 1; fi
  flock -n 9 || { say "[!] el candado de parches esta tomado: ya hay algo corriendo"; exit 1; }
fi
sha() { [ "$(sha256sum "$1" 2> /dev/null | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio o falta"; exit 1; }; }
sha scripts/eval_harness.py af97432b765da580f3d358b26d1bb28fc6a93ee644391ca83d04313f1a2f0a9b
sha scripts/disfraz.py 85672a6a3618377e393e1996e9928d448e3ac7ce1205b3215a92e6cb81cf9932
sha scripts/disfraz_viejos.py b436b2b87ffc90d3550fc06c2588861dcb13f750b372924c5e72ce01443e2a7a
sha scripts/juez.py d4a7243c3ce1950bfd4680ebbb0229d86ff6e90e23d6eb1bdf76cb3e9ab0bb16
sha scripts/juez_util.py 7c186ceaaf9fcf846528c1e8afdb4f31cea2ae2a644104fff27dbe9e8bd9dc62
sha scripts/juez_viejos.py 6be01eed1901e88480245b51dcf39716c647dd2e3940ec4b4ed6bb2ec3f29aa5
sha scripts/juez_estricto.py 1ee63718eefa27d1c722dd64abed7699320330f056a2da7ca813991254bb911a
sha "$CONG/congelado.json" "$SHA_CONG"
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
[ "$(grep -c . "$IDS" 2> /dev/null)" = "$CASOS" ] || { say "[!] $IDS no tiene $CASOS casos"; exit 1; }
faltan=0
while read -r v; do
  [ -x "$WS/$v/vulnerable/.venv/bin/python" ] && [ -d "$WS/$v/fixed/.git" ] || { say "[!] falta el entorno de $v en $WS"; faltan=1; }
done < "$IDS"
[ "$faltan" = 0 ] && [ -d "$WS/.vul4py_tools" ] || { say "[!] faltan entornos"; exit 1; }
mkdir -p "$OUT/congelado" && cp "$CONG"/* "$OUT/congelado/" 2> /dev/null
if [ "${APAGAR:-0}" = 1 ]; then
  APAGA="${SHUTDOWN:-sudo shutdown}"; $APAGA -c >> "$LOG" 2>&1      # si quedaba un apagado pendiente de antes, se cancela
  trap 'say "la maquina se apaga en 15 minutos (para evitarlo: sudo shutdown -c)"; $APAGA -h +15 >> "$LOG" 2>&1' EXIT
fi

if [ ! -s "$OUT/entrada/parches95.json" ]; then
  say "1/5 arreglos incompletos de $CASOS casos (sin ejecutar pruebas)"
  python scripts/juez_estricto.py piezas --workspaces "$WS" --out "$OUT" --ids-file "$IDS" 2>&1 | tee -a "$LOG"; [ "${PIPESTATUS[0]}" = 0 ] || { say "[!] no pude armar los arreglos incompletos; manda la pantalla"; exit 4; }
fi
TOTAL=$(ls "$OUT/entrada/parches" | wc -l)
dos() {  # dos <que> <comando...>: lo que quede sin medir se intenta una segunda vez; si sigue igual se cuenta como sin medir y la corrida sigue
  local que="$1"; shift
  "$@" >> "$LOG" 2>&1 && return 0
  say "$que: algo quedo sin medir; lo intento otra vez"; "$@" >> "$LOG" 2>&1 || say "[!] $que: algo sigue sin medir y se contara asi"
}
say "2/5 el juez independiente, $TOTAL arreglos incompletos"
dos "el juez" python scripts/juez_viejos.py medir --workspaces "$WS" --entrada "$OUT/entrada" --out "$OUT" --sha-congelado "$SHA_CONG"
say "3/5 las pruebas oficiales del exploit, $TOTAL arreglos incompletos"
dos "las pruebas oficiales" python scripts/juez_estricto.py oficial --workspaces "$WS" --out "$OUT"
say "4/5 los que hay que leer a mano, con las pruebas normales del proyecto"
python scripts/juez_estricto.py leer --workspaces "$WS" --out "$OUT" >> "$LOG" 2>&1 || { say "[!] fallo la preparacion de la lectura; relanza el mismo comando"; exit 4; }
tar czf "$FUERA/$TGZ" --exclude="$OUT/congelado" "$OUT" || { say "[!] no pude empaquetar"; exit 4; }
say "5/5 FIN: listo $FUERA/$TGZ ($(du -h "$FUERA/$TGZ" | cut -f1), sha256 $(sha256sum "$FUERA/$TGZ" | cut -c1-16)...)"
