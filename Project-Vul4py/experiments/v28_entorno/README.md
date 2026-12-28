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
