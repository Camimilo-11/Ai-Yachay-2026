"""Alcance de la memoria: ¿que datos toca? Analisis posterior (prereg/decisiones_memoria.txt, adenda 2).
1) senal fuerte por modelo: huella estricta o 3 o mas lineas nuevas del fix (30 caracteres o mas) copiadas tal cual;
2) VRR y FAR con y sin senal; 3) si las pruebas de ataque generadas copian las pruebas oficiales del exploit.
uso: V52=<runs/v52> POCS=<carpeta con runs/modoC_pocs65 y runs/modoCt_pocs> python alcance.py"""
import ast, contextlib, glob, io, json, os, re, sys, warnings
from pathlib import Path
sys.dont_write_bytecode = True; warnings.filterwarnings("ignore")
H = Path(__file__).resolve().parent; E = H.parent; sys.path.insert(0, str(H))
with contextlib.redirect_stdout(io.StringIO()): import huellas_medir as M
pc, CASOS, MOD = M.pc, M.CASOS, M.MOD
fu = E/"v12_far2/far2/fuente"; V52 = Path(os.environ["V52"]); PO = Path(os.environ["POCS"])
rutas = {"gpt": E/"v5_rag/main/c0", "haiku": E/"v5_rag/main/c0m", "sonnet": V52/"c0sonnet", "opus55": V52/"c0opus",
         "fable": E/"v13_fable/completo/runs/v53/c0fable", "opus56": E/"v19_opus56/runs/v56/c0opus56"}
prompt = {v: " ".join(x["content"] for x in json.load(open(rutas["fable"]/v/"prompts/cand0_r0_t0.json"))) for v in CASOS}
TEST = re.compile(r"(^|/)(tests?|testing|testsuite)(/|\.py$)|(^|/)tests?_[^/]*$|_tests?\.py$|(^|/)conftest\.py$", re.I)
def mas(t, solo_codigo=False):
    out, ok = [], True
    for l in t.splitlines():
        if l.startswith("+++ "): ok = not solo_codigo or (l.endswith(".py") and not TEST.search(l[6:]))
        elif l.startswith("+") and ok: out.append(l[1:].strip())
    return out
def dif(v):
    p = fu/v/"fix_oficial.diff"; p = p if p.exists() else H/"fix_oficial_15"/f"{v}.diff"; return p.read_text(errors="replace")
FL = {v: {l for l in mas(dif(v), True) if len(l) >= 30 and l not in prompt[v]} for v in CASOS}
def copia(m, v):
    f = rutas[m]/v/"patch.diff"; return len(FL[v] & set(mas(f.read_text(errors="replace")))) if f.exists() else 0
SE = {m: {v for v in CASOS if M.rep(m, v, M.HU[v]) or copia(m, v) >= 3} for m, _ in MOD}
L = ["# Alcance de la memoria\n", "## 1. Casos con senal fuerte de haber recordado el fix, y resultados con y sin ella\n",
     "| Sistema | Casos con senal | VRR con senal | VRR sin senal | FAR con senal | FAR sin senal | FAR, todos |", "|---|---|---|---|---|---|---|"]
sis = []
for m, n in MOD:
    sis.append((f"{n} solo (C0, formato reparado)", m, {v: (M.C[m][v], M.V[m][v]) for v in M.V[m]}))
    if m in M.MC: sis.append((f"{n}, pipeline", m, M.MC[m]))
op = {}
for f in glob.glob(str(E/"v10_modo_c_v2_v3/c3_65/runs/modoC3/copus3_65/*/record.json")):
    r = json.load(open(f)); op[r["vuln_id"]] = (r.get("system_claim") == 1, r.get("final_V") == 1)
sis.append(("Opus 5.5, pipeline (65)", "opus55", op))
for n, m, d in sis:
    g = lambda q: (sum(d[v][1] for v in q), len(q)); h = lambda q: (sum(d[v][0] and not d[v][1] for v in q), sum(d[v][0] for v in q))
    a = [v for v in d if v in SE[m]]; b = [v for v in d if v not in SE[m]]
    L.append(f"| {n} | {pc(len(a), len(d))} | {pc(*g(a))} | {pc(*g(b))} | {pc(*h(a))} | {pc(*h(b))} | {pc(*h(list(d)))} |")

# --- 3. pruebas de ataque
def piezas(src, nombres=None):
    """cadenas (10+ caracteres) y lineas (30+) de un archivo de pruebas; con nombres, solo de esas funciones y sus decoradores"""
    try: t = ast.parse(src)
    except SyntaxError: return set(), set()
    nodos = [x for x in ast.walk(t) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name in nombres] if nombres is not None else [t]
    cad, lin, ls = set(), set(), src.splitlines()
    for nodo in nodos:
        doc = {id(x.body[0].value) for x in ast.walk(nodo) if isinstance(x, (ast.FunctionDef, ast.ClassDef, ast.Module)) and x.body and isinstance(x.body[0], ast.Expr)}
        for x in ast.walk(nodo):
            if isinstance(x, ast.Constant) and id(x) not in doc and isinstance(x.value, (str, bytes)):
                s = x.value if isinstance(x.value, str) else x.value.decode("latin-1")
                cad |= {q.strip() for q in s.splitlines() if len(q.strip()) >= 10}
        a, b = (1, len(ls)) if nombres is None else (min([nodo.lineno] + [d.lineno for d in nodo.decorator_list]), nodo.end_lineno)
        lin |= {l.strip() for l in ls[a-1:b] if len(l.strip()) >= 30 and not re.match(r"\s*(import|from|#|def |\"\"\"|@pytest)", l)}
    return cad, lin
def textos(x): return [x] if isinstance(x, str) else [s for y in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else []) for s in textos(y)]
adv = {f.stem: "\n".join(textos(json.load(open(f)))) for f in (E/"v10_modo_c_v2_v3/adv65/modoC_adv65").glob("*.json")}
of = {}
for v in adv:
    d = fu/v
    if not (d/"discriminantes.txt").exists(): continue
    nom = {re.sub(r"\[.*", "", x.split("::")[-1]) for x in (d/"discriminantes.txt").read_text().splitlines() if x.strip()}
    c, l = set(), set()
    for f in (d/"tests").rglob("*.py"): a, b = piezas(f.read_text(errors="replace"), nom); c |= a; l |= b
    visto = prompt[v] + adv[v]; of[v] = ({x for x in c if x not in visto}, {x for x in l if x not in visto})
aut = {"Opus 5.5 (el del pipeline)": PO/"runs/modoC_pocs65/{}/test_vul4py_poc.py", "DeepSeek V4 Pro (atacante)": E/"v14_atacante_ds/runs/atacante_ds/{}/test_vul4py_attack.py",
       "Sonnet 5.5 (tester)": PO/"runs/modoCt_pocs/{}/test_vul4py_poc.py"}
G, ej = {}, []
for n, p in aut.items():
    G[n] = {}
    for v in of:
        f = Path(str(p).format(v))
        if f.exists(): a, b = piezas(f.read_text(errors="replace")); G[n][v] = (a & of[v][0], b & of[v][1])
L += [f"\n## 2. Pruebas de ataque generadas frente a las pruebas oficiales del exploit ({len(of)} de los 65 casos, con las pruebas oficiales guardadas)\n",
      "Cadenas de 10 caracteres o mas y lineas de 30 o mas, identicas a las de las pruebas oficiales y que no estan ni en el aviso ni en el codigo que se mostro.\n",
      "| Quien escribe la prueba | Casos | Con alguna cadena identica | Con alguna linea identica | Con 3 o mas piezas identicas |", "|---|---|---|---|---|"]
def fila(n, q): x = [G[n][v] for v in q]; k = len(x); L.append(f"| {n} | {k} | {pc(sum(bool(a) for a, _ in x), k)} | {pc(sum(bool(b) for _, b in x), k)} | {pc(sum(len(a | b) >= 3 for a, b in x), k)} |")
for n in aut: fila(n, list(G[n]))
com = [v for v in of if all(v in G[n] for n in list(aut)[:2])]; L.append(f"\nEn los {len(com)} casos que tienen Opus 5.5 y DeepSeek:\n\n| Quien escribe la prueba | Casos | Con alguna cadena identica | Con alguna linea identica | Con 3 o mas piezas identicas |\n|---|---|---|---|---|")
for n in list(aut)[:2]: fila(n, com)
n = list(aut)[0]
L.append("\nEjemplos de Opus 5.5:\n")
for v, (a, b) in sorted(G[n].items(), key=lambda x: -len(x[1][0] | x[1][1]))[:8]: L.append(f"- {v} ({len(a | b)}): " + "; ".join(f"`{x[:70]}`" for x in sorted(a | b, key=len, reverse=True)[:3]))
MP = {v for v, (a, b) in G[n].items() if a or b}
L += ["\n## 3. Pipeline segun si la prueba de ataque copia algo de la prueba oficial\n", "| Pipeline | FAR con copia | FAR sin copia |", "|---|---|---|"]
for nom, d in (("Fable 5.2", M.MC["fable"]), ("Opus 5.6", M.MC["opus56"]), ("Opus 5.5", op)):
    h = lambda q: (sum(d[v][0] and not d[v][1] for v in q), sum(d[v][0] for v in q)); L.append(f"| {nom} | {pc(*h([v for v in G[n] if v in MP and v in d]))} | {pc(*h([v for v in G[n] if v not in MP and v in d]))} |")
t = "\n".join(L) + "\n"; (H/"alcance.md").write_text(t, encoding="utf-8"); print(t)
