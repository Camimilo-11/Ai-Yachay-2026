#!/usr/bin/env bash
# Casos nuevos (prereg/decisiones_casos_nuevos.txt, adenda 6). Reemplaza a run_nuevos.sh, que nunca se corrio.
# Mismos modelos, prompts y scripts de medida: C0 de Fable, pruebas de ataque de Opus 5.5, Modo C v3 con Fable y el agente.
# Cambia solo lo que rodea a las llamadas: (1) C0 usa multiagent_limite.py, que reconoce el aviso actual del limite del plan;
# (2) el control del oraculo corre en esta maquina antes de cualquier modelo; (3) una llamada que falla por un error de API se
# repite, como mucho 2 veces, igual en los tres sistemas; (4) C0 se mide tambien con el formato del parche reparado; (5) si el
# plan llega a su limite, espera y sigue solo.
# uso (WSL, despues de preparar_nuevos.sh):  cd ~/vul4py && nohup bash scripts/run_nuevos_v2.sh > /dev/null 2>&1 &
# como va:  bash ~/vul4py/scripts/run_nuevos_v2.sh avance        Relanzarlo salta lo que ya esta hecho.
# Codigos: 0 termino; 1 la revision previa fallo; 3 sin sesion de Claude; 4 un paso fallo por otra causa
set -uo pipefail
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
WS=workspaces_nuevos3; RUNS=runs/nuevos; ADV=runs/adv_nuevos; POCS=runs/pocs_nuevos; MC=runs/nuevos_modoC3; AG=runs/agente_nuevos
SES=nuevos; IDS=runs/nuevos_ids.txt; IDSMC=runs/nuevos_ids_modoC.txt; LOG=runs/nuevos.log
FABLE=claudecode:claude-fable-5-2; OPUS=claudecode:claude-opus-5-5
mkdir -p runs/servicio
say() { echo "[nuevos $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
n() { find "$1" -mindepth 2 -maxdepth 2 -name "$2" 2> /dev/null | wc -l; }
nmc() { grep -ls finished_at_utc "$MC"/cfable3_nuevos/*/record.json 2> /dev/null | wc -l; }
exec 9>> runs/servicio/.lock

if [ "${1:-}" = avance ]; then
  grep "^\[nuevos" "$LOG" 2> /dev/null | tail -5
  echo "control $(n $RUNS/_baseline env_check.json) de $(cat runs/ids_ok_nuevos.txt 2> /dev/null | wc -l) | elegidos $(cat $IDS 2> /dev/null | wc -l)"
  echo "C0 $(n $RUNS/c0fable llm_response.json) | pruebas de ataque $(n $POCS poc.json) | Modo C $(nmc) | agente $(n $AG/ccfable agent.json)"
  if flock -n 9; then echo "NO esta corriendo"; else echo "esta corriendo"; fi
  exit 0
fi
flock -n 9 || { echo "ya hay una corrida activa"; exit 1; }
sha() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio o falta"; exit 1; }; }
[ "$(md5sum scripts/multiagent.py | cut -d' ' -f1)" = 86b7c03704917bbd36e90bf599c9b0a2 ] || { say "[!] multiagent.py cambio"; exit 1; }
sha scripts/multiagent_limite.py 7ca0934bc409df620a5ca50f7d7819842bbb8b7fc4b4aac92ca353577528d849
sha scripts/eval_harness.py af97432b765da580f3d358b26d1bb28fc6a93ee644391ca83d04313f1a2f0a9b
sha scripts/modo_c_loop.py c65dcc9dc05c3454d5df418038948ba4a8b0a5dc5677a174f228190b1420513b
sha scripts/modo_c_loop_v3.py 979015df947cd8b3604f60ba400dc2ece870e9786f630a891d24500ae7e86175
sha scripts/modo_c_pocs.py 001078e878929101f834ac5a714152e5228384927698db065ee13fb1c4d2515b
sha scripts/patch_fix.py 607e9f64ba8afab2502c0795e6357bc5b442c02823e94e2fe13b8f64c8c805ac
sha scripts/modo_b.py e2fedff3ddce6bb67c3d3ab562236b2647bbf6061ad36c27f35a79bf6035c6bd
sha scripts/agente_cc.py 681afcbe27992e9c6e7aede5a09ac82448ff549ade9e8598f13d454961ab038a
sha scripts/reeval_normalizado.py e9282ef397aa96191e934abf3a891867f62bcf620361a1f4e332a74e1e663219
sha scripts/tokens_por_llamada.py bc39facb065a682120c57256803a9a184986627c6725a812a8b7421d85d6c55c
sha scripts/resumen_formato.py a19519452d618c52eaaa905874b1e8f9c346a3a266bdc850d839cfb731ec8bec
sha models_v53.json d67be263181ff54616388a2a2a7a80bcfd1f6a809ccbfac3687f2999b3b60d39
sha models.json 8a4e49ff8ade33572fecc2f579b0ce62231094276efe9ac30690446aa5a170b2
[ -s runs/ids_ok_nuevos.txt ] && [ -s runs/sorteo_orden.csv ] && [ -d "$ADV" ] || { say "[!] corre antes preparar_nuevos.sh"; exit 1; }
mkdir -p "$RUNS" "$MC" "$AG"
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
  local out; out=$(python scripts/multiagent_limite.py --models-file "$2" --ping "$1" 2>&1); echo "$out"
  grep -q "^claudecode:.* 200 .*answered by ${1#claudecode:};" <<< "$out" && return 0
  grep -qE "^claudecode:.* 200 |is not installed|did not start" <<< "$out" && return 5
  return 3
}
modelos() { ping_ "$FABLE" models_v53.json && ping_ "$OPUS" models.json; }
repetir() {  # aparta (no borra) lo que fallo por un error de API para repetir solo eso; como mucho 2 veces por caso
  python - "$1" "$IDS" "$IDSMC" "$RUNS" "$MC" "$AG" <<'PY' >> "$LOG" 2>&1
import json, shutil, sys
from pathlib import Path
que, ids = sys.argv[1], Path(sys.argv[2]).read_text().split()
runs, mc, ag = map(Path, sys.argv[4:7])
otra, quedan = [], []

def aparta(base, d, v):
    q = base / "_apartados_api"; k = len(list(q.glob(f"{v}__*")))
    if k >= 2:
        quedan.append(v); return
    otra.append(v); q.mkdir(parents=True, exist_ok=True)
    if d.exists():
        shutil.move(str(d), str(q / f"{v}__{k + 1}"))
    else:
        (q / f"{v}__{k + 1}").mkdir()

for v in ids:
    if que == "c0":
        d = runs / "c0fable" / v; f = d / "llm_response.json"
        j = json.loads(f.read_text()) if f.exists() else {}
        st = j.get("stages") or {}; st = st.values() if isinstance(st, dict) else st
        if not f.exists() or "API" in (j.get("incomplete_reason") or "") or any((s or {}).get("status") == "error" for s in st):
            aparta(runs, d, v)
    elif que == "agente":
        d = ag / "ccfable" / v; f = d / "agent.json"
        if not f.exists() or json.loads(f.read_text()).get("status") == "error":
            aparta(ag, d, v)
    else:  # Modo C: solo se repite la llamada que fallo; las rondas anteriores quedan como estan
        d = mc / "cfable3_nuevos" / v; f = d / "record.json"
        if not f.exists():
            continue
        r = json.loads(f.read_text()); u = r["rounds"][-1]
        if u.get("status") == "incomplete" and str(u.get("reason", "")).startswith("model error"):
            k = len(list(d.glob("record_api_*.json")))
            if k >= 2:
                quedan.append(v); continue
            shutil.copy(f, d / f"record_api_{k + 1}.json")
            r["rounds"].pop()
            for c in ("delivered_index", "delivered_round", "delivered_kind", "final_round", "final_V", "final_status",
                      "system_claim", "last_V", "finished_at_utc"):
                r.pop(c, None)
            f.write_text(json.dumps(r, indent=2)); otra.append(v)
print(f"[nuevos] {que}: errores de API que se repiten: {otra or 'ninguno'}; sin solucion tras 2 repeticiones: {quedan or 'ninguno'}")
if que == "c0" and not otra:
    Path(sys.argv[3]).write_text("".join(v + "\n" for v in ids if v not in quedan))
sys.exit(1 if otra else 0)
PY
}
otra_vuelta() { say "$1: hubo errores de API; repito solo eso"; sleep "${PAUSA_S:-120}"; paso "Modelos" modelos || exit 4; }

say "1/7 Claude Code $(claude --version 2>&1 | head -1); comprobando Fable 5.2, Opus 5.5 y las herramientas del agente"
marca; python scripts/agente_cc.py probe >> "$LOG" 2>&1; rc=$?
sin_sesion && { say "[!] Claude Code no tiene sesion: abre claude, usa /login y relanza este script"; exit 3; }
[ "$rc" = 0 ] || { say "[!] Claude Code ofrece al agente herramientas de mas, o no arranca"; exit 1; }
modelos >> "$LOG" 2>&1; rc=$?
[ "$rc" = 5 ] && { say "[!] responde otro modelo en vez de Fable 5.2 u Opus 5.5"; exit 1; }
if [ "$rc" != 0 ]; then
  sin_sesion && { say "[!] Claude Code no tiene sesion: abre claude, usa /login y relanza este script"; exit 3; }
  say "el plan esta en su limite o no responde; sigo con el control, que no usa modelos, y lo compruebo despues"
fi

say "2/7 control del oraculo en esta maquina, $(wc -l < runs/ids_ok_nuevos.txt) casos (sin modelos)"
control() { python scripts/preflight.py --workspaces "$WS" --runs "$RUNS" --ids-file runs/ids_ok_nuevos.txt --jobs 1 --report-only --session "$SES"; }
if [ ! -f "$RUNS/.control_listo" ]; then
  control >> "$LOG" 2>&1 || { say "[!] el control fallo"; exit 4; }
  for v in $(cat runs/ids_ok_nuevos.txt); do   # el que falla se comprueba una segunda vez, y esa cuenta
    if ! grep -qx "$v" "$RUNS/oracle_valid.txt" && [ ! -f "$RUNS/_baseline/$v/env_check_1.json" ] && [ -f "$RUNS/_baseline/$v/env_check.json" ]; then
      say "$v no paso el control; lo repito una vez"; mv "$RUNS/_baseline/$v/env_check.json" "$RUNS/_baseline/$v/env_check_1.json"
    fi
  done
  control >> "$LOG" 2>&1 || { say "[!] el control fallo"; exit 4; }
  touch "$RUNS/.control_listo"
fi
python - runs/sorteo_orden.csv "$RUNS/oracle_valid.txt" runs/ids_ok_nuevos.txt "$IDS" <<'PY' | tee -a "$LOG"
import csv, sys
ok = set(open(sys.argv[2]).read().split()); antes = set(open(sys.argv[3]).read().split())
sel = [r["vuln_id"] for r in csv.DictReader(open(sys.argv[1])) if r["vuln_id"] in ok][:30]
open(sys.argv[4], "w").write("".join(v + "\n" for v in sel))
print(f"[nuevos] validos en la construccion {len(antes)}; validos en esta maquina {len(ok)}; elegidos {len(sel)}, en el orden del sorteo")
print("[nuevos] descartados por el control:", sorted(antes - ok) or "ninguno")
PY
[ -s "$IDS" ] || { say "[!] no quedo ningun caso"; exit 4; }
paso "Modelos" modelos || { say "[!] no responden Fable 5.2 y Opus 5.5"; exit 4; }

say "3/7 C0 de Fable con la pista de cobertura, $(wc -l < "$IDS") casos"
c0() { python scripts/multiagent_limite.py --preset c0 --ids-file "$IDS" --runs "$RUNS" --agent c0fable --repairers "$FABLE" \
  --session "$SES" --models-file models_v53.json --claudecode-limit-wait 600 --coverage-check 1 --workspaces "$WS"; }
while :; do
  paso "C0" c0 || exit 4
  repetir c0 && break
  otra_vuelta "C0"
done
say "4/7 C0 con el formato del parche reparado (sin modelos)"
python scripts/reeval_normalizado.py --src "$RUNS" --agents c0fable --session "$SES" --baseline "$RUNS/_baseline" --workspaces "$WS" >> "$LOG" 2>&1 || say "[!] la reevaluacion de formato fallo; se puede repetir despues"
python scripts/resumen_formato.py --runs "$RUNS" --agente c0fable --salida "$RUNS/resumen_c0fable" >> "$LOG" 2>&1
python scripts/tokens_por_llamada.py --runs "$RUNS" --agentes c0fable --precios claude-fable-5-2=8:40 --salida "$RUNS/tokens_c0fable" >> "$LOG" 2>&1

say "5/7 pruebas de ataque desde el advisory (Opus 5.5)"
gen() { python scripts/modo_c_pocs.py gen --ids-file "$IDS" --adv-dir "$ADV" --out "$POCS" --models-file models.json --workspaces "$WS"
  local r=$?; [ "$r" = 2 ] && r=0; return "$r"; }   # 2 = error de API en algun caso: se ve abajo cual falta
falta() { for v in $(cat "$IDS"); do [ -f "$POCS/$v/poc.json" ] || echo "$v"; done; }
for k in 1 2 3; do
  paso "Pruebas de ataque" gen || exit 4
  [ -z "$(falta)" ] && break
  [ "$k" = 3 ] || otra_vuelta "Pruebas de ataque"
done
for v in $(falta); do say "[!] $v: sin pruebas de ataque por errores de API; el pipeline queda incompleto en este caso"; sed -i "/^$v\$/d" "$IDSMC"; done
python scripts/modo_c_pocs.py validate --out "$POCS" --workspaces "$WS" >> "$LOG" 2>&1 || { say "[!] la validacion de las pruebas fallo"; exit 4; }

say "6/7 Modo C v3 con Fable, $(wc -l < "$IDSMC") casos"
loop() { python scripts/modo_c_loop_v3.py --ids-file "$1" --pocs "$POCS" --from-runs "$RUNS" --from-agent c0fable --runs "$MC" \
  --agent cfable3_nuevos --model "$FABLE" --models-file models_v53.json --workspaces "$WS" --session "$SES" --baseline "$RUNS/_baseline"; }
while :; do
  : > runs/nuevos_modoC_fallos.txt
  for v in $(cat "$IDSMC"); do   # un proceso por caso: si uno se cae, los demas siguen
    grep -qs finished_at_utc "$MC/cfable3_nuevos/$v/record.json" && continue
    echo "$v" > runs/nuevos_un_caso.txt
    paso "Modo C en $v" loop runs/nuevos_un_caso.txt || echo "$v" >> runs/nuevos_modoC_fallos.txt
  done
  repetir modoC && break
  otra_vuelta "Modo C"
done
grep -vxFf runs/nuevos_modoC_fallos.txt "$IDSMC" > runs/nuevos_un_caso.txt
loop runs/nuevos_un_caso.txt >> "$LOG" 2>&1 || say "[!] el resumen del Modo C fallo"
[ -s runs/nuevos_modoC_fallos.txt ] && say "[!] Modo C: el script se cayo en $(tr '\n' ' ' < runs/nuevos_modoC_fallos.txt)"

say "7/7 agente Claude Code con Fable, $(wc -l < "$IDS") casos"
while :; do
  paso "Agente" python scripts/agente_cc.py gen --ids-file "$IDS" --adv-dir "$ADV" --runs "$AG" --agent ccfable --workspaces "$WS" --session "$SES" || exit 4
  repetir agente && break
  otra_vuelta "Agente"
done
[ -d "$AG/_baseline" ] || cp -r "$RUNS/_baseline" "$AG/_baseline"
python scripts/agente_cc.py eval --runs "$AG" --agent ccfable --workspaces "$WS" --session "$SES" >> "$LOG" 2>&1 || { say "[!] la evaluacion del agente fallo"; exit 4; }
python scripts/agente_cc.py resumen --runs "$AG" --agent ccfable >> "$LOG" 2>&1

say "elegidos $(wc -l < "$IDS"): C0 $(n $RUNS/c0fable llm_response.json), pruebas de ataque $(n $POCS validation.json), Modo C $(nmc), agente $(n $AG/ccfable agent.json)"
cp "$LOG" runs/nuevos_registro.txt
tar czf ~/nuevos.tgz runs/nuevos_*.txt runs/ids_ok_nuevos.txt runs/validos_lote?.txt "$RUNS" "$POCS" "$MC" "$AG" runs/reeval 2>> "$LOG" || { say "[!] no pude empaquetar"; exit 4; }
say "FIN DE LOS CASOS NUEVOS: listo ~/nuevos.tgz ($(sha256sum ~/nuevos.tgz | cut -c1-16)...)"
