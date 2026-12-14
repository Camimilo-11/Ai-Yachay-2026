"""VRR del Modo B y del Modo C de Opus, original y con el formato reparado (prereg/decisiones_reeval_formato.txt, adenda 1).

Por caso:
  original          V de la ronda final entregada (registro congelado)
  formato_final     la ronda final entregada con su formato reparado (si no aplicaba)
  formato_alguna    alguna ronda (0, 1 o 2) verificada, original o con formato: lectura de la adenda; en el Modo B
                    equivale a lo que habria pasado (el bucle se detiene al verificar); en el Modo C es una cota
                    superior, porque elige la ronda mirando el oraculo
Ronda 0 = Modo A congelado (reevaluado en v11: reeval_modoA_<agente>.csv).
"""
import csv, json, glob, math
from pathlib import Path
H = Path(__file__).resolve().parent
RE = H / "bc/runs/reeval"
R0 = H.parent / "v12_far2/entradas"

def wilson(k, n):
    z, p = 1.959964, k / n; d = 1 + z*z/n; c = (p + z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return f"{100*(c-h):.1f}-{100*(c+h):.1f}"

def load(p):
    return {r["vuln_id"]: r for r in csv.DictReader(open(p))} if Path(p).exists() else {}

MODES = [("Modo B Opus (29, muestra principal)", "modoB", "bopus"), ("Modo B Opus (65)", "modoB", "bopus65"),
         ("Modo C Opus (30)", "modoC", "copus"), ("Modo C Opus (65)", "modoC65", "copus"),
         ("Modo C v2 Opus (65)", "modoC2", "copus2"), ("Modo C Opus + puerta (Cg)", "modoCg", "copus"),
         ("Modo C Opus + tester (Ct)", "modoCt", "copus")]
rows = []
for name, src, ag in MODES:
    recs = [json.load(open(f)) for f in sorted(glob.glob(str(H / f"bc/registros_runs/{src}/{ag}/*/record.json")))]
    recs = [r for r in recs if r.get("final_status") == "complete"]
    if not recs:
        continue
    r0 = load(R0 / f"reeval_modoA_{recs[0].get('from', 'aopus')}.csv")
    fr = {i: load(RE / f"reeval_{src}_{ag}_r{i}.csv") for i in (1, 2)}
    def vf(rec, rd):
        i = rd["round"]
        if rd.get("V") == 1:
            return True
        t = r0 if i == 0 else fr.get(i, {})
        x = t.get(rec["vuln_id"])
        return bool(x and x.get("V") == "1")
    n = len(recs)
    vo = sum(1 for r in recs if r.get("final_V") == 1)
    vfin = sum(1 for r in recs if vf(r, r["rounds"][-1]))
    vany = sum(1 for r in recs if any(vf(r, rd) for rd in r["rounds"]))
    cl = [r for r in recs if (r.get("system_claim") if "system_claim" in r else r.get("final_claim")) == 1]
    fo = sum(1 for r in cl if r.get("final_V") != 1)
    ff = sum(1 for r in cl if not vf(r, r["rounds"][-1]))
    rows.append({"configuracion": name, "casos": n, "VRR_original": f"{vo}/{n} = {100*vo/n:.1f}% ({wilson(vo,n)})",
                 "VRR_formato_final": f"{vfin}/{n} = {100*vfin/n:.1f}% ({wilson(vfin,n)})",
                 "VRR_formato_alguna_ronda": f"{vany}/{n} = {100*vany/n:.1f}% ({wilson(vany,n)})",
                 "reclamos": len(cl), "FAR_original": f"{fo}/{len(cl)} = {100*fo/len(cl):.1f}%" if cl else "",
                 "FAR_formato_final": f"{ff}/{len(cl)} = {100*ff/len(cl):.1f}%" if cl else ""})
cols = list(rows[0])
md = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in rows]
(H / "modos_b_c_formato.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
