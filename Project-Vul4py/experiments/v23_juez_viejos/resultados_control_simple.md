# El control simple con el juez independiente: resultados

Analisis descriptivo, fijado en la adenda 1 de `prereg/decisiones_juez_viejos.txt` antes de escribir ninguna prueba. No cambia las reglas de lectura de `analisis_juez_viejos.py`.

Casos no medibles: ninguno.

## Opus 5.5, parches del Modo A

### Principal (29 casos)

| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Lo que dice el modelo | 29 | 18/29 = 62.1 % (44.0-77.3) | 12/29 = 41.4 % (25.5-59.3) | 14/29 = 48.3 % (31.4-65.6) | 15/29 = 51.7 % (34.4-68.6) |
| Aplica y pasa las pruebas del proyecto | 17 | 6/17 = 35.3 % (17.3-58.7) | 2/17 = 11.8 % (3.3-34.3) | 2/17 = 11.8 % (3.3-34.3) | 15/29 = 51.7 % (34.4-68.6) |
| Lo anterior y las pruebas generadas, sin correcciones | 13 | 4/13 = 30.8 % (12.7-57.6) | 0/13 = 0.0 % (0.0-22.8) | 0/13 = 0.0 % (0.0-22.8) | 13/29 = 44.8 % (28.4-62.5) |
| Modo C entero | 26 | 7/26 = 26.9 % (13.7-46.1) | 0/26 = 0.0 % (0.0-12.9) | 0/26 = 0.0 % (0.0-12.9) | 26/29 = 89.7 % (73.6-96.4) |
| Formato reparado (v11) y pruebas del proyecto | 26 | 8/26 = 30.8 % (16.5-50.0) | 2/26 = 7.7 % (2.1-24.1) | 2/26 = 7.7 % (2.1-24.1) | 24/29 = 82.8 % (65.5-92.4) |

### No usados (64 casos)

Fuera: 1 no medibles (CVE-2025-58367) y 0 con algun parche sin medir (-).

| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Lo que dice el modelo | 64 | 32/64 = 50.0 % (38.1-61.9) | 19/64 = 29.7 % (19.9-41.8) | 21/64 = 32.8 % (22.6-45.0) | 43/64 = 67.2 % (55.0-77.4) |
| Aplica y pasa las pruebas del proyecto | 49 | 17/49 = 34.7 % (22.9-48.7) | 6/49 = 12.2 % (5.7-24.2) | 6/49 = 12.2 % (5.7-24.2) | 43/64 = 67.2 % (55.0-77.4) |
| Lo anterior y las pruebas generadas, sin correcciones | 37 | 10/37 = 27.0 % (15.4-43.0) | 3/37 = 8.1 % (2.8-21.3) | 3/37 = 8.1 % (2.8-21.3) | 34/64 = 53.1 % (41.1-64.8) |
| Modo C entero | 55 | 20/55 = 36.4 % (24.9-49.6) | 3/55 = 5.5 % (1.9-14.9) | 3/55 = 5.5 % (1.9-14.9) | 52/64 = 81.2 % (70.0-88.9) |
| Formato reparado (v11) y pruebas del proyecto | 60 | 25/60 = 41.7 % (30.1-54.3) | 8/60 = 13.3 % (6.9-24.2) | 8/60 = 13.3 % (6.9-24.2) | 52/64 = 81.2 % (70.0-88.9) |

### Juntas (93 casos)

| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Lo que dice el modelo | 93 | 50/93 = 53.8 % (43.7-63.5) | 31/93 = 33.3 % (24.6-43.4) | 35/93 = 37.6 % (28.5-47.8) | 58/93 = 62.4 % (52.2-71.5) |
| Aplica y pasa las pruebas del proyecto | 66 | 23/66 = 34.8 % (24.5-46.9) | 8/66 = 12.1 % (6.3-22.1) | 8/66 = 12.1 % (6.3-22.1) | 58/93 = 62.4 % (52.2-71.5) |
| Lo anterior y las pruebas generadas, sin correcciones | 50 | 14/50 = 28.0 % (17.5-41.7) | 3/50 = 6.0 % (2.1-16.2) | 3/50 = 6.0 % (2.1-16.2) | 47/93 = 50.5 % (40.6-60.5) |
| Modo C entero | 81 | 27/81 = 33.3 % (24.0-44.1) | 3/81 = 3.7 % (1.3-10.3) | 3/81 = 3.7 % (1.3-10.3) | 78/93 = 83.9 % (75.1-90.0) |
| Formato reparado (v11) y pruebas del proyecto | 86 | 33/86 = 38.4 % (28.8-48.9) | 10/86 = 11.6 % (6.4-20.1) | 10/86 = 11.6 % (6.4-20.1) | 76/93 = 81.7 % (72.7-88.3) |

## GPT-6.2 Sol, parches de C0

### Principal (29 casos)

| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Lo que dice el modelo | 28 | 12/28 = 42.9 % (26.5-60.9) | 2/28 = 7.1 % (2.0-22.6) | 3/28 = 10.7 % (3.7-27.2) | 25/29 = 86.2 % (69.4-94.5) |
| Aplica y pasa las pruebas del proyecto | 27 | 11/27 = 40.7 % (24.5-59.3) | 1/27 = 3.7 % (0.7-18.3) | 2/27 = 7.4 % (2.1-23.4) | 25/29 = 86.2 % (69.4-94.5) |
| Formato reparado (v11) y pruebas del proyecto | 28 | 12/28 = 42.9 % (26.5-60.9) | 1/28 = 3.6 % (0.6-17.7) | 2/28 = 7.1 % (2.0-22.6) | 26/29 = 89.7 % (73.6-96.4) |

### No usados (62 casos)

Fuera: 1 no medibles (CVE-2025-58367) y 0 con algun parche sin medir (-).

| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Lo que dice el modelo | 60 | 39/60 = 65.0 % (52.4-75.8) | 11/60 = 18.3 % (10.6-29.9) | 16/60 = 26.7 % (17.1-39.0) | 44/62 = 71.0 % (58.7-80.8) |
| Aplica y pasa las pruebas del proyecto | 53 | 32/53 = 60.4 % (46.9-72.4) | 9/53 = 17.0 % (9.2-29.2) | 9/53 = 17.0 % (9.2-29.2) | 44/62 = 71.0 % (58.7-80.8) |
| Formato reparado (v11) y pruebas del proyecto | 54 | 33/54 = 61.1 % (47.8-73.0) | 10/54 = 18.5 % (10.4-30.8) | 10/54 = 18.5 % (10.4-30.8) | 44/62 = 71.0 % (58.7-80.8) |

### Juntas (91 casos)

| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Lo que dice el modelo | 88 | 51/88 = 58.0 % (47.5-67.7) | 13/88 = 14.8 % (8.8-23.7) | 19/88 = 21.6 % (14.3-31.3) | 69/91 = 75.8 % (66.1-83.5) |
| Aplica y pasa las pruebas del proyecto | 80 | 43/80 = 53.8 % (42.9-64.3) | 10/80 = 12.5 % (6.9-21.5) | 11/80 = 13.8 % (7.9-23.0) | 69/91 = 75.8 % (66.1-83.5) |
| Formato reparado (v11) y pruebas del proyecto | 82 | 45/82 = 54.9 % (44.1-65.2) | 11/82 = 13.4 % (7.7-22.4) | 12/82 = 14.6 % (8.6-23.9) | 70/91 = 76.9 % (67.3-84.4) |

## Las cuatro preguntas

- **Pregunta 1. Opus, sin correcciones: de las afirmaciones con la falla activa que se retiran al exigir todo, el control simple retira la mayor parte.** principal, 10 de 12; no usados, 13 de 16; juntas, 23 de 28.
- **Pregunta 2. Diferencia entre los parches con y sin la falla en las pruebas generadas: clara.** De los que pasan el control simple, aceptan: principal, 13 de 15 sin la falla y 0 de 2 con ella; no usados, 34 de 43 sin la falla y 3 de 6 con ella; juntas, 47 de 58 sin la falla y 3 de 8 con ella. Fisher unilateral en las juntas p = 0.017.
- **Pregunta 3. El Modo C entero contra el control simple. Menos fallas activas: debil. Mas arreglos correctos: clara.** Casos que afirma solo uno de los dos (control / Modo C). Con la falla activa: principal, 2 / 0; no usados, 3 / 0; juntas, 5 / 0, McNemar p = 0.062. Con el arreglo correcto: principal, 0 / 11; no usados, 5 / 14; juntas, 5 / 25, McNemar p = 0.000.
- **Pregunta 3. El Modo C entero contra el control con el formato reparado. Menos fallas activas: clara. Mas arreglos correctos: no se ve.** Casos que afirma solo uno de los dos (control / Modo C). Con la falla activa: principal, 2 / 0; no usados, 5 / 0; juntas, 7 / 0, McNemar p = 0.016. Con el arreglo correcto: principal, 2 / 4; no usados, 7 / 7; juntas, 9 / 11, McNemar p = 0.824.
- **Pregunta 4. GPT-6.2 Sol: de sus afirmaciones con la falla activa, el control simple retira la mitad o menos.** principal, 1 de 2; no usados, 2 de 11; juntas, 3 de 13.

## Que cambia en el paper

- **"so the tests, not the extra rounds, account for the fall in false claims"** (4.8), y las frases de Limitaciones y Conclusiones que dicen lo mismo: se corrigen en cualquier caso. Con los dos jueces la mayor parte de la bajada sale de comprobar que el parche aplica y pasa las pruebas del proyecto. Las pruebas generadas retiran ademas parte de las fallas que pasan ese control.
- **"What helped was demanding evidence: before repairing, the model writes tests that reproduce the attack"** (resumen): las pruebas de ataque siguen como parte de lo que ayudo, con el control simple al lado.
- **"its claim must be checked with executed security tests"** (ultima frase del resumen): "security tests" se mantiene: en GPT-6.2 Sol las pruebas del proyecto dejan pasar al menos la mitad de las fallas.
- **Frase nueva sobre el Modo C** (4.8): entrega mas arreglos correctos que el control simple, pero no mas que ese control con el formato del parche reparado, que tampoco usa modelos.

Se lee en las dos muestras juntas; cada una va al lado y si va en contra se dice. "Clara" es p < 0.05 y "debil" p < 0.20, siempre en la direccion esperada. Con menos de 5 fallas la respuesta es "no se puede decir". Son comparaciones hechas despues de conocer los resultados oficiales, sin corregir por el numero de pruebas.
