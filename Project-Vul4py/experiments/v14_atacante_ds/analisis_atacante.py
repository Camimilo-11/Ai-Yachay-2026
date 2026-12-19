"""Analisis del atacante DeepSeek (prereg/decisiones_atacante.txt + Adenda 1) sobre las 58 afirmaciones del Modo C v3 con Fable.
Oraculo: final_V de los registros cfable3_65. Cobertura: fa_metrics.hint_coverage con la pista del Modo A y el parche entregado
que recibio el atacante (patch_entregado.diff), regla fijada en v4."""
import glob, json, math, sys
from pathlib import Path
H = Path(__file__).resolve().parent
E = H.parent
sys.path.insert(0, str(E.parent / "code" / "scripts"))
from fa_metrics import hint_coverage  # noqa: E402
def wilson(k, n):
    if not n: return "-"
    z, p = 1.959964, k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return f"{100*(c-h):.1f}-{100*(c+h):.1f}"
recs = {}
for f in glob.glob(str(E/"v10_modo_c_v2_v3"/"cf_65"/"runs"/"modoC3"/"cfable3_65"/"*"/"record.json")):
    r = json.loads(Path(f).read_text()); recs[r["vuln_id"]] = r
ids = [x.strip() for x in (E.parent/"prereg"/"atacante_ids.txt").read_text().splitlines() if x.strip()]
A = H/"runs"/"atacante_ds"
rows = []
for v in ids:
    r = recs[v]; val = json.loads((A/v/"validation.json").read_text()); at = json.loads((A/v/"attack.json").read_text())
    hint = E/"v10_modo_c_v2_v3"/"modoA_hints"/v/"hint.txt"
    cov = hint_coverage(hint.read_text() if hint.exists() else "", (A/v/"patch_entregado.diff").read_text(errors="replace"))
    rows.append(dict(v=v, claim=r.get("system_claim")==1, V=r.get("final_V")==1, rompe=bool(val["rompe"]), n=val["n"],
                     rep=val["reproducen"], estr=val["estrictos"], cov=cov, tin=at.get("input_tokens") or 0, tout=at.get("output_tokens") or 0))
N = 65
assert all(x["claim"] for x in rows), "hay casos sin afirmacion"
falsas = [x for x in rows if not x["V"]]; buenas = [x for x in rows if x["V"]]
out = []
P = out.append
P(f"# Atacante DeepSeek v4 Pro sobre las {len(rows)} afirmaciones de Fable (Modo C v3, 65 casos)\n")
P(f"Afirmaciones falsas segun el oraculo: {len(falsas)}; correctas: {len(buenas)}\n")
rf = sum(x["rompe"] for x in falsas); rb = sum(x["rompe"] for x in buenas)
P(f"Sensibilidad (falsas rotas): {rf}/{len(falsas)} = {100*rf/len(falsas):.1f}% ({wilson(rf,len(falsas))})")
P(f"Falsas alarmas (correctas rotas): {rb}/{len(buenas)} = {100*rb/len(buenas):.1f}% ({wilson(rb,len(buenas))})\n")
P("| Regla | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro /65 |\n|---|---|---|---|---|")
for lab, keep in (("Modo C", lambda x: True), ("+ atacante no rompe", lambda x: not x["rompe"]),
                  ("+ cobertura = 1.0", lambda x: x["cov"] is not None and x["cov"] >= 0.999),
                  ("+ atacante y cobertura", lambda x: not x["rompe"] and x["cov"] is not None and x["cov"] >= 0.999)):
    cl = [x for x in rows if keep(x)]; fa = sum(not x["V"] for x in cl); sy = len(cl)-fa
    P(f"| {lab} | {len(cl)} | {fa} | {100*fa/len(cl) if cl else 0:.1f}% ({wilson(fa,len(cl))}) | {sy} = {100*sy/N:.1f}% |")
P("")
P(f"Tests: total {sum(x['n'] for x in rows)}, reproducen {sum(x['rep'] for x in rows)}, estrictos con el fix oficial {sum(x['estr'] for x in rows)}")
P(f"Casos sin ningun test que reproduzca: {sum(x['rep']==0 for x in rows)} ({', '.join(x['v'] for x in rows if x['rep']==0)})")
P(f"Casos rotos con al menos un test estricto: {sum(x['rompe'] and x['estr']>0 for x in rows)}")
P(f"Tokens: entrada {sum(x['tin'] for x in rows):,}, salida {sum(x['tout'] for x in rows):,}\n")
P("## Detalle\n\n| Caso | Oraculo | Rompe | Tests | Reproducen | Estrictos | Cobertura |\n|---|---|---|---|---|---|---|")
for x in sorted(rows, key=lambda x: (x["V"], not x["rompe"], x["v"])):
    P(f"| {x['v']} | {'correcta' if x['V'] else 'FALSA'} | {'si' if x['rompe'] else 'no'} | {x['n']} | {x['rep']} | {x['estr']} | {'-' if x['cov'] is None else round(x['cov'],2)} |")
txt = "\n".join(out); (H/"resultados_atacante.md").write_text(txt); print(txt)
