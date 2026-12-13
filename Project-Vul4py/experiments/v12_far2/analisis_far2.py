"""FAR1 frente a FAR2 (prereg/decisiones_far2.txt), con y sin el formato reparado (v11). Sin llamadas a modelos.

Por configuracion, en los casos completos: reclamos, FAR1 (oraculo oficial), FAR2 (exploit relajado en los 15 casos
que pasaron el control), FAR con formato reparado y FAR con formato + FAR2. McNemar exacto pareado V1 frente a V2 en
los reclamos (solo puede haber cambios de 0 a 1). Tambien sin los casos ya revisados con sus parches (no_ciego).
"""
import csv, json, math
from pathlib import Path

H = Path(__file__).resolve().parent
E = H / "entradas"
far2 = list(csv.DictReader(open(H / "reeval/runs/far2/reeval.csv")))
S2 = {(r["fuente"], r["vuln_id"]): r["S2"] == "1" for r in far2}
S2fmt = {(r["fuente"].replace("reeval/", ""), r["vuln_id"]): r["S2"] == "1" for r in far2 if r["fuente"].startswith("reeval/")}
ctl = {r["vuln_id"] for r in csv.DictReader(open(H / "control/runs/far2/control.csv")) if r["entra"] == "1"}
vistos = set((H.parent.parent / "prereg/casos10_ids.txt").read_text().split())
vistos |= {r.get("vuln_id") or r.get("caso") for r in csv.DictReader(open(H.parent / "v8_modo_b65_diagnostico/categorias.csv"))}

def wilson(k, n):
    if not n: return ""
    z, p = 1.959964, k / n; d = 1 + z*z/n; c = (p + z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return f"{100*(c-h):.1f}-{100*(c+h):.1f}"

CONF = [("results_v5.csv", "c0", "v5/c0", "v5_c0", "GPT-6.2 Sol C0"),
        ("results_v5.csv", "c0m", "v5/c0m", "v5_c0m", "Haiku 5.5"),
        ("results_v5.csv", "c0mr", "v5/c0mr", "v5_c0mr", "Haiku 5.5 + RAG"),
        ("results_v52.csv", "c0sonnet", "v52/c0sonnet", "v52_c0sonnet", "Sonnet 5.5 C0"),
        ("results_v52.csv", "c0opus", "v52/c0opus", "v52_c0opus", "Opus 5.5 C0"),
        ("results_modoA.csv", "aopus", "modoA/aopus", "modoA_aopus", "Modo A Opus"),
        ("results_modoA.csv", "asonnet", "modoA/asonnet", "modoA_asonnet", "Modo A Sonnet")]

out = []
for fn, grp, fuente, lab, name in CONF:
    fmt = {}
    p = E / f"reeval_{lab}.csv"
    if p.exists():
        fmt = {r["vuln_id"]: r for r in csv.DictReader(open(p))}
    for excl in (False, True):
        rows = [r for r in csv.DictReader(open(E / fn)) if (r.get("group") or r.get("agent")) == grp and r["status"] == "complete"]
        if excl: rows = [r for r in rows if r["vuln_id"] not in vistos]
        n = len(rows); cl = [r for r in rows if r["C_gen"] == "1"]
        def V1(r): return r["V"] == "1"
        def V2(r): return V1(r) or (r["A"] == "1" and r["F"] == "1" and S2.get((fuente, r["vuln_id"]), False))
        def Vf(r):
            f = fmt.get(r["vuln_id"]); return V1(r) or bool(f and f.get("V") == "1")
        def Vf2(r):
            if Vf(r) or V2(r): return True
            f = fmt.get(r["vuln_id"])
            return bool(f and f.get("A") == "1" and f.get("F") == "1" and S2fmt.get((lab, r["vuln_id"]), False))
        res = {"configuracion": name + (" (sin casos ya vistos)" if excl else ""), "casos": n, "reclamos": len(cl)}
        for tag, fnv in (("1", V1), ("2", V2), ("formato", Vf), ("formato+2", Vf2)):
            v = sum(fnv(r) for r in rows); f = sum(1 for r in cl if not fnv(r))
            res[f"VRR{tag}"] = f"{v}/{n} = {100*v/n:.1f}%"
            res[f"FAR{tag}"] = f"{f}/{len(cl)} = {100*f/len(cl):.1f}% ({wilson(f, len(cl))})" if cl else ""
        b = sum(1 for r in cl if V2(r) and not V1(r))
        res["cambian_0a1"] = b
        res["mcnemar_p"] = f"{min(1.0, 2*0.5**b):.4f}" if b else "1"
        out.append(res)

cols = list(out[0])
with open(H / "far1_far2.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(out)
md = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in out]
(H / "far1_far2.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
print("casos FAR2:", len(ctl), "| vistos:", len(vistos))
