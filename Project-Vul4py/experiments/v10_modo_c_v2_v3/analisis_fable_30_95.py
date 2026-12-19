"""Modo C v3 con Fable: muestra principal (30, cfable3_30) y los 95 juntos (prereg/decisiones_modo_c_fable.txt, adenda 1).
Regla de cobertura fijada en prereg/regla_afirmacion_calibrada.txt (hint_coverage = 1.0, tolerancia 3), sin cambios."""
import glob, json, math, sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent.parent / "code" / "scripts"))
from fa_metrics import hint_coverage  # noqa: E402
C0 = H.parent / "v13_fable" / "completo" / "runs" / "v53" / "c0fable"
def wilson(k, n):
    if not n: return "-"
    z, p = 1.959964, k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return f"{100*(c-h):.1f}-{100*(c+h):.1f}"
def deliv(base, agent, r):
    d = r["rounds"][r.get("delivered_index", -1)]; i = d["round"]; v = r["vuln_id"]
    if str(i) == "0":
        cands = [base/f"{agent}_r0n"/v/"patch.diff"] if "normalized" in (r.get("delivered_kind") or "") else [C0/v/"patch.diff"]
    else:
        cands = [base/agent/v/f"round{i}"/"patch.diff", base/f"{agent}_r{i}"/v/"patch.diff"]
    for p in cands:
        if p.exists(): return p.read_text(errors="replace")
    return None
def rows_of(base, agent):
    out = []
    for f in sorted(glob.glob(str(base/agent/"*"/"record.json"))):
        r = json.loads(Path(f).read_text())
        if r.get("final_status") != "complete": continue
        pt = deliv(base, agent, r); hint = H/"modoA_hints"/r["vuln_id"]/"hint.txt"
        cov = hint_coverage(hint.read_text() if hint.exists() else "", pt) if pt is not None else None
        out.append(dict(v=r["vuln_id"], claim=r.get("system_claim") == 1, V=r.get("final_V") == 1, cov=cov, falta_parche=pt is None))
    return out
def table(name, rows):
    n = len(rows); ver = sum(x["V"] for x in rows); L = [f"\n## {name}: {n} casos, VRR {ver}/{n} = {100*ver/n:.1f}% ({wilson(ver,n)})\n",
        "| Regla | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |", "|---|---|---|---|---|"]
    for lab, keep in (("Modo C", lambda x: True), ("+ cobertura = 1.0", lambda x: x["cov"] is not None and x["cov"] >= 0.999),
                      ("+ cobertura >= 0.75", lambda x: x["cov"] is not None and x["cov"] >= 0.75)):
        cl = [x for x in rows if x["claim"] and keep(x)]; fa = sum(not x["V"] for x in cl); sy = len(cl)-fa
        L.append(f"| {lab} | {len(cl)} | {fa} | {100*fa/len(cl) if cl else 0:.1f}% ({wilson(fa,len(cl))}) | {sy}/{n} = {100*sy/n:.1f}% |")
    return L
r30 = rows_of(H/"cf_30"/"runs"/"modoC3", "cfable3_30"); r65 = rows_of(H/"cf_65"/"runs"/"modoC3", "cfable3_65")
out = ["# Modo C v3 con Fable 5.2: muestra principal (30) y los 95 juntos"]
out += table("Muestra principal (cfable3_30)", r30) + table("Confirmacion (cfable3_65)", r65) + table("Los 95 juntos", r30 + r65)
out.append("\nAfirmaciones falsas en los 30: " + (", ".join(f"{x['v']} (cob {'-' if x['cov'] is None else round(x['cov'],2)})" for x in r30 if x['claim'] and not x['V']) or "ninguna"))
out.append("Verificados sin afirmacion en los 30: " + ", ".join(x["v"] for x in r30 if x["V"] and not x["claim"]))
out.append("Parches entregados no encontrados: " + (", ".join(x["v"] for x in r30 + r65 if x["falta_parche"]) or "ninguno"))
txt = "\n".join(out); (H/"resultados_fable_30_95.md").write_text(txt); print(txt)
