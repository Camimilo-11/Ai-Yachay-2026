#!/usr/bin/env bash
# Adenda 1 de la v28 (prereg/decisiones_entorno.txt). No llama a ningun modelo. En la PC de la corrida, 6 de los 12 casos no quedaron limpios en el primer escaneo por
# pruebas que alli fallan tambien en la version corregida: no hay Node.js, ripgrep ni sqlite3, si hay tarjeta grafica, y algunas dependen del reloj. Ese escaneo corre
# las pruebas una sola vez y borra el entorno de un caso por una sola que falle. Este guion:
#   1. copia las recetas corregidas (experiments/v28_entorno/overrides) y las aplica
#   2. reinstala desde cero los casos que no quedaron limpios; a los demas no los toca
#   3. corre el control, que es quien decide segun las reglas, y se detiene si pasan menos de 10
#   4. sigue con run_entorno.sh preparar, sin cambios
# uso (WSL):  cd ~/vul4py && (nohup bash scripts/entorno_adenda1.sh > /dev/null 2>&1 < /dev/null &)        como va:  bash ~/vul4py/scripts/run_entorno.sh avance
# Codigos: 0 lo de run_entorno.sh; 1 la revision previa fallo; 4 un paso fallo o pasan menos de 10
set -uo pipefail
cd ~/vul4py || exit 1
source .venv/bin/activate || exit 1
WS="${WS:-workspaces_entorno}"; CTL=runs/ent_control; LOG=runs/ent.log; CSV=dataset/entorno.csv; QUIERO="${QUIERO:-10}"
for r in "${REPO:-}" /mnt/c/Users/*/Documents/GitHub/Ai-Yachay-2026/Project-Vul4py; do [ -n "$r" ] && [ -d "$r/experiments" ] && REPO="$r" && break; done
DEST="${REPO:-/no}/experiments/v28_entorno"
mkdir -p runs/servicio
say() { echo "[ent $(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }
lineas() { grep -c . "$1" 2> /dev/null || true; }
exec 9>> runs/servicio/.lock
flock -n 9 || { echo "hay una corrida activa: parala primero"; exit 1; }
if pgrep -f "scan_wrapper|preflight.py|multiagent|juez.py|niveles.py" > /dev/null; then say "[!] hay otra corrida activa"; exit 1; fi
en_github() { git -c safe.directory='*' -C "$REPO" show "origin/main:./$1" 2> /dev/null | tr -d '\r' | sha256sum; }
grep -q "^# Adenda 1," "$REPO/prereg/decisiones_entorno.txt" 2> /dev/null || { say "[!] falta la adenda 1 en las reglas: haz Pull en GitHub Desktop"; exit 1; }
[ "$(en_github prereg/decisiones_entorno.txt)" = "$(tr -d '\r' < "$REPO/prereg/decisiones_entorno.txt" | sha256sum)" ] || { say "[!] las reglas no estan en GitHub, o la copia de esta PC es otra: haz commit y push, y despues Pull aqui"; exit 1; }
[ ! -e runs/ent_juez ] && [ ! -e runs/ent_pocs ] || { say "[!] la corrida anterior ya habia llegado a las pruebas del juez: no sigo, pega esto en el chat"; exit 1; }
[ -s "$CSV" ] && [ -f "$WS/pip_constraints.txt" ] || { say "[!] falta $CSV o $WS: lanza primero run_entorno.sh preparar"; exit 1; }
[ -x "$HOME/vul4py/herramientas/micromamba" ] && export VUL4PY_MAMBA_EXE="${VUL4PY_MAMBA_EXE:-$HOME/vul4py/herramientas/micromamba}"
export PIP_CONSTRAINT="$PWD/$WS/pip_constraints.txt"
export VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2 DISABLE_AUTOUPDATER=1 UV_NO_CACHE=1 PIP_NO_CACHE_DIR=1 VUL4PY_TEST_TIMEOUT="${VUL4PY_TEST_TIMEOUT:-1800}"

say "adenda 1: recetas corregidas; reinstalo solo los casos que no quedaron limpios (sin modelos)"
for f in "$DEST"/overrides/*.json; do tr -d '\r' < "$f" > "dataset/meta_overrides/$(basename "$f")"; done
python scripts/apply_overrides.py --workspaces "$WS" >> "$LOG" 2>&1 || { say "[!] no pude aplicar las recetas"; exit 4; }
python - "$WS" "$CSV" <<'PY' 2>&1 | tee -a "$LOG"
import csv, shutil, sys, time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, "scripts")
import scan_wrapper  # noqa: F401  (guarda el estado del proyecto despues de instalar, igual que en el escaneo)
import vul4py as V
ws = Path(sys.argv[1]).resolve(); tools = V.get_tools_root(ws)
def limpio(c):
    fv, ff, ev, ef = (V._parse_junit(c / "logs" / f"{k}.junit.xml") for k in ("functional_vulnerable", "functional_fixed", "exploit_vulnerable", "exploit_fixed"))
    pasa = lambda r: bool(r) and r["passed"] > 0 and not r["failed"] + r["errored"]
    return (c / "vulnerable/.venv/bin/python").exists() and pasa(fv) and pasa(ff) and pasa(ef) and bool(ev) and ev["failed"] + ev["errored"] > 0
filas = []
for r in csv.DictReader(open(sys.argv[2])):
    v = r["vuln_id"]; c = ws / v; que = "limpio en el escaneo"
    if not (c / "meta.json").exists():
        que = "sin clonar"
    elif not limpio(c):
        t = time.time()
        for s in ("vulnerable", "fixed"):
            shutil.rmtree(c / s / ".venv", ignore_errors=True)
        try:
            V._restore_target(c / "vulnerable"); V.create_and_install(tools, c / "vulnerable", V.load_meta(c), c / "logs")
            que = f"reinstalado en {time.time() - t:.0f} s"
        except Exception as e:  # noqa: BLE001
            shutil.rmtree(c / "vulnerable" / ".venv", ignore_errors=True); que = "NO SE INSTALO: " + " ".join(str(e).split())[:200]
    filas.append((v, que)); print(f"[ent {datetime.now(timezone.utc):%FT%TZ}] {v}: {que}", flush=True)
(ws / "adenda1.tsv").write_text("caso\tresultado\n" + "".join(f"{a}\t{b}\n" for a, b in filas))
PY
[ "${PIPESTATUS[0]}" = 0 ] || { say "[!] fallo la reinstalacion"; exit 4; }
[ -f "$WS/scan_report.tsv" ] || cp "$WS/adenda1.tsv" "$WS/scan_report.tsv"
touch "$WS/.construido"
unset PIP_CONSTRAINT

# el control, igual que en run_entorno.sh: el que falla se comprueba una segunda vez, y esa cuenta
for x in "$CTL" runs/ent_ids_nuevos.txt; do [ -e "$x" ] && mv "$x" "${x}_antes_adenda1_$(date +%s)"; done
mkdir -p "$CTL"
for v in $(tail -n +2 "$CSV" | cut -d, -f1); do [ -x "$WS/$v/vulnerable/.venv/bin/python" ] && echo "$v"; done > runs/ent_construidos.txt
say "3/6 control del oraculo, $(lineas runs/ent_construidos.txt) casos construidos (sin modelos)"
c() { python scripts/preflight.py --workspaces "$WS" --runs "$CTL" --ids-file runs/ent_construidos.txt --jobs 1 --report-only --session ent-control >> "$LOG" 2>&1; }
c || { say "[!] el control fallo"; exit 4; }
for v in $(cat runs/ent_construidos.txt); do
  if ! grep -qx "$v" "$CTL/oracle_valid.txt" && [ ! -f "$CTL/_baseline/$v/env_check_1.json" ] && [ -f "$CTL/_baseline/$v/env_check.json" ]; then
    say "$v no paso el control; lo repito una vez"; mv "$CTL/_baseline/$v/env_check.json" "$CTL/_baseline/$v/env_check_1.json"
  fi
done
c || { say "[!] el control fallo"; exit 4; }
touch "$CTL/.control_listo"
N=$(lineas "$CTL/oracle_valid.txt")
if [ "$N" -lt "$QUIERO" ]; then
  say "[!] pasan el control $N y hacen falta $QUIERO: me detengo sin llamar a ningun modelo. No pasan:$(grep -vxFf "$CTL/oracle_valid.txt" runs/ent_construidos.txt | tr '\n' ' ' | sed 's/^/ /')"
  exit 4
fi
say "pasan el control $N; sigo con run_entorno.sh preparar"
exec bash scripts/run_entorno.sh preparar
