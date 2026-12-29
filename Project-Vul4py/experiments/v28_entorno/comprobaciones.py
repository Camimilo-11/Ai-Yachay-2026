#!/usr/bin/env python3
"""comprobaciones.py -- los casos que deciden, revisados a mano DESPUES de ver los resultados de la v28. No reemplaza a analisis_entorno.py, que se fijo antes:
dice cuanto cambian sus cuentas si se corrigen dos veredictos que dependen de la maquina y se quita un caso al que le faltaba un paquete. No llama a ningun modelo.

uso:  python comprobaciones.py      lee entorno.tgz, ../v21_juez/juez.tgz y comprobaciones.json, y escribe resultados_comprobaciones.md"""
import copy, json, sys, tarfile, tempfile
import xml.etree.ElementTree as T
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import analisis_entorno as A

RELOJ, RUIDO, TEXTO, FALTABA = "CVE-2026-132275", "CVE-2026-68520", "CVE-2026-69138", "CVE-2026-75515"


def tiempos(tgz, dentro, prueba):
    """Lo que tardo una prueba del juez en cada vez, y el sha256 del parche medido."""
    with tarfile.open(tgz) as z:
        N = [n for n in z.getnames() if f"/medicion/logs/{dentro}/{RELOJ}/vez" in n and n.endswith(".junit.xml")]
        s = [float(t.get("time")) for n in sorted(N) for t in T.fromstring(z.extractfile(n).read()).iter("testcase") if t.get("name") == prueba]
        j = json.loads(z.extractfile(next(n for n in z.getnames() if n.endswith(f"/medicion/{dentro}/{RELOJ}.json"))).read())
    return s, j["parche_sha256"], j["ataque_ok"]


def pon(c, k, **v):
    """Cambia lo que se anoto de un nivel en un caso, en todos los sitios donde se usa."""
    for x in [c[k]] + ([c["n4_vueltas"][0], c["n2_vueltas"][0]] if k == "n1" else []):
        x.update(v); x["bien"] = bool(x["proyecto"] and x["cierra"] and x["uso"])


def main():
    with tempfile.TemporaryDirectory() as t:
        with tarfile.open(H / "entorno.tgz") as z:
            z.extractall(t, filter="data", members=[m for m in z if "/logs/" not in m.name])
        C = A.cargar(Path(t) / "runs")
    base, caso = A.analizar(C), lambda X, v: next(c for c in X if c["caso"] == v)
    s21, h21, ok21 = tiempos(H.parent / "v21_juez/juez.tgz", "c0", "test_attack_5"); s28, h28, ok28 = tiempos(H / "entorno.tgz", "n1", "test_attack_5"); s4, _, _ = tiempos(H / "entorno.tgz", "n4_r1", "test_attack_5")
    assert h21 == h28 and ok21 and not ok28, "el caso del reloj no es como se describe"
    aqui = json.loads((H / "comprobaciones.json").read_text(encoding="utf-8"))
    R = copy.deepcopy(C); pon(caso(R, RELOJ), "n1", cierra=True); pon(caso(R, RELOJ), "n4", cierra=True); reloj = A.analizar(R)
    G = copy.deepcopy(R); pon(caso(G, RUIDO), "n2", proyecto=True, oficial=True); ruido = A.analizar(G)
    sin = A.analizar([c for c in G if c["caso"] != FALTABA])
    n1 = [c for c in C if c["n1"]["afirma"] and c["n1"]["bien"] is not None]
    abiertas = [c["caso"] for c in n1 if not caso(R, c["caso"])["n1"]["cierra"]]
    f = lambda x: ", ".join(f"{y:.1f}" for y in x)
    fila = lambda n, r: (f"| {n} | {A.pct(r['H1']['k'], r['H1']['n'])}: {'se cumple' if r['H1']['se_cumple'] else 'no se cumple'} | {r['H2']['modo_b']} y {r['H2']['insistir']} de {r['H2']['casos']} | "
                         f"{r['H2']['bien']['modo_b']} y {r['H2']['bien']['insistir']} de {r['H2']['bien']['casos']} (p = {r['H2']['bien']['p']:.3f}) | {len(r['insistir_en_buenos']['se_dañan'])} de {r['insistir_en_buenos']['casos']} | "
                         f"{r['H3']['forma']} de {r['H3']['correcciones']} ({100*r['H3']['ic'][0]:.0f}-{100*r['H3']['ic'][1]:.0f} %) |")
    L = ["# Los casos que deciden, revisados a mano\n", "Generado por `comprobaciones.py`. Se hizo despues de ver los resultados: no reemplaza al analisis fijado antes, dice cuanto depende de tres casos.\n",
         "| Cuenta | H1, Fable solo no esta bien | H2, pasan las oficiales: viendo e insistiendo | Lo mismo, bien segun el juez | Insistir daña | H3, correcciones solo de forma |", "|---|---|---|---|---|---|",
         fila("Como se fijo antes", base), fila(f"Con {RELOJ} segun la primera medicion", reloj), fila(f"Y ademas {RUIDO} sin el ruido de la PC", ruido), fila(f"Y ademas sin {FALTABA}, al que le faltaba un paquete", sin), "",
         f"## {RELOJ}: decide el reloj\n",
         f"El ataque 5 del juez da 20 segundos para terminar. El mismo parche de Fable solo (sha256 {h28[:12]}...) tardo {f(s21)} s en la v21, y paso; en la v28, en la misma PC, no termino en 20 s las {len(s28)} veces. "
         f"En otra maquina, con las mismas versiones, tarda {aqui['svglib']['n1_ataque5_s']} s y pasa las {aqui['svglib']['pasan']} pruebas del juez; el del nivel 4, {aqui['svglib']['n4_ataque5_s']} s y tambien. El arreglo oficial, {aqui['svglib']['oficial_ataque5_s']} s. "
         "El parche pone un tope al trabajo, pero un tope alto: gasta unas tres veces mas que el oficial. No es una falla abierta clara ni un arreglo igual de bueno.\n",
         f"## {RUIDO}: ruido de la PC\n", f"Al insistir quedaron fallando 5 pruebas del proyecto que miden el procesador y la memoria de la maquina ({', '.join(aqui['glances']['fallaron_en_la_pc'])}). El cambio de esa vuelta no toca nada de eso. "
         f"En otra maquina, con el mismo parche, pasan las {aqui['glances']['pasan']} pruebas del proyecto. Insistir no daño ese arreglo.\n",
         f"## {TEXTO}: un texto\n", "El parche cierra la falla. Lo rechazan 2 pruebas del proyecto porque cambio un mensaje de error por otro que ya existia en el archivo.\n",
         "## Lo que queda abierto de verdad en Fable solo\n", f"{A.pct(len(abiertas), len(n1))}: {', '.join(abiertas)}.\n",
         f"## {FALTABA}: a nuestro entorno le faltaba un paquete\n", f"En el nivel 4 este caso pasa todas las pruebas oficiales que corrieron, y 2 ataques del juez siguen funcionando: el dispositivo todavia puede mandar las peticiones de control y de suscripcion a otra maquina (controlURL y eventSubURL). "
         f"El motivo es nuestro. La construccion automatica de la v16 no instalo pytest-asyncio, y sin el las pruebas asincronas fallan tambien con el arreglo oficial, asi que se apartaron {aqui['upnp']['apartadas_en_nuestro_entorno']} pruebas de los archivos del arreglo. {aqui['upnp']['de_ellas_sobre_las_direcciones']} de ellas miran justo esas direcciones. "
         f"Con el paquete puesto pasan las {aqui['upnp']['total']} con el arreglo oficial y el parche del nivel 4 falla {aqui['upnp']['fallan']['nivel 4, v28']}. El juez independiente si lo noto. Es el unico de los 33 casos en que se apartaron pruebas sobre la falla.\n",
         "Pruebas oficiales completas que falla cada parche de ese caso: " + "; ".join(f"{k}, {v}" for k, v in aqui["upnp"]["fallan"].items()) + ".\n",
         "## Una prueba vieja empeoro un arreglo bueno\n", "CVE-2026-111063, nivel 3: el primer parche hacia lo mismo que el oficial. En el entorno que armo el sistema quedo una prueba del proyecto que exige el comportamiento inseguro (el arreglo oficial la cambia y por eso en el nuestro esta apartada). "
         "El sistema le dijo a Fable que habia roto algo, y Fable agrego una excepcion para las direcciones de la propia maquina. Esa excepcion es la que marca el juez. El riesgo es bajo, porque ese trafico no sale de la maquina.\n",
         "## Los entornos que arma el sistema\n", "Los 10 instalan y corren. En 8 corren casi las mismas pruebas que en el nuestro. En mlflow el sistema eligio solo la carpeta de la parte afectada (681 de 1251) y en potato solo los dos archivos de la parte afectada (45 de 20090).\n"]
    (H / "resultados_comprobaciones.md").write_text("\n".join(L), encoding="utf-8"); print("\n".join(L))


if __name__ == "__main__":
    main()
