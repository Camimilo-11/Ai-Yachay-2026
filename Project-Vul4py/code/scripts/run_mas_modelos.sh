#!/usr/bin/env bash
# Opus 5.5, Sonnet 5.5 y Haiku 5.5 en los 24 casos nuevos: solos y con el Modo C, medidos por el juez congelado (prereg/decisiones_mas_modelos.txt).
# Los mismos pasos, prompts y pruebas de ataque que con Fable en esos casos (run_nuevos_v2.sh). Dos cambios, fijados antes: un parche que entra a
# medias cuenta como que no aplica, y se miden tambien los controles sin modelos. Al final mide que tan estricto es el juez en estos casos.
# uso (WSL, en la PC de los casos nuevos):  cd ~/vul4py && (nohup bash scripts/run_mas_modelos.sh > /dev/null 2>&1 < /dev/null &)
# como va:  bash ~/vul4py/scripts/run_mas_modelos.sh avance        Relanzarlo salta lo que ya esta hecho. Si el plan llega a su limite, espera y sigue solo.
# Codigos: 0 termino; 1 la revision previa fallo; 3 sin sesion de Claude; 4 un paso fallo
set -uo pipefail
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
WS="${WS:-workspaces_nuevos3}"; RUNS=runs/mas; MC=runs/mas_modoC3; POCS=runs/pocs_nuevos; JZ=runs/mas_juez; SES=mas; IDS="${IDS:-runs/nuevos_ids.txt}"; LOG=runs/mas.log; CASOS="${CASOS:-24}"
CONG=runs/juez/congelado; SHA_CONG="${SHA_CONG:-cc690888f6a39fafd8bb932e25b64494b3c07b7850d079f97e18d423d8665428}"; MODELOS=models_v53.json
NOMBRES="opus55 sonnet55 haiku55"
modelo() { case "$1" in opus55) echo claudecode:claude-opus-5-5;; sonnet55) echo claudecode:claude-sonnet-5-5;; haiku55) echo claudecode:claude-haiku-5-5;; esac; }
for r in "${REPO:-}" /mnt/c/Users/*/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py; do [ -n "$r" ] && [ -d "$r/experiments" ] && REPO="$r" && break; done
mkdir -p runs/servicio
say() { echo "[mas $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
n() { find "$1" -mindepth 2 -maxdepth 2 -name "$2" 2> /dev/null | wc -l; }
nmc() { grep -ls finished_at_utc "$MC/c${1}3_mas"/*/record.json 2> /dev/null | wc -l; }

if [ "${1:-}" = avance ]; then
  grep "^\[mas\|^\[!\]" "$LOG" 2> /dev/null | tail -5
  for m in $NOMBRES; do echo "$m: solo $(n "$RUNS/c0$m" llm_response.json) | Modo C $(nmc "$m")   de $CASOS"; done
  echo "control $(n $RUNS/_baseline env_check.json) de $CASOS | medidos por el juez $(n $JZ/medicion '*.json') de $((9 * CASOS)) | juez estricto: $(find runs/estricto_nuevos/oficial -mindepth 2 -maxdepth 2 -name '*.json' ! -name control.json 2> /dev/null | wc -l) de $(ls runs/estricto_nuevos/entrada/parches 2> /dev/null | wc -l)"
  exec 9>> runs/servicio/.lock
  if flock -n 9; then echo "NO esta corriendo"; else echo "esta corriendo"; fi
  exit 0
fi
exec 9>> runs/servicio/.lock
if pgrep -f "multiagent|modo_b.py|modo_c_loop|modo_c_pocs|eval_harness.py|run_agent.py|agente_cc.py|juez.py|juez_viejos.py|juez_estricto.py" > /dev/null; then say "[!] hay otra corrida activa"; exit 1; fi
flock -n 9 || { echo "ya hay una corrida activa"; exit 1; }
sha() { [ "$(sha256sum "$1" 2> /dev/null | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio o falta"; exit 1; }; }
[ "$(md5sum scripts/multiagent.py | cut -d' ' -f1)" = 86b7c03704917bbd36e90bf599c9b0a2 ] || { say "[!] multiagent.py cambio"; exit 1; }
sha scripts/multiagent_limite.py 7ca0934bc409df620a5ca50f7d7819842bbb8b7fc4b4aac92ca353577528d849
sha scripts/eval_harness.py af97432b765da580f3d358b26d1bb28fc6a93ee644391ca83d04313f1a2f0a9b
sha scripts/modo_c_loop.py c65dcc9dc05c3454d5df418038948ba4a8b0a5dc5677a174f228190b1420513b
sha scripts/modo_c_loop_v3.py 979015df947cd8b3604f60ba400dc2ece870e9786f630a891d24500ae7e86175
sha scripts/modo_c_pocs.py 001078e878929101f834ac5a714152e5228384927698db065ee13fb1c4d2515b
sha scripts/patch_fix.py 607e9f64ba8afab2502c0795e6357bc5b442c02823e94e2fe13b8f64c8c805ac
sha scripts/modo_b.py e2fedff3ddce6bb67c3d3ab562236b2647bbf6061ad36c27f35a79bf6035c6bd
sha scripts/reeval_normalizado.py e9282ef397aa96191e934abf3a891867f62bcf620361a1f4e332a74e1e663219
sha scripts/disfraz.py 85672a6a3618377e393e1996e9928d448e3ac7ce1205b3215a92e6cb81cf9932
sha scripts/juez.py d4a7243c3ce1950bfd4680ebbb0229d86ff6e90e23d6eb1bdf76cb3e9ab0bb16
sha scripts/juez_util.py 7c186ceaaf9fcf846528c1e8afdb4f31cea2ae2a644104fff27dbe9e8bd9dc62
sha scripts/aplicar_entero.py 5b8766999845ea0b6e11c3ab7530cd63c1ef726424dbf42dfddaa19b016cedc3
sha scripts/mas_modelos.py f53dada5697749ccb69a711f827002cd75f8bafbaaddb3affdf5ad67042abb1a
sha scripts/run_estricto.sh 75b896caf691e78c13fcbd4baab4e7ef1ee18a5dd06994d7e13a16617128ec4b
sha "$MODELOS" d67be263181ff54616388a2a2a7a80bcfd1f6a809ccbfac3687f2999b3b60d39
sha "$CONG/congelado.json" "$SHA_CONG"
[ -n "${REPO:-}" ] || { say "[!] no encuentro el repositorio en Documents/GitHub"; exit 1; }
reglas=$(git -c safe.directory='*' -C "$REPO" log -1 --format='%h del %cI' origin/main -- prereg/decisiones_mas_modelos.txt 2> /dev/null)
[ -n "$reglas" ] || { say "[!] las reglas no estan en GitHub: haz commit y push, y despues Pull en esta PC"; exit 1; }
[ "$(grep -c . "$IDS")" = "$CASOS" ] || { say "[!] $IDS no tiene $CASOS casos"; exit 1; }
faltan=0
while read -r v; do
  [ -x "$WS/$v/vulnerable/.venv/bin/python" ] && [ -s "$POCS/$v/validation.json" ] || { say "[!] falta el entorno o las pruebas de ataque de $v"; faltan=1; }
done < "$IDS"
[ "$faltan" = 0 ] || exit 1
mkdir -p "$RUNS" "$MC" "$JZ/congelado"; cp "$CONG"/* "$JZ/congelado/" 2> /dev/null
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2 DISABLE_AUTOUPDATER=1

marca() { DESDE=$(wc -c < "$LOG"); }   # sin_sesion solo mira lo que se escribio despues de la ultima marca
sin_sesion() { grep -qiE "not logged in|token was rejected|run /login|invalid bearer|token has expired" <(tail -c +$((DESDE + 1)) "$LOG" | tail -8); }
paso() {  # paso <nombre> <comando...>: repite mientras el plan este en su limite o no responda (codigo 3), hasta 7 dias
  local que="$1" i rc; shift
  for i in $(seq 1 336); do
    marca; "$@" >> "$LOG" 2>&1; rc=$?
    [ "$rc" = 0 ] && return 0
    [ "$rc" = 3 ] || { say "[!] $que salio con codigo $rc"; return "$rc"; }
    sin_sesion && { say "[!] Claude Code no tiene sesion: abre claude, usa /login y relanza este script"; exit 3; }
    say "$que: limite del plan o sin respuesta; espero 30 minutos y sigo (espera $i)"; sleep "${ESPERA_S:-1800}"
  done
  say "[!] $que: 7 dias esperando"; exit 3
}
ping_() {  # 0 = responde el modelo pedido; 5 = responde otro o no hay Claude Code; 3 = limite, sin sesion o sin red
  local out; out=$(python scripts/multiagent_limite.py --models-file "$MODELOS" --ping "$1" 2>&1); echo "$out"
  grep -q "^claudecode:.* 200 .*answered by ${1#claudecode:}[;-]" <<< "$out" && return 0
  grep -qE "^claudecode:.* 200 |is not installed|did not start" <<< "$out" && return 5
  return 3
}
repetir() {  # repetir c0|modoC <nombre>: aparta (no borra) lo que fallo por un error de API para repetir solo eso; como mucho 2 veces por caso.
             # Un corte del filtro de seguridad no es un error de API: no se repite y el caso queda sin medir para ese modelo
  python - "$1" "$2" "$IDS" "$RUNS" "$MC" <<'PY' >> "$LOG" 2>&1
import json, shutil, sys
from pathlib import Path
que, m, ids = sys.argv[1], sys.argv[2], Path(sys.argv[3]).read_text().split()
runs, mc, otra, quedan, filtro = Path(sys.argv[4]), Path(sys.argv[5]), [], [], []
for v in ids:
    if que == "c0":
        d = runs / f"c0{m}" / v; f = d / "llm_response.json"
        j = json.loads(f.read_text()) if f.exists() else {}
        st = j.get("stages") or {}; st = st.values() if isinstance(st, dict) else st
        if any((s or {}).get("status") == "error" and "safeguards flagged" in json.dumps(s) for s in st): filtro.append(v); continue
        if not f.exists() or "API" in (j.get("incomplete_reason") or "") or any((s or {}).get("status") == "error" for s in st):
            q = runs / "_apartados_api"; k = len(list(q.glob(f"{m}_{v}__*")))
            if k >= 2: quedan.append(v); continue
            otra.append(v); q.mkdir(parents=True, exist_ok=True)
            shutil.move(str(d), str(q / f"{m}_{v}__{k + 1}")) if d.exists() else (q / f"{m}_{v}__{k + 1}").mkdir()
    else:      # solo se repite la llamada que fallo; las rondas anteriores quedan como estan
        d = mc / f"c{m}3_mas" / v; f = d / "record.json"
        if not f.exists(): continue
        r = json.loads(f.read_text()); u = r["rounds"][-1]
        if u.get("status") == "incomplete" and str(u.get("reason", "")).startswith("model error"):
            if "safeguards flagged" in u["reason"]: filtro.append(v); continue
            k = len(list(d.glob("record_api_*.json")))
            if k >= 2: quedan.append(v); continue
            shutil.copy(f, d / f"record_api_{k + 1}.json"); r["rounds"].pop()
            for c in ("delivered_index", "delivered_round", "delivered_kind", "final_round", "final_V", "final_status", "system_claim", "last_V", "finished_at_utc"): r.pop(c, None)
            f.write_text(json.dumps(r, indent=2)); otra.append(v)
print(f"[mas] {que} de {m}: errores de API que se repiten: {otra or 'ninguno'}; sin solucion tras 2 repeticiones: {quedan or 'ninguno'}; cortados por el filtro: {filtro or 'ninguno'}")
if que == "c0" and not otra: (runs / f"ids_c0{m}.txt").write_text("".join(v + "\n" for v in ids if v not in quedan + filtro))
sys.exit(1 if otra else 0)
PY
}

say "1/6 reglas en GitHub: $reglas. Claude Code $(claude --version 2>&1 | head -1); comprobando los tres modelos"
for m in $NOMBRES; do paso "$m" ping_ "$(modelo "$m")"; rc=$?; [ "$rc" = 0 ] || { say "[!] no responde $(modelo "$m")"; exit 1; }; done
if [ ! -f "$RUNS/.control_listo" ]; then
  say "2/6 control del oraculo en esta maquina, $CASOS casos (sin modelos)"
  control() { python scripts/preflight.py --workspaces "$WS" --runs "$RUNS" --ids-file "$IDS" --jobs 1 --report-only --session "$SES"; }
  control >> "$LOG" 2>&1 || { say "[!] el control fallo"; exit 4; }
  for v in $(cat "$IDS"); do   # el que falla se comprueba una segunda vez, y esa cuenta
    if ! grep -qx "$v" "$RUNS/oracle_valid.txt" && [ ! -f "$RUNS/_baseline/$v/env_check_1.json" ] && [ -f "$RUNS/_baseline/$v/env_check.json" ]; then
      say "$v no paso el control; lo repito una vez"; mv "$RUNS/_baseline/$v/env_check.json" "$RUNS/_baseline/$v/env_check_1.json"
    fi
  done
  control >> "$LOG" 2>&1 || { say "[!] el control fallo"; exit 4; }
  touch "$RUNS/.control_listo"; say "pasan el control $(grep -cxFf "$IDS" "$RUNS/oracle_valid.txt") de $CASOS"
fi

for m in $NOMBRES; do
  M=$(modelo "$m"); C=c0$m; L=c${m}3_mas
  say "3/6 $m solo, con la pista de cobertura"
  c0() { python scripts/mas_modelos.py correr multiagent_limite.py --preset c0 --ids-file "$IDS" --runs "$RUNS" --agent "$C" --repairers "$M" --session "$SES" \
    --models-file "$MODELOS" --claudecode-limit-wait 600 --coverage-check 1 --workspaces "$WS"; }
  if [ ! -s "$RUNS/ids_$C.txt" ]; then
    while :; do
      paso "$m solo" c0 || exit 4
      repetir c0 "$m" && break
      say "$m solo: hubo errores de API; repito solo eso"; sleep "${PAUSA_S:-120}"
    done
  fi
  python scripts/mas_modelos.py medias --ids-file "$RUNS/ids_$C.txt" --workspaces "$WS" --modelo "$m" 2>&1 | tee -a "$LOG"; [ "${PIPESTATUS[0]}" = 0 ] || { say "[!] fallo la revision de los parches de $m"; exit 4; }
  if [ ! -s "runs/reeval/reeval_mas_$C.csv" ]; then
    python scripts/reeval_normalizado.py --src "$RUNS" --agents "$C" --session "$SES" --baseline "$RUNS/_baseline" --workspaces "$WS" >> "$LOG" 2>&1 || { say "[!] fallo la reparacion de formato de $m"; exit 4; }
  fi
  say "4/6 $m con el Modo C, $(grep -c . "$RUNS/ids_$C.txt") casos"
  loop() { MAS_CASO=$v python scripts/mas_modelos.py correr modo_c_loop_v3.py --ids-file "$1" --pocs "$POCS" --from-runs "$RUNS" --from-agent "$C" --runs "$MC" --agent "$L" --model "$M" \
    --models-file "$MODELOS" --workspaces "$WS" --session "$SES" --baseline "$RUNS/_baseline"; }
  while :; do
    : > "runs/mas_fallos_$m.txt"
    for v in $(cat "$RUNS/ids_$C.txt"); do   # un proceso por caso: si uno se cae, los demas siguen
      grep -qs finished_at_utc "$MC/$L/$v/record.json" && continue
      echo "$v" > runs/mas_un_caso.txt
      paso "Modo C de $m en $v" loop runs/mas_un_caso.txt || echo "$v" >> "runs/mas_fallos_$m.txt"
    done
    repetir modoC "$m" && break
    say "Modo C de $m: hubo errores de API; repito solo eso"; sleep "${PAUSA_S:-120}"
  done
  [ -s "runs/mas_fallos_$m.txt" ] && say "[!] Modo C de $m: el script se cayo en $(tr '\n' ' ' < "runs/mas_fallos_$m.txt")"
  python scripts/mas_modelos.py enteros --ids-file "$RUNS/ids_$C.txt" --workspaces "$WS" --modelo "$m" 2>&1 | tee -a "$LOG"; [ "${PIPESTATUS[0]}" = 0 ] || { say "[!] fallo la revision de lo que entrego el Modo C de $m"; exit 4; }
done

say "5/6 el juez independiente sobre los parches de los tres modelos (sin modelos)"
python scripts/mas_modelos.py juez --ids-file "$IDS" --workspaces "$WS" --modelos "$(tr ' ' , <<< "$NOMBRES")" >> "$LOG" 2>&1 || { say "[!] la medicion del juez fallo; relanza el mismo comando"; exit 4; }
DEST="$REPO/experiments/v25_mas_modelos"; mkdir -p "$DEST"; cp "$LOG" "$RUNS/registro.txt"
tar czf ~/mas_modelos.tgz --exclude="$JZ/congelado" "$RUNS" "$MC" "$JZ" runs/reeval/reeval_mas_c0*.csv $(ls -d runs/reeval/mas_c0* 2> /dev/null) 2>> "$LOG" && cp ~/mas_modelos.tgz "$DEST/" || { say "[!] no pude empaquetar"; exit 4; }
say "5/6 listo: experiments/v25_mas_modelos/mas_modelos.tgz ($(sha256sum ~/mas_modelos.tgz | cut -c1-16)...)"

if [ "${SIN_ESTRICTO:-0}" != 1 ]; then
  say "6/6 que tan estricto es el juez en estos $CASOS casos (sin modelos)"
  NUEVOS=1 CON_CANDADO=1 WS="$WS" IDS="$IDS" CASOS="$CASOS" CONG="$CONG" SHA_CONG="$SHA_CONG" bash scripts/run_estricto.sh > /dev/null 2>&1 || { say "[!] fallo la ultima parte; relanza el mismo comando"; exit 4; }
  D2="$REPO/experiments/v26_juez_estricto"; mkdir -p "$D2"; cp ~/estricto_nuevos.tgz "$D2/" || { say "[!] no pude copiar estricto_nuevos.tgz"; exit 4; }
fi
say "FIN: haz commit y push de experiments/v25_mas_modelos y experiments/v26_juez_estricto"
