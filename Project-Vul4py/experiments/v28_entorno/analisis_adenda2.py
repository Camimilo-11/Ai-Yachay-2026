#!/usr/bin/env python3
"""analisis_adenda2.py -- complemento de analisis_entorno.py (prereg/decisiones_entorno_adenda2.txt). No cambia ninguna cuenta del plan; solo lee registros.

Las reglas piden repetir la cuenta sin los casos en que contesto otro modelo. El registro de esas llamadas no guardo el caso cuando la hizo un script que
atiende varios a la vez (caso: null). Aqui se busca de cual era: por el numero de sesion de Claude Code, o por el archivo que esa llamada escribio al terminar.
Despues se repite la cuenta sin esos casos, solo en los niveles que usan lo que escribio el otro modelo. De paso comprueba que los parches congelados de Fable
solo son los mismos despues del cambio de permisos.

uso:  python analisis_adenda2.py            lee entorno.tgz y preparar.tgz de esta carpeta y escribe resultados_adenda2.md
      python analisis_adenda2.py --probar   lo comprueba con datos inventados cuyas cuentas se conocen"""
from __future__ import annotations

import hashlib
import json
import sys
import tarfile
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

sys.dont_write_bytecode = True
import analisis_entorno as A

AQUI = Path(__file__).resolve().parent
MARGEN = 3          # segundos entre la respuesta y el archivo que se escribe con ella
TODOS = ("n1", "n2", "n3", "n3ref", "n4")


def hora(x: str) -> datetime:
    return datetime.fromisoformat(x.replace("Z", "+00:00"))


def de_quien(R: Path, x: Dict[str, Any]) -> str:
    """El caso de una llamada que se registro sin caso. Vacio si no se puede saber con seguridad."""
    s = Path(x["script"]).name
    if s == "multiagent_limite.py":           # Fable solo: el registro del caso guarda el numero de sesion
        q = [p.parent.name for p in (R / "ent" / "c0fable").glob("*/llm_response.json") if x.get("sesion") and x["sesion"] in p.read_text(encoding="utf-8")]
    else:
        arch, campo = {"modo_c_pocs.py": ("ent_pocs/*/poc.json", "frozen_at_utc")}.get(s, ("", ""))
        q = [p.parent.name for p in (R.glob(arch) if arch else []) if 0 <= (hora(A.leer(p)[campo]) - hora(x["utc"])).total_seconds() <= MARGEN]
    return q[0] if len(q) == 1 else ""


def otros(R: Path) -> List[Dict[str, Any]]:
    f = R / "ent" / "otro_modelo.jsonl"
    L = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else []
    for x in L:
        x["registrado"], x["caso"] = bool(x.get("caso")), x.get("caso") or de_quien(R, x)
        x["niveles"] = ("n3", "n3ref") if Path(x["script"]).name == "modo_c_pocs.py" else TODOS      # las pruebas de ataque del pipeline solo se usan en el nivel 3 y el 3b
    return L


def congelados(R: Path) -> List[str]:
    """Casos en que el parche que se midio en el nivel 1 no es el que quedo congelado al pedirlo."""
    mal = []
    for p in sorted((R / "ent" / "n1").glob("*/llm_response.json")):
        esc, h = p.parent / "patch_escrito.diff", (A.leer(p).get("sha256") or {}).get("patch.diff")
        if not esc.exists() or not h or hashlib.sha256(esc.read_bytes()).hexdigest() != h:
            mal.append(p.parent.name)
    return mal


def informe(R: Path) -> str:
    C, L = A.cargar(R), otros(R)
    n, mal = len(list((R / "ent" / "n1").glob("*/llm_response.json"))), congelados(R)
    T = ["# v28, adenda 2", "", "Generado por `analisis_adenda2.py`.", "", "## Los parches congelados", "",
         f"El parche medido en el nivel 1 es el mismo que se congelo al pedirlo en {n - len(mal)} de {n} casos" + (f". NO coincide en: {', '.join(mal)}." if mal else "."), "", "## Llamadas que contesto otro modelo", ""]
    if not L:
        return "\n".join(T + ["Ninguna."]) + "\n"
    T += ["| Hora | Script | Se pidio | Contesto | Caso | Como se sabe | Niveles que lo usan |", "|---|---|---|---|---|---|---|"]
    T += [f"| {x['utc'][:19]}Z | {Path(x['script']).name} | {x['pedido']} | {x['respondio']} | {x['caso'] or 'SIN IDENTIFICAR'} | {'quedo escrito' if x['registrado'] else 'por la hora o la sesion' if x['caso'] else ''} | "
          f"{'el 3 y el 3b' if x['niveles'] != TODOS else 'todos'} |" for x in L]
    fuera = {k: sorted({x["caso"] for x in L if x["caso"] and k in x["niveles"]}) for k in TODOS}
    T += ["", "## La cuenta sin esos casos", "", "| Nivel, en los casos nuevos | Sin | Casos | Afirma | Falsas, pruebas oficiales | Dejan la falla, juez independiente | No esta bien, juez independiente |", "|---|---|---|---|---|---|---|"]
    for k in TODOS:
        x = A.por_nivel([c for c in C if c["grupo"] == "nuevo" and c["caso"] not in fuera[k]], k)
        T.append(f"| {A.NIVEL[k]} | {', '.join(fuera[k]) or '—'} | {x['casos']} | {x['afirma']} | {A.pct(x['falsas_oficial'], x['afirma'])} | {A.pct(x['deja_la_falla'], x['medibles'])} | {A.pct(x['no_esta_bien'], x['medibles'])} |")
    r3 = A.analizar([c for c in C if c["caso"] not in fuera["n3"]])
    for k, q in (("n3", "con su propio entorno"), ("n3ref", "en nuestro entorno")):
        x = r3[f"{k}_vs_solo"]
        T += ["", f"Afirmaciones que no estan bien en los mismos {x['casos']} casos nuevos, sin esos: Fable solo {x['solo']}, el pipeline {q} {x['pipeline']} (McNemar exacto p = {x['p']:.3f})."]
    r = A.analizar([c for c in C if c["caso"] not in fuera["n1"]])
    T += ["", "Las hipotesis no usan los niveles 3 y 3b. " + ("Ninguna llamada de los otros niveles la contesto otro modelo, asi que quedan igual." if not fuera["n1"] else
          f"Sin {', '.join(fuera['n1'])}: H1 {A.pct(r['H1']['k'], r['H1']['n'])}; H2 pasan {r['H2']['modo_b']} y {r['H2']['insistir']} de {r['H2']['casos']} (p = {r['H2']['p']:.4f}); H3 {r['H3']['forma']} de {r['H3']['correcciones']} correcciones solo de forma.")]
    return "\n".join(T) + "\n"


def probar() -> int:
    mal = 0
    def ver(que: str, x: bool) -> None:
        nonlocal mal
        print("bien" if x else "MAL ", que)
        mal += not x
    with tempfile.TemporaryDirectory() as t:
        R = Path(t) / "runs"
        A.inventar(R)
        ver("sin registro no se inventa nada", "Ninguna." in informe(R))
        for i, v in enumerate([f"N{i}" for i in range(10)]):
            (R / "ent_pocs" / v).mkdir(parents=True)
            (R / "ent_pocs" / v / "poc.json").write_text(json.dumps({"frozen_at_utc": f"2026-01-01T00:{10 + i}:00+00:00"}))
            d = R / "ent" / "c0fable" / v
            d.mkdir(parents=True)
            (d / "llm_response.json").write_text(json.dumps({"stages": {"a": {"response_id": f"sesion-{v}"}}}))
        for p in (R / "ent" / "n1").glob("*/llm_response.json"):
            (p.parent / "patch_escrito.diff").write_bytes(b"x\r\n")
            p.write_text(json.dumps({**json.loads(p.read_text()), "sha256": {"patch.diff": hashlib.sha256(b"x\r\n").hexdigest()}}))
        pon = lambda *L: (R / "ent" / "otro_modelo.jsonl").write_text("".join(json.dumps({"pedido": "a", "respondio": "b", **x}) + "\n" for x in L))
        ata = lambda i, s=0: {"caso": None, "script": "modo_c_pocs.py", "sesion": "z", "utc": f"2026-01-01T00:{10 + i}:{s:02d}+00:00"}
        pon(ata(1), ata(2))
        x = informe(R)
        ver("las dos pruebas de ataque son de N1 y N2", [y["caso"] for y in otros(R)] == ["N1", "N2"])
        # el pipeline con su entorno afirma en N0 N1 N2 N5 N6 N8 N9 (7); sin N1 y N2, 5. Oficiales: solo N0 pasa, asi que 4 falsas. En el nuestro afirma en los 10; sin los dos, 8, todas falsas
        ver("nivel 3 sin esos dos: 5 afirmaciones, 4 falsas", "| N1, N2 | 8 | 5 | 4 de 5" in x)
        ver("nivel 3b sin esos dos: 8 afirmaciones, 8 falsas", "| N1, N2 | 8 | 8 | 8 de 8" in x)
        ver("el nivel 1 no cambia: 9 afirmaciones, 7 falsas", "| — | 10 | 9 | 7 de 9" in x)
        ver("las hipotesis quedan igual", "asi que quedan igual" in x)
        ver("los 12 parches coinciden", "en 12 de 12 casos." in x)
        pon({"caso": None, "script": "scripts/multiagent_limite.py", "sesion": "sesion-N2", "utc": "2026-01-01T05:00:00+00:00"})
        x = informe(R)
        ver("una de Fable solo se busca por la sesion y saca el caso de todo", otros(R)[0]["caso"] == "N2" and "Sin N2: H1 2 de 9" in x and "pasan 7 y 0 de 8" in x)
        pon({**ata(1), "utc": "2026-01-01T00:30:00+00:00"})
        ver("si no coincide con ninguno lo dice", "SIN IDENTIFICAR" in informe(R))
        (R / "ent" / "n1" / "N3" / "patch_escrito.diff").write_bytes(b"otro")
        ver("un parche cambiado se nota", "NO coincide en: N3." in informe(R))
    print("PRUEBA", "BIEN" if not mal else f"MAL ({mal})")
    return 1 if mal else 0


def main() -> int:
    if "--probar" in sys.argv:
        return probar()
    with tempfile.TemporaryDirectory() as t:
        for f in ("preparar.tgz", "entorno.tgz"):
            with tarfile.open(AQUI / f) as z:
                z.extractall(t, filter="data")
        texto = informe(Path(t) / "runs")
    (AQUI / "resultados_adenda2.md").write_text(texto, encoding="utf-8", newline="\n")
    print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
