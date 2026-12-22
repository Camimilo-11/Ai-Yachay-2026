"""Casos nuevos: pipeline (Modo C v3), agente y C0 con Fable 5.2 (prereg/decisiones_casos_nuevos.txt, adenda 6).
Escrito antes de correr ningun modelo en estos casos y probado con una corrida simulada.
uso:  tar xzf nuevos.tgz -C experiments/v16_casos_nuevos ;  python experiments/v16_casos_nuevos/analisis_nuevos.py [--runs <carpeta runs>] [--sin-guardar]"""
import csv, json, math, sys
from collections import Counter
from math import comb
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent.parent / "code" / "scripts"))
from fa_metrics import hint_coverage  # noqa: E402
R = Path(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else H / "runs"
IDS = (R / "nuevos_ids.txt").read_text().split()
YA = {r["vuln_id"] for r in csv.DictReader(open(H / "sorteo_orden.csv")) if (r.get("repo_en_vul4py") or "").strip().lower() == "true"}
leer = lambda f: json.loads(f.read_text(encoding="utf-8"))

def wilson(k, n):
    if not n: return 0.0, 100.0
    z, p = 1.959964, k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*max(0, c-h), 100*min(1, c+h)
def mcnemar(b, c):
    n = b+c
    return 1.0 if n == 0 else min(1.0, 2*sum(comb(n, i) for i in range(min(b, c)+1))/2**n)

C0 = R / "nuevos" / "c0fable"; MC = R / "nuevos_modoC3"; AG = R / "agente_nuevos" / "ccfable"; POC = R / "pocs_nuevos"
PISTA = {v: leer(C0/v/"llm_response.json").get("hint_text", "") for v in IDS if (C0/v/"llm_response.json").exists()}
c0 = {r["caso"]: dict(claim=r["afirma"] == "1", V=r["V_original"] == "1", Vf=r["V_formato"] == "1")
      for r in csv.DictReader(open(R/"nuevos"/"resumen_c0fable.csv")) if r["estado"] == "complete" and r["caso"] in IDS}
pipe, fixes, usd_fix = {}, Counter(), 0.0
for v in IDS:
    f = MC/"cfable3_nuevos"/v/"record.json"
    if not f.exists(): continue
    r = leer(f); fx = [x for x in r["rounds"] if x["round"] > 0]; fixes[v] = len(fx)
    usd_fix += sum((x.get("input_tokens") or 0)*8 + (x.get("output_tokens") or 0)*40 for x in fx)/1e6
    if r.get("final_status") != "complete" or r["rounds"][-1].get("status") == "incomplete": continue   # error de API sin resolver
    d = r["rounds"][r["delivered_index"]]
    p = MC/"cfable3_nuevos"/v/f"round{d['round']}"/"patch.diff" if d["round"] else (
        MC/"cfable3_nuevos_r0n"/v/"patch.diff" if "normalized" in (r.get("delivered_kind") or "") else C0/v/"patch.diff")
    pipe[v] = dict(claim=r["system_claim"] == 1, V=r["final_V"] == 1, cov=hint_coverage(PISTA.get(v, ""), p.read_text(errors="replace")),
                   ronda=d["round"], pruebas=len(r["reproducing_generated_tests"]))
ag, usd_ag, notas = {}, 0.0, {"contaminado": [], "timeout": []}
for v in IDS:
    f = AG/v/"agent.json"
    if not f.exists(): continue
    g = leer(f); e = leer(AG/v/"eval.json") if (AG/v/"eval.json").exists() else {}; usd_ag += g.get("api_equivalent_usd") or 0
    if g.get("contaminado"): notas["contaminado"].append(v)
    if g.get("status") == "timeout": notas["timeout"].append(v)
    if g.get("status") == "error" or (e.get("env_check") or {}).get("healthy") is False or (g.get("patch_lines") and not e): continue
    ag[v] = dict(claim=g["self_claim"] == 1, V=bool(e.get("apply_ok") and e.get("func_ok") and e.get("exploit_ok")))
cob = {v: dict(x, claim=x["claim"] and x["cov"] is not None and x["cov"] >= 0.999) for v, x in pipe.items()}
c0f = {v: dict(claim=x["claim"], V=x["Vf"]) for v, x in c0.items()}
SIS = [("Pipeline, regla principal", pipe), ("Pipeline + cobertura de la pista 1.0 (secundaria)", cob), ("Agente Claude Code", ag),
       ("C0 con formato reparado", c0f), ("C0 original", c0)]

def cifras(d, vs):
    vs = [v for v in vs if v in d]; cl = [v for v in vs if d[v]["claim"]]
    return len(vs), sum(d[v]["V"] for v in vs), len(cl), sum(not d[v]["V"] for v in cl)
def tabla(vs):
    out = ["| Sistema | n | VRR (IC 95%) | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |", "|---|---|---|---|---|---|---|"]
    for nom, d in SIS:
        n, ver, cl, fa = cifras(d, vs); a, b = wilson(ver, n); x, y = wilson(fa, cl)
        out.append(f"| {nom} | {n} | {100*ver/max(n,1):.1f}% ({a:.1f}-{b:.1f}) | {cl} | {fa} | {100*fa/max(cl,1):.1f}% ({x:.1f}-{y:.1f}) | {100*(cl-fa)/max(n,1):.1f}% |")
    return out
def pareado(na, a, nb, b, vs):
    vs = [v for v in vs if v in a and v in b]; f = lambda x: x["claim"] and not x["V"]
    q = lambda t: (sum(t(a[v]) and not t(b[v]) for v in vs), sum(t(b[v]) and not t(a[v]) for v in vs))
    x, y = q(lambda r: r["V"]), q(f)
    return (f"- {na} vs {nb} ({len(vs)} casos). Verificados: solo {na} {x[0]}, solo {nb} {x[1]}, p = {mcnemar(*x):.3f}. "
            f"Afirmaciones falsas: solo {na} {y[0]}, solo {nb} {y[1]}, p = {mcnemar(*y):.3f}")
def hipotesis(nom, d):
    n, ver, cl, fa = cifras(d, IDS); lo, hi = wilson(fa, cl); far = 100*fa/max(cl, 1)
    dic = "se cumple (FAR observada <= 10 %)" if cl and far <= 10 else "descartada (el limite inferior del intervalo supera 10 %)" if lo > 10 else "no concluyente"
    return f"- {nom}: precision de afirmacion {100-far:.1f} % ({100-hi:.1f}-{100-lo:.1f}), {fa} falsas de {cl}. Hipotesis de precision >= 90 %: **{dic}**"

ok = (R/"ids_ok_nuevos.txt").read_text().split(); aqui = set((R/"nuevos"/"oracle_valid.txt").read_text().split())
L = [f"# Casos nuevos: resultados ({len(IDS)} casos)", "",
     f"Validos en la construccion: {len(ok)}. Descartados por el control en la maquina de la corrida: {sorted(set(ok)-aqui) or 'ninguno'}.",
     "Sin resultado completo: " + "; ".join(f"{nom} {[v for v in IDS if v not in d] or 'ninguno'}" for nom, d in (("pipeline", pipe), ("agente", ag), ("C0", c0))) + ".",
     f"Agente: contaminados {notas['contaminado'] or 'ninguno'}; timeouts {notas['timeout'] or 'ninguno'}.", "", "## Todos los casos", ""] + tabla(IDS)
L += ["", "## Hipotesis", "", hipotesis("Regla principal", pipe), hipotesis("Con cobertura de la pista", cob),
      "- Escrito antes de correr: VRR 65-85 %; FAR 12-28 % con la regla principal y 5-20 % con cobertura."]
L += ["", "## Comparaciones pareadas (McNemar exacto)", "", pareado("pipeline", pipe, "agente", ag, IDS) + " (principal)",
      pareado("pipeline", pipe, "C0 con formato", c0f, IDS), pareado("agente", ag, "C0 con formato", c0f, IDS)]
sin = [v for v in IDS if v not in YA]
L += ["", f"## Sin los repositorios que ya estan en Vul4Py ({len(sin)} casos; fuera {[v for v in IDS if v in YA] or 'ninguno'})", ""] + tabla(sin)
if notas["contaminado"]:
    vs = [v for v in IDS if v not in notas["contaminado"]]; L += ["", f"## Sin los casos contaminados del agente ({len(vs)})", ""] + tabla(vs)
val = {v: leer(POC/v/"validation.json") for v in IDS if (POC/v/"validation.json").exists()}
L += ["", "## Pruebas de ataque generadas (Opus 5.5)", "", f"- Casos con pruebas: {len(val)}; con al menos una que reproduce el ataque: {sum(x['reproduces'] > 0 for x in val.values())}; "
      f"con al menos una que ademas pasa con el fix oficial: {sum(x['discriminates'] > 0 for x in val.values())}",
      f"- Correcciones pedidas por el pipeline: {sum(fixes.values())} en {sum(k > 0 for k in fixes.values())} casos"]
L += ["", "## Afirmaciones falsas, para clasificar a mano (incompleto / forma del fix / no se puede decidir)", ""]
F = {nom: {v for v in d if d[v]["claim"] and not d[v]["V"]} for nom, d in (("pipeline", pipe), ("agente", ag), ("C0 con formato", c0f))}
for v in IDS:
    q = [nom for nom, s in F.items() if v in s]
    if q: L.append(f"- {v}: {', '.join(q)}")
usd_c0 = sum(float(r["costo_api_claude_code"] or 0) for r in csv.DictReader(open(R/"nuevos"/"tokens_c0fable.csv")) if r["caso"] in IDS)
tk = [leer(POC/v/"poc.json") for v in IDS if (POC/v/"poc.json").exists()]; usd_poc = sum((t.get("input_tokens") or 0)*4 + (t.get("output_tokens") or 0)*20 for t in tk)/1e6
vp, va = sum(x["V"] for x in pipe.values()), sum(x["V"] for x in ag.values()); tot = usd_c0 + usd_poc + usd_fix
L += ["", "## Costo equivalente de API", "", f"- Pipeline: C0 {usd_c0:.2f} + pruebas de ataque {usd_poc:.2f} + correcciones {usd_fix:.2f} = {tot:.2f} USD; por reparacion verificada {tot/max(vp,1):.2f}",
      f"- Agente: {usd_ag:.2f} USD; por reparacion verificada {usd_ag/max(va,1):.2f}"]
mod = Counter(s.get("model_reported") for v in IDS if (C0/v/"llm_response.json").exists() for s in leer(C0/v/"llm_response.json")["stages"].values() if s.get("status") == "ok")
L.append(f"- Modelo que respondio en C0 (llamadas): {dict(mod)}")
L += ["", "## Caso por caso", "", "| Caso | Pipeline | Ronda | Cobertura | Pruebas que reproducen | Agente | C0 con formato |", "|---|---|---|---|---|---|---|"]
e_ = lambda d, v: "sin resultado" if v not in d else ("verificado" if d[v]["V"] else "no") + (", afirma" if d[v]["claim"] else ", no afirma")
for v in IDS:
    x = pipe.get(v, {}); L.append(f"| {v} | {e_(pipe, v)} | {x.get('ronda', '-')} | {'-' if x.get('cov') is None else format(x['cov'], '.2f')} | {x.get('pruebas', '-')} | {e_(ag, v)} | {e_(c0f, v)} |")
txt = "\n".join(L) + "\n"; print(txt)
if "--sin-guardar" not in sys.argv: (H / "resultados_nuevos.md").write_text(txt, encoding="utf-8")
