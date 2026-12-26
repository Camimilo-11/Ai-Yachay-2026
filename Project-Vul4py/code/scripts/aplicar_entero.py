#!/usr/bin/env python3
"""aplicar_entero.py -- comprueba que el arnes aplico un parche ENTERO (prereg/decisiones_parches_a_medias.txt).

eval_harness._apply, igual que run_eval.py de Vul4Py, prueba `git apply`, luego `patch -f`, y se queda con el codigo de salida. Si el modelo
conto mal las lineas de un bloque, los dos pueden dejar fuera parte del parche y salir con 0. revisar() repite esa receta en el entorno real y
compara lo que queda con el mismo parche puesto por patch_fix.normalize, que ubica cada bloque por su contenido y no usa las cuentas.

  confirmar   para cada parche de la lista: aplica? entero? Los que quedaron a medias pasan a <out>/src/<k>/<caso>/, con un eval.json que dice
              apply_ok = false, para que reeval_normalizado.py (v11, sin cambios) les repare el formato y los pase por el juez oficial
  juez        arma la entrada del juez independiente con los parches ya reparados de la v23

uso (desde ~/vul4py): ver scripts/run_medias.sh. En una corrida nueva: si revisar(...)["entero"] es False, el parche cuenta como que no aplica."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import patch_fix  # noqa: E402

RAIZ = HERE.parent


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def estado(vuln: Path) -> Dict[str, Optional[str]]:
    """Los archivos que git ve cambiados, nuevos o borrados, con el sha256 de su contenido."""
    import postinstall
    fuera = [f":(exclude,top){x}" for x in sorted(postinstall.EXCLUDE_TOP - {".git"})]      # el entorno virtual tiene miles de archivos y ningun parche lo toca
    q = subprocess.run(["git", "-C", str(vuln), "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", "--", ".", *fuera], capture_output=True, check=True)
    out = {}
    for x in q.stdout.decode("utf-8", "surrogateescape").split("\0"):
        if x and not x.endswith((".rej", ".orig")):
            p = vuln / x[3:]
            out[x[3:]] = sha(p.read_bytes()) if p.is_file() else None
    return out


def revisar(vuln: Path, parche: Path) -> Dict[str, Any]:
    """{aplica, entero, difiere, ubicado}. Deja vulnerable/ como estaba."""
    import eval_harness as EH
    import postinstall
    r: Dict[str, Any] = {"aplica": False, "entero": None, "difiere": [], "ubicado": []}
    try:
        postinstall.restore(vuln)
        base = estado(vuln)
        r["aplica"] = EH._apply(vuln, parche)
        if not r["aplica"]:
            return r
        a = estado(vuln)
        postinstall.restore(vuln)
        fijo, rep = patch_fix.normalize(vuln, parche.read_text(encoding="utf-8", errors="surrogateescape"))
        r["ubicado"] = [h for f in rep.get("files", []) for h in f.get("hunks", [])]
        if fijo is None:
            return r
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "fijo.diff"
            p.write_text(fijo, encoding="utf-8", errors="surrogateescape", newline="")
            if not EH._apply(vuln, p):
                return r
        b = estado(vuln)
        r["difiere"] = sorted(f for f in set(a) | set(b) if a.get(f, "sin cambios") != b.get(f, "sin cambios"))
        r["entero"], r["sin_cambios"] = not r["difiere"], a == base
        return r
    finally:
        postinstall.restore(vuln)


def confirmar(a) -> int:
    out, mal = {}, 0
    for p in json.loads(a.lista.read_text(encoding="utf-8")):
        f = a.lista.parent / "parches" / f"{p['k']}_{p['caso']}.diff" if "instancia" not in p else RAIZ / p["instancia"]
        if not f.exists() or sha(f.read_bytes()) != p["sha256"]:
            print(f"[!] {p['k']} {p['caso']}: falta el parche o cambio: {f}")
            mal += 1
            continue
        try:
            r = revisar(a.workspaces / p["caso"] / "vulnerable", f)
        except Exception as e:  # noqa: BLE001
            print(f"[!] {p['k']} {p['caso']}: {e!r}")
            mal += 1
            continue
        out[p["k"]] = {**p, **r}
        if r["aplica"] and r["entero"] is False:
            d = a.out / "src" / p["k"] / p["caso"]
            d.mkdir(parents=True, exist_ok=True)
            (d / "patch.diff").write_bytes(f.read_bytes())
            (d / "eval.json").write_text(json.dumps({"apply_ok": False, "notes": "el arnes lo aplico a medias (aplicar_entero.py)"}))
        print(f"[medias] {p['k']} {p['caso']}: " + ("no aplica" if not r["aplica"] else "entero" if r["entero"] else "a medias" if r["entero"] is False else "no se pudo comparar"), flush=True)
    if mal:
        return 1
    (a.out / "confirmacion.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"[medias] a medias: {sum(x['entero'] is False for x in out.values())} de {len(out)}")
    return 0


def juez(a) -> int:
    conf, d, L = json.loads((a.out / "confirmacion.json").read_text(encoding="utf-8")), a.out / "juez" / "entrada", []
    (d / "parches").mkdir(parents=True, exist_ok=True)
    for k, p in conf.items():
        f = a.out / "reeval" / f"src_{k}" / p["caso"] / "patch_normalized.diff"
        if p["v23"] and f.exists():
            b = f.read_bytes()
            (d / "parches" / f"{k}.diff").write_bytes(b)
            L.append({"caso": p["caso"], "sha256": sha(b), "archivo": f"parches/{k}.diff", "k": k})
    (d / "parches95.json").write_text(json.dumps({"parches": L}, indent=1) + "\n", encoding="utf-8")
    print(f"[medias] para el juez independiente: {len(L)} parches reparados")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("confirmar", "juez"))
    ap.add_argument("--lista", type=Path)
    ap.add_argument("--workspaces", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out = a.out.resolve()
    if a.cmd == "confirmar":
        a.lista, a.workspaces = a.lista.resolve(), a.workspaces.resolve()
    sys.exit(confirmar(a) if a.cmd == "confirmar" else juez(a))
