#!/usr/bin/env bash
# Une los dos lotes de casos nuevos en esta PC y deja todo listo para run_nuevos_v2.sh (prereg/decisiones_casos_nuevos.txt, adenda 6).
# No llama a ningun modelo. Se puede repetir: salta lo que ya esta hecho.
# uso (WSL):  bash ~/vul4py/scripts/preparar_nuevos.sh <lote1.tgz> <ruta de Project-Vul4py>
set -euo pipefail
TGZ="${1:?falta la ruta de lote1.tgz}"; REPO="${2:?falta la ruta de Project-Vul4py}"
cd ~/vul4py; source .venv/bin/activate
A=workspaces_nuevos3; B=workspaces_nuevos3b; PA=runs/preflight_nuevos3; PB=runs/preflight_nuevos3b; V16="$REPO/experiments/v16_casos_nuevos"
mal() { echo; echo "[!] $*"; echo "No se lanzo nada. Pasame este mensaje."; exit 1; }
limpio() { tr -d '\r' < "$1" | sed '/^[[:space:]]*$/d'; }
saca() {  # al leer el archivo entero, gzip tambien comprueba que la copia no este danada
  tar xzf "$TGZ" -C ~/vul4py "$@" 2> runs/tar_lote1.txt && return 0
  grep -qiE "unexpected e|crc error|not in gzip|invalid compressed" runs/tar_lote1.txt && mal "la copia de lote1.tgz esta danada: copiala otra vez desde la laptop"
  mal "no pude descomprimir el lote 1: $(head -3 runs/tar_lote1.txt)"
}

echo "1/6 comprobaciones"
if pgrep -f "build_environment|scan_wrapper|preflight.py" > /dev/null; then mal "la construccion del lote 2 sigue corriendo"; fi
[ -f "$PB/environment.txt" ] || mal "el lote 2 no termino: falta $PB/environment.txt"
[ -f "$TGZ" ] || mal "no encuentro $TGZ"
[ -f "$V16/sorteo_orden.csv" ] && [ -f "$REPO/code/scripts/run_nuevos_v2.sh" ] || mal "faltan archivos en $REPO: haz Pull en GitHub Desktop"

echo "2/6 casos validos del lote 1 (lee el archivo completo dos veces: unos 15 minutos)"
if [ ! -f "$A/.lote1_listo" ]; then
  if [ -e "$A" ] && [ ! -f "$A/.lote1_en_curso" ]; then mal "ya existe ~/vul4py/$A y no lo creo este script"; fi
  LIBRE=$(df -BG --output=avail /mnt/c 2> /dev/null | tail -1 | tr -dc 0-9 || true)
  [ -z "$LIBRE" ] || [ "$LIBRE" -ge 25 ] || mal "quedan $LIBRE GB libres en C: y hacen falta 25"
  PRIMERO=$({ tar tzf "$TGZ" 2> /dev/null || true; } | head -1)
  case "$PRIMERO" in ./*) P=./ ;; *) P= ;; esac
  mkdir -p "$A"; touch "$A/.lote1_en_curso"
  saca "$P$A/.vul4py_tools" "$P$PA"
  [ -s "$PA/oracle_valid.txt" ] || mal "el archivo del lote 1 no trae la lista de casos validos"
  saca $(limpio "$PA/oracle_valid.txt" | sed "s#^#$P$A/#")
  touch "$A/.lote1_listo"
fi
limpio "$PA/oracle_valid.txt" > runs/validos_lote1.txt; limpio "$PB/oracle_valid.txt" > runs/validos_lote2.txt
N1=$(wc -l < runs/validos_lote1.txt); N2=$(wc -l < runs/validos_lote2.txt)
[ "$N1" -ge 1 ] && [ "$N2" -ge 1 ] || mal "una de las listas de validos esta vacia ($N1 y $N2)"

echo "3/6 enlaces a los casos validos del lote 2"
while read -r v; do
  [ -d "$B/$v/vulnerable" ] || mal "falta $B/$v"
  if [ -L "$A/$v" ]; then continue; elif [ -e "$A/$v" ]; then mal "$v esta en los dos lotes"; fi
  ln -s ~/vul4py/"$B/$v" "$A/$v"
done < runs/validos_lote2.txt
sort -u runs/validos_lote1.txt runs/validos_lote2.txt > runs/ids_ok_nuevos.txt

echo "4/6 entornos"
MALOS=
while read -r v; do
  E=$("$A/$v/vulnerable/.venv/bin/python" -c "import pytest" 2>&1 < /dev/null) || { echo "   $v no arranca: $(tail -1 <<< "$E")"; MALOS="$MALOS $v"; }
  [ -f "$A/$v/meta.json" ] && [ -d "$A/$v/fixed" ] || { echo "   $v esta incompleto"; MALOS="$MALOS $v"; }
done < runs/ids_ok_nuevos.txt
[ -z "$MALOS" ] || mal "hay casos que no se pueden usar en esta PC:$MALOS"

echo "5/6 archivos del pipeline"
mkdir -p runs/adv_nuevos runs/servicio
for f in "$V16"/adv_nuevos/*.json; do tr -d '\r' < "$f" > "runs/adv_nuevos/$(basename "$f")"; done
while read -r v; do [ -s "runs/adv_nuevos/$v.json" ] || mal "falta el advisory de $v"; done < runs/ids_ok_nuevos.txt
tr -d '\r' < "$REPO/experiments/v13_fable/completo/models_v53.json" > models_v53.json
tr -d '\r' < "$REPO/code/models.json" > models.json
tr -d '\r' < "$V16/sorteo_orden.csv" > runs/sorteo_orden.csv
for f in "$REPO"/code/scripts/*.py "$REPO"/code/scripts/*.sh; do   # los del repo; vul4py.py y los demas del benchmark no se tocan
  s=$(basename "$f"); [ "$s" = preparar_nuevos.sh ] || tr -d '\r' < "$f" > "scripts/$s"
done

echo "6/6 registro de los dos lotes en el repo (para el commit)"
registro() {  # registro <carpeta> <preflight> <csv del lote>
  local d="$V16/$1" v; mkdir -p "$d/overrides"
  cp "$2"/{oracle_valid.txt,oracle_report.tsv,oracle_repaired.txt,environment.txt} "$2"/scan_report*.tsv "$d/"
  for v in $(tr -d '\r' < "$REPO/code/dataset/$3" | tail -n +2 | cut -d, -f1); do
    if [ -f "$2/meta_overrides_used/$v.json" ]; then cp "$2/meta_overrides_used/$v.json" "$d/overrides/"; fi
  done
}
registro lote1 "$PA" nuevos_lote1.csv; registro lote2 "$PB" nuevos_lote2.csv

echo; echo "LISTO: $(wc -l < runs/ids_ok_nuevos.txt) casos validos ($N1 del lote 1 y $N2 del lote 2)."
echo "Para lanzar:  cd ~/vul4py && nohup bash scripts/run_nuevos_v2.sh > /dev/null 2>&1 &"
echo "Para ver como va:  bash ~/vul4py/scripts/run_nuevos_v2.sh avance"
