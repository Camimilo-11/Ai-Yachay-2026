#!/usr/bin/env bash
# Casos nuevos (prereg/decisiones_casos_nuevos.txt + adenda 4): el pipeline fijado (C0 de Fable, pruebas generadas por Opus,
# Modo C v3 con Fable) y la linea base del agente (Claude Code con Fable), en los mismos casos. Sin cambios en los scripts.
# uso (WSL, en ~/vul4py, con la construccion terminada):  nohup bash scripts/run_nuevos.sh runs/preflight_nuevos3/nuevos30_ids.txt > /dev/null 2>&1 &
# Se puede relanzar: cada paso salta lo ya hecho. Codigo 3 = limite del plan de Claude: relanzar cuando se renueve.
set -u
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
IDS="${1:?falta el archivo de ids}"
WS=workspaces_nuevos3; RUNS=runs/nuevos; ADV=runs/adv_nuevos; POCS=runs/pocs_nuevos; SES=nuevos
FABLE=claudecode:claude-fable-5-2; LOG=runs/nuevos.log
mkdir -p "$RUNS" runs/servicio
say() { echo "[nuevos $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
sha() { [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$2" ] || { say "[!] $1 cambio"; exit 1; }; }
sha scripts/modo_c_loop.py c65dcc9dc05c3454d5df418038948ba4a8b0a5dc5677a174f228190b1420513b
sha scripts/modo_c_loop_v3.py 979015df947cd8b3604f60ba400dc2ece870e9786f630a891d24500ae7e86175
sha scripts/modo_c_pocs.py 001078e878929101f834ac5a714152e5228384927698db065ee13fb1c4d2515b
sha scripts/patch_fix.py 607e9f64ba8afab2502c0795e6357bc5b442c02823e94e2fe13b8f64c8c805ac
sha scripts/modo_b.py e2fedff3ddce6bb67c3d3ab562236b2647bbf6061ad36c27f35a79bf6035c6bd
sha scripts/agente_cc.py 681afcbe27992e9c6e7aede5a09ac82448ff549ade9e8598f13d454961ab038a
sha models_v53.json d67be263181ff54616388a2a2a7a80bcfd1f6a809ccbfac3687f2999b3b60d39
sha models.json 8a4e49ff8ade33572fecc2f579b0ce62231094276efe9ac30690446aa5a170b2
[ "$(wc -l < "$IDS")" -ge 1 ] && [ -d "$ADV" ] || { say "[!] faltan ids o advisories"; exit 1; }
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
python scripts/multiagent.py --models-file models_v53.json --ping "$FABLE" 2>&1 | tee -a "$LOG" | grep -q "^claudecode:.* 200 " || { say "[!] Fable no responde (sesion o limite)"; exit 3; }

say "1/5 C0 de Fable con la pista de cobertura"
flock runs/servicio/.lock python scripts/multiagent.py --preset c0 --ids-file "$IDS" --runs "$RUNS" --agent c0fable \
  --repairers "$FABLE" --session "$SES" --models-file models_v53.json --claudecode-limit-wait 600 --coverage-check 1 \
  --workspaces "$WS" >> "$LOG" 2>&1 || { say "C0 rc=$? (3 = limite: relanzar)"; exit 3; }

say "2/5 pruebas generadas desde el advisory (Opus, models.json, como en el Modo C original)"
python scripts/modo_c_pocs.py gen --ids-file "$IDS" --adv-dir "$ADV" --out "$POCS" --models-file models.json \
  --workspaces "$WS" >> "$LOG" 2>&1 || { say "gen rc=$? (3 = limite: relanzar)"; exit 3; }
flock runs/servicio/.lock python scripts/modo_c_pocs.py validate --out "$POCS" --workspaces "$WS" >> "$LOG" 2>&1

say "3/5 Modo C v3 con Fable"
flock runs/servicio/.lock python scripts/modo_c_loop_v3.py --ids-file "$IDS" --pocs "$POCS" --from-runs "$RUNS" --from-agent c0fable \
  --runs runs/nuevos_modoC3 --agent cfable3_nuevos --model "$FABLE" --models-file models_v53.json \
  --workspaces "$WS" --session "$SES" --baseline "$RUNS/_baseline" >> "$LOG" 2>&1
RC=$?; [ "$RC" -eq 0 ] || { say "Modo C rc=$RC (3 = limite: relanzar)"; exit 3; }

say "4/5 agente Claude Code con Fable"
python scripts/agente_cc.py gen --ids-file "$IDS" --adv-dir "$ADV" --runs runs/agente_nuevos --agent ccfable \
  --workspaces "$WS" --session "$SES" >> "$LOG" 2>&1 || { say "agente rc=$? (3 = limite: relanzar)"; exit 3; }
flock runs/servicio/.lock python scripts/agente_cc.py eval --runs runs/agente_nuevos --agent ccfable --workspaces "$WS" --session "$SES" >> "$LOG" 2>&1
python scripts/agente_cc.py resumen --runs runs/agente_nuevos --agent ccfable >> "$LOG" 2>&1

say "5/5 empaquetado"
tar czf ~/nuevos.tgz "$IDS" "$RUNS" "$POCS" runs/nuevos_modoC3 runs/agente_nuevos "$LOG" --exclude='*/.venv' 2>/dev/null
say "fin: ~/nuevos.tgz"
