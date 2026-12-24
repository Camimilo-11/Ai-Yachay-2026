#!/usr/bin/env bash
# El juez independiente en los casos viejos de Vul4Py, sobre los parches del primer paper (prereg/decisiones_juez_viejos.txt).
#   pruebas        Opus 5.6 escribe las pruebas de cada caso y cada una se comprueba; al final se congelan. No se abre ningun parche.
#   medir <sha>    ejecuta las pruebas congeladas sobre los parches, sin modelos. <sha> es el sha256 de congelado.json en GitHub:
#                  las pruebas tienen que estar subidas antes de medir.
# uso (en la instancia):  cd ~/vul4py && (nohup bash scripts/run_juez95.sh pruebas > /dev/null 2>&1 < /dev/null &)
# como va:                bash ~/vul4py/scripts/run_juez95.sh avance          Relanzarlo salta lo que ya esta hecho.
# Codigos: 0 termino; 1 la revision previa fallo; 3 sin sesion de Claude; 4 un paso fallo
set -uo pipefail
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
export PATH="$HOME/.local/bin:$HOME/.claude/local:$HOME/.npm-global/bin:$PATH"
command -v claude > /dev/null || { [ -s ~/.nvm/nvm.sh ] && . ~/.nvm/nvm.sh; }
WS="${WS:-workspaces}"; OUT="${OUT:-runs/juez95}"; IN="${IN:-$OUT/entrada}"; IDS="$IN/ids.txt"; LOG="$OUT/registro.txt"; MODELOS=models_juez.json; OPUS=claudecode:claude-opus-5-6
DIS="${DIS:-runs/disfraz95/disfraz}"; FUERA="${FUERA:-$HOME}"
mkdir -p runs/servicio "$OUT"
say() { echo "[juez95 $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
n() { find "$OUT/$1" -maxdepth "$2" -name "$3" ! -name control.json 2> /dev/null | wc -l; }
exec 9>> runs/servicio/.lock

if [ "${1:-}" = avance ]; then
  grep "^\[juez95\|^\[!\]" "$LOG" 2> /dev/null | tail -5
  echo "pruebas escritas $(n casos 2 juez.json) de $(wc -l < "$IDS") casos | parches medidos $(find "$OUT/medicion" -mindepth 2 -maxdepth 2 -name '*.json' ! -name control.json 2> /dev/null | wc -l) de $(grep -c '"caso"' "$IN/parches95.json")"
  grep "^\[juez\] " "$LOG" 2> /dev/null | tail -2
  if flock -n 9; then echo "NO esta corriendo"; else echo "esta corriendo"; fi
  exit 0
fi
FASE="${1:-}"; [ "$FASE" = pruebas ] || [ "$FASE" = medir ] || { echo "uso: run_juez95.sh pruebas | medir <sha> | avance"; exit 1; }
if pgrep -f "multiagent|modo_b.py|modo_c_loop|modo_c_pocs|eval_harness.py|run_agent.py|agente_cc.py|disfraz_viejos.py" > /dev/null; then say "[!] hay otra corrida activa"; exit 1; fi
flock -n 9 || { say "[!] el candado de parches esta tomado: ya hay algo corriendo"; exit 1; }

sha() { [ "$(sha256sum "$1" 2> /dev/null | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio o falta"; exit 1; }; }
[ "$(md5sum scripts/multiagent.py | cut -d' ' -f1)" = 86b7c03704917bbd36e90bf599c9b0a2 ] || { say "[!] multiagent.py cambio"; exit 1; }
sha scripts/multiagent_limite.py 7ca0934bc409df620a5ca50f7d7819842bbb8b7fc4b4aac92ca353577528d849
sha scripts/eval_harness.py af97432b765da580f3d358b26d1bb28fc6a93ee644391ca83d04313f1a2f0a9b
sha scripts/modo_c_pocs.py 001078e878929101f834ac5a714152e5228384927698db065ee13fb1c4d2515b
sha scripts/disfraz.py 85672a6a3618377e393e1996e9928d448e3ac7ce1205b3215a92e6cb81cf9932
sha scripts/disfraz_viejos.py b436b2b87ffc90d3550fc06c2588861dcb13f750b372924c5e72ce01443e2a7a
sha scripts/juez.py d4a7243c3ce1950bfd4680ebbb0229d86ff6e90e23d6eb1bdf76cb3e9ab0bb16
sha scripts/juez_util.py 7c186ceaaf9fcf846528c1e8afdb4f31cea2ae2a644104fff27dbe9e8bd9dc62
sha scripts/juez_viejos.py 6be01eed1901e88480245b51dcf39716c647dd2e3940ec4b4ed6bb2ec3f29aa5
[ "${ENSAYO:-0}" = 1 ] || { sha "$IDS" a18044edebd7e9224cb62d8f12f8353ce89f4c50fec2328c6a7eda6e330b7bd7; sha "$IN/parches95.json" 10d973b5794020dfaa3dca54b19e2b852ed5719fb4ec31c996801887cf241016; }
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2 DISABLE_AUTOUPDATER=1
faltan=0
while read -r v; do
  [ -x "$WS/$v/vulnerable/.venv/bin/python" ] && [ -d "$WS/$v/fixed/.git" ] || { say "[!] falta el entorno de $v en $WS"; faltan=1; }
done < "$IDS"
[ "$faltan" = 0 ] && [ -d "$WS/.vul4py_tools" ] || { say "[!] faltan entornos"; exit 1; }
python scripts/juez_viejos.py revisar --workspaces "$WS" --entrada "$IN" --out "$OUT" 2>&1 | tee -a "$LOG"; [ "${PIPESTATUS[0]}" = 0 ] || { say "[!] faltan parches en esta maquina: avisar antes de seguir"; exit 1; }

if [ "$FASE" = medir ]; then
  [ -s "$OUT/congelado/congelado.json" ] || { say "[!] primero corre la fase pruebas"; exit 1; }
  [ -n "${2:-}" ] || { say "[!] falta el sha256 de congelado.json en GitHub"; exit 1; }
  say "midiendo los parches con las pruebas congeladas ($(nproc) procesadores)"
  python scripts/juez_viejos.py medir --workspaces "$WS" --entrada "$IN" --out "$OUT" --sha-congelado "$2" >> "$LOG" 2>&1; rc=$?
  [ "$rc" = 1 ] && { say "[!] las pruebas de esta maquina no son las de GitHub"; exit 1; }
  tar czf "$FUERA/juez95.tgz" --exclude="$IN" "$OUT" || { say "[!] no pude empaquetar"; exit 4; }
  [ "$rc" = 0 ] || { say "[!] algun parche quedo sin medir; relanza el mismo comando"; exit 4; }
  say "FIN DE LA MEDICION: listo $FUERA/juez95.tgz ($(du -h "$FUERA/juez95.tgz" | cut -f1), sha256 $(sha256sum "$FUERA/juez95.tgz" | cut -c1-16)...)"
  exit 0
fi

say "1/4 advisories publicos y resultados del arreglo disfrazado"
mkdir -p "$OUT/adv" "$OUT/disfraz"
cp "$DIS"/*.json "$OUT/disfraz/" 2> /dev/null; [ "$(n disfraz 1 '*.json')" -gt 0 ] || { say "[!] falta $DIS"; exit 1; }
while read -r v; do
  f="$OUT/adv/$v.json"; [ -s "$f" ] && continue
  if [ -s "$IN/adv/$v.json" ]; then cp "$IN/adv/$v.json" "$f"; continue; fi
  case "$v" in CVE-*) u="https://api.github.com/advisories?cve_id=$v" ;; *) u="https://api.github.com/advisories/$v" ;; esac
  curl -sf --retry 3 --max-time 60 -H "Accept: application/vnd.github+json" "$u" -o "$f.tmp" && mv "$f.tmp" "$f" || { rm -f "$f.tmp"; say "[!] no pude bajar el advisory de $v (si es el limite de GitHub, relanza en una hora)"; exit 4; }
  sleep 1
done < "$IDS"
python - "$OUT/adv" "$IN/repos.tsv" <<'PY' 2>&1 | tee -a "$LOG"; [ "${PIPESTATUS[0]}" = 0 ] || { say "[!] revisar los advisories"; exit 4; }
import json, re, sys
from pathlib import Path
n = lambda u: re.sub(r"\.git$|/$", "", (u or "").lower()).split("github.com/")[-1]; mal = 0
for l in Path(sys.argv[2]).read_text().splitlines():
    v, repo = l.split("\t"); j = json.loads((Path(sys.argv[1]) / f"{v}.json").read_text()); d = (j[0] if j else {}) if isinstance(j, list) else j
    if len(d.get("description") or "") < 40: print(f"[!] {v}: advisory vacio"); mal += 1
    elif d.get("source_code_location") and n(d["source_code_location"]) != n(repo): print(f"[juez95] revisar {v}: el advisory es de {n(d['source_code_location'])} y el caso de {n(repo)}")
sys.exit(1 if mal else 0)
PY

marca() { DESDE=$(wc -c < "$LOG"); }
sin_sesion() { grep -qiE "not logged in|token was rejected|run /login|invalid bearer|token has expired" <(tail -c +$((DESDE + 1)) "$LOG" | tail -8); }
paso() {  # paso <nombre> <comando...>: repite mientras el plan este en su limite o no responda (codigo 3), hasta 7 dias
  local que="$1" i rc; shift
  for i in $(seq 1 336); do
    marca; "$@" >> "$LOG" 2>&1; rc=$?
    [ "$rc" = 3 ] || return "$rc"
    sin_sesion && { say "[!] Claude Code no tiene sesion: entra a la instancia, abre claude, usa /login y relanza este script"; exit 3; }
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
juez() { python scripts/juez_viejos.py "$1" --ids-file "$IDS" --workspaces "$WS" --out "$OUT" --adv-dir "$OUT/adv" --model "$OPUS" --models-file "$MODELOS" --destino "$OUT/entrega/pruebas"; }

sha models_v53.json d67be263181ff54616388a2a2a7a80bcfd1f6a809ccbfac3687f2999b3b60d39
python - "$MODELOS" <<'PY' || exit 1
import json, sys
m = json.load(open("models_v53.json"))
m["claudecode:claude-opus-5-6"] = {"context": 1000000, "max_output": 16384, "reasoning_effort": "high", "price_in": 4.0, "price_out": 20.0}
open(sys.argv[1], "w").write(json.dumps(m, indent=2, ensure_ascii=False) + "\n")
PY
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
E="$OUT/entrega"; mkdir -p "$E/casos" && cp -r "$OUT/adv" "$E/"
while read -r v; do mkdir -p "$E/casos/$v" && cp "$OUT/casos/$v"/*.json "$OUT/casos/$v"/*.md "$E/casos/$v/" 2> /dev/null; for d in "$OUT/casos/$v"/intento*/; do cp "$d/validacion.json" "$E/casos/$v/validacion_$(basename "$d").json" 2> /dev/null; done; done < "$IDS"
cp "$LOG" "$E/registro_pruebas.txt"
tar czf "$FUERA/juez95_pruebas.tgz" -C "$E" . || { say "[!] no pude empaquetar"; exit 4; }
say "PRUEBAS LISTAS: baja $FUERA/juez95_pruebas.tgz ($(du -h "$FUERA/juez95_pruebas.tgz" | cut -f1)); congelado.json $(sha256sum "$OUT/congelado/congelado.json" | cut -d' ' -f1)"
