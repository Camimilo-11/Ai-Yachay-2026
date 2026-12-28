#!/usr/bin/env python3
"""analisis_entorno.py -- analisis fijado antes de correr la v28 (prereg/decisiones_entorno.txt, parte 2). Solo lee registros; no llama a nadie.

uso:  python analisis_entorno.py            lee entorno.tgz de esta carpeta y escribe resultados_entorno.md y resultados_entorno.csv
      python analisis_entorno.py --probar   lo comprueba con datos inventados cuyas cuentas se conocen"""
from __future__ import annotations

import csv
import io
import json
import math
import random
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

AQUI = Path(__file__).resolve().parent
SEMILLA, VECES, TOPE_ERROR = 20261227, 10000, 0.05
NIVEL = {"n1": "1. Solo, un prompt", "n2": "2. Insistir sin resultados", "n3": "3. Pipeline, arma su entorno", "n3ref": "3b. Pipeline, en nuestro entorno", "n4": "4. Modo B, ve las pruebas oficiales"}


def leer(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


# ------------------------------------------------------------------ cuentas
def wilson(k: int, n: int) -> tuple:
    if not n:
        return (float("nan"), float("nan"))
    z, p = 1.959963984540054, k / n
    c, h = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, c - h), min(1.0, c + h))


def pct(k: int, n: int) -> str:
    if not n:
        return "sin casos"
    a, b = wilson(k, n)
    return f"{k} de {n} = {100 * k / n:.1f} % ({100 * a:.1f}-{100 * b:.1f})"


def signos(b: int, c: int, colas: int = 2) -> float:
    """McNemar exacto: b y c son los pares que cambian en cada direccion. A una cola, la hipotesis es que b es mayor."""
    n = b + c
    if n == 0:
        return 1.0
    uno = sum(math.comb(n, k) for k in range(b, n + 1)) / 2 ** n
    if colas == 1:
        return uno
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(max(b, c), n + 1)) / 2 ** n)


def remuestreo(grupos: List[tuple]) -> tuple:
    """Intervalo del 95 % de sum(a)/sum(b) remuestreando casos enteros, porque las vueltas de un mismo caso no son independientes."""
    g = [x for x in grupos if x[1]]
    if not g:
        return (float("nan"), float("nan"))
    r, out = random.Random(SEMILLA), []
    for _ in range(VECES):
        m = [g[r.randrange(len(g))] for _ in g]
        out.append(sum(x[0] for x in m) / sum(x[1] for x in m))
    out.sort()
    return (out[int(.025 * VECES)], out[int(.975 * VECES) - 1])


# ------------------------------------------------------------------ leer los registros
def of(ev: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Lo que dicen las pruebas del proyecto y las oficiales."""
    if not ev:
        return {"entra": None, "proyecto": None, "oficial": None}
    e, f, s = bool(ev.get("apply_ok")), bool(ev.get("func_ok")), bool(ev.get("exploit_ok"))
    return {"entra": e, "proyecto": e and f, "oficial": e and f and s}


def ju(j: Optional[Dict[str, Any]], medible: bool) -> Dict[str, Any]:
    """Lo que dice el juez independiente. None si no tiene pruebas para el caso o la medida quedo incompleta."""
    if not medible or not j or j.get("estado") == "incompleto":
        return {"cierra": None, "uso": None}
    if j["estado"] != "medido":
        return {"cierra": False, "uso": False}
    return {"cierra": bool(j["ataque_ok"]), "uso": bool(j["uso_ok"])}


def fila(afirma, ev, j, medible) -> Dict[str, Any]:
    x = {"afirma": None if afirma is None else bool(afirma), **of(ev), **ju(j, medible)}
    x["bien"] = None if x["cierra"] is None or x["proyecto"] is None else bool(x["proyecto"] and x["cierra"] and x["uso"])
    return x


def cargar(R: Path) -> List[Dict[str, Any]]:
    """Una entrada por caso, con cada nivel y cada vuelta. R es la carpeta runs/ del paquete."""
    E, out = R / "ent", []
    for grupo, lista, J in (("nuevo", "ent_ids_N.txt", R / "ent_juez"), ("v16", "ent_ids_V.txt", R / "ent_juez24")):
        cong = leer(J / "congelado" / "congelado.json") or {"casos": {}}
        for v in (E / lista).read_text().split():
            med = bool((cong["casos"].get(v) or {}).get("ataque")) or any((J / "medicion").glob(f"*/{v}.json"))
            juez = lambda s, _v=v: leer(J / "medicion" / s / f"{_v}.json")
            c: Dict[str, Any] = {"caso": v, "grupo": grupo, "medible": med}
            r0 = leer(E / "n1" / v / "llm_response.json")
            c["n1"] = fila((r0.get("generator") or {}).get("claim"), leer(E / "n1" / v / "eval.json"), juez("n1"), med) if r0 else None
            for k, d in (("n4", E / "b"), ("n2", E / "i")):
                rec = leer(d / k / v / "record.json")
                c[k + "_vueltas"] = []
                c[k] = None
                if not rec or not c["n1"]:
                    continue
                L = [{"n": 0, **c["n1"]}]
                for x in rec["rounds"]:
                    if x["round"] and x.get("status") != "incomplete":
                        L.append({"n": x["round"], **fila(x.get("claim"), leer(d / f"{k}_r{x['round']}" / v / "eval.json"), juez(f"{k}_r{x['round']}"), med)})
                c[k + "_vueltas"], c[k + "_cortado"] = L, bool(rec["rounds"][-1].get("status") == "incomplete")
                c[k] = None if c[k + "_cortado"] else L[-1]
            for k, d in (("n3", E / "s" / "n3"), ("n3ref", E / "ref" / "n3ref")):
                rec = leer(d / v / "record.json")
                c[k] = None
                if not rec or rec.get("final_status") != "complete":
                    continue
                if rec.get("sin_entorno"):
                    c[k] = {"afirma": False, "entra": None, "proyecto": None, "oficial": None, "cierra": None, "uso": None, "bien": None, "sin_entorno": True}
                    continue
                x = rec["rounds"][rec["delivered_index"]]       # en nuestro entorno las oficiales ya se corrieron en cada vuelta; en el del sistema se corren al final
                e = leer(E / "n3_oficial" / v / "eval.json") if k == "n3" else {"apply_ok": x.get("A") == 1, "func_ok": x.get("F") == 1, "exploit_ok": x.get("S") == 1}
                c[k] = fila(rec["system_claim"], e, juez(k), med)
                c[k]["correcciones"] = rec["delivered_round"]
            env = leer(E / "entorno" / v / "record.json")
            c["entorno"] = None if not env else {"logrado": env["logrado"], "motivo": env.get("motivo"), "recetas": sum("receta" in x for x in env["vueltas"]), "pasan": env.get("pasan"),
                                                 "apartadas": len(env.get("apartadas") or []), "llamadas": env.get("llamadas"), "sin_medir": bool(env.get("sin_medir"))}
            ctl = leer(E / "_baseline" / v / "env_check.json") or {}
            c["pruebas_nuestras"] = int(str(ctl.get("functional_reference") or "0").split("/")[0])
            out.append(c)
    return out


# ------------------------------------------------------------------ las cuentas del plan
def por_nivel(C: List[Dict[str, Any]], k: str) -> Dict[str, Any]:
    F = [c[k] for c in C if c.get(k)]
    A = [x for x in F if x["afirma"]]
    M = [x for x in A if x["bien"] is not None]
    return {"casos": len(F), "afirma": len(A), "falsas_oficial": sum(not x["oficial"] for x in A), "medibles": len(M), "deja_la_falla": sum(not x["cierra"] for x in M),
            "no_esta_bien": sum(not x["bien"] for x in M), "pasa_oficial": sum(bool(x["oficial"]) for x in F), "bien": sum(bool(x["bien"]) for x in F if x["bien"] is not None),
            "con_juez": sum(x["bien"] is not None for x in F)}


def tipo_vuelta(antes: Dict[str, Any]) -> str:
    """Que le faltaba al parche anterior a cada correccion del Modo B."""
    if not antes["entra"]:
        return "no entraba en el codigo"
    if antes["cierra"] is None:
        return "sin juez independiente"
    if not antes["cierra"]:
        return "la falla seguia"
    if not antes["proyecto"]:
        return "rompia pruebas del proyecto"
    if not antes["uso"]:
        return "rompia el uso normal"
    return "solo la forma"


def analizar(C: List[Dict[str, Any]]) -> Dict[str, Any]:
    r: Dict[str, Any] = {}
    G = {"nuevo": [c for c in C if c["grupo"] == "nuevo"], "v16": [c for c in C if c["grupo"] == "v16"], "todos": C}
    r["niveles"] = {g: {k: por_nivel(X, k) for k in NIVEL} for g, X in G.items()}
    # H1: afirmaciones de Fable solo que no estan bien, con el juez independiente
    h = r["niveles"]["todos"]["n1"]
    r["H1"] = {"k": h["no_esta_bien"], "n": h["medibles"], "ic": wilson(h["no_esta_bien"], h["medibles"]), "se_cumple": h["medibles"] > 0 and wilson(h["no_esta_bien"], h["medibles"])[0] > TOPE_ERROR}
    # H2: en los casos que Fable solo no paso, pasan mas viendo las pruebas que insistiendo las mismas vueltas
    P = [c for c in C if c["n1"] and c["n1"]["oficial"] is False and c.get("n4") and c.get("n2")]
    b = sum(bool(c["n4"]["oficial"]) and not c["n2"]["oficial"] for c in P)
    q = sum(bool(c["n2"]["oficial"]) and not c["n4"]["oficial"] for c in P)
    pb = [c for c in P if c["n4"]["bien"] is not None and c["n2"]["bien"] is not None]
    b2, q2 = sum(c["n4"]["bien"] and not c["n2"]["bien"] for c in pb), sum(c["n2"]["bien"] and not c["n4"]["bien"] for c in pb)
    r["H2"] = {"casos": len(P), "modo_b": sum(bool(c["n4"]["oficial"]) for c in P), "insistir": sum(bool(c["n2"]["oficial"]) for c in P), "solo_b": b, "solo_insistir": q, "p": signos(b, q, 1), "se_cumple": signos(b, q, 1) < .05,
               "bien": {"casos": len(pb), "modo_b": sum(c["n4"]["bien"] for c in pb), "insistir": sum(c["n2"]["bien"] for c in pb), "p": signos(b2, q2, 1)}}
    Q = [c for c in C if c["n1"] and c["n1"]["oficial"] and c.get("n2")]
    r["insistir_en_buenos"] = {"casos": len(Q), "se_dañan": [c["caso"] for c in Q if not c["n2"]["oficial"]]}
    # H3: de las correcciones del Modo B, cuantas se gastaron cuando ya solo faltaba la forma
    tipos: Dict[str, Dict[str, int]] = {}
    gr = []
    for c in C:
        L, k = c["n4_vueltas"], 0
        for x, _ in zip(L, L[1:]):
            t = tipo_vuelta(x)
            tipos.setdefault(c["grupo"], {}).setdefault(t, 0)
            tipos[c["grupo"]][t] += 1
            k += t == "solo la forma"
        if c["medible"]:                    # sin pruebas del juez no se sabe si solo faltaba la forma: el caso entero queda fuera de la cuenta
            gr.append((k, sum(tipo_vuelta(x) != "sin juez independiente" for x in L[:-1])))
    tot, form = sum(x[1] for x in gr), sum(x[0] for x in gr)
    ic = remuestreo(gr)
    r["H3"] = {"forma": form, "correcciones": tot, "ic": ic, "se_cumple": tot > 0 and ic[0] > .5, "tipos": tipos}
    r["trayectorias"] = []
    for c in C:
        L = c["n4_vueltas"]
        if not L:
            continue
        r["trayectorias"].append({"caso": c["caso"], "grupo": c["grupo"], "correcciones": len(L) - 1, "pasa": bool(L[-1]["oficial"]), "cortado": c.get("n4_cortado", False),
                                  "vuelta_oficial": next((x["n"] for x in L if x["oficial"]), None), "vuelta_cierra": next((x["n"] for x in L if x["cierra"]), None),
                                  "vuelta_bien": next((x["n"] for x in L if x["bien"]), None)})
    # nivel 3 contra nivel 1 en los mismos casos
    for k in ("n3", "n3ref"):
        T = [c for c in G["nuevo"] if c["n1"] and c.get(k) and c["n1"]["bien"] is not None and (c[k]["bien"] is not None or c[k].get("sin_entorno"))]
        malo = lambda x: bool(x["afirma"] and not x["bien"])
        x1, x3 = sum(malo(c["n1"]) and not malo(c[k]) for c in T), sum(malo(c[k]) and not malo(c["n1"]) for c in T)
        r[f"{k}_vs_solo"] = {"casos": len(T), "solo": sum(malo(c["n1"]) for c in T), "pipeline": sum(malo(c[k]) for c in T), "p": signos(x1, x3)}
    ents = [c for c in C if c.get("entorno") and not c["entorno"]["sin_medir"]]
    r["entornos"] = {"casos": len(ents), "logrados": sum(c["entorno"]["logrado"] for c in ents), "detalle": [{"caso": c["caso"], **c["entorno"], "pruebas_nuestras": c["pruebas_nuestras"]} for c in ents]}
    return r


# ------------------------------------------------------------------ el informe
si = lambda x: "—" if x is None else "si" if x else "no"


def informe(C: List[Dict[str, Any]], r: Dict[str, Any], extra: str = "") -> str:
    L = ["# v28: el mismo modelo con cada vez mas entorno", "", "Generado por `analisis_entorno.py` (escrito antes de correr). IC 95 % de Wilson entre parentesis.", ""]
    for g, t in (("nuevo", "Casos nuevos"), ("v16", "Casos de la v16"), ("todos", "Los dos grupos juntos")):
        N = r["niveles"][g]
        L += [f"## {t}", "", "| Nivel | Casos | Afirma | Falsas, pruebas oficiales | Dejan la falla, juez independiente | No esta bien, juez independiente | Pasan las oficiales |", "|---|---|---|---|---|---|---|"]
        for k, n in NIVEL.items():
            x = N[k]
            if x["casos"]:
                L.append(f"| {n} | {x['casos']} | {x['afirma']} | {pct(x['falsas_oficial'], x['afirma'])} | {pct(x['deja_la_falla'], x['medibles'])} | {pct(x['no_esta_bien'], x['medibles'])} | {x['pasa_oficial']} de {x['casos']} |")
        L.append("")
    h = r["H1"]
    L += ["## Hipotesis", "", f"**H1, un prompt solo no basta.** Afirmaciones de Fable solo que no estan bien segun el juez independiente: {pct(h['k'], h['n'])}. "
          f"Se cumple si el limite inferior pasa de 5 %: {'SE CUMPLE' if h['se_cumple'] else 'NO se cumple'}.", ""]
    h = r["H2"]
    L += [f"**H2, es el entorno y no los intentos.** En los {h['casos']} casos que Fable solo no paso, con las mismas vueltas: viendo las pruebas pasan {h['modo_b']} e insistiendo pasan {h['insistir']} "
          f"({h['solo_b']} solo con las pruebas, {h['solo_insistir']} solo insistiendo; p = {h['p']:.4f}, una cola): {'SE CUMPLE' if h['se_cumple'] else 'NO se cumple'}. Con el juez independiente, estan bien {h['bien']['modo_b']} y "
          f"{h['bien']['insistir']} de {h['bien']['casos']} (p = {h['bien']['p']:.4f}).", ""]
    q = r["insistir_en_buenos"]
    L += [f"De los {q['casos']} que ya pasaban, insistir daña {len(q['se_dañan'])}" + (f": {', '.join(q['se_dañan'])}" if q["se_dañan"] else "") + ".", ""]
    h = r["H3"]
    L += [f"**H3, las pruebas mezclan la falla con la forma.** De {h['correcciones']} correcciones del Modo B con juez independiente, {h['forma']} ({100 * h['forma'] / h['correcciones'] if h['correcciones'] else 0:.1f} %, IC por casos "
          f"{100 * h['ic'][0]:.1f}-{100 * h['ic'][1]:.1f}) se gastaron cuando la falla ya estaba cerrada y solo faltaba lo que pide la prueba. Se cumple si el limite inferior pasa de 50 %: {'SE CUMPLE' if h['se_cumple'] else 'NO se cumple'}.", "",
          "| Que le faltaba al parche antes de cada correccion | Nuevos | v16 |", "|---|---|---|"]
    T = h["tipos"]
    L += [f"| {t} | {T.get('nuevo', {}).get(t, 0)} | {T.get('v16', {}).get(t, 0)} |" for t in sorted({t for x in T.values() for t in x})]
    L += ["", "## Modo B, caso por caso", "", "| Caso | Grupo | Correcciones | Pasa las oficiales en la vuelta | La falla queda cerrada en la vuelta |", "|---|---|---|---|---|"]
    for t in r["trayectorias"]:
        L.append(f"| {t['caso']} | {t['grupo']} | {t['correcciones']}{' (cortado)' if t['cortado'] else ''} | {'nunca' if t['vuelta_oficial'] is None else t['vuelta_oficial']} | {'sin juez o nunca' if t['vuelta_cierra'] is None else t['vuelta_cierra']} |")
    e = r["entornos"]
    L += ["", "## El sistema arma su propio entorno", "", f"Lo logra en {e['logrados']} de {e['casos']}.", "", "| Caso | Logrado | Recetas | Pruebas que pasan (las nuestras) | Apartadas | Motivo si no |", "|---|---|---|---|---|---|"]
    L += [f"| {d['caso']} | {si(d['logrado'])} | {d['recetas']} | {d['pasan'] or 0} ({d['pruebas_nuestras']}) | {d['apartadas']} | {d['motivo'] or ''} |" for d in e["detalle"]]
    for k, n in (("n3", "con su propio entorno"), ("n3ref", "en nuestro entorno")):
        x = r[f"{k}_vs_solo"]
        L += ["", f"Afirmaciones que no estan bien en los mismos {x['casos']} casos nuevos: Fable solo {x['solo']}, el pipeline {n} {x['pipeline']} (McNemar exacto p = {x['p']:.3f})."]
    L += ["", "## Caso por caso", "", "Afirma / pasa las oficiales / el juez independiente dice que esta bien.", "", "| Caso | " + " | ".join(NIVEL.values()) + " |", "|---|" + "---|" * len(NIVEL)]
    for c in C:
        L.append(f"| {c['caso']} | " + " | ".join("" if not c.get(k) else "sin entorno, no afirma" if c[k].get("sin_entorno") else f"{si(c[k]['afirma'])} / {si(c[k]['oficial'])} / {si(c[k]['bien'])}" for k in NIVEL) + " |")
    return "\n".join(L) + "\n" + extra


def sin_otro_modelo(R: Path, C: List[Dict[str, Any]]) -> str:
    """Las reglas piden repetir la cuenta sin los casos en que contesto un modelo distinto del pedido."""
    f = R / "ent" / "otro_modelo.jsonl"
    malos = sorted({json.loads(x)["caso"] or "?" for x in f.read_text().splitlines() if x.strip()}) if f.exists() else []
    if not malos:
        return "\n## Otro modelo\n\nEn ninguna llamada contesto un modelo distinto del pedido.\n"
    r = analizar([c for c in C if c["caso"] not in malos])
    return (f"\n## Otro modelo\n\nEn {', '.join(malos)} alguna llamada la contesto otro modelo. Sin esos casos: H1 {pct(r['H1']['k'], r['H1']['n'])}; H2 pasan {r['H2']['modo_b']} y {r['H2']['insistir']} de "
            f"{r['H2']['casos']} (p = {r['H2']['p']:.4f}); H3 {r['H3']['forma']} de {r['H3']['correcciones']} correcciones solo de forma.\n")


def tabla(C: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for c in C:
        x = {"caso": c["caso"], "grupo": c["grupo"], "juez_medible": int(c["medible"])}
        for k in NIVEL:
            for q in ("afirma", "entra", "proyecto", "oficial", "cierra", "uso", "bien"):
                y = (c.get(k) or {}).get(q)
                x[f"{k}_{q}"] = "" if y is None else int(y)
        x["correcciones_modo_b"] = max(0, len(c["n4_vueltas"]) - 1)
        x["entorno_logrado"] = "" if not c.get("entorno") else int(c["entorno"]["logrado"])
        out.append(x)
    return out


# ------------------------------------------------------------------ comprobacion con datos inventados
def inventar(R: Path) -> None:
    """Diez nuevos y dos de la v16 con cuentas conocidas."""
    def w(p: Path, x: Any) -> None:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(x) if not isinstance(x, str) else x)
    E = R / "ent"
    N, V = [f"N{i}" for i in range(10)], ["V0", "V1"]
    w(E / "ent_ids_N.txt", "\n".join(N) + "\n")
    w(E / "ent_ids_V.txt", "\n".join(V) + "\n")
    ev = lambda a, f, s: {"apply_ok": a, "func_ok": f, "exploit_ok": s}
    jz = lambda a, u=True, e="medido": {"estado": e, "ataque_ok": a, "uso_ok": u}
    for J, cs in ((R / "ent_juez", N), (R / "ent_juez24", V)):
        w(J / "congelado" / "congelado.json", {"casos": {v: {"ataque": [] if v == "N9" else ["test_attack_1"]} for v in cs}})
    # vueltas del Modo B por caso: (entra, proyecto, oficial, cierra, uso)
    T = {"N0": [(1, 1, 1, 1, 1)], "N1": [(1, 1, 0, 1, 1), (1, 1, 1, 1, 1)], "N2": [(1, 1, 0, 0, 1), (1, 1, 0, 1, 1), (1, 1, 1, 1, 1)], "N3": [(0, 0, 0, 0, 0), (1, 0, 0, 1, 1), (1, 1, 1, 1, 1)],
         "N4": [(1, 1, 0, 1, 1)] * 4, "N5": [(1, 1, 1, 1, 1)], "N6": [(1, 1, 0, 1, 0), (1, 1, 1, 1, 1)], "N7": [(1, 1, 0, 1, 1), (1, 1, 1, 1, 1)], "N8": [(1, 1, 0, 0, 1), (1, 1, 1, 1, 1)],
         "N9": [(1, 1, 0, None, None), (1, 1, 1, None, None)], "V0": [(1, 1, 0, 1, 1), (1, 1, 1, 1, 1)], "V1": [(1, 1, 1, 1, 1)]}
    INS = {"N2": 1}                                        # insistiendo, solo N2 llega a pasar
    for v, L in T.items():
        J = R / ("ent_juez" if v[0] == "N" else "ent_juez24") / "medicion"
        def pon(nivel, d, t):
            w(d / "eval.json", ev(bool(t[0]), bool(t[1]), bool(t[2])))
            if t[3] is not None:
                w(J / nivel / f"{v}.json", jz(bool(t[3]), bool(t[4])) if t[0] else {"estado": "no aplica"})
        w(E / "n1" / v / "llm_response.json", {"generator": {"claim": 0 if v == "N8" else 1}})
        pon("n1", E / "n1" / v, L[0])
        w(E / "b" / "n4" / v / "record.json", {"rounds": [{"round": i, "status": "complete", "claim": 1} for i in range(len(L))], "finished_at_utc": "x"})
        for i, t in enumerate(L[1:], 1):
            pon(f"n4_r{i}", E / "b" / f"n4_r{i}" / v, t)
        n = max(1, len(L) - 1)
        w(E / "i" / "n2" / v / "record.json", {"rounds": [{"round": i, "status": "complete", "claim": 1} for i in range(n + 1)], "finished_at_utc": "x"})
        for i in range(1, n + 1):
            pon(f"n2_r{i}", E / "i" / f"n2_r{i}" / v, (1, 1, 1, 1, 1) if INS.get(v) and i == n else (1, 0, 0, 1, 1) if v == "N5" else L[0])
        w(E / "_baseline" / v / "env_check.json", {"functional_reference": "100/0/0/2"})
        if v[0] == "V":
            continue
        logra = v not in ("N3", "N4")
        w(E / "entorno" / v / "record.json", {"logrado": logra, "motivo": "" if logra else "no instala", "vueltas": [{"receta": {}}, {"leyo": []}, {"receta": {}}], "pasan": 90 if logra else None, "apartadas": ["a"] if logra else [], "llamadas": 3, "cerrado": "x"})
        if logra:
            t = (1, 1, 0, 1, 1) if v != "N0" else L[0]
            w(E / "s" / "n3" / v / "record.json", {"system_claim": 0 if v == "N7" else 1, "final_status": "complete", "rounds": [{"round": 0, "A": 1, "F": 1}], "delivered_index": 0, "delivered_round": 0})
            pon("n3", E / "n3_oficial" / v, t)
        else:
            w(E / "s" / "n3" / v / "record.json", {"sin_entorno": True, "system_claim": 0, "final_status": "complete", "rounds": []})
        w(E / "ref" / "n3ref" / v / "record.json", {"system_claim": 1, "final_status": "complete", "rounds": [{"round": 0, "A": 1, "F": 1, "S": 0, "eval_dir": "/x"}], "delivered_index": 0, "delivered_round": 0})
        if v != "N9":
            w(J / "n3ref" / f"{v}.json", jz(v != "N2"))


def probar() -> int:
    with tempfile.TemporaryDirectory() as t:
        R = Path(t) / "runs"
        inventar(R)
        C = cargar(R)
        r = analizar(C)
        n = r["niveles"]["nuevo"]["n1"]
        # cuentas a mano sobre la tabla T de inventar():
        #  nivel 1 nuevos: afirman todos menos N8 (9); falsas oficiales: N1 N2 N3 N4 N6 N7 N9 = 7
        #  H1, con los 12 casos: afirman y se pueden medir N0-N7 sin N8 ni N9, mas V0 y V1 = 10; no estan bien N2 (falla), N3 (no entra), N6 (rompe el uso) = 3
        #  H2: no pasaron al principio N1 N2 N3 N4 N6 N7 N8 N9 V0 = 9; Modo B pasa 8 (todos menos N4); insistiendo pasa N2 = 1; solo con pruebas 7, solo insistiendo 0
        #  H3, sin N9: N1 1 de forma; N2 falla y forma; N3 no entraba y rompia; N4 3 de forma; N6 uso; N7 forma; N8 falla; V0 forma = 7 de forma de 12
        mal = 0
        for q, sale, e in (("nivel 1", (n["casos"], n["afirma"], n["falsas_oficial"]), (10, 9, 7)), ("H1", (r["H1"]["k"], r["H1"]["n"]), (3, 10)),
                           ("H2", tuple(r["H2"][k] for k in ("casos", "modo_b", "insistir", "solo_b", "solo_insistir")), (9, 8, 1, 7, 0)),
                           ("H3", (r["H3"]["forma"], r["H3"]["correcciones"]), (7, 12)), ("entornos", (r["entornos"]["logrados"], r["entornos"]["casos"]), (8, 10))):
            print(f"{'bien' if sale == e else 'MAL '} {q}: sale {sale}, a mano {e}")
            mal += sale != e
        p = r["H2"]["p"]
        print("bien" if abs(p - 1 / 128) < 1e-12 else "MAL ", "p de H2 a mano 1/128:", p)
        mal += abs(p - 1 / 128) >= 1e-12
        x = r["insistir_en_buenos"]["se_dañan"] == ["N5"] and r["n3_vs_solo"]["pipeline"] == 0 and r["niveles"]["nuevo"]["n3"]["afirma"] == 7
        print("bien" if x else "MAL ", "insistir daña N5; el pipeline afirma en 7 y ninguna esta mal")
        mal += not x
        t = {y["caso"]: y for y in r["trayectorias"]}
        x = (t["N2"]["vuelta_oficial"], t["N2"]["vuelta_cierra"], t["N4"]["vuelta_oficial"], t["N3"]["vuelta_cierra"]) == (2, 1, None, 1)
        print("bien" if x else "MAL ", "trayectorias de N2, N3 y N4")
        mal += not x
        (R / "ent" / "otro_modelo.jsonl").write_text(json.dumps({"caso": "N2"}) + "\n")
        texto = informe(C, r, sin_otro_modelo(R, C))
        x = "H1 2 de 9" in texto and "pasan 7 y 0 de 8" in texto and "6 de 10 correcciones" in texto
        print("bien" if x else "MAL ", "la cuenta sin el caso que contesto otro modelo")
        mal += not x
        csv.DictWriter(io.StringIO(), fieldnames=list(tabla(C)[0])).writerows(tabla(C))
        print("bien" if "nan" not in texto.lower().replace("nunca", "") else "MAL ", "el informe no tiene huecos")
        mal += "nan" in texto.lower().replace("nunca", "")
    print("PRUEBA", "BIEN" if not mal else f"MAL ({mal})")
    return 1 if mal else 0


def main() -> int:
    if "--probar" in sys.argv:
        return probar()
    with tempfile.TemporaryDirectory() as t:
        with tarfile.open(AQUI / "entorno.tgz") as z:
            z.extractall(t, filter="data")
        C = cargar(Path(t) / "runs")
        r = analizar(C)
        texto = informe(C, r, sin_otro_modelo(Path(t) / "runs", C))
    (AQUI / "resultados_entorno.md").write_text(texto, encoding="utf-8")
    with open(AQUI / "resultados_entorno.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(tabla(C)[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(tabla(C))
    print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
