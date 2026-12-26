"""El analisis de la adenda 1 sin los casos cuyas pruebas escribio el modelo de respaldo (prereg/decisiones_juez_viejos.txt, adenda 2).
Mismas reglas y mismas cuentas que analisis_control_simple.py, que no cambia: solo se quitan esos casos de los medibles.
uso:  python analisis_sin_respaldo.py [--tgz juez95.tgz] [--sin-guardar]"""
import json, re, sys, tarfile
from pathlib import Path
import analisis_control_simple as A


def respaldo():
    """Casos en que Claude Code informa que respondio tambien otro modelo, de los registros de la fase de pruebas."""
    with tarfile.open(A.H/"juez95_pruebas.tgz") as t:
        J = {q[1]: json.load(t.extractfile(m)) for m in t if (q := re.search(r"casos/([^/]+)/juez\.json$", m.name))}
    return sorted(v for v, j in J.items() if j["respondio"] != ["claude-opus-5-6"])


if __name__ == "__main__":
    TGZ = Path(sys.argv[sys.argv.index("--tgz")+1]) if "--tgz" in sys.argv else A.H/"juez95.tgz"
    R = A.reglas(json.loads((A.H/"parches95.json").read_text(encoding="utf-8"))["sistemas"], A.ronda0()); A.comprobar(R)
    medibles, MED, CONG = A.leer(TGZ); fuera = respaldo(); t, _ = A.informe(R, medibles-set(fuera), MED, sorted((set(CONG)-medibles) | set(fuera)))
    t = t.replace("# El control simple con el juez independiente: resultados\n", f"# Lo mismo sin los {len(fuera)} casos cuyas pruebas escribio el modelo de respaldo (adenda 2)\n", 1); print(t)
    if "--sin-guardar" not in sys.argv: (A.H/"resultados_sin_respaldo.md").write_text(t, encoding="utf-8", newline="\n")
