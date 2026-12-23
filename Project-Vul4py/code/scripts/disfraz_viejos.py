#!/usr/bin/env python3
"""disfraz_viejos.py -- el arreglo oficial con otra forma en los casos viejos de Vul4Py (prereg/decisiones_juez.txt, adenda 1).

Es scripts/disfraz.py sin cambios, con una regla mas: un nombre que el arreglo importa de fuera del proyecto no se renombra. Sin ella,
"from pydantic import JsonValue" (CVE-2024-4941) y "from _string import formatter_field_name_split" (CVE-2025-24359) pedirian un nombre que
no existe y el arreglo se romperia. En los 24 casos nuevos la regla no quita ningun nombre. No usa modelos.

uso (desde ~/vul4py):  python scripts/disfraz_viejos.py medir --workspaces workspaces --ids-file scripts/disfraz95_ids.txt --out runs/disfraz95/disfraz
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import Any, Dict, List, Set

sys.path.insert(0, str(Path(__file__).resolve().parent))
import disfraz as D  # noqa: E402

_analizar = D.analizar


def importados_de_fuera(fixed: Path, archivos: List[str]) -> Set[str]:
    """Nombres que estos archivos importan de un paquete que no esta en el repositorio."""
    del_proyecto = {x for p in D.rastreados(fixed) if p.suffix == ".py" for x in (*p.relative_to(fixed).parts[:-1], p.stem)}
    out: Set[str] = set()
    for r in archivos:
        for n in ast.walk(ast.parse(D.leer(fixed / r))):
            if isinstance(n, ast.ImportFrom) and not n.level and (n.module or "").split(".")[0] not in del_proyecto:
                out |= {x for a in n.names for x in (a.name, a.asname) if x}
            elif isinstance(n, ast.Import):
                out |= {x for a in n.names if a.name.split(".")[0] not in del_proyecto for x in (*a.name.split("."), a.asname) if x}
    return out


def analizar(case: Path) -> Dict[str, Any]:
    i = _analizar(case)
    fuera = importados_de_fuera(case / "fixed", i["archivos_py"])
    i["nombres_importados"] = [n for n in i["nombres"] if n in fuera]
    i["nombres"] = [n for n in i["nombres"] if n not in fuera]
    return i


D.analizar = analizar

if __name__ == "__main__":
    sys.exit(D.main())
