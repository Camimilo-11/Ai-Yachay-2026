#!/usr/bin/env bash
# Atacante con DeepSeek (prereg/decisiones_atacante.txt, Adenda 1). La clave se carga antes con: read -rs DEEPSEEK_API_KEY && export DEEPSEEK_API_KEY
set -u
cd ~/vul4py
[ -n "${DEEPSEEK_API_KEY:-}" ] || { echo "Falta DEEPSEEK_API_KEY"; exit 1; }
OUT=runs/atacante_ds; LOG=runs/atacante_ds.log
echo "[run] inicio $(date -u +%FT%TZ)" >> "$LOG"
.venv/bin/python scripts/atacante.py gen --ids-file runs/preflight/atacante_ids.txt --adv-dir runs/modoC_adv65 \
  --out "$OUT" --model deepseek:deepseek-v4-pro --models-file models.json --concurrency 3 >> "$LOG" 2>&1
rc=$?
echo "[run] gen rc=$rc $(date -u +%FT%TZ)" >> "$LOG"
if [ "$rc" -ne 0 ]; then echo "[run] gen incompleto: recarga saldo y vuelve a lanzar (los casos hechos se conservan)" >> "$LOG"; exit "$rc"; fi
flock runs/servicio/.lock .venv/bin/python scripts/atacante.py validate --out "$OUT" >> "$LOG" 2>&1
echo "[run] validate rc=$? $(date -u +%FT%TZ)" >> "$LOG"
tar czf ~/atacante_ds.tgz "$OUT" "$LOG"
echo "[run] fin: ~/atacante_ds.tgz $(date -u +%FT%TZ)" >> "$LOG"
