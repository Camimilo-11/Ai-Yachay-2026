#!/usr/bin/env bash
# Mide enteros los parches que el arnes aplico a medias (prereg/decisiones_parches_a_medias.txt). Sin modelos y sin gastar plan.
#   1 confirma en el entorno real cuales quedaron a medias    2 les repara solo el formato y los pasa por las pruebas oficiales (v11, sin cambios)
#   3 pasa los de la v23 por el juez independiente, con sus pruebas congeladas    4 empaqueta ~/medias.tgz
# uso (en la instancia):  cd ~/vul4py && (nohup bash scripts/run_medias.sh > /dev/null 2>&1 < /dev/null &)
# como va:                bash ~/vul4py/scripts/run_medias.sh avance          Relanzarlo salta lo que ya esta hecho.
# Codigos: 0 termino; 1 la revision previa fallo; 4 un paso fallo
set -uo pipefail
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
WS="${WS:-workspaces}"; OUT="${OUT:-runs/medias}"; IN="${IN:-$OUT/entrada}"; LOG="$OUT/registro.txt"; CONG="${CONG:-runs/juez95/congelado}"; FUERA="${FUERA:-$HOME}"
mkdir -p runs/servicio "$OUT"
say() { echo "[v24 $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
exec 9>> runs/servicio/.lock

if [ "${1:-}" = avance ]; then
  grep "^\[v24\|^\[!\]" "$LOG" 2> /dev/null | tail -5
  echo "parches reparados y medidos con las pruebas oficiales: $(ls "$OUT"/reeval/reeval_src_*.csv 2> /dev/null | wc -l) de $(ls "$OUT/src" 2> /dev/null | wc -l)"
  if flock -n 9; then echo "NO esta corriendo"; else echo "esta corriendo"; fi
  exit 0
fi
if pgrep -f "multiagent|modo_b.py|modo_c_loop|modo_c_pocs|eval_harness.py|run_agent.py|agente_cc.py|disfraz_viejos.py|juez_viejos.py" > /dev/null; then say "[!] hay otra corrida activa"; exit 1; fi
flock -n 9 || { say "[!] el candado de parches esta tomado: ya hay algo corriendo"; exit 1; }
sha() { [ "$(sha256sum "$1" 2> /dev/null | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio o falta"; exit 1; }; }
sha scripts/eval_harness.py af97432b765da580f3d358b26d1bb28fc6a93ee644391ca83d04313f1a2f0a9b
sha scripts/patch_fix.py 607e9f64ba8afab2502c0795e6357bc5b442c02823e94e2fe13b8f64c8c805ac
sha scripts/reeval_normalizado.py e9282ef397aa96191e934abf3a891867f62bcf620361a1f4e332a74e1e663219
sha scripts/juez.py d4a7243c3ce1950bfd4680ebbb0229d86ff6e90e23d6eb1bdf76cb3e9ab0bb16
sha scripts/juez_util.py 7c186ceaaf9fcf846528c1e8afdb4f31cea2ae2a644104fff27dbe9e8bd9dc62
sha scripts/juez_viejos.py 6be01eed1901e88480245b51dcf39716c647dd2e3940ec4b4ed6bb2ec3f29aa5
sha scripts/aplicar_entero.py 5b8766999845ea0b6e11c3ab7530cd63c1ef726424dbf42dfddaa19b016cedc3
sha "$CONG/congelado.json" "${SHA_CONG:-c27fd1a941112f9b8a54f3a42dc3bb6670ab1e2b5a22f9508f9c62941d711193}"
[ "${ENSAYO:-0}" = 1 ] || sha "$IN/lista.json" ff95126b3cfa74332f1db79dcc4dfeb1e57597706dc26be2dd2780e66ff6488e
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
python - "$IN/lista.json" "$WS" <<'PY' 2>&1 | tee -a "$LOG"; [ "${PIPESTATUS[0]}" = 0 ] || { say "[!] la revision previa fallo"; exit 1; }
import json, sys
from pathlib import Path
sys.path.insert(0, "scripts")
import reeval_normalizado  # noqa: F401  (que se pueda importar en esta maquina)
c = sorted({p["caso"] for p in json.load(open(sys.argv[1]))}); w = Path(sys.argv[2])
mal = [v for v in c if not (w/v/"vulnerable/.venv/bin/python").exists() or not (w/v/"fixed/.git").is_dir()]
print(f"[v24] {len(c)} casos; con su control del entorno ya hecho (sesion v5): {sum((Path('runs/v5/_baseline')/v/'env_check.json').exists() for v in c)}")
if mal or not (w/".vul4py_tools").is_dir(): print("[!] faltan entornos:", mal or ".vul4py_tools"); sys.exit(1)
PY

if [ ! -s "$OUT/confirmacion.json" ]; then
  say "1/4 que parches quedaron a medias en los entornos de esta maquina"
  python scripts/aplicar_entero.py confirmar --lista "$IN/lista.json" --workspaces "$WS" --out "$OUT" 2>&1 | tee -a "$LOG"; [ "${PIPESTATUS[0]}" = 0 ] || { say "[!] no pude confirmar la lista; manda la pantalla"; exit 4; }
fi
say "2/4 formato reparado y pruebas oficiales, $(ls "$OUT/src" | wc -l) parches"
mal=0
for d in "$OUT"/src/*/; do
  k=$(basename "$d"); [ -s "$OUT/reeval/reeval_src_$k.csv" ] && continue
  python scripts/reeval_normalizado.py --src "$OUT/src" --agents "$k" --out "$OUT/reeval" --workspaces "$WS" >> "$LOG" 2>&1 || { say "[!] fallo $k"; mal=1; }
done
[ "$mal" = 0 ] || { say "[!] algun parche quedo sin medir; relanza el mismo comando"; exit 4; }
say "3/4 juez independiente"
python scripts/aplicar_entero.py juez --out "$OUT" 2>&1 | tee -a "$LOG"; [ "${PIPESTATUS[0]}" = 0 ] || { say "[!] no pude armar la entrada del juez"; exit 4; }
mkdir -p "$OUT/juez" && cp -r "$CONG" "$OUT/juez/"
python scripts/juez_viejos.py medir --workspaces "$WS" --entrada "$OUT/juez/entrada" --out "$OUT/juez" --sha-congelado "${SHA_CONG:-c27fd1a941112f9b8a54f3a42dc3bb6670ab1e2b5a22f9508f9c62941d711193}" >> "$LOG" 2>&1 || { say "[!] algun parche quedo sin medir con el juez; relanza el mismo comando"; exit 4; }
tar czf "$FUERA/medias.tgz" --exclude="$OUT/juez/congelado" "$OUT" || { say "[!] no pude empaquetar"; exit 4; }
say "4/4 FIN: baja $FUERA/medias.tgz ($(du -h "$FUERA/medias.tgz" | cut -f1), sha256 $(sha256sum "$FUERA/medias.tgz" | cut -c1-16)...)"
