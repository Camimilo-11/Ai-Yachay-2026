#!/usr/bin/env python3
"""complementos.py -- las dos cuentas descriptivas que las reglas de la v28 dejan fuera del analisis principal (prereg/decisiones_entorno.txt, parte 2).
Usa las funciones de la v20 y de la v26 sin cambiarlas. No llama a ningun modelo. Escrito antes de ver ningun resultado.

uso:  python complementos.py memoria      la medida de la v20 en el primer parche de los casos nuevos (necesita git y red hacia GitHub)
      python complementos.py estrictas    que tan estrictas son las pruebas oficiales y el juez independiente en los casos nuevos
Escriben resultados_memoria.md y resultados_estrictas.md. lectura_estricto.csv (caso, pieza, lectura, motivo) se llena a mano despues de medir."""
import contextlib, csv, io, json, subprocess, sys, tarfile, tempfile
from math import comb
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent; E = H.parent
sys.path[:0] = [str(E / "v20_memoria"), str(E / "v26_juez_estricto")]


def fisher(a, b, c, d):
    n, r, k = a+b+c+d, a+b, a+c; p = lambda x: comb(r, x)*comb(n-r, k-x)/comb(n, k); p0 = p(a)
    return min(1.0, sum(p(x) for x in range(max(0, k-(n-r)), min(r, k)+1) if p(x) <= p0*(1+1e-9)))


def memoria():
    with contextlib.redirect_stdout(io.StringIO()): import huellas_medir as M
    def cuenta(casos):                       # la misma de huellas_nuevos.py, que no se puede importar sin que corra
        out = {}
        for lab, S in (("Huella estricta (principal)", lambda f: M.estricta(f["definidos"])), ("Huella amplia", lambda f: set(f["definidos"]))):
            q = [(S(j["fix_oficial"]), set((j["modelos"].get("fable") or M.vac)["identificadores"])) for j in casos]; q = [x for x in q if x[0]]
            out[lab + ", casos"] = (sum(bool(a & b) for a, b in q), len(q)); out[lab + ", nombres"] = (sum(len(a & b) for a, b in q), sum(len(a) for a, _ in q))
        q = [(set(j["fix_oficial"]["frases"]), set((j["modelos"].get("fable") or M.vac)["frases"])) for j in casos]; q = [x for x in q if x[0]]
        out["Frases copiadas, casos"] = (sum(bool(a & b) for a, b in q), len(q)); return out
    f = H / "huellas_nuevos10.json"
    if not f.exists():
        with tempfile.TemporaryDirectory() as t:
            with tarfile.open(H / "entorno.tgz") as z:
                z.extractall(t, filter="data", members=[m for m in z if m.name == "runs/ent/ent_ids_N.txt" or m.name.startswith("runs/ent/c0fable/") and m.name.endswith("/patch.diff")])
            ids = Path(t, "runs/ent/ent_ids_N.txt"); faltan = [v for v in ids.read_text().split() if not Path(t, "runs/ent/c0fable", v, "patch.diff").exists()]
            if faltan: sys.exit(f"[!] sin parche: {faltan}")
            print(subprocess.run([sys.executable, str(E/"v20_memoria/huellas_extraer.py"), str(H/"casos.csv"), f"{t}/json", f"{t}/trabajo", "--ids", str(ids), f"fable={t}/runs/ent/c0fable/{{id}}/patch.diff"], capture_output=True, text=True, check=True).stdout)
            J = [json.loads(p.read_text()) for p in sorted(Path(t, "json").glob("*.json"))]
        if len(J) != len(set(j["id"] for j in J)) or not J or any(j["modelos"].get("fable") is None for j in J): sys.exit("[!] la extraccion quedo incompleta; relanza")
        f.write_text(json.dumps(J, indent=1, ensure_ascii=False), encoding="utf-8")
    diez, v24 = json.loads(f.read_text(encoding="utf-8")), json.loads((E/"v20_memoria/huellas_nuevos24.json").read_text(encoding="utf-8"))
    G = [cuenta(list(M.CASOS.values())), cuenta(v24), cuenta(diez), cuenta(v24 + diez)]
    L = ["# Nombres del arreglo oficial en el primer parche de Fable 5.2\n", f"La medida de la v20. Los {len(diez)} casos nuevos de la v28 y los {len(v24)} de la v16 se arreglaron despues del corte de Fable: ahi un nombre igual es coincidencia o sale del codigo, no memoria.\n",
         f"| Medida | 95 casos viejos | {len(v24)} de la v16 | {len(diez)} de la v28 | {len(v24) + len(diez)} juntos | Fisher exacto, dos colas, viejos contra juntos |", "|---|---|---|---|---|---|"]
    for k in G[0]:
        (a, n), (c, r) = G[0][k], G[3][k]
        L.append(f"| {k} | " + " | ".join(M.pc(*g[k]) for g in G) + f" | {f'p = {fisher(a, n-a, c, r-c):.4f}' if k.endswith('casos') and r else 'no se prueba'} |")
    L += ["\n## Caso por caso\n", "| Caso | Nombres que inventa el arreglo oficial | Los que escribio Fable | Frases del arreglo / copiadas |", "|---|---|---|---|"]
    for j in diez:
        s, m = M.estricta(j["fix_oficial"]["definidos"]), j["modelos"]["fable"]
        L.append(f"| {j['id']} | {', '.join(sorted(s)) or '—'} | {', '.join(sorted(s & set(m['identificadores']))) or '—'} | {len(j['fix_oficial']['frases'])} / {len(set(j['fix_oficial']['frases']) & set(m['frases']))} |")
    return "\n".join(L) + "\n"


def estrictas():
    import analisis_estricto as X
    D = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((H/"disfraz").glob("*.json"))]
    ids = set((H/"elegidos.txt").read_text().split()); D = [d for d in D if d["caso"] in ids and d["modos"]["control"]["pasa"]]
    no = lambda k: [d["caso"] for d in D if not d["modos"][k]["pasa"]]
    L = ["# Que tan estrictas son las pruebas en los casos nuevos\n", "## Las pruebas oficiales contra su propio arreglo con otra forma\n", "Es el mismo arreglo oficial, con otros nombres y otros mensajes; lo que hace no cambia.\n",
         "| Que cambia | Lo rechazan | Casos |", "|---|---|---|"]
    L += [f"| {t} | {X.pc(len(no(k)), len(D))} | {', '.join(no(k)) or '—'} |" for k, t in (("nombres", "solo los nombres"), ("mensajes", "solo los mensajes"), ("ambos", "los dos"))]
    sin = [d["caso"] for d in D if not d["nombres"] and not d["nombres_ajenos"] and not d["mensajes"]]
    L += ["", f"En {len(sin)} de {len(D)} el arreglo oficial no trae nombres ni mensajes propios que cambiar: {', '.join(sin) or '—'}.\n"]
    F, info = X.leer(H/"estricto_entorno.tgz"); f = H/"lectura_estricto.csv"; lec = {}
    if f.exists():
        lec = {(r["caso"], int(r["pieza"])): r["lectura"] for r in csv.DictReader(open(f, encoding="utf-8"))}; assert set(lec.values()) <= set(X.LECTURAS), "lectura desconocida"
        assert set(lec) == {(x["caso"], x["pieza"]) for x in F if x["leer"]}, "la lectura no es la de los sorteados"
    t, _ = X.informe(F, info, lec, None, f"los {len(info['casos'])} casos nuevos de la v28")
    return "\n".join(L) + "\n" + t.replace("# Que tan", "## Arreglos incompletos. Que tan", 1).replace("\n## ", "\n### ")


if __name__ == "__main__":
    que = sys.argv[1] if len(sys.argv) == 2 else ""
    if que not in ("memoria", "estrictas"): sys.exit(__doc__)
    texto = globals()[que](); print(texto)
    (H/f"resultados_{que}.md").write_text(texto, encoding="utf-8", newline="\n")
