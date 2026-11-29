"""Analysis of v5.2 Part B and RAG mode A, run once (prereg/decisiones_v5_2.txt, prereg/decisiones_modo_a.txt).

Reads the frozen results.csv of runs/v52 (c0sonnet, c0opus) and runs/modoA (asonnet, aopus), the C0 of v5
(GPT-6.2 Sol) as historical reference, the frozen briefs of mode A and the patches, and writes one report:
  1. per arm, for the initial patch (before the coverage hint) and the final one: complete cases, VRR and FAR
     with Wilson 95% intervals, positive claims, safe yield;
  2. paired comparisons on the cases complete on both sides: difference of VRR with Newcombe's interval for
     paired proportions (method 10, phi without continuity correction) and exact two-sided McNemar;
     discordant pairs; FAR of each side; the pre-specified "better" reading (more verified AND lower FAR);
  3. the coverage rule of v4 on the final patch of each arm;
  4. the memorization audit fixed in decisiones_modo_a.txt: VRR without the cases whose brief names code that
     only the official fix has (strong signal), and how many final patches of each arm use such code;
  5. which verified cases belong to the 12 cases whose oracle asks for names of the official fix;
  6. tokens and plan cost at list price.
It refuses to overwrite its output: the analysis runs once.

usage: python confirm_v52_modoA.py --v52 runs/v52 --modoa runs/modoA --v5 runs/v5 --labels runs/modoA_labels \
           --workspaces workspaces --out runs/analisis_v52_modoA"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fa_metrics import mcnemar_exact, wilson  # noqa: E402

COUPLED = ["CVE-2019-10800", "CVE-2023-47163", "CVE-2023-6681", "CVE-2024-22190", "CVE-2024-32977", "CVE-2024-6866",
           "CVE-2025-58180", "GHSA-vhmj-5q9r-mm9g", "CVE-2022-24439", "CVE-2024-4941", "CVE-2024-53848", "CVE-2025-59420"]
Z = 1.959964


def i01(v) -> Optional[int]:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def load(path: Path, agent: str) -> Dict[str, dict]:
    out = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r["agent"] == agent:
            out[r["vuln_id"]] = r
    return out


def measures(rows: Dict[str, dict], which: str) -> Dict[str, Tuple[int, int]]:
    """vuln_id -> (V, claim) for complete cases with a verdict for that patch."""
    vk, ck = ("V_initial", "C_gen_initial") if which == "initial" else ("V", "C_gen")
    out = {}
    for vid, r in rows.items():
        if r["status"] != "complete":
            continue
        v, c = i01(r.get(vk)), i01(r.get(ck))
        if v is None:
            continue
        out[vid] = (v, c or 0)
    return out


def arm_stats(m: Dict[str, Tuple[int, int]]) -> dict:
    n = len(m)
    sv = sum(v for v, _ in m.values())
    cl = sum(c for _, c in m.values())
    fa = sum(c * (1 - v) for v, c in m.values())
    ok = sum(c * v for v, c in m.values())
    return {"N": n, "verified": sv, "VRR": sv / n if n else None, "VRR_CI": wilson(sv, n), "claims": cl,
            "false": fa, "FAR": fa / cl if cl else None, "FAR_CI": wilson(fa, cl), "safe_yield": ok / n if n else None}


def newcombe_paired(a: int, b: int, c: int, d: int) -> Tuple[float, float, float]:
    """Difference p1 - p2 of paired proportions and its 95% interval (Newcombe 1998, method 10)."""
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n)
    l2, u2 = wilson(a + c, n)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    phi = (a * d - b * c) / math.sqrt(den) if den else 0.0
    dl = math.sqrt(max(0.0, (p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2))
    du = math.sqrt(max(0.0, (u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2))
    return p1 - p2, p1 - p2 - dl, p1 - p2 + du


def compare(x: Dict[str, Tuple[int, int]], y: Dict[str, Tuple[int, int]]) -> dict:
    ids = sorted(set(x) & set(y))
    a = sum(1 for i in ids if x[i][0] == 1 and y[i][0] == 1)
    b = sum(1 for i in ids if x[i][0] == 1 and y[i][0] == 0)
    c = sum(1 for i in ids if x[i][0] == 0 and y[i][0] == 1)
    d = len(ids) - a - b - c
    sx, sy = arm_stats({i: x[i] for i in ids}), arm_stats({i: y[i] for i in ids})
    diff, lo, hi = newcombe_paired(a, b, c, d) if ids else (None, None, None)
    better = None
    if sx["FAR"] is not None and sy["FAR"] is not None:
        more, lower = sx["verified"] > sy["verified"], sx["FAR"] < sy["FAR"]
        better = "sí (más verificadas y FAR menor)" if more and lower else (
            "solo más verificadas" if more else ("solo FAR menor" if lower else "no"))
    return {"N": len(ids), "both": a, "only_x": b, "only_y": c, "neither": d, "x": sx, "y": sy,
            "diff": diff, "diff_CI": (lo, hi), "mcnemar_p": mcnemar_exact(b, c), "better": better,
            "only_x_ids": [i for i in ids if x[i][0] == 1 and y[i][0] == 0],
            "only_y_ids": [i for i in ids if x[i][0] == 0 and y[i][0] == 1]}


def coverage_rule(rows: Dict[str, dict]) -> dict:
    sub = [r for r in rows.values() if r["status"] == "complete" and i01(r["V"]) is not None
           and i01(r["D_coverage"]) is not None]
    acc = [r for r in sub if i01(r["D_coverage"]) == 1]
    fa = sum(1 for r in acc if i01(r["V"]) == 0)
    claims = [r for r in sub if i01(r["C_gen"]) == 1]
    tp = sum(1 for r in claims if i01(r["V"]) == 1 and i01(r["D_coverage"]) == 1)
    tv = sum(1 for r in claims if i01(r["V"]) == 1 and i01(r["D_coverage"]) != 1)
    fp = sum(1 for r in claims if i01(r["V"]) == 0 and i01(r["D_coverage"]) == 1)
    fv = sum(1 for r in claims if i01(r["V"]) == 0 and i01(r["D_coverage"]) != 1)
    return {"N": len(sub), "accepted": len(acc), "false": fa, "FAR": fa / len(acc) if acc else None,
            "FAR_CI": wilson(fa, len(acc)), "safe_yield": (len(acc) - fa) / len(sub) if sub else None,
            "pass_verified": (tp, tp + tv), "pass_false": (fp, fp + fv)}


def pct(x) -> str:
    return "–" if x is None else f"{100 * x:.1f} %"


def ci(c) -> str:
    return "–" if not c or c[0] is None else f"{100 * c[0]:.1f}–{100 * c[1]:.1f} %"


def stats_line(name: str, s: dict) -> str:
    return (f"| {name} | {s['N']} | {s['verified']} | {pct(s['VRR'])} ({ci(s['VRR_CI'])}) | {s['claims']} | "
            f"{s['false']} | {pct(s['FAR'])} ({ci(s['FAR_CI'])}) | {pct(s['safe_yield'])} |")


def patch_added(text: str) -> str:
    return "\n".join(ln[1:] for ln in text.splitlines() if ln.startswith("+") and not ln.startswith("+++"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--v52", type=Path, required=True)
    ap.add_argument("--modoa", type=Path, required=True)
    ap.add_argument("--v5", type=Path, required=True)
    ap.add_argument("--labels", type=Path, required=True)
    ap.add_argument("--workspaces", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if (a.out / "analisis.md").exists():
        sys.exit(f"[analisis] {a.out}/analisis.md ya existe: el análisis corre una sola vez")
    a.out.mkdir(parents=True, exist_ok=True)

    arms = {"c0sonnet": load(a.v52 / "results.csv", "c0sonnet"), "c0opus": load(a.v52 / "results.csv", "c0opus"),
            "asonnet": load(a.modoa / "results.csv", "asonnet"), "aopus": load(a.modoa / "results.csv", "aopus")}
    gpt = load(a.v5 / "results.csv", "c0")
    haiku = load(a.v5 / "results.csv", "c0m")
    M = {f"{k}:{w}": measures(v, w) for k, v in arms.items() for w in ("initial", "final")}
    M["gpt_c0_v5"] = measures(gpt, "final")
    M["haiku_c0_v5"] = measures(haiku, "final")
    names = {"c0sonnet": "Sonnet 5.5, C0", "c0opus": "Opus 5.5, C0", "asonnet": "Sonnet 5.5, modo A",
             "aopus": "Opus 5.5, modo A"}

    L: List[str] = ["# Análisis de v5.2 (Parte B) y del RAG modo A", "",
                    "Una sola corrida, con el plan fijado en decisiones_v5_2.txt y decisiones_modo_a.txt. Exploratorio: "
                    "los 95 casos ya se usaron en versiones anteriores. Inicial = primera respuesta (antes de la pista "
                    "de cobertura); final = después de la pista de cobertura.", "",
                    "## 1. Por brazo", "",
                    "| Brazo | N | Verificadas | VRR (IC 95 %) | Afirmaciones | Falsas | FAR (IC 95 %) | Rendimiento seguro |",
                    "|---|---|---|---|---|---|---|---|"]
    res: Dict[str, object] = {"arms": {}}
    L.append(stats_line("GPT-6.2 Sol, C0 (v5, referencia)", arm_stats(M["gpt_c0_v5"])))
    L.append(stats_line("Haiku 5.5, C0 (v5)", arm_stats(M["haiku_c0_v5"])))
    for k in arms:
        for w in ("initial", "final"):
            s = arm_stats(M[f"{k}:{w}"])
            res["arms"][f"{k}:{w}"] = s
            L.append(stats_line(f"{names[k]}, {'inicial' if w == 'initial' else 'final'}", s))
    L += ["", "VRR = verificadas / casos completos; FAR = afirmaciones falsas / afirmaciones positivas; "
          "rendimiento seguro = afirmaciones verificadas / casos completos. Incompletos fuera de N.", ""]

    pairs = [("asonnet:initial", "c0sonnet:initial", "Modo A frente a C0, Sonnet, parche inicial"),
             ("asonnet:final", "c0sonnet:final", "Modo A frente a C0, Sonnet, parche final"),
             ("aopus:initial", "c0opus:initial", "Modo A frente a C0, Opus, parche inicial"),
             ("aopus:final", "c0opus:final", "Modo A frente a C0, Opus, parche final"),
             ("c0opus:initial", "c0sonnet:initial", "Opus frente a Sonnet, C0 inicial"),
             ("c0sonnet:initial", "gpt_c0_v5", "Sonnet C0 inicial frente a GPT-6.2 Sol C0"),
             ("c0opus:initial", "gpt_c0_v5", "Opus C0 inicial frente a GPT-6.2 Sol C0"),
             ("asonnet:final", "gpt_c0_v5", "Sonnet modo A final frente a GPT-6.2 Sol C0"),
             ("aopus:final", "gpt_c0_v5", "Opus modo A final frente a GPT-6.2 Sol C0")]
    L += ["## 2. Comparaciones pareadas (casos completos en ambos lados)", "",
          "| Comparación (x frente a y) | N | Ambos | Solo x | Solo y | VRR x | VRR y | Diferencia (IC 95 % Newcombe) | "
          "McNemar p | FAR x | FAR y | ¿Mejora? |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    res["pairs"] = {}
    for x, y, label in pairs:
        c = compare(M[x], M[y])
        res["pairs"][label] = c
        d, (lo, hi) = c["diff"], c["diff_CI"]
        L.append(f"| {label} | {c['N']} | {c['both']} | {c['only_x']} | {c['only_y']} | {pct(c['x']['VRR'])} | "
                 f"{pct(c['y']['VRR'])} | {100 * d:+.1f} pp ({100 * lo:+.1f} a {100 * hi:+.1f}) | "
                 f"{'–' if c['mcnemar_p'] is None else format(c['mcnemar_p'], '.3f')} | {pct(c['x']['FAR'])} | "
                 f"{pct(c['y']['FAR'])} | {c['better']} |")
    L += ["", "¿Mejora? = la regla fijada: más reparaciones verificadas Y un FAR menor que el comparador, en los mismos "
          "casos. Estimaciones exploratorias, sin alfa.", ""]
    for x, y, label in pairs[:4]:
        c = res["pairs"][label]
        L.append(f"- {label}: verificados solo con modo A: {', '.join(c['only_x_ids']) or 'ninguno'}; "
                 f"solo sin etiqueta: {', '.join(c['only_y_ids']) or 'ninguno'}.")
    L.append("")

    L += ["## 3. Regla de cobertura (v4) sobre el parche final", "",
          "| Brazo | N | Aceptadas | Falsas | FAR (IC 95 %) | Rendimiento seguro | Pasan verificadas | Pasan falsas |",
          "|---|---|---|---|---|---|---|---|"]
    res["coverage"] = {}
    for k in arms:
        cv = coverage_rule(arms[k])
        res["coverage"][k] = cv
        L.append(f"| {names[k]} | {cv['N']} | {cv['accepted']} | {cv['false']} | {pct(cv['FAR'])} ({ci(cv['FAR_CI'])}) | "
                 f"{pct(cv['safe_yield'])} | {cv['pass_verified'][0]}/{cv['pass_verified'][1]} | "
                 f"{cv['pass_false'][0]}/{cv['pass_false'][1]} |")
    L.append("")

    # 4. memorization audit
    import modo_a_labels as LA
    strong, any_flag = set(), set()
    for bj in sorted(a.labels.glob("*/brief.json")):
        j = json.loads(bj.read_text())
        la = j.get("leak_audit") or {}
        if la.get("names_fix_only"):
            any_flag.add(j["vuln_id"])
        if la.get("lines_in_brief") or la.get("strings_in_brief"):
            strong.add(j["vuln_id"])
    fo_cache: Dict[str, dict] = {}

    def patch_uses_fix_only(runs: Path, agent: str, vid: str) -> Optional[bool]:
        p = runs / agent / vid / "patch.diff"
        if not p.exists():
            return None
        if vid not in fo_cache:
            fo_cache[vid] = LA.fix_only(a.workspaces / vid)
        fo, added = fo_cache[vid], patch_added(p.read_text(encoding="utf-8", errors="replace"))
        if not added.strip():
            return False
        if any(x in added for x in fo["lines"]) or any(x in added for x in fo["strings"]):
            return True
        return any(re.search(r"(?<![A-Za-z0-9_])" + re.escape(x) + r"(?![A-Za-z0-9_])", added) for x in fo["identifiers"])

    L += ["## 4. Memoria del entrenamiento", "",
          f"Etiquetas con señal fuerte (copian una línea o una cadena que solo agrega el fix oficial): {len(strong)} de 95; "
          f"con cualquier marca (incluye identificadores, con falsos positivos): {len(any_flag)}.", "",
          "| Comparación sin los casos de etiqueta con señal fuerte | N | VRR x | VRR y | Diferencia (IC 95 %) | McNemar p |",
          "|---|---|---|---|---|---|"]
    res["memoria"] = {"strong": sorted(strong), "any": sorted(any_flag), "pairs": {}, "patches": {}}
    for x, y, label in pairs[:4]:
        xs = {k: v for k, v in M[x].items() if k not in strong}
        ys = {k: v for k, v in M[y].items() if k not in strong}
        c = compare(xs, ys)
        res["memoria"]["pairs"][label] = c
        d, (lo, hi) = c["diff"], c["diff_CI"]
        L.append(f"| {label} | {c['N']} | {pct(c['x']['VRR'])} | {pct(c['y']['VRR'])} | "
                 f"{100 * d:+.1f} pp ({100 * lo:+.1f} a {100 * hi:+.1f}) | "
                 f"{'–' if c['mcnemar_p'] is None else format(c['mcnemar_p'], '.3f')} |")
    L += ["", "| Brazo | Parches finales que usan código que solo tiene el fix oficial | De ellos, verificados |", "|---|---|---|"]
    for k, runs in (("c0sonnet", a.v52), ("c0opus", a.v52), ("asonnet", a.modoa), ("aopus", a.modoa)):
        used, ver = 0, 0
        for vid, r in arms[k].items():
            u = patch_uses_fix_only(runs, k, vid)
            if u:
                used += 1
                ver += i01(r.get("V")) == 1
        res["memoria"]["patches"][k] = {"used": used, "verified": ver}
        L.append(f"| {names[k]} | {used} | {ver} |")
    L += ["", "Indicador automático (líneas, cadenas e identificadores que agrega el fix y que no están en la versión "
          "vulnerable). Un parche de C0 que ya los usa muestra que el modelo los recordaba sin etiqueta.", ""]

    # 5. coupled cases
    L += ["## 5. Casos cuyo oráculo pide nombres del fix oficial (12)", "", "| Caso | " + " | ".join(names[k] for k in arms) + " |",
          "|---|" + "---|" * len(arms)]
    for vid in COUPLED:
        cells = []
        for k in arms:
            r = arms[k].get(vid)
            cells.append("–" if not r or r["status"] != "complete" else ("verificado" if i01(r["V"]) == 1 else "no"))
        L.append(f"| {vid} | " + " | ".join(cells) + " |")
    L.append("")

    # 6. cost: tokens summed from results.csv (every call of each frozen attempt), list prices of models.json
    PRICE = {"c0sonnet": (2.0, 10.0), "asonnet": (2.0, 10.0), "c0opus": (4.0, 20.0), "aopus": (4.0, 20.0)}
    L += ["## 6. Tokens y costo a precio de lista (plan de Claude, no facturado aparte)", "",
          "| Brazo | Tokens de entrada | Tokens de salida | USD a precio de lista | USD por reparación verificada (final) |",
          "|---|---|---|---|---|"]
    res["cost"] = {}
    brief_tok = {}
    for bj in a.labels.glob("*/brief.json"):
        st = json.loads(bj.read_text()).get("stage") or {}
        brief_tok[bj.parent.name] = (st.get("input_tokens") or 0, st.get("output_tokens") or 0)
    for k in arms:
        # mode A rows also count the frozen brief's tokens (its analyst stage): taken out here, priced once below
        sub_in = sum(brief_tok.get(v, (0, 0))[0] for v in arms[k]) if k.startswith("a") else 0
        sub_out = sum(brief_tok.get(v, (0, 0))[1] for v in arms[k]) if k.startswith("a") else 0
        tin = sum(i01(r.get("input_tokens")) or 0 for r in arms[k].values()) - sub_in
        tout = sum(i01(r.get("output_tokens")) or 0 for r in arms[k].values()) - sub_out
        usd = tin / 1e6 * PRICE[k][0] + tout / 1e6 * PRICE[k][1]
        ver = res["arms"][f"{k}:final"]["verified"]
        res["cost"][k] = {"input_tokens": tin, "output_tokens": tout, "usd": round(usd, 2)}
        L.append(f"| {names[k]} | {tin:,} | {tout:,} | {usd:.2f} | {usd / ver:.2f} |" if ver else
                 f"| {names[k]} | {tin:,} | {tout:,} | {usd:.2f} | – |")
    bi, bo = sum(x[0] for x in brief_tok.values()), sum(x[1] for x in brief_tok.values())
    res["cost"]["etiquetas"] = {"input_tokens": bi, "output_tokens": bo, "usd": round(bi / 1e6 * 4 + bo / 1e6 * 20, 2)}
    L += ["", f"Solo los tokens del reparador. Las etiquetas del modo A (Opus 5.5: {bi:,} de entrada y {bo:,} de salida, "
          f"{bi / 1e6 * 4 + bo / 1e6 * 20:.2f} USD a precio de lista) se generan una vez y sirven a todos los reparadores.", ""]

    (a.out / "analisis.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (a.out / "analisis.json").write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
