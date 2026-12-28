#!/usr/bin/env bash
# v28: el mismo modelo, Fable 5.2, con cada vez mas entorno, en 10 casos nuevos y en los 24 de la v16 (prereg/decisiones_entorno.txt).
# Dos fases, en la PC donde corrieron la v16 y la v25:
#   preparar  antes de que exista ningun parche: construye los casos nuevos, comprueba el control y congela lo que se escribe a ciegas (las pruebas
#             del juez independiente, Opus 5.6, y las pruebas de ataque del pipeline, Opus 5.5). Lo deja en el repositorio para el commit
#   correr    solo si lo congelado ya esta en GitHub: Fable solo, Modo B hasta que pase, el pipeline completo (arma su propio entorno), insistir sin
#             darle resultados, y al final el juez, sin modelos
# uso (WSL):  cd ~/vul4py && (nohup bash scripts/run_entorno.sh preparar > /dev/null 2>&1 < /dev/null &)        y despues lo mismo con  correr
# como va:    bash ~/vul4py/scripts/run_entorno.sh avance       Relanzarlo salta lo que ya esta hecho. Si el plan llega a su limite, espera y sigue solo.
# Codigos: 0 termino; 1 la revision previa fallo; 3 sin sesion de Claude; 4 un paso fallo
set -uo pipefail
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
WS="${WS:-workspaces_entorno}"; WSS="${WSS:-workspaces_sistema}"; WSV="${WSV:-workspaces_nuevos3}"      # referencia, el que arma el sistema, y el de la v16
R=runs/ent; JN=runs/ent_juez; JV=runs/ent_juez24; POCS=runs/ent_pocs; ADV=runs/adv_ent; CTL=runs/ent_control; LOG=runs/ent.log
CSV=dataset/entorno.csv; IDSN=runs/ent_ids_nuevos.txt; IDSV="${IDSV:-runs/nuevos_ids.txt}"
QUIERO="${QUIERO:-10}"; CASOSV="${CASOSV:-24}"; TOPE="${TOPE:-10}"; VIEJOS="${VIEJOS:-runs/nuevos}"
CONGV="${CONGV:-runs/juez/congelado}"; SHA_CONGV="${SHA_CONGV:-cc690888f6a39fafd8bb932e25b64494b3c07b7850d079f97e18d423d8665428}"
FABLE=claudecode:claude-fable-5-2; OPUS55=claudecode:claude-opus-5-5; OPUS56=claudecode:claude-opus-5-6
for r in "${REPO:-}" /mnt/c/Users/*/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py; do [ -n "$r" ] && [ -d "$r/experiments" ] && REPO="$r" && break; done
DEST="${REPO:-/no}/experiments/v28_entorno"
mkdir -p runs/servicio
say() { echo "[ent $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
n() { find "$1" -mindepth 2 -maxdepth 2 -name "$2" 2> /dev/null | wc -l; }
lineas() { grep -c . "$1" 2> /dev/null || true; }

if [ "${1:-}" = avance ]; then
  grep "^\[ent 20\|^\[!\]" "$LOG" 2> /dev/null | tail -6
  echo "construidos: $(ls -d $WS/*/vulnerable/.venv 2> /dev/null | wc -l) | control $(n $CTL/_baseline env_check.json) | elegidos ${QUIERO}: $(lineas $IDSN) | pruebas del juez $(n $JN/casos juez.json) | de ataque $(n $POCS poc.json)"
  echo "Fable solo en los nuevos: $(n $R/c0fable llm_response.json)"
  [ -d "$R" ] && python scripts/niveles.py cuentas --runs "$R"
  echo "medidos por el juez: $(n $JN/medicion '*.json') en los nuevos y $(n $JV/medicion '*.json') en los $CASOSV"
  exec 9>> runs/servicio/.lock
  if flock -n 9; then echo "NO esta corriendo"; else echo "esta corriendo"; fi
  exit 0
fi
FASE="${1:-}"; [ "$FASE" = preparar ] || [ "$FASE" = correr ] || { echo "uso: run_entorno.sh preparar | correr | avance"; exit 1; }
exec 9>> runs/servicio/.lock
if pgrep -f "multiagent|modo_b.py|modo_c_loop|modo_c_pocs|eval_harness.py|scan_wrapper|preflight.py|agente_cc.py|juez.py|juez_viejos.py|juez_estricto.py|niveles.py|entorno_sistema.py" > /dev/null; then say "[!] hay otra corrida activa"; exit 1; fi
flock -n 9 || { echo "ya hay una corrida activa"; exit 1; }

# ---------------------------------------------------------------- comprobaciones comunes
sha() { [ "$(sha256sum "$1" 2> /dev/null | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio o falta"; exit 1; }; }
[ "$(md5sum scripts/multiagent.py | cut -d' ' -f1)" = 86b7c03704917bbd36e90bf599c9b0a2 ] || { say "[!] multiagent.py cambio"; exit 1; }
sha scripts/multiagent_limite.py 7ca0934bc409df620a5ca50f7d7819842bbb8b7fc4b4aac92ca353577528d849
sha scripts/eval_harness.py af97432b765da580f3d358b26d1bb28fc6a93ee644391ca83d04313f1a2f0a9b
sha scripts/modo_b.py e2fedff3ddce6bb67c3d3ab562236b2647bbf6061ad36c27f35a79bf6035c6bd
sha scripts/modo_c_loop.py c65dcc9dc05c3454d5df418038948ba4a8b0a5dc5677a174f228190b1420513b
sha scripts/modo_c_loop_v3.py 979015df947cd8b3604f60ba400dc2ece870e9786f630a891d24500ae7e86175
sha scripts/modo_c_pocs.py 001078e878929101f834ac5a714152e5228384927698db065ee13fb1c4d2515b
sha scripts/patch_fix.py 607e9f64ba8afab2502c0795e6357bc5b442c02823e94e2fe13b8f64c8c805ac
sha scripts/aplicar_entero.py 5b8766999845ea0b6e11c3ab7530cd63c1ef726424dbf42dfddaa19b016cedc3
sha scripts/disfraz.py 85672a6a3618377e393e1996e9928d448e3ac7ce1205b3215a92e6cb81cf9932
sha scripts/juez.py d4a7243c3ce1950bfd4680ebbb0229d86ff6e90e23d6eb1bdf76cb3e9ab0bb16
sha scripts/juez_util.py 7c186ceaaf9fcf846528c1e8afdb4f31cea2ae2a644104fff27dbe9e8bd9dc62
sha scripts/run_estricto.sh 75b896caf691e78c13fcbd4baab4e7ef1ee18a5dd06994d7e13a16617128ec4b
sha scripts/niveles.py ac26bb6c889bf0846b133cae27e91147917b40246a21961da0f59b0e25f79764
sha scripts/entorno_sistema.py 0343e836576951117e0848d0c3f0451528e609ee845e31aa6441cde89ae4c106
sha models_v53.json d67be263181ff54616388a2a2a7a80bcfd1f6a809ccbfac3687f2999b3b60d39
sha models.json 8a4e49ff8ade33572fecc2f579b0ce62231094276efe9ac30690446aa5a170b2
[ -n "${REPO:-}" ] && [ -d "$DEST/overrides" ] || { say "[!] no encuentro experiments/v28_entorno en el repositorio: haz Pull en GitHub Desktop"; exit 1; }
en_github() { git -c safe.directory='*' -C "$REPO" show "origin/main:./$1" 2> /dev/null | tr -d '\r' | sha256sum; }
[ "$(en_github prereg/decisiones_entorno.txt)" = "$(tr -d '\r' < "$REPO/prereg/decisiones_entorno.txt" | sha256sum)" ] || { say "[!] las reglas no estan en GitHub, o la copia de esta PC es otra: haz commit y push, y despues Pull aqui"; exit 1; }
[ -x "$HOME/vul4py/herramientas/micromamba" ] && export VUL4PY_MAMBA_EXE="${VUL4PY_MAMBA_EXE:-$HOME/vul4py/herramientas/micromamba}"
command -v uv > /dev/null || { say "[!] falta uv en .venv: python -m pip install uv==0.11.32"; exit 1; }
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2 DISABLE_AUTOUPDATER=1 UV_NO_CACHE=1 PIP_NO_CACHE_DIR=1 VUL4PY_TEST_TIMEOUT="${VUL4PY_TEST_TIMEOUT:-1800}"

marca() { DESDE=$(wc -c < "$LOG"); }   # sin_sesion solo mira lo que se escribio despues de la ultima marca
sin_sesion() { grep -qiE "not logged in|token was rejected|run /login|invalid bearer|token has expired" <(tail -c +$((DESDE + 1)) "$LOG" | tail -8); }
paso() {  # paso <nombre> <comando...>: repite mientras el plan este en su limite o no responda (codigo 3), hasta 7 dias
  local que="$1" i rc; shift
  for i in $(seq 1 336); do
    marca; "$@" >> "$LOG" 2>&1; rc=$?
    [ "$rc" = 3 ] || { [ "$rc" = 0 ] || [ "$rc" = 2 ] || say "[!] $que salio con codigo $rc"; return "$rc"; }
    sin_sesion && { say "[!] Claude Code no tiene sesion: abre claude, usa /login y relanza este script"; exit 3; }
    say "$que: limite del plan o sin respuesta; espero 30 minutos y sigo (espera $i)"; sleep "${ESPERA_S:-1800}"
  done
  say "[!] $que: 7 dias esperando"; exit 3
}
ping_() {  # 0 = responde el modelo pedido; 5 = responde otro o no hay Claude Code; 3 = limite, sin sesion o sin red
  local out; out=$(python scripts/multiagent_limite.py --models-file "$2" --ping "$1" 2>&1); echo "$out"
  grep -q "^claudecode:.* 200 .*answered by ${1#claudecode:}[;-]" <<< "$out" && return 0
  grep -qE "^claudecode:.* 200 |is not installed|did not start" <<< "$out" && return 5
  return 3
}
responde() { paso "$1" ping_ "$1" "$2" || { say "[!] no responde $1: actualiza Claude Code con  claude update  y relanza"; exit 1; }; }
control() {  # control <carpeta> <ids> <sesion>: el que falla se comprueba una segunda vez, y esa cuenta
  local v; [ -f "$1/.control_listo" ] && return 0
  c() { python scripts/preflight.py --workspaces "$WS" --runs "$1" --ids-file "$2" --jobs 1 --report-only --session "$3" >> "$LOG" 2>&1; }
  c "$@" || { say "[!] el control fallo"; exit 4; }
  for v in $(cat "$2"); do
    if ! grep -qx "$v" "$1/oracle_valid.txt" && [ ! -f "$1/_baseline/$v/env_check_1.json" ] && [ -f "$1/_baseline/$v/env_check.json" ]; then
      say "$v no paso el control; lo repito una vez"; mv "$1/_baseline/$v/env_check.json" "$1/_baseline/$v/env_check_1.json"
    fi
  done
  c "$@" || { say "[!] el control fallo"; exit 4; }
  touch "$1/.control_listo"
}

clona() {  # clona <csv> <carpeta>: hasta 3 intentos; lo que quedo a medio clonar se quita y se vuelve a bajar. 1 = todavia falta alguno
  local k v falta
  for k in 1 2 3 4; do
    falta=
    for v in $(tail -n +2 "$1" | cut -d, -f1); do
      [ -f "$2/$v/meta.json" ] && continue
      falta="$falta $v"
      [ "$k" = 4 ] || { [ -d "$2/$v" ] && rm -rf "${2:?}/${v:?}"; }
    done
    [ -z "$falta" ] && return 0
    [ "$k" = 1 ] || say "sin clonar:$falta"
    [ "$k" = 4 ] && return 1
    [ "$k" = 1 ] || sleep "${PAUSA_S:-120}"
    python scripts/prepare_robust.py --csv "$1" --workspace-root "$2" --jobs 3 >> "$LOG" 2>&1
  done
}

# ================================================================ preparar
if [ "$FASE" = preparar ]; then
  LIBRE=$(df -BG --output=avail /mnt/c 2> /dev/null | tail -1 | tr -dc 0-9 || true)
  [ -z "$LIBRE" ] || [ "$LIBRE" -ge 35 ] || [ -f "$WS/.construido" ] || { say "[!] quedan $LIBRE GB libres en C: y hacen falta 35"; exit 1; }
  python - models_juez.json <<'PY' || exit 1
import json, sys
m = json.load(open("models_v53.json"))
m["claudecode:claude-opus-5-6"] = {"context": 1000000, "max_output": 16384, "reasoning_effort": "high", "price_in": 4.0, "price_out": 20.0}
open(sys.argv[1], "w").write(json.dumps(m, indent=2, ensure_ascii=False) + "\n")
PY
  if [ ! -f "$WS/.construido" ]; then
    mkdir -p "$WS" "$ADV"
    tr -d '\r' < "$DEST/casos.csv" > "$CSV"
    for f in "$DEST"/overrides/*.json; do tr -d '\r' < "$f" > "dataset/meta_overrides/$(basename "$f")"; done
    for v in $(tail -n +2 "$CSV" | cut -d, -f1); do tr -d '\r' < "$REPO/experiments/v16_casos_nuevos/adv_nuevos/$v.json" > "$ADV/$v.json" || { say "[!] falta el aviso de $v"; exit 1; }; done
    [ -e "$WS/.vul4py_tools" ] || { [ -d ~/vul4py/workspaces_nuevos3b/.vul4py_tools/pyenvs ] && ln -s ~/vul4py/workspaces_nuevos3b/.vul4py_tools "$WS/.vul4py_tools"; }
    echo "pytest<9" > "$WS/pip_constraints.txt"; export PIP_CONSTRAINT="$PWD/$WS/pip_constraints.txt"
    say "1/6 clonando $(($(lineas "$CSV") - 1)) proyectos (dos copias de cada uno)"
    clona "$CSV" "$WS" || say "[!] no pude clonar alguno; sigo con los demas"
    python scripts/apply_overrides.py --workspaces "$WS" >> "$LOG" 2>&1
    say "2/6 instalando y corriendo las pruebas en las dos versiones"
    python scripts/scan_wrapper.py --workspace-root "$WS" scan --jobs "${JOBS:-2}" --timeout 10800 >> "$LOG" 2>&1
    MAL=$(awk -F'\t' 'NR>1 && $2!="OK"{print $1}' "$WS/scan_report.tsv" | paste -sd, -)
    if [ -n "$MAL" ]; then
      say "no salieron a la primera: $MAL; los construyo otra vez desde cero"
      for v in ${MAL//,/ }; do rm -rf "${WS:?}/${v:?}/vulnerable/.venv" "${WS:?}/${v:?}/fixed/.venv"; done
      cp "$WS/scan_report.tsv" "$WS/scan_report_1.tsv"
      python scripts/scan_wrapper.py --workspace-root "$WS" scan --jobs 1 --only "$MAL" --timeout 10800 >> "$LOG" 2>&1
    fi
    touch "$WS/.construido"
  fi
  unset PIP_CONSTRAINT
  mkdir -p "$CTL"
  for v in $(tail -n +2 "$CSV" | cut -d, -f1); do [ -x "$WS/$v/vulnerable/.venv/bin/python" ] && echo "$v"; done > runs/ent_construidos.txt
  say "3/6 control del oraculo, $(lineas runs/ent_construidos.txt) casos construidos (sin modelos)"
  control "$CTL" runs/ent_construidos.txt ent-control
  if [ ! -s "$IDSN" ]; then
    for v in $(tail -n +2 "$CSV" | cut -d, -f1); do grep -qx "$v" "$CTL/oracle_valid.txt" && echo "$v"; done | head -"$QUIERO" > "$IDSN"
  fi
  say "pasan el control $(lineas "$CTL/oracle_valid.txt"); se quedan los $(lineas "$IDSN") primeros en el orden del sorteo: $(paste -sd' ' "$IDSN")"
  [ -s "$IDSN" ] || { say "[!] no paso ningun caso"; exit 4; }
  [ "$(lineas "$IDSN")" = "$QUIERO" ] || say "[!] son menos de $QUIERO; sigo con los que hay y se dice"

  say "4/6 el arreglo oficial con otros nombres y otros mensajes contra las pruebas oficiales (sin modelos)"
  python scripts/disfraz.py medir --workspaces "$WS" --ids-file "$IDSN" --out "$JN/disfraz" >> "$LOG" 2>&1 || say "[!] algun caso quedo sin disfraz (ver $LOG); sus pruebas se comprueban solo con el arreglo oficial"
  say "5/6 Claude Code $(claude --version 2>&1 | head -1); pruebas del juez independiente (Opus 5.6)"
  responde "$OPUS56" models_juez.json; responde "$OPUS55" models_v53.json
  juez_escribe() { python scripts/niveles.py correr juez.py pruebas --ids-file "$IDSN" --workspaces "$WS" --out "$JN" --adv-dir "$ADV" --model "$OPUS56" --models-file models_juez.json --destino "$DEST/pruebas_juez"; }
  for k in 1 2 3; do
    paso "Pruebas del juez" juez_escribe; rc=$?
    [ "$rc" = 2 ] || break
    [ "$k" = 3 ] && { say "[!] siguen los errores de API; los casos sin pruebas quedan sin medir por el juez"; rc=0; break; }
    say "hubo errores de API; repito solo eso"; sleep "${PAUSA_S:-120}"
  done
  [ "$rc" = 0 ] || { say "[!] la fase de pruebas del juez fallo con codigo $rc; relanza el mismo comando"; exit 4; }
  say "6/6 pruebas de ataque del pipeline desde el aviso (Opus 5.5)"
  gen() { python scripts/niveles.py correr modo_c_pocs.py gen --ids-file "$IDSN" --adv-dir "$ADV" --out "$POCS" --models-file models.json --workspaces "$WS"; }
  falta() { for v in $(cat "$IDSN"); do [ -f "$POCS/$v/poc.json" ] || echo "$v"; done; }
  for k in 1 2 3; do
    paso "Pruebas de ataque" gen; rc=$?
    [ "$rc" = 0 ] || [ "$rc" = 2 ] || exit 4
    [ -z "$(falta)" ] && break
    [ "$k" = 3 ] || { say "hubo errores de API; repito solo eso"; sleep "${PAUSA_S:-120}"; }
  done
  for v in $(falta); do say "[!] $v: sin pruebas de ataque por errores de API; el pipeline queda sin medir en este caso"; done
  python scripts/niveles.py correr juez.py congelar --ids-file "$IDSN" --workspaces "$WS" --out "$JN" --destino "$DEST/pruebas_juez" 2>&1 | tee -a "$LOG"; [ "${PIPESTATUS[0]}" = 0 ] || { say "[!] no pude congelar"; exit 4; }
  python - "$POCS" "$DEST/pruebas_ataque" "$IDSN" <<'PY' || { say "[!] no pude congelar las pruebas de ataque"; exit 4; }
import hashlib, json, shutil, sys
from pathlib import Path
p, d, casos = Path(sys.argv[1]), Path(sys.argv[2]), {}
d.mkdir(parents=True, exist_ok=True)
for v in open(sys.argv[3]).read().split():
    f = p / v / "test_vul4py_poc.py"
    if (p / v / "poc.json").exists():
        assert hashlib.sha256(f.read_bytes()).hexdigest() == json.loads((p / v / "poc.json").read_text())["test_sha256"], v
        shutil.copyfile(f, d / f"{v}.py"); casos[v] = hashlib.sha256(f.read_bytes()).hexdigest()
(d / "congelado.json").write_text(json.dumps(casos, indent=1) + "\n"); shutil.copyfile(d / "congelado.json", p / "congelado.json")
PY
  cp "$IDSN" "$DEST/elegidos.txt"; cp "$CTL/oracle_report.tsv" "$DEST/control_pc.tsv"; cp "$WS/scan_report.tsv" "$DEST/construccion_pc.tsv"
  mkdir -p "$DEST/disfraz" && cp "$JN"/disfraz/*.json "$DEST/disfraz/" 2> /dev/null
  tar czf "$DEST/preparar.tgz" --exclude='functional_*' "$CTL" "$JN" "$POCS" "$LOG" 2>> "$LOG"
  say "LISTO PARA EL COMMIT: haz commit y push de experiments/v28_entorno. Despues:  cd ~/vul4py && (nohup bash scripts/run_entorno.sh correr > /dev/null 2>&1 < /dev/null &)"
  exit 0
fi

# ================================================================ correr
[ -s "$IDSN" ] && [ -s "$JN/congelado/congelado.json" ] && [ -s "$POCS/congelado.json" ] || { say "[!] primero corre la fase preparar"; exit 1; }
[ "$(sha256sum < "$JN/congelado/congelado.json")" = "$(en_github experiments/v28_entorno/pruebas_juez/congelado.json)" ] && [ "$(sha256sum < "$POCS/congelado.json")" = "$(en_github experiments/v28_entorno/pruebas_ataque/congelado.json)" ] \
  || { say "[!] las pruebas congeladas no estan en GitHub: haz commit y push de experiments/v28_entorno, y relanza"; exit 1; }
sha "$CONGV/congelado.json" "$SHA_CONGV"
[ "$(lineas "$IDSV")" = "$CASOSV" ] || { say "[!] $IDSV no tiene $CASOSV casos"; exit 1; }
for v in $(cat "$IDSV"); do
  [ -s "$VIEJOS/c0fable/$v/llm_response.json" ] && [ -d "$WSV/$v/vulnerable" ] || { say "[!] falta el parche congelado o el entorno de $v"; exit 1; }
  [ -e "$WS/$v" ] || ln -s ~/vul4py/"$WSV/$v" "$WS/$v"
done
mkdir -p "$R" "$JV/congelado"; cp "$CONGV"/* "$JV/congelado/" 2> /dev/null
cat "$IDSN" "$IDSV" > runs/ent_ids_todos.txt
say "1/9 reglas y pruebas congeladas en GitHub. Claude Code $(claude --version 2>&1 | head -1); comprobando Fable 5.2"
responde "$FABLE" models_v53.json
say "2/9 control del oraculo en los $(lineas runs/ent_ids_todos.txt) casos (sin modelos)"
control "$R" runs/ent_ids_todos.txt ent
for q in N V; do i=IDS$q; grep -xFf "$R/oracle_valid.txt" "${!i}" > "runs/ent_ids_$q.txt"; done
say "pasan el control: $(lineas runs/ent_ids_N.txt) nuevos y $(lineas runs/ent_ids_V.txt) de la v16"

niv() { python scripts/niveles.py "$@" --runs "$R" --workspaces "$WS" --model "$FABLE" --models-file models_v53.json --session ent; }
tope() {  # segundos que se le dan a las pruebas de un caso con un parche puesto: unas 4 veces lo que tardan sin parche, entre 10 y 30 minutos
  python - "$1" "$2" "$R" <<'PY'
import json, sys
import xml.etree.ElementTree as ET
from pathlib import Path
v, que, r = sys.argv[1], sys.argv[2], Path(sys.argv[3])
try:
    if que == "Pipeline":
        s = json.loads((r / "entorno" / v / "record.json").read_text())["seg_pruebas"]
    else:
        s = max(float(x.get("time") or 0) for x in ET.parse(r / "_baseline" / v / "functional_envcheck.junit.xml").getroot().iter("testsuite"))
except (OSError, KeyError, TypeError, ValueError, ET.ParseError):
    s = 450
print(int(min(1800, max(600, 4 * (s or 0)))))
PY
}
por_caso() {  # por_caso <nombre> <ids> <comando...>: un proceso por caso; si uno se cae, los demas siguen. Repite solo lo que dio error de API
  local que="$1" lista="$2" v rc k otra; shift 2; CAIDOS=
  for k in 1 2 3; do
    otra=0; CAIDOS=
    for v in $(cat "$lista"); do
      echo "$v" > runs/ent_un_caso.txt; export ENT_CASO="$v" VUL4PY_TEST_TIMEOUT="$(tope "$v" "$que")"
      paso "$que en $v" "$@" --ids-file runs/ent_un_caso.txt; rc=$?
      case "$rc" in 0) ;; 2) otra=1;; *) CAIDOS="$CAIDOS $v";; esac
    done
    [ -z "${REPITE:-}" ] || niv repetir --que "$REPITE" --ids-file "$lista" >> "$LOG" 2>&1 || otra=1
    [ "$otra" = 1 ] || break
    say "$que: hubo errores de API; repito solo eso"; sleep "${PAUSA_S:-120}"
  done
  export VUL4PY_TEST_TIMEOUT=1800
  [ -z "$CAIDOS" ] || say "[!] $que: el script se cayo en$CAIDOS"
}

say "3/9 nivel 1, Fable solo en los $(lineas runs/ent_ids_N.txt) nuevos"
c0() { python scripts/niveles.py correr multiagent_limite.py --preset c0 --ids-file runs/ent_ids_N.txt --runs "$R" --agent c0fable --repairers "$FABLE" --session ent \
  --models-file models_v53.json --claudecode-limit-wait 600 --coverage-check 1 --workspaces "$WS" --no-eval; }      # lo mide ronda0, con la misma vara que lo demas
if [ ! -s runs/ent_ids_N1.txt ]; then
  while :; do
    paso "Fable solo" c0 || exit 4
    python scripts/niveles.py repetir --que c0 --ids-file runs/ent_ids_N.txt --from-runs "$R" --salida runs/ent_ids_N1.txt >> "$LOG" 2>&1 && break
    say "Fable solo: hubo errores de API; repito solo eso"; sleep "${PAUSA_S:-120}"
  done
fi
niv ronda0 --ids-file runs/ent_ids_N1.txt --from-runs "$R" >> "$LOG" 2>&1 && niv ronda0 --ids-file runs/ent_ids_V.txt --from-runs "$VIEJOS" >> "$LOG" 2>&1 || { say "[!] fallo la medida de los parches de Fable solo"; exit 4; }
say "4/9 nivel 4, Modo B hasta que pase (como mucho $TOPE correcciones), casos nuevos"
REPITE=modob por_caso "Modo B" runs/ent_ids_N1.txt niv modob --max-fix "$TOPE"

say "5/9 nivel 3, el sistema arma su propio entorno en los casos nuevos"
if [ ! -f "$WSS/.clonado" ]; then
  mkdir -p "$WSS"; [ -e "$WSS/.vul4py_tools" ] || ln -s ~/vul4py/"$WS/.vul4py_tools" "$WSS/.vul4py_tools"
  { head -1 "$CSV"; grep -Ff runs/ent_ids_N1.txt "$CSV"; } > dataset/entorno_sistema.csv
  clona dataset/entorno_sistema.csv "$WSS" || { say "[!] no pude clonar los proyectos para el sistema; revisa internet y relanza el mismo comando"; exit 4; }
  touch "$WSS/.clonado"
fi
arma() { env -u PIP_CONSTRAINT python scripts/entorno_sistema.py armar --workspaces "$WSS" --out "$R/entorno" --model "$FABLE" --models-file models_v53.json "$@"; }
REPITE= por_caso "Entorno" runs/ent_ids_N1.txt arma
python scripts/entorno_sistema.py estado --out "$R/entorno" 2>&1 | tee -a "$LOG"
say "6/9 nivel 3, el pipeline completo en el entorno que armo"
sis() { python scripts/niveles.py "$@" --runs "$R" --workspaces "$WSS" --model "$FABLE" --models-file models_v53.json --session ent; }
sis pocs --del-sistema --ids-file runs/ent_ids_N1.txt --pocs "$POCS" --out "$R/pocs_sistema" >> "$LOG" 2>&1 && niv pocs --ids-file runs/ent_ids_N1.txt --pocs "$POCS" --out "$R/pocs_referencia" >> "$LOG" 2>&1 \
  || { say "[!] fallo la validacion de las pruebas de ataque"; exit 4; }
REPITE=sistema por_caso "Pipeline" runs/ent_ids_N1.txt sis sistema --pocs "$R/pocs_sistema"
say "6/9 el mismo pipeline en nuestro entorno, para comparar"
REPITE=referencia por_caso "Pipeline en nuestro entorno" runs/ent_ids_N1.txt niv referencia --pocs "$R/pocs_referencia"
niv oficial --ids-file runs/ent_ids_N1.txt >> "$LOG" 2>&1 || { say "[!] fallo la medida oficial del pipeline"; exit 4; }

say "7/9 nivel 4 en los $(lineas runs/ent_ids_V.txt) casos de la v16, y nivel 2 (insistir sin resultados) en todos"
REPITE=modob por_caso "Modo B" runs/ent_ids_V.txt niv modob --max-fix "$TOPE"
cat runs/ent_ids_N1.txt runs/ent_ids_V.txt > runs/ent_ids_insistir.txt
REPITE= por_caso "Insistir" runs/ent_ids_insistir.txt niv insistir

say "8/9 el juez independiente sobre el parche de cada vuelta (sin modelos)"
niv juez --ids-file runs/ent_ids_N1.txt --out "$JN" >> "$LOG" 2>&1 && niv juez --ids-file runs/ent_ids_V.txt --out "$JV" >> "$LOG" 2>&1 || { say "[!] la medicion del juez fallo; relanza el mismo comando"; exit 4; }
cp "$LOG" "$R/registro.txt"; cp runs/ent_ids_*.txt "$R/"
tar czf ~/entorno.tgz --exclude='functional_*' --exclude="$JV/congelado" "$R" "$JN" "$JV" 2>> "$LOG" && cp ~/entorno.tgz "$DEST/" || { say "[!] no pude empaquetar"; exit 4; }
say "8/9 listo: experiments/v28_entorno/entorno.tgz ($(sha256sum ~/entorno.tgz | cut -c1-16)..., $(du -h ~/entorno.tgz | cut -f1))"

if [ "${SIN_ESTRICTO:-0}" != 1 ]; then
  mkdir -p runs/estricto_sale
  say "9/9 que tan estrictas son las pruebas en los casos nuevos: arreglos incompletos (sin modelos)"
  NUEVOS=1 CON_CANDADO=1 WS="$WS" IDS=runs/ent_ids_N.txt CASOS="$(lineas runs/ent_ids_N.txt)" OUT=runs/estricto_ent CONG="$JN/congelado" SHA_CONG="$(sha256sum < "$JN/congelado/congelado.json" | cut -d' ' -f1)" FUERA="$PWD/runs/estricto_sale" \
    bash scripts/run_estricto.sh > /dev/null 2>&1 || { say "[!] fallo la ultima parte; relanza el mismo comando"; exit 4; }
  cp runs/estricto_sale/estricto_nuevos.tgz "$DEST/estricto_entorno.tgz" || { say "[!] no pude copiar estricto_entorno.tgz"; exit 4; }
fi
say "FIN: haz commit y push de experiments/v28_entorno"
