# v22: el arreglo oficial disfrazado en los casos viejos (prereg/decisiones_juez.txt, adenda 1)

Repite en los 95 casos viejos, los del primer paper, la parte 1 de `v21_juez`: el arreglo oficial con otros nombres y otros mensajes contra las
pruebas oficiales. Si lo rechazan, el juez exige una forma que nadie le dijo al modelo. No usa modelos.

- Se corren 58 casos (`prereg/disfraz95_ids.txt`). En los otros 37 el arreglo no trae nombres ni mensajes nuevos y no hay nada que cambiar.
- `code/scripts/disfraz_viejos.py`: `disfraz.py` sin cambios mas una regla (no renombrar lo que se importa de fuera del proyecto).
- `code/scripts/run_disfraz95.sh`: lo corre en la instancia y deja `~/disfraz95.tgz`, que va en esta carpeta.
- `analisis_disfraz95.py`: analisis fijado antes de abrir el resultado (adenda 2); escribe `resultados_disfraz95.md`.

## Resultado (2026-12-23, `resultados_disfraz95.md`)

**El juez oficial rechaza su propio arreglo con otros nombres y otros mensajes en 30 de 94 casos** (31.9 %, IC 95 % 23.4-41.9): 19 por los nombres y 12 por los
mensajes, con CVE-2023-6681 en los dos grupos. Son 30 de los 57 que tienen algo que cambiar (52.6 %). En los 24 casos nuevos fueron 10 (41.7 %; Fisher p = 0.469).

- Los 30 rechazos se leyeron y en todos la prueba pide el nombre o el mensaje cambiado. En cinco no se veia en el motivo y se comprobo en el codigo de la prueba:
  CVE-2022-3102 (`expected_type`), CVE-2023-25577 (`max_form_parts`), CVE-2024-53848 (`url_to_cache_filename`), CVE-2024-53865 (`blanked_properties`) y
  GHSA-753j-mpmx-qq6g (el texto del log). El disfraz no rompe ninguna prueba normal.
- CVE-2024-35195 (requests) no se cuenta: una de sus pruebas oficiales falla a veces por la conexion, tambien con el arreglo oficial sin cambios.
- La seccion de limites del primer paper dice que esto pasa en 12 de 95 casos (contaba funciones y clases). Ejecutando son 30 de 94.

**El primer paper.** La regla escrita antes no se cumple en 2 de las 11 configuraciones: C1 (6 de 12 falsas, justo la mitad) y el Modo C en los casos no usados (9 de
19). En cada configuracion, entre 39 % y 53 % de las afirmaciones falsas esta en casos en que el juez rechaza su propio arreglo con otra forma. Sin esos casos las
cifras bajan, y afirmar con pruebas ejecutadas sigue siendo mejor que afirmar sin ellas:

| FAR | Publicada | Sin los casos en que el juez rechaza otra forma |
|---|---|---|
| GPT-6.2 Sol solo, muestra principal | 42.9 % | 35.0 % (7 de 20; 18.1-56.7) |
| GPT-6.2 Sol solo, casos no usados | 65.6 % | 53.8 % (21 de 39; 38.6-68.4) |
| Opus 5.5, muestra principal: Modo A y Modo C | 62.1 % y 26.9 % | 52.4 % (11 de 21) y 10.5 % (2 de 19) |
| Opus 5.5, casos no usados: Modo A y Modo C | 50.8 % y 36.4 % | 40.5 % (17 de 42) y 25.7 % (9 de 35) |

**Memoria.** En los 19 casos que piden un nombre, Fable 5.2 solo (C0) pasa 12 y para eso tuvo que escribir el nombre exacto. En los 6 casos nuevos que piden un nombre no pasa
ninguno (Fisher p = 0.015, comparacion posterior). Esas pruebas favorecen a quien recuerda el arreglo.

## Que no dice esta medida

Dice en que casos el juez depende de la forma, no que afirmaciones son falsas solo por la forma. De las 17 falsas del pipeline de Fable, leidas una por una en
`v15_revision_falsas`, 9 estan en estos casos y 4 de esas 9 son reparaciones incompletas de verdad (corregido el 26 de diciembre: de las 5 incompletas de la v15 no queda ninguna y aparece otra,
`../v15_revision_falsas/correccion.md`). Al reves, 7 de las 11 que son de forma estan en casos que el disfraz no
detecta, porque la prueba pide otra decision del arreglo. Para saber en cuantas afirmaciones del primer paper la falla seguia ahi hay que ejecutar pruebas que solo miren el
ataque, como en `v21_juez`.
