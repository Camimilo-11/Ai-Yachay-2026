"""Elige la muestra de casos nuevos (prereg/decisiones_casos_nuevos.txt): los primeros 30, en el orden del sorteo,
de los casos que pasaron el control del oraculo. Entrada: archivo con los ids que pasaron (uno por linea).
uso: python seleccion_30.py <ids_ok.txt> <salida_nuevos30_ids.txt>"""
import csv, sys
from pathlib import Path
H = Path(__file__).resolve().parent
ok = {x.strip() for x in Path(sys.argv[1]).read_text().splitlines() if x.strip()}
orden = [r["vuln_id"] for r in csv.DictReader(open(H / "sorteo_orden.csv"))]
sel = [v for v in orden if v in ok][:30]
Path(sys.argv[2]).write_text("\n".join(sel) + "\n")
print(f"{len(ok)} casos validos; elegidos {len(sel)} (orden del sorteo hasta {orden.index(sel[-1]) + 1 if sel else '-'})")
if len(sel) < 30:
    print("[!] menos de 30: segun el prereg hay que construir los siguientes casos del sorteo (orden 80 en adelante)")
