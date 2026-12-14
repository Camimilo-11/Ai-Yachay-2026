"""Regla de afirmacion con cobertura de la pista sobre el Modo C de Opus (sin datos de Fable).

Regla fijada en v4 (prereg/decisiones_v4.txt) y confirmada alli: afirmar solo si el sistema afirma Y el parche
entregado toca todos los rangos de lineas de la pista (hint_coverage = 1.0, fa_metrics.hint_coverage, tolerancia 3);
secundaria con cobertura >= 0.75. Aqui se aplica, sin ajustar nada, a los registros del Modo C de Opus en los 65 casos
(v1 en c1_65/, v3 en c3_65/), para ver si conviene como regla secundaria para el Modo C con Fable.
Pista: hint_text del Modo A congelado (modoA_hints/<caso>/hint.txt).
"""
import glob, json, math, sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent.parent / "code" / "scripts"))
from fa_metrics import hint_coverage  # noqa: E402

def wilson(k, n):
    if not n: return "-"
    z, p = 1.959964, k / n; d = 1 + z*z/n; c = (p + z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return f"{100*(c-h):.1f}-{100*(c+h):.1f}"

def delivered_patch(base: Path, agent: str, rec: dict) -> str:
    vid = rec["vuln_id"]
    if "delivered_index" in rec:
        d = rec["rounds"][rec["delivered_index"]]
    else:
        d = rec["rounds"][-1]
    i = d["round"]
    if i in (0, "0") or str(i) == "0":
        if "normalized" in (rec.get("delivered_kind") or ""):
            p = base / f"{agent}_r0n" / vid / "patch.diff"
        else:
            p = H / "modoA_hints" / vid / "patch.diff"
    else:
        p = base / agent / vid / f"round{i}" / "patch.diff"
    return p.read_text(errors="replace") if p.exists() else ""

def run(name, base, agent):
    rows = []
    for f in sorted(glob.glob(str(base / agent / "*" / "record.json"))):
        r = json.loads(Path(f).read_text())
        if r.get("final_status") != "complete":
            continue
        hint = (H / "modoA_hints" / r["vuln_id"] / "hint.txt")
        cov = hint_coverage(hint.read_text() if hint.exists() else "", delivered_patch(base, agent, r))
        rows.append((r["vuln_id"], r.get("system_claim") == 1, r.get("final_V") == 1, cov))
    n = len(rows)
    out = [f"{name}: {n} casos"]
    for label, keep in (("regla del Modo C", lambda c: True), ("+ cobertura = 1.0", lambda c: c is not None and c >= 0.999),
                        ("+ cobertura >= 0.75", lambda c: c is not None and c >= 0.75)):
        cl = [x for x in rows if x[1] and keep(x[3])]
        fa = sum(1 for x in cl if not x[2])
        sy = sum(1 for x in cl if x[2])
        out.append(f"  {label:22s} afirmaciones {len(cl):3d}, falsas {fa:3d}, FAR {100*fa/len(cl) if cl else 0:5.1f}% ({wilson(fa, len(cl))}), "
                   f"rendimiento seguro {sy}/{n} = {100*sy/n:.1f}%")
    return "\n".join(out)

if __name__ == "__main__":
    print(run("Modo C v1 Opus", H / "c1_65" / "modoC65", "copus"))
    print(run("Modo C v3 Opus", H / "c3_65" / "runs" / "modoC3", "copus3_65"))
