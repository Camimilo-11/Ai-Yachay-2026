"""Junta los parches que se van a juzgar en los casos viejos (prereg/decisiones_juez.txt, adenda 3). No juzga nada.

Para cada configuracion y cada caso completo anota si el sistema afirmo, que dijo el juez oficial (A aplica, F pasa las pruebas normales, V verificado)
y el sha256 del parche entregado; si ese parche no aplicaba y v11 le reparo el formato, tambien el del parche normalizado. Todo sale de los registros
que ya estan en este repositorio. Se detiene si no reproduce las cifras publicadas.
uso:  python armar_parches.py       escribe parches95.json y la carpeta parches/ (un .diff por parche distinto que aplica)"""
import csv, hashlib, io, json, re, shutil, sys, tarfile
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent; P = E.parent / "prereg"
IDS = (P/"v5_ids.txt").read_text().split(); MAIN = (P/"main_ids.txt").read_text().split(); CONF = (P/"confirm65_ids.txt").read_text().split()
sha = lambda b: hashlib.sha256(b).hexdigest()
CUERPO, ORIGEN = {}, {}                   # sha -> bytes; sha -> de donde sale (o la ruta en la instancia)
_z = {}
def tgz(ruta):
    if ruta not in _z:
        with tarfile.open(E/ruta) as t: _z[ruta] = {m.name: t.extractfile(m).read() for m in t if m.isfile() and m.name.endswith(("patch.diff", "eval.json", "record.json", "agent.json", ".csv"))}
    return _z[ruta]
def guardar(b, origen):
    if b is None or not b.strip(): return None
    s = sha(b); CUERPO.setdefault(s, b); ORIGEN.setdefault(s, origen); return s
def archivo(ruta): p = E/ruta; return p.read_bytes() if p.exists() else None
def eva(b):
    j = json.loads(b); return dict(A=bool(j.get("apply_ok")), F=bool(j.get("func_ok")), V=bool(j.get("apply_ok") and j.get("func_ok") and j.get("exploit_ok")))
def normalizado(ruta, carpeta, v):
    z = tgz(ruta); e = z.get(f"{carpeta}/{v}/eval.json"); b = z.get(f"{carpeta}/{v}/patch.diff")
    if not e or not b: return None
    e = eva(e); return dict(sha=guardar(b, f"{ruta}:{carpeta}/{v}"), **e) if e["A"] else None
R11, RBC = "v11_reeval_formato/reeval.tgz", "v11_reeval_formato/reeval_bc.tgz"
def de_csv(ruta, grupo, lee, reeval, afirma="C_gen"):
    out = {}
    for r in csv.DictReader(open(E/ruta, encoding="utf-8-sig")):
        if r["group"] != grupo or r["status"] != "complete": continue
        v = r["vuln_id"]; b = lee(v); s = guardar(b, f"{grupo}/{v}")
        if b is not None and r.get("patch_sha256") and sha(b) != r["patch_sha256"]: sys.exit(f"[!] {grupo} {v}: el parche no es el registrado")
        x = dict(afirma=r[afirma] == "1", A=r["A"] == "1", F=r["F"] == "1", V=r["V"] == "1", sha=s)
        if not x["A"]: x["normalizado"] = normalizado(R11, f"runs/reeval/{reeval}", v)
        out[v] = x
    return out
V52 = "v6_newer_models_modeA/registros_v52_modoA.tgz"
S = {"c0_principal": de_csv("v3_main/results.csv", "c0", lambda v: archivo(f"v3_main/final/c0/{v}/patch.diff"), "final_c0"),
     "c0g_principal": de_csv("v3_main/results.csv", "c0g", lambda v: archivo(f"v3_main/final/c0g/{v}/patch.diff"), "final_c0g"),
     "c1_principal": de_csv("v3_main/results.csv", "c1", lambda v: archivo(f"v3_main/final/c1/{v}/patch.diff"), "final_c1", "D_unanimous"),
     "c0_no_usados": de_csv("v4_evigate_confirmation/confirm/results.csv", "c0", lambda v: archivo(f"v4_evigate_confirmation/confirm/c0/{v}/patch.diff"), "confirm_c0"),
     "haiku": de_csv("v5_rag/results.csv", "c0m", lambda v: archivo(f"v5_rag/main/c0m/{v}/patch.diff"), "v5_c0m"),
     "haiku_rag": de_csv("v5_rag/results.csv", "c0mr", lambda v: archivo(f"v5_rag/main/c0mr/{v}/patch.diff"), "v5_c0mr"),
     "opus55_c0": de_csv("v12_far2/entradas/results_v52.csv", "c0opus", lambda v: tgz(V52).get(f"runs/v52/c0opus/{v}/patch.diff"), "v52_c0opus"),
     "opus55_modoA": de_csv("v12_far2/entradas/results_modoA.csv", "aopus", lambda v: tgz(V52).get(f"runs/modoA/aopus/{v}/patch.diff"), "modoA_aopus")}
A = S["opus55_modoA"]
def de_lazo(ruta, carpeta, afirma, patron, reeval):
    """Modos B y C del primer paper: la ronda entregada es la ultima. La ronda 0 es el parche del Modo A."""
    out = {}
    for n, b in tgz(ruta).items():
        if not re.search(rf"(^|/)runs/{carpeta}/[^/]+/record\.json$", n): continue
        r = json.loads(b)
        if r.get("final_status") != "complete": continue
        v, d = r["vuln_id"], r["rounds"][-1]; x = dict(afirma=r.get(afirma) == 1, A=d.get("A") == 1, F=d.get("F") == 1, V=d.get("V") == 1)
        if d["round"] == 0:
            x["sha"] = A[v]["sha"] if v in A else None
            if not x["A"] and v in A: x["normalizado"] = A[v].get("normalizado")
        else:
            q = tgz(patron[0]).get(patron[1].format(v=v, k=d["round"])) if patron[0] else None
            if q is not None and sha(q) != d["patch_sha256"]: sys.exit(f"[!] {carpeta} {v}: el parche no es el registrado")
            x["sha"] = guardar(q, f"{carpeta}/{v} ronda {d['round']}") if q is not None else d["patch_sha256"]
            if q is None: ORIGEN.setdefault(x["sha"], f"instancia:runs/{carpeta}/{v}/round{d['round']}/patch.diff")
            if not x["A"]: x["normalizado"] = normalizado(RBC, f"runs/reeval/{reeval}_r{d['round']}", v)
        out[v] = x
    return out
S["modoC_principal"] = de_lazo("v7_evidence_loops/registros_modoC.tgz", "modoC/copus", "system_claim", (None, ""), "modoC_copus")
S["modoC_no_usados"] = de_lazo("v7_evidence_loops/registros_modoC65.tgz", "modoC65/copus", "system_claim", ("v7_evidence_loops/registros_modoC65.tgz", "runs/modoC65/copus_r{k}/{v}/patch.diff"), "modoC65_copus")
S["modoB_principal"] = de_lazo("v7_evidence_loops/registros_modoB.tgz", "modoB/bopus", "final_claim", ("v7_evidence_loops/registros_auditoria_modoB.tgz", "runs/modoB/bopus/{v}/round{k}/patch.diff"), "modoB_bopus")
# segundo paper: Fable 5.2 solo (con el formato reparado), su pipeline y el agente
F13, F65, F30 = "v13_fable/v53_fable_completo.tgz", "v10_modo_c_v2_v3/modoC3_fable.tgz", "v10_modo_c_v2_v3/modoC3_fable30.tgz"
S["fable_c0"] = {}
for r in csv.DictReader(io.StringIO(tgz(F13)["runs/v53/resumen_c0fable.csv"].decode("utf-8-sig"))):
    if r["estado"] != "complete": continue
    v = r["caso"]; b = tgz(F13).get(f"runs/v53/c0fable/{v}/patch.diff"); e = eva(tgz(F13)[f"runs/v53/c0fable/{v}/eval.json"])
    S["fable_c0"][v] = dict(afirma=r["afirma"] == "1", **e, sha=guardar(b, f"c0fable/{v}"))
    if not e["A"]: S["fable_c0"][v]["normalizado"] = normalizado(F13, "runs/reeval/v53_c0fable", v)
S["fable_pipeline"] = {}
for ruta, car in ((F65, "cfable3_65"), (F30, "cfable3_30")):
    for n, b in tgz(ruta).items():
        if not re.search(rf"(^|/)runs/modoC3/{car}/[^/]+/record\.json$", n): continue
        r = json.loads(b); v = r["vuln_id"]
        if r.get("final_status") != "complete": continue
        d = r["rounds"][r["delivered_index"]]; c0 = S["fable_c0"][v]
        x = dict(afirma=r.get("system_claim") == 1, A=bool(d.get("A")), F=bool(d.get("F")), V=bool(d.get("V")))
        q = c0["sha"] if d["round"] == 0 and "normalized" not in (d.get("kind") or "") else guardar(
            tgz(ruta).get(f"runs/modoC3/{car}/{v}/" + (f"round{d['round']}" if d["round"] else "round0n") + "/patch.diff"), f"{car}/{v} ronda {d['round']}")
        S["fable_pipeline"][v] = dict(**x, sha=q)
ag, ev, pt = {}, {}, {}
for ruta in ("agente_cc.tgz", "agente_reeval.tgz"):
    for n, b in tgz(ruta).items():
        m = re.match(r"runs/agente/ccfable/([^/]+)/(agent\.json|eval\.json|patch\.diff)$", n)
        if m: {"agent.json": ag, "eval.json": ev, "patch.diff": pt}[m[2]][m[1]] = b
S["agente"] = {v: dict(afirma=json.loads(g)["self_claim"] == 1, **eva(ev.get(v, b"{}")), sha=guardar(pt.get(v), f"agente/{v}")) for v, g in ag.items()}

ESPERADO = {"c0_principal": (16, 12, 28), "c0g_principal": (14, 14, 28), "c1_principal": (14, 12, 26), "c0_no_usados": (22, 40, 61), "haiku": (14, 48, 62), "haiku_rag": (13, 45, 58),
            "opus55_c0": (39, 53, 92), "opus55_modoA": (43, 51, 94), "modoC_principal": (19, 7, 26), "modoC_no_usados": (37, 20, 55), "modoB_principal": (27, 2, 29),
            "fable_c0": (None, None, 94), "fable_pipeline": (74, 17, 85), "agente": (44, 21, 65)}
for s, (r, f, a) in ESPERADO.items():
    d = S[s].values(); y = (sum(x["V"] for x in d), sum(x["afirma"] and not x["V"] for x in d), sum(x["afirma"] for x in d))
    if any(q is not None and q != w for q, w in zip((r, f, a), y)): sys.exit(f"[!] {s}: {y} y se esperaba {(r, f, a)}")
vf = lambda x: x["V"] or bool((x.get("normalizado") or {}).get("V"))
if (sum(map(vf, S["fable_c0"].values())), sum(x["afirma"] and not vf(x) for x in S["fable_c0"].values())) != (73, 21): sys.exit("[!] fable_c0 con formato no da 73 y 21")

caso, medir = {}, set()
for s, d in S.items():
    for v, x in d.items():
        for y in (x, x.get("normalizado") or {}):
            if y.get("sha") and y.get("A"): medir.add((v, y["sha"]))
        if x["A"] and not x["sha"]: sys.exit(f"[!] {s} {v}: aplica pero no hay parche")
out = H/"parches"; shutil.rmtree(out, ignore_errors=True); out.mkdir()
M = []
for v, s in sorted(medir):
    if s in CUERPO: (out/f"{s[:16]}.diff").write_bytes(CUERPO[s])
    M.append({"caso": v, "sha256": s, **({"archivo": f"parches/{s[:16]}.diff"} if s in CUERPO else {"instancia": ORIGEN[s].split(":", 1)[1]})})
(H/"parches95.json").write_text(json.dumps({"parches": M, "sistemas": S}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"{len(S)} configuraciones reproducen lo publicado; {len(M)} parches distintos que aplican, {sum('instancia' in m for m in M)} de ellos solo en la instancia; en {len({m['caso'] for m in M})} casos")
