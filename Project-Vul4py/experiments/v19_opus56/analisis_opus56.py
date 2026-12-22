"""Opus 5.6 como reparador, C0 y Modo C v3, en los 95 casos (prereg/decisiones_opus56.txt y adenda 1).
Escrito antes de abrir resultados de Opus 5.6 y probado con los datos de Fable (--prueba).
uso:  tar xzf opus56_95.tgz -C experiments/v19_opus56 ;  python analisis_opus56.py
      python analisis_opus56.py --prueba      (usa a Fable en el lugar de Opus 5.6; no escribe el resultado)"""
import csv, glob, json, math, sys
from math import comb
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent; P = E.parent / "prereg"; V10 = E / "v10_modo_c_v2_v3"
sys.path.insert(0, str(E.parent / "code" / "scripts"))
from fa_metrics import hint_coverage  # noqa: E402
PRUEBA = "--prueba" in sys.argv
ids = lambda f: [x.strip() for x in (P / f).read_text().splitlines() if x.strip()]
I65, I30 = ids("confirm65_ids.txt"), ids("main_ids.txt")
F53 = E / "v13_fable" / "completo" / "runs" / "v53"
FAB = dict(c0=F53 / "c0fable", res=F53 / "resumen_c0fable.csv", tok=F53 / "tokens_c0fable.csv", precio=(8, 40),
           mc=[(V10 / "cf_65/runs/modoC3", "cfable3_65"), (V10 / "cf_30/runs/modoC3", "cfable3_30")])
R = H / "runs"
O56 = FAB if PRUEBA else dict(c0=R / "v56/c0opus56", res=R / "v56/resumen95_c0opus56.csv", tok=R / "v56/tokens95_c0opus56.csv",
                              precio=(4, 20), mc=[(R / "modoC3", "copus56_65"), (R / "modoC3", "copus56_30")])
O55 = dict(c0=None, mc=[(V10 / "c3_65/runs/modoC3", "copus3_65")])

def wilson(k, n):
    if not n: return "-"
    z, p = 1.959964, k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return f"{100*(c-h):.1f}-{100*(c+h):.1f}"
def mcnemar(b, c):
    n = b+c
    return 1.0 if n == 0 else min(1.0, 2*sum(comb(n, i) for i in range(min(b, c)+1))/2**n)
def entregado(base, agent, r, c0):
    d = r["rounds"][r.get("delivered_index", -1)]; i, v = d["round"], r["vuln_id"]
    if str(i) == "0":
        ps = [base/f"{agent}_r0n"/v/"patch.diff"] if "normalized" in (r.get("delivered_kind") or "") else ([c0/v/"patch.diff"] if c0 else [])
    else:
        ps = [base/agent/v/f"round{i}"/"patch.diff", base/f"{agent}_r{i}"/v/"patch.diff"]
    return next((p.read_text(errors="replace") for p in ps if p.exists()), None)
def modo_c(S):
    out = {}
    for base, agent in S["mc"]:
        for f in glob.glob(str(base/agent/"*"/"record.json")):
            r = json.loads(Path(f).read_text())
            if r.get("final_status") != "complete": continue
            v = r["vuln_id"]; pt = entregado(base, agent, r, S["c0"]); h = V10/"modoA_hints"/v/"hint.txt"
            pin, pout = S.get("precio", (0, 0)); fix = [x for x in r["rounds"] if x["round"] > 0]
            out[v] = dict(claim=r.get("system_claim") == 1, V=r.get("final_V") == 1, fixes=len(fix),
                          cov=hint_coverage(h.read_text() if h.exists() else "", pt) if pt is not None else None,
                          usd=sum((x.get("input_tokens") or 0)*pin + (x.get("output_tokens") or 0)*pout for x in fix)/1e6)
    return out
def c0(S):
    return {r["caso"]: dict(claim=r["afirma"] == "1", V=r["V_original"] == "1", Vf=r["V_formato"] == "1")
            for r in csv.DictReader(open(S["res"])) if r["estado"] == "complete"}
def resumen(d, vs, key="V", keep=lambda x: True):
    n = len(vs); ver = sum(d[v][key] for v in vs); cl = [v for v in vs if d[v]["claim"] and keep(d[v])]; fa = sum(not d[v][key] for v in cl)
    if not n: return "| - | - | - | - | - |"
    return (f"| {ver}/{n} = {100*ver/n:.1f}% ({wilson(ver,n)}) | {len(cl)} | {fa} | {100*fa/len(cl) if cl else 0:.1f}% ({wilson(fa,len(cl))}) "
            f"| {len(cl)-fa}/{n} = {100*(len(cl)-fa)/n:.1f}% |")
COB = lambda x: x.get("cov") is not None and x["cov"] >= 0.999
f_ = lambda x: x["claim"] and not x["V"]
def pareado(na, a, nb, b, vs):
    vs = [v for v in vs if v in a and v in b]
    q = lambda t: (sum(t(a[v]) and not t(b[v]) for v in vs), sum(t(b[v]) and not t(a[v]) for v in vs))
    x, y = q(lambda r: r["V"]), q(f_)
    return [f"- {na} vs {nb} ({len(vs)} casos). Verificados: solo {na} {x[0]}, solo {nb} {x[1]}, p = {mcnemar(*x):.3f}. "
            f"Afirmaciones falsas: solo {na} {y[0]}, solo {nb} {y[1]}, p = {mcnemar(*y):.3f}"]
A = "Fable (prueba)" if PRUEBA else "Opus 5.6"
o0, om, f0, fm, m55 = c0(O56), modo_c(O56), c0(FAB), modo_c(FAB), modo_c(O55)
L = [f"# {A} como reparador: C0 y Modo C v3 (exploratorio, casos ya usados)"]
falt = {k: [v for v in I65+I30 if v not in d] for k, d in (("C0", o0), ("Modo C", om))}
L.append(f"\nCasos sin resultado completo: C0 {falt['C0'] or 'ninguno'}; Modo C {falt['Modo C'] or 'ninguno'}")
for nombre, vs in (("Confirmacion, 65 casos (principal)", I65), ("Muestra principal, 30 casos", I30), ("Los 95 juntos", I65+I30)):
    L += [f"\n## {nombre}\n", "| Sistema | VRR (IC 95%) | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |", "|---|---|---|---|---|---|"]
    filas = [(f"C0, {A}", o0, "V", None), (f"C0, {A}, formato reparado", o0, "Vf", None), ("C0, Fable 5.2", f0, "V", None),
             (f"Modo C v3, {A}", om, "V", None), ("Modo C v3, Fable 5.2", fm, "V", None)]
    if vs == I65: filas.append(("Modo C v3, Opus 5.5", m55, "V", None))
    filas += [(f"Modo C v3 + cobertura 1.0, {A}", om, "V", COB), ("Modo C v3 + cobertura 1.0, Fable 5.2", fm, "V", COB)]
    for n, d, k, keep in filas:
        L.append(f"| {n} {resumen(d, [v for v in vs if v in d], k, keep or (lambda x: True))}")
    L.append("\nPareado, McNemar exacto:\n")
    L += pareado(f"Modo C {A}", om, "Modo C Fable", fm, vs) + pareado(f"C0 {A}", o0, "C0 Fable", f0, vs) + pareado(f"Modo C {A}", om, f"C0 {A}", o0, vs)
    if vs == I65: L += pareado(f"Modo C {A}", om, "Modo C Opus 5.5", m55, vs)
T = [v for v in I65+I30 if v in om]
L.append("\n## Afirmaciones falsas del Modo C\n")
a, b = {v for v in T if f_(om[v])}, {v for v in T if v in fm and f_(fm[v])}
for n, s in ((f"Las cometen {A} y Fable", a & b), (f"Solo {A}", a-b), ("Solo Fable", b-a)): L.append(f"- {n} ({len(s)}): {', '.join(sorted(s)) or 'ninguna'}")
cla = V10.parent / "v15_revision_falsas" / "clasificacion.csv"
if cla.exists():
    rows = list(csv.DictReader(open(cla, encoding="utf-8-sig"))); ks = list(rows[0])
    kc = next((k for k in ks if "clas" in k.lower() or "categ" in k.lower() or "tipo" in k.lower()), None); ki = next((k for k in ks if "caso" in k.lower() or "cve" in k.lower() or "vuln" in k.lower()), ks[0])
    if kc:
        m = {r[ki]: r[kc] for r in rows}; L.append("- Clasificacion previa (v15) de las compartidas: " + "; ".join(f"{v}: {m.get(v,'?')}" for v in sorted(a & b)))
L.append("\n## Costo (equivalente de API) y modelo que respondio\n")
def costo(S, d, n):
    t = [r for r in csv.DictReader(open(S["tok"])) if r["agente"].startswith("c0") and r["caso"] in d]
    c = sum(float(r["costo_api_claude_code"] or 0) for r in t); g = sum(d[v]["usd"] for v in d); ver = sum(d[v]["V"] for v in d)
    L.append(f"- {n}: C0 {c:.2f} USD (Claude Code) + correcciones {g:.2f} USD (lista, sin descuento de cache) = {c+g:.2f}; por caso {(c+g)/len(d):.2f}; por reparacion verificada {(c+g)/ver:.2f}. Correcciones: {sum(d[v]['fixes'] for v in d)}")
    return t
to = costo(O56, om, A); costo(FAB, fm, "Fable 5.2")
otros = sorted({r["caso"] for r in to if r["modelo_que_respondio"] not in ("claude-opus-5-6", "claude-fable-5-2" if PRUEBA else "claude-opus-5-6")})
L.append(f"- C0: casos en que respondio otro modelo: {len(otros)} {otros or ''}")
log = R / "opus56.log"
if log.exists() and not PRUEBA:
    s = [x.strip() for x in log.read_text(errors="replace").splitlines() if "answered by" in x and "[answered by claude-opus-5-6" not in x]
    L.append(f"- Correcciones: avisos de otro modelo en el registro: {len(s)}" + "".join(f"\n  - {x}" for x in s[:20]))
txt = "\n".join(L) + "\n"; print(txt)
if not PRUEBA: (H / "resultados_opus56.md").write_text(txt)
