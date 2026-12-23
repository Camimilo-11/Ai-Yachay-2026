#!/usr/bin/env bash
# El arreglo oficial con otros nombres y otros mensajes contra las pruebas oficiales, en los casos viejos de Vul4Py
# (prereg/decisiones_juez.txt, adenda 1). No usa modelos ni abre ningun parche. Relanzarlo salta lo que ya esta hecho.
# uso (en la instancia):  cd ~/vul4py && (nohup bash scripts/run_disfraz95.sh > /dev/null 2>&1 &)
# como va:                bash ~/vul4py/scripts/run_disfraz95.sh avance
# Codigos: 0 termino; 1 la revision previa fallo; 4 quedaron casos sin resultado (igual empaqueta)
set -uo pipefail
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
WS="${WS:-workspaces}"; IDS="${IDS:-scripts/disfraz95_ids.txt}"; OUT="${OUT:-runs/disfraz95}"; LOG="$OUT/registro.txt"; TGZ="${TGZ:-$HOME/disfraz95.tgz}"
mkdir -p runs/servicio "$OUT"
say() { echo "[disfraz95 $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
hechos() { find "$OUT/disfraz" -maxdepth 1 -name '*.json' 2> /dev/null | wc -l; }
exec 9>> runs/servicio/.lock

if [ "${1:-}" = avance ]; then
  grep "^\[disfraz95\|^\[!\]" "$LOG" 2> /dev/null | tail -4
  echo "listos $(hechos) de $(wc -l < "$IDS")"
  grep "^\[disfraz\] " "$LOG" 2> /dev/null | tail -3
  if flock -n 9; then echo "NO esta corriendo"; else echo "esta corriendo"; fi
  exit 0
fi

sha() { [ "$(sha256sum "$1" 2> /dev/null | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio o falta"; exit 1; }; }
sha scripts/disfraz.py 85672a6a3618377e393e1996e9928d448e3ac7ce1205b3215a92e6cb81cf9932
sha scripts/disfraz_viejos.py b436b2b87ffc90d3550fc06c2588861dcb13f750b372924c5e72ce01443e2a7a
sha scripts/eval_harness.py af97432b765da580f3d358b26d1bb28fc6a93ee644391ca83d04313f1a2f0a9b
[ "${ENSAYO:-0}" = 1 ] || sha "$IDS" ee144b947bb0b8aeae469fd5243d1b93ba140231c315657c8ba9c35308bdcb65
if pgrep -f "multiagent|modo_b.py|modo_c_loop|modo_c_pocs|eval_harness.py|run_agent.py|agente_cc.py|juez.py" > /dev/null; then say "[!] hay otra corrida activa"; exit 1; fi
flock -n 9 || { say "[!] el candado de parches esta tomado: ya hay algo corriendo"; exit 1; }
faltan=0
while read -r v; do
  [ -x "$WS/$v/vulnerable/.venv/bin/python" ] && [ -d "$WS/$v/fixed/.git" ] || { say "[!] falta el entorno de $v en $WS"; faltan=1; }
done < "$IDS"
[ "$faltan" = 0 ] || exit 1
[ -d "$WS/.vul4py_tools" ] || { say "[!] falta $WS/.vul4py_tools"; exit 1; }
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
say "$(wc -l < "$IDS") casos, $(python --version 2>&1), $(nproc) procesadores, $(df -h --output=avail . | tail -1 | tr -d ' ') libres"
rc=1
for k in 1 2; do
  python scripts/disfraz_viejos.py medir --workspaces "$WS" --ids-file "$IDS" --out "$OUT/disfraz" >> "$LOG" 2>&1; rc=$?
  [ "$rc" = 0 ] && break
  [ "$k" = 1 ] && say "algun caso fallo; lo repito una vez"
done
say "con resultado $(hechos) de $(wc -l < "$IDS")"
tar czf "$TGZ" "$OUT" || { say "[!] no pude empaquetar"; exit 4; }
say "FIN: listo $TGZ ($(du -h "$TGZ" | cut -f1), sha256 $(sha256sum "$TGZ" | cut -c1-16)...)"
[ "$rc" = 0 ] || exit 4
