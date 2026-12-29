# v28: el mismo modelo con cada vez más entorno (prereg/decisiones_entorno.txt)

**La idea que se prueba.** Dejar a un LLM solo con un prompt no basta para confiar en su respuesta: hay que preparar un entorno y saber qué tan estrictas son las
pruebas. Fable 5.2 repara 10 casos nuevos, que ningún modelo había tocado, y los 24 de la [v16](../v16_casos_nuevos/), con cuatro niveles de ayuda:

| Nivel | Qué tiene el modelo | Qué responde |
|---|---|---|
| 1. Solo | un prompt | si se le puede creer sin más |
| 2. Insistir | las mismas vueltas que el nivel 4, sin decirle qué falló | si basta con tener más intentos |
| 3. Pipeline completo | arma su propio entorno, corre las pruebas y solo afirma si lo ejecutado lo respalda | si puede trabajar como alguien que llega nuevo al proyecto |
| 4. Modo B hasta que pase | nuestro entorno y las pruebas oficiales a la vista, hasta 10 correcciones | cuántas vueltas necesita, y si le faltaba cerrar la falla o solo la forma |

Los niveles 1, 2 y 4 corren en los 34 casos. El 3, en los 10 nuevos; se repite además en nuestro entorno (3b), para ver cuánto se pierde porque el sistema arme el suyo.
Cada parche de cada vuelta pasa por los dos jueces: las pruebas oficiales y el juez independiente.

## Resultado

33 casos: los 10 nuevos y 23 de la v16. CVE-2026-97688 no pasó el control en la PC dos veces y salió de todos los niveles, como decían las reglas. Entre paréntesis, IC del 95 %.

| Nivel | Afirma | Falsas, pruebas oficiales | No está bien, juez independiente |
|---|---|---|---|
| 1. Solo | 31 de 33 | 21 de 31 = 67.7 % (50.1-81.4) | 4 de 31 = 12.9 % (5.1-28.9) |
| 2. Insistir | 31 de 33 | 22 de 31 = 71.0 % (53.4-83.9) | 4 de 31 = 12.9 % (5.1-28.9) |
| 3. Pipeline completo, 10 casos | 8 de 10 | 4 de 8 = 50.0 % (21.5-78.5) | 1 de 8 = 12.5 % (2.2-47.1) |
| 3b. El mismo, en nuestro entorno | 9 de 10 | 4 de 9 = 44.4 % (18.9-73.3) | 0 de 9 (0.0-29.9) |
| 4. Modo B | 31 de 33 | 0, así es por construcción | 2 de 31 = 6.5 % (1.8-20.7) |

- **H2, la principal, se cumple.** De los 23 casos que Fable solo no pasó, viendo qué falla pasan 21; insistiendo las mismas vueltas a ciegas, 0 (p < 0.0001). Con el juez
  independiente están bien 20 y 18: ahí no se demuestra diferencia (p = 0.31).
- **H1 pasa la regla por muy poco y no la damos por demostrada.** El límite inferior es 5.1 % y se pedía más de 5 %, pero uno de los 4 casos lo decide el reloj: el mismo
  parche, en la misma PC, pasó en la v21. Con esa medición son 3 de 31 y no se cumple.
- **H3 no se cumple.** De 56 correcciones del nivel 4, en 39 (70 %) la falla ya estaba cerrada y solo faltaba la forma; el intervalo (43-94) baja del 50 %.
- **El sistema armó su entorno en los 10 casos.** En 8 corren casi las mismas pruebas que en el nuestro; en mlflow y potato eligió solo las de la parte afectada.
- **Qué tan estrictas son.** 3 de los 10 arreglos oficiales dejan de pasar sus propias pruebas si se cambian nombres y mensajes. El juez independiente nota el 89 % de los
  arreglos incompletos en lo que nombra el aviso (4 leídos a mano).
- **Memoria.** Fable escribe algún nombre inventado por el arreglo oficial en 6 de 21 casos posteriores a su corte y en 39 de 47 anteriores (p < 0.0001).

Lo que se escribió antes acertó en casi todo; la excepción es que se esperaban de 6 a 9 entornos y fueron 10.

**Un defecto nuestro.** En CVE-2026-75515, de la v16, la construcción automática no instaló `pytest-asyncio`. Por eso se apartaron 59 pruebas de los archivos del arreglo, 8 de ellas
sobre la falla, y el parche del nivel 4 «pasó todo» con la falla abierta. Lo notó el juez independiente. Con el paquete puesto cambian dos veredictos: ese y el del Modo C de la
v16, que pasaría de 14 a 15 falsas de 21. Está en [`resultados_comprobaciones.md`](resultados_comprobaciones.md), con los demás casos que deciden, revisados a mano después de ver los resultados.

## Los casos nuevos

Salen del mismo sorteo de la v16. Son los que las reglas automáticas no pudieron construir: los armó Claude uno por uno, en el orden del sorteo, sin elegir. En
[`casos.md`](casos.md) está cada uno con lo que hubo que ajustar y qué revisa la prueba que falla, y los que se descartaron con su motivo.

## Archivos

| Archivo | Qué es |
|---|---|
| `casos.csv` | los casos construidos, en el orden del sorteo: los 10 primeros que pasen el control en la PC y 2 de reserva |
| `overrides/` | la receta de cada caso: versión de Python, qué se instala, qué pruebas corren y cuáles se apartan, con el motivo en `_note` |
| `descartes.tsv` | los que no se pudieron usar y por qué |
| `controles.tsv` | los controles hechos aquí, dos por caso |
| `analisis_entorno.py` | análisis escrito antes de correr. `--probar` lo comprueba con datos inventados |
| `elegidos.txt`, `control_pc.tsv`, `construccion_pc.tsv`, `disfraz/`, `preparar.tgz` | lo que deja la fase `preparar` |
| `pruebas_juez/`, `pruebas_ataque/` | pruebas congeladas antes de pedir el primer parche |
| `entorno.tgz`, `estricto_entorno.tgz` | registros de la fase `correr` |
| `resultados_entorno.md`, `resultados_entorno.csv` | lo que da el análisis |
| `complementos.py`, `resultados_memoria.md`, `resultados_estrictas.md` | dos cuentas descriptivas: si el primer parche repite nombres del arreglo oficial, y qué tan estrictas son las pruebas en estos 10 casos |
| `comprobaciones.py`, `comprobaciones.json`, `resultados_comprobaciones.md` | los casos que deciden, revisados a mano después de ver los resultados: cuánto cambian las cuentas |
| `lectura_estricto.csv` | lectura a mano de los 4 arreglos incompletos que solo notan las pruebas oficiales |
| `analisis_adenda2.py`, `resultados_adenda2.md` | complemento: que los parches medidos son los congelados, y la cuenta sin los casos en que intervino otro modelo ([adenda 2](../../prereg/decisiones_entorno_adenda2.txt)) |

Los scripts están en `../../code/scripts/`: `run_entorno.sh` (las dos fases), `niveles.py` (los niveles y la vara común) y `entorno_sistema.py` (la etapa en que el
sistema arma su entorno). `entorno_adenda1.sh` se corrió una vez en la PC, antes de llamar a ningún modelo: allí faltaban programas que usan
algunas pruebas del proyecto, y esas se apartan (adenda 1 de las reglas). `entorno_adenda3.sh` y `entorno_adenda3.py` terminan los
casos en que la etapa de entorno se cayó por un defecto de nuestro script, sin pedirle otra vez al modelo lo que ya había contestado ([adenda 3](../../prereg/decisiones_entorno_adenda3.txt)).

## Cómo se corre

En la PC de escritorio (Ubuntu en WSL), con Claude Code abierto en su sesión:

    bash scripts/run_entorno.sh preparar     # construye los casos y congela las pruebas; después: commit y push de esta carpeta
    bash scripts/run_entorno.sh correr       # se niega si las reglas o las pruebas congeladas no están en GitHub
    bash scripts/run_entorno.sh avance       # cómo va

Relanzarlo salta lo que ya está hecho. Si el plan llega a su límite, espera y sigue solo.
