# v23: el juez independiente sobre los parches del primer paper (prereg/decisiones_juez_viejos.txt)

El primer paper cuenta como falsa toda afirmacion cuyo parche no pasa las pruebas oficiales, y en 30 de 94 casos esas pruebas rechazan hasta el arreglo
oficial con otros nombres y mensajes (`v22_disfraz95`). Aqui se pregunta otra cosa: en cuantas de esas afirmaciones la falla seguia ahi. Opus 5.6 escribe
pruebas que solo miran el ataque y el uso normal, sin ver los parches, igual que en `v21_juez`, y se ejecutan sobre los 687 parches distintos de 14
configuraciones. Las cifras con las pruebas oficiales no cambian: esta medida va al lado.

**Estado:** medido el 26 de diciembre, los 94 casos y 682 parches. Los resultados estan en `resultados_juez_viejos.md`, `resultados_control_simple.md` y
`resultados_sin_respaldo.md`. Al leerlos aparecio un defecto del evaluador: 25 de esos parches se habian aplicado a medias. La [`v24`](../v24_parches_a_medias/) los
midio enteros y vuelve a responder las preguntas: vale la lectura mas debil de las dos (seccion 4 de su `resultados_medias.md`).

## Lo que queda, con la v24

| Pregunta | Respuesta |
|---|---|
| En cuantas afirmaciones de GPT-6.2 Sol seguia la falla | 2 de 28 (7.1 %) y 11 de 60 (18.3 %), no 43 y 66 % |
| Ejecutar pruebas baja las fallas, y no solo las afirmaciones falsas | Si, en las dos muestras: de 12 de 29 a 0 de 26 y de 19 de 64 a 3 de 55 |
| De donde sale la bajada | Casi toda de comprobar que el parche aplica y pasa las pruebas del proyecto (23 de 28) |
| Las pruebas generadas separan los parches con falla | No se puede decir: quedan 4 fallas |
| El Modo C contra un programa que repara el formato y corre las pruebas del proyecto | No es claramente mejor |
| En GPT-6.2 Sol, bastan las pruebas del proyecto | No: retiran 3 de las 13 afirmaciones con falla |

Despues, y fuera de las reglas escritas antes, se miraron dos cosas mas para el paper (`../../papers/final/revision/`, seccion 4.10). **La regla de cobertura no baja las fallas:** 4 de 22
(18.2 %) contra 11 de 60. Y la ventaja de Opus 5.5 sobre GPT-6.2 Sol con el formato reparado se reduce de 20 casos a 7 (76 contra 69 de 89, p = 0.065; p = 0.021 sin los 11 casos del modelo de respaldo).

**Para lanzarlo:** la guia paso a paso, con los comandos de PowerShell, esta en [`GUIA.md`](GUIA.md).

| Archivo | Que es |
|---|---|
| `GUIA.md` | que hacer, en que orden, cuanto tarda cada parte y que hacer si algo sale distinto |
| `juez95_entrada.tgz` | lo que se copia a la instancia: scripts, parches, advisories y listas |
| `../../code/scripts/revisar_juez95.py` | revision previa en la instancia; solo lee y dice en una linea si se puede lanzar |
| `armar_parches.py`, `parches95.json` | que afirmo cada sistema, que dijo el juez oficial y que parche entrego; sale de los registros del repositorio |
| `revisar_pruebas.py` | se corre al descargar `juez95_pruebas.tgz`: comprueba que es lo congelado, cuenta pruebas validas por caso, senala que leer y da el sha256 para medir |
| `analisis_juez_viejos.py` | analisis escrito antes de escribir ninguna prueba; genera `resultados_juez_viejos.md` |
| `analisis_control_simple.py` | adenda 1: afirmar solo si el parche aplica y pasa las pruebas del proyecto, contra el Modo C; genera `resultados_control_simple.md`. `--probar` lo comprueba con resultados inventados |
| `analisis_sin_respaldo.py` | adenda 2: lo mismo sin los 11 casos cuyas pruebas escribio el modelo de respaldo; genera `resultados_sin_respaldo.md` |

Aparecen al correrlo:

| Archivo | Que es |
|---|---|
| `juez95_pruebas.tgz` | lo que deja la primera corrida: pruebas, advisories y registro |
| `pruebas/`, `revision_pruebas.md` | las pruebas congeladas con `congelado.json` (sha256 y cuales son validas), y la cuenta por caso antes de medir |
| [`lectura_pruebas.md`](lectura_pruebas.md) | lo que se leyo de esas pruebas antes de medir, y lo que hay que tener en cuenta |
| `juez95.tgz` | registros completos de la medicion |
| [`lectura_desacuerdos.md`](lectura_desacuerdos.md) | la lectura a mano que pedian las reglas: por que se contradicen los dos jueces, parche por parche |

Los comandos, en la instancia de AWS donde estan los 95 entornos:

    python3 revisar_juez95.py                          # antes de lanzar y despues de cualquier corte
    tar xzf juez95_entrada.tgz -C ~/vul4py
    bash scripts/run_juez95.sh pruebas                 # despues: revisar_pruebas.py y subir las pruebas a GitHub
    bash scripts/run_juez95.sh medir <sha256>          # el que da revisar_pruebas.py
    bash scripts/run_juez95.sh avance                  # como va

Y en el repositorio, con `juez95.tgz` en esta carpeta:

    python analisis_juez_viejos.py
    python analisis_control_simple.py
    python analisis_sin_respaldo.py
