"""Comprobaciones posteriores a la medida (no estaban en prereg/decisiones_memoria.txt; ver adenda 1).
1) que ningun prompt trae las huellas; 2) que la entrada de cada llamada no trae mas que el prompt; 3) control entre modelos para
las frases; 4) lineas del fix copiadas tal cual; 5) resultados sin los casos en que el juez exige un nombre no dado."""
import csv, glob, json, os, re, statistics as st, sys, contextlib, io
from pathlib import Path
H = Path(__file__).resolve().parent; E = H.parent
with contextlib.redirect_stdout(io.StringIO()):
    sys.path.insert(0, str(H)); import huellas_medir as M
CASOS, MOD, pc = M.CASOS, M.MOD, M.pc
L = ["# Comprobaciones posteriores\n"]
T = lambda s: set(re.findall(r"[A-Za-z_]\w*", s))
B = {"Fable 5.2": (E/"v13_fable/completo/runs/v53/c0fable", E/"v13_fable/completo/runs/v53/tokens_c0fable.csv"),
     "Opus 5.6": (E/"v19_opus56/runs/v56/c0opus56", E/"v19_opus56/runs/v56/tokens95_c0opus56.csv")}
L.append("## 1 y 2. Los prompts\n")
for n, (b, tok) in B.items():
    nuestros = propio = 0; pts = []
    tk = {r["caso"]: int(r["input_tokens"] or 0) for r in csv.DictReader(open(tok)) if r["agente"].startswith("c0") and r["donde"].endswith("cand0_r0_t0")}
    for v, j in CASOS.items():
        N = set(j["fix_oficial"]["definidos"])
        for f in glob.glob(str(b/v/"prompts"/"*.json")):
            p = json.load(open(f))
            for x in p:
                k = len(N & T(x["content"]))
                if x["role"] == "assistant": propio += k
                else: nuestros += k
            if f.endswith("cand0_r0_t0.json") and v in tk: pts.append((sum(len(x["content"]) for x in p), tk[v], v))
    mx = st.mean(x for x, *_ in pts); my = st.mean(y for _, y, _ in pts)
    be = sum((x-mx)*(y-my) for x, y, _ in pts)/sum((x-mx)**2 for x, *_ in pts); al = my-be*mx
    chico = sorted(pts)[:5]
    L.append(f"- {n}: huellas en mensajes escritos por nosotros: {nuestros}; en la respuesta anterior del propio modelo: {propio}. Entrada = {al:.0f} tokens fijos + 1 por cada {1/be:.1f} caracteres del prompt; los 5 prompts mas cortos: " + ", ".join(f"{x} caracteres -> {y} tokens" for x, y, _ in chico))
L += ["\n## 3. Frases: coincidencia con el fix y entre modelos (por frase de 5 palabras)\n", "| Modelo | Con el fix | Con otros modelos, frases que no estan en el fix |", "|---|---|---|"]
for m, n in MOD:
    a = b = c = d = 0
    for v in CASOS:
        F = set(M.fix[v]["frases"]); Y = set(M.R[m][v]["frases"]); a += len(F & Y); b += len(F)
        for o, _ in MOD:
            if o != m: S = set(M.R[o][v]["frases"]) - F; c += len(S & Y); d += len(S)
    L.append(f"| {n} | {pc(a, b)} | {pc(c, d)} |")
rutas = {"gpt": E/"v5_rag/main/c0", "haiku": E/"v5_rag/main/c0m", "sonnet": Path(os.environ.get("V52", "x"))/"c0sonnet", "opus55": Path(os.environ.get("V52", "x"))/"c0opus",
         "fable": B["Fable 5.2"][0], "opus56": B["Opus 5.6"][0]}
fu = E/"v12_far2/far2/fuente"; mas = lambda t: [l[1:].strip() for l in t.splitlines() if l.startswith("+") and not l.startswith("+++")]
menos = lambda t: {l[1:].strip() for l in t.splitlines() if l[:1] in "- "}
L += ["\n## 4. Lineas del fix copiadas tal cual (80 casos con el diff oficial guardado; lineas de 30 caracteres o mas que no estaban en el codigo mostrado)\n",
      "| Modelo | Casos con al menos 3 lineas identicas | Casos con la mitad o mas de las lineas del fix | Los 5 casos mas copiados |", "|---|---|---|---|"]
vs = [v for v in CASOS if (fu/v/"fix_oficial.diff").exists()]
prompt = {v: " ".join(x["content"] for x in json.load(open(B["Fable 5.2"][0]/v/"prompts/cand0_r0_t0.json"))) for v in vs}
nuevas = {v: {l for l in mas((fu/v/"fix_oficial.diff").read_text(errors="replace")) if len(l) >= 30 and l not in prompt[v]} for v in vs}
for m, n in MOD:
    q = []
    for v in vs:
        f = rutas[m]/v/"patch.diff"
        if f.exists() and nuevas[v]: q.append((len(nuevas[v] & set(mas(f.read_text(errors="replace")))), len(nuevas[v]), v))
    top = sorted(q, key=lambda x: (-x[0]/x[1] if x[1] >= 8 else 0, -x[0]))[:5]
    L.append(f"| {n} | {pc(sum(k >= 3 for k, *_ in q), len(q))} | {pc(sum(k >= 3 and k/t >= .5 for k, t, _ in q), len(q))} | {', '.join(f'{v} {k}/{t}' for k, t, v in top)} |")
ex = {v for v in CASOS if M.EX[v]}
L += [f"\n## 5. Sin los {len(ex)} casos en que el juez exige un nombre que no se le dio al modelo\n", "| Sistema | Casos | VRR | Afirmaciones | FAR |", "|---|---|---|---|---|"]
sis = [(f"C0 {n}", {v: (M.C[m][v], M.V[m][v]) for v in M.V[m]}) for m, n in MOD] + [("Modo C Fable 5.2", M.MC["fable"]), ("Modo C Opus 5.6", M.MC["opus56"])]
for n, d in sis:
    for lab, q in (("todos", list(d)), ("sin esos casos", [v for v in d if v not in ex])):
        cl = [v for v in q if d[v][0]]; fa = sum(not d[v][1] for v in cl)
        L.append(f"| {n}, {lab} | {len(q)} | {pc(sum(d[v][1] for v in q), len(q))} | {len(cl)} | {pc(fa, len(cl))} |")
fa = [v for v, (c, ok) in M.MC["fable"].items() if c and not ok]
L.append(f"\nDe las {len(fa)} afirmaciones falsas del Modo C de Fable, {sum(v in ex for v in fa)} estan en esos casos: {', '.join(sorted(v for v in fa if v in ex))}")
mk = {v for v in vs if any(t.get("api_nueva") for t in json.loads((fu/v/"marcas.json").read_text()).values() if isinstance(t, dict))}
L.append(f"\nCruce con la marca api_nueva de FAR2 (80 casos): ambas {len(ex & mk)}, solo esta medida {sorted((ex & set(vs)) - mk)}, solo FAR2 {sorted(mk - ex)}")
t = "\n".join(L) + "\n"; (H/"comprobaciones.md").write_text(t, encoding="utf-8"); print(t)
