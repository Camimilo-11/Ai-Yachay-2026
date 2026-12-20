"""Linea base del agente (Claude Code con Fable 5.2) frente a C0 de Fable y al Modo C v3 de Fable en los 65 casos
(prereg/decisiones_agente_cc.txt). Pareado con McNemar exacto."""
import csv, glob, json, math
from pathlib import Path
from math import comb
H = Path(__file__).resolve().parent; E = H.parent
ids = [x.strip() for x in (E.parent / "prereg" / "confirm65_ids.txt").read_text().splitlines() if x.strip()]
def wilson(k, n):
    if not n: return "-"
    z, p = 1.959964, k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return f"{100*(c-h):.1f}-{100*(c+h):.1f}"
def mcnemar(b, c):
    n = b+c
    return 1.0 if n == 0 else min(1.0, 2*sum(comb(n, i) for i in range(0, min(b, c)+1))/2**n)
ag = {}
for f in glob.glob(str(H/"runs"/"agente"/"ccfable"/"*"/"agent.json")):
    g = json.load(open(f)); d = Path(f).parent; ev = json.load(open(d/"eval.json")) if (d/"eval.json").exists() else {}
    ag[g["vuln_id"]] = dict(claim=g["self_claim"]==1, V=bool(ev.get("apply_ok") and ev.get("func_ok") and ev.get("exploit_ok")),
        A=bool(ev.get("apply_ok")), F=bool(ev.get("func_ok")), S=bool(ev.get("exploit_ok")), claim_text=g["claim_text"],
        calls=g["tool_calls"], secs=g["seconds"], usd=g.get("api_equivalent_usd") or 0, lines=g["patch_lines"],
        tests=g["test_files_touched_excluded"], copy_ref=g.get("copy_ref"),
        env_invalid="environment check failed" in (ev.get("notes") or ""))
c0 = {r["caso"]: dict(claim=r["afirma"]=="1", V=r["V_original"]=="1", Vf=r["V_formato"]=="1")
      for r in csv.DictReader(open(E/"v13_fable"/"completo"/"runs"/"v53"/"resumen_c0fable.csv"))}
mc = {}
for f in glob.glob(str(E/"v10_modo_c_v2_v3"/"cf_65"/"runs"/"modoC3"/"cfable3_65"/"*"/"record.json")):
    r = json.load(open(f))
    if r.get("final_status") == "complete": mc[r["vuln_id"]] = dict(claim=r.get("system_claim")==1, V=r.get("final_V")==1)
assert set(ids) <= set(ag) and set(ids) <= set(c0) and set(ids) <= set(mc), "faltan casos"
out = ["# Linea base: Claude Code como agente con Fable 5.2 (65 casos de confirmacion)\n",
       "| Sistema | VRR | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |", "|---|---|---|---|---|---|"]
def row(name, d, key="V"):
    ver = sum(d[v][key] for v in ids); cl = [v for v in ids if d[v]["claim"]]; fa = sum(not d[v][key] for v in cl)
    out.append(f"| {name} | {ver}/65 = {100*ver/65:.1f}% ({wilson(ver,65)}) | {len(cl)} | {fa} | {100*fa/len(cl) if cl else 0:.1f}% ({wilson(fa,len(cl))}) | {len(cl)-fa}/65 = {100*(len(cl)-fa)/65:.1f}% |")
row("Agente Claude Code (Fable)", ag); row("C0 de Fable (una llamada)", c0); row("C0 de Fable, formato reparado", c0, "Vf"); row("Modo C v3 de Fable (pipeline)", mc)
out.append("\n## Pareado (McNemar exacto)\n")
for name, d in (("C0", c0), ("Modo C v3", mc)):
    b = sum(ag[v]["V"] and not d[v]["V"] for v in ids); c = sum(d[v]["V"] and not ag[v]["V"] for v in ids)
    fb = sum((ag[v]["claim"] and not ag[v]["V"]) and not (d[v]["claim"] and not d[v]["V"]) for v in ids)
    fc = sum((d[v]["claim"] and not d[v]["V"]) and not (ag[v]["claim"] and not ag[v]["V"]) for v in ids)
    out.append(f"- Verificados, agente vs {name}: solo el agente {b}, solo {name} {c}, p = {mcnemar(b,c):.3f}")
    out.append(f"- Afirmaciones falsas, agente vs {name}: solo el agente {fb}, solo {name} {fc}, p = {mcnemar(fb,fc):.3f}")
fail = [v for v in ids if not ag[v]["V"]]
out.append(f"\n## Fallos del agente ({len(fail)})\n")
out.append(f"- Parche no aplica: {sum(not ag[v]['A'] for v in fail)}; rompe funcionales: {sum(ag[v]['A'] and not ag[v]['F'] for v in fail)}; no pasa el exploit: {sum(ag[v]['A'] and ag[v]['F'] and not ag[v]['S'] for v in fail)}")
out.append(f"- Fallos del agente que el Modo C v3 si verifica: {', '.join(v for v in fail if mc[v]['V']) or 'ninguno'}")
out.append(f"- Afirmaciones falsas del agente que el Modo C v3 no afirma: {sum(ag[v]['claim'] and not ag[v]['V'] and not mc[v]['claim'] for v in ids)}")
out.append(f"\n## Proceso\n\n- Afirmo en {sum(ag[v]['claim'] for v in ids)} de 65; linea CLAIM ausente en {sum(ag[v]['claim_text'] is None for v in ids)}; NOT_FIXED en {sum(ag[v]['claim_text']=='NOT_FIXED' for v in ids)}")
out.append(f"- Toco archivos de prueba (excluidos del parche) en {sum(bool(ag[v]['tests']) for v in ids)} casos")
out.append(f"- Copia desde HEAD por falta del commit vulnerable (adenda 2): {sum(ag[v]['copy_ref']=='HEAD' for v in ids)}")
cs = sorted(ag[v]['calls'] for v in ids); ss = sorted(ag[v]['secs'] for v in ids)
out.append(f"- Llamadas a herramientas: mediana {cs[32]}, maximo {cs[-1]}; segundos: mediana {ss[32]:.0f}, maximo {ss[-1]:.0f}; costo equivalente de API {sum(ag[v]['usd'] for v in ids):.2f} USD")
inv = [v for v in ids if ag[v]["env_invalid"]]
out.append(f"\n## Sensibilidad: sin los {len(inv)} casos cuyo control del oraculo fallo en esta sesion ({', '.join(inv)})\n")
out.append("| Sistema | VRR | Afirmaciones | Falsas | FAR (IC 95%) |"); out.append("|---|---|---|---|---|")
keep = [v for v in ids if v not in inv]; n = len(keep)
for name, d in (("Agente", ag), ("C0", c0), ("Modo C v3", mc)):
    ver = sum(d[v]["V"] for v in keep); cl = [v for v in keep if d[v]["claim"]]; fa = sum(not d[v]["V"] for v in cl)
    out.append(f"| {name} | {ver}/{n} = {100*ver/n:.1f}% | {len(cl)} | {fa} | {100*fa/len(cl):.1f}% ({wilson(fa,len(cl))}) |")
txt = "\n".join(out); (H/"resultados_agente.md").write_text(txt); print(txt)
