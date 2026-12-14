#!/usr/bin/env bash
# Atacante independiente (Opus) contra los parches que el Modo C con Fable afirmo (prereg/decisiones_atacante.txt).
# Fase gen sin candado (solo llamadas a Opus); fase validate con el candado. Gasta el limite general, no el de Fable.
# uso (en la instancia):  nohup bash ~/vul4py/scripts/run_atacante.sh > /dev/null 2>&1 &
# avance:  tail -f ~/vul4py/runs/atacante.log
cd ~/vul4py || exit 1
PY=.venv/bin/python
LOG=runs/atacante.log
OUT=runs/atacante
IDS=runs/preflight/atacante_ids.txt
mkdir -p "$OUT" runs/servicio
say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
[ "$(sha256sum scripts/atacante.py | cut -d' ' -f1)" = "773db036bc4ea8107d4021efdc98ed978f410032bd2b2b273c66296772ab569d" ] || { say "scripts/atacante.py cambio, me detengo"; exit 1; }
[ "$(grep -c . "$IDS" 2>/dev/null)" = 58 ] || { say "falta $IDS (58 casos)"; exit 1; }
ADV=""
for d in runs/modoC_adv65 runs/adv65 runs/adv modoC_adv65; do [ -d "$d" ] && ADV=$d && break; done
[ -n "$ADV" ] || { say "no encuentro los advisories (runs/modoC_adv65)"; exit 1; }
for f in runs/modoC3/cfable3_65 runs/v53/c0fable runs/modoC_pocs65 models_v52.json; do [ -e "$f" ] || { say "falta $f"; exit 1; }; done
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2
say "gen: atacante Opus, 58 casos, advisories en $ADV"
$PY scripts/atacante.py gen --ids-file "$IDS" --adv-dir "$ADV" --out "$OUT" --models-file models_v52.json >> "$LOG" 2>&1
RC=$?; say "gen termino con codigo $RC (0 = ok; 2 = algun caso con error: relanza, lo hecho se conserva)"
[ "$RC" = 0 ] || exit $RC
say "validate: esperando el candado"
flock runs/servicio/.lock $PY scripts/atacante.py validate --out "$OUT" >> "$LOG" 2>&1
say "validate termino con codigo $?"
tar czf ~/atacante.tgz "$OUT" "$LOG"
sha256sum ~/atacante.tgz | tee -a "$LOG"; say "listo ~/atacante.tgz"
