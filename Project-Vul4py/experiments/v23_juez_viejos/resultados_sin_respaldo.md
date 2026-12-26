# Lo mismo sin los 11 casos cuyas pruebas escribio el modelo de respaldo (adenda 2)

Analisis descriptivo, fijado en la adenda 1 de `prereg/decisiones_juez_viejos.txt` antes de escribir ninguna prueba. No cambia las reglas de lectura de `analisis_juez_viejos.py`.

Casos no medibles: CVE-2017-16615, CVE-2017-16618, CVE-2023-26145, CVE-2023-37271, CVE-2023-46446, CVE-2024-56201, CVE-2025-24359, CVE-2025-5120, CVE-2025-54413, CVE-2025-62708, GHSA-3vg9-h568-4w9m.

## Opus 5.5, parches del Modo A

### Principal (26 casos)

Fuera: 3 no medibles (CVE-2017-16615, CVE-2024-56201, CVE-2025-62708) y 0 con algun parche sin medir (-).

| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Lo que dice el modelo | 26 | 17/26 = 65.4 % (46.2-80.6) | 12/26 = 46.2 % (28.8-64.5) | 14/26 = 53.8 % (35.5-71.2) | 12/26 = 46.2 % (28.8-64.5) |
| Aplica y pasa las pruebas del proyecto | 14 | 5/14 = 35.7 % (16.3-61.2) | 2/14 = 14.3 % (4.0-39.9) | 2/14 = 14.3 % (4.0-39.9) | 12/26 = 46.2 % (28.8-64.5) |
| Lo anterior y las pruebas generadas, sin correcciones | 11 | 3/11 = 27.3 % (9.7-56.6) | 0/11 = 0.0 % (0.0-25.9) | 0/11 = 0.0 % (0.0-25.9) | 11/26 = 42.3 % (25.5-61.1) |
| Modo C entero | 23 | 6/23 = 26.1 % (12.5-46.5) | 0/23 = 0.0 % (0.0-14.3) | 0/23 = 0.0 % (0.0-14.3) | 23/26 = 88.5 % (71.0-96.0) |
| Formato reparado (v11) y pruebas del proyecto | 23 | 7/23 = 30.4 % (15.6-50.9) | 2/23 = 8.7 % (2.4-26.8) | 2/23 = 8.7 % (2.4-26.8) | 21/26 = 80.8 % (62.1-91.5) |

### No usados (56 casos)

Fuera: 9 no medibles (CVE-2017-16618, CVE-2023-26145, CVE-2023-37271, CVE-2023-46446, CVE-2025-24359, CVE-2025-5120, CVE-2025-54413, CVE-2025-58367, GHSA-3vg9-h568-4w9m) y 0 con algun parche sin medir (-).

| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Lo que dice el modelo | 56 | 27/56 = 48.2 % (35.7-61.0) | 18/56 = 32.1 % (21.4-45.2) | 20/56 = 35.7 % (24.5-48.8) | 36/56 = 64.3 % (51.2-75.5) |
| Aplica y pasa las pruebas del proyecto | 42 | 13/42 = 31.0 % (19.1-46.0) | 6/42 = 14.3 % (6.7-27.8) | 6/42 = 14.3 % (6.7-27.8) | 36/56 = 64.3 % (51.2-75.5) |
| Lo anterior y las pruebas generadas, sin correcciones | 34 | 8/34 = 23.5 % (12.4-40.0) | 3/34 = 8.8 % (3.0-23.0) | 3/34 = 8.8 % (3.0-23.0) | 31/56 = 55.4 % (42.4-67.6) |
| Modo C entero | 49 | 16/49 = 32.7 % (21.2-46.6) | 3/49 = 6.1 % (2.1-16.5) | 3/49 = 6.1 % (2.1-16.5) | 46/56 = 82.1 % (70.2-90.0) |
| Formato reparado (v11) y pruebas del proyecto | 52 | 20/52 = 38.5 % (26.5-52.0) | 8/52 = 15.4 % (8.0-27.5) | 8/52 = 15.4 % (8.0-27.5) | 44/56 = 78.6 % (66.2-87.3) |

### Juntas (82 casos)

| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Lo que dice el modelo | 82 | 44/82 = 53.7 % (42.9-64.0) | 30/82 = 36.6 % (27.0-47.4) | 34/82 = 41.5 % (31.4-52.3) | 48/82 = 58.5 % (47.7-68.6) |
| Aplica y pasa las pruebas del proyecto | 56 | 18/56 = 32.1 % (21.4-45.2) | 8/56 = 14.3 % (7.4-25.7) | 8/56 = 14.3 % (7.4-25.7) | 48/82 = 58.5 % (47.7-68.6) |
| Lo anterior y las pruebas generadas, sin correcciones | 45 | 11/45 = 24.4 % (14.2-38.7) | 3/45 = 6.7 % (2.3-17.9) | 3/45 = 6.7 % (2.3-17.9) | 42/82 = 51.2 % (40.6-61.7) |
| Modo C entero | 72 | 22/72 = 30.6 % (21.1-42.0) | 3/72 = 4.2 % (1.4-11.5) | 3/72 = 4.2 % (1.4-11.5) | 69/82 = 84.1 % (74.7-90.5) |
| Formato reparado (v11) y pruebas del proyecto | 75 | 27/75 = 36.0 % (26.1-47.3) | 10/75 = 13.3 % (7.4-22.8) | 10/75 = 13.3 % (7.4-22.8) | 65/82 = 79.3 % (69.3-86.6) |

## GPT-6.2 Sol, parches de C0

### Principal (26 casos)

Fuera: 3 no medibles (CVE-2017-16615, CVE-2024-56201, CVE-2025-62708) y 0 con algun parche sin medir (-).

| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Lo que dice el modelo | 25 | 11/25 = 44.0 % (26.7-62.9) | 2/25 = 8.0 % (2.2-25.0) | 3/25 = 12.0 % (4.2-30.0) | 22/26 = 84.6 % (66.5-93.8) |
| Aplica y pasa las pruebas del proyecto | 24 | 10/24 = 41.7 % (24.5-61.2) | 1/24 = 4.2 % (0.7-20.2) | 2/24 = 8.3 % (2.3-25.8) | 22/26 = 84.6 % (66.5-93.8) |
| Formato reparado (v11) y pruebas del proyecto | 25 | 11/25 = 44.0 % (26.7-62.9) | 1/25 = 4.0 % (0.7-19.5) | 2/25 = 8.0 % (2.2-25.0) | 23/26 = 88.5 % (71.0-96.0) |

### No usados (55 casos)

Fuera: 8 no medibles (CVE-2017-16618, CVE-2023-26145, CVE-2023-37271, CVE-2023-46446, CVE-2025-24359, CVE-2025-54413, CVE-2025-58367, GHSA-3vg9-h568-4w9m) y 0 con algun parche sin medir (-).

| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Lo que dice el modelo | 53 | 33/53 = 62.3 % (48.8-74.1) | 10/53 = 18.9 % (10.6-31.4) | 15/53 = 28.3 % (18.0-41.6) | 38/55 = 69.1 % (56.0-79.7) |
| Aplica y pasa las pruebas del proyecto | 46 | 26/46 = 56.5 % (42.2-69.8) | 8/46 = 17.4 % (9.1-30.7) | 8/46 = 17.4 % (9.1-30.7) | 38/55 = 69.1 % (56.0-79.7) |
| Formato reparado (v11) y pruebas del proyecto | 47 | 27/47 = 57.4 % (43.3-70.5) | 9/47 = 19.1 % (10.4-32.5) | 9/47 = 19.1 % (10.4-32.5) | 38/55 = 69.1 % (56.0-79.7) |

### Juntas (81 casos)

| Regla para afirmar | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Lo que dice el modelo | 78 | 44/78 = 56.4 % (45.4-66.9) | 12/78 = 15.4 % (9.0-25.0) | 18/78 = 23.1 % (15.1-33.6) | 60/81 = 74.1 % (63.6-82.4) |
| Aplica y pasa las pruebas del proyecto | 70 | 36/70 = 51.4 % (40.0-62.8) | 9/70 = 12.9 % (6.9-22.7) | 10/70 = 14.3 % (7.9-24.3) | 60/81 = 74.1 % (63.6-82.4) |
| Formato reparado (v11) y pruebas del proyecto | 72 | 38/72 = 52.8 % (41.4-63.9) | 10/72 = 13.9 % (7.7-23.7) | 11/72 = 15.3 % (8.8-25.3) | 61/81 = 75.3 % (64.9-83.4) |

## Las cuatro preguntas

- **Pregunta 1. Opus, sin correcciones: de las afirmaciones con la falla activa que se retiran al exigir todo, el control simple retira la mayor parte.** principal, 10 de 12; no usados, 12 de 15; juntas, 22 de 27.
- **Pregunta 2. Diferencia entre los parches con y sin la falla en las pruebas generadas: clara.** De los que pasan el control simple, aceptan: principal, 11 de 12 sin la falla y 0 de 2 con ella; no usados, 31 de 36 sin la falla y 3 de 6 con ella; juntas, 42 de 48 sin la falla y 3 de 8 con ella. Fisher unilateral en las juntas p = 0.005.
- **Pregunta 3. El Modo C entero contra el control simple. Menos fallas activas: debil. Mas arreglos correctos: clara.** Casos que afirma solo uno de los dos (control / Modo C). Con la falla activa: principal, 2 / 0; no usados, 3 / 0; juntas, 5 / 0, McNemar p = 0.062. Con el arreglo correcto: principal, 0 / 11; no usados, 3 / 13; juntas, 3 / 24, McNemar p = 0.000.
- **Pregunta 3. El Modo C entero contra el control con el formato reparado. Menos fallas activas: clara. Mas arreglos correctos: no se ve.** Casos que afirma solo uno de los dos (control / Modo C). Con la falla activa: principal, 2 / 0; no usados, 5 / 0; juntas, 7 / 0, McNemar p = 0.016. Con el arreglo correcto: principal, 2 / 4; no usados, 5 / 7; juntas, 7 / 11, McNemar p = 0.481.
- **Pregunta 4. GPT-6.2 Sol: de sus afirmaciones con la falla activa, el control simple retira la mitad o menos.** principal, 1 de 2; no usados, 2 de 10; juntas, 3 de 12.

## Que cambia en el paper

- **"so the tests, not the extra rounds, account for the fall in false claims"** (4.8), y las frases de Limitaciones y Conclusiones que dicen lo mismo: se corrigen en cualquier caso. Con los dos jueces la mayor parte de la bajada sale de comprobar que el parche aplica y pasa las pruebas del proyecto. Las pruebas generadas retiran ademas parte de las fallas que pasan ese control.
- **"What helped was demanding evidence: before repairing, the model writes tests that reproduce the attack"** (resumen): las pruebas de ataque siguen como parte de lo que ayudo, con el control simple al lado.
- **"its claim must be checked with executed security tests"** (ultima frase del resumen): "security tests" se mantiene: en GPT-6.2 Sol las pruebas del proyecto dejan pasar al menos la mitad de las fallas.
- **Frase nueva sobre el Modo C** (4.8): entrega mas arreglos correctos que el control simple, pero no mas que ese control con el formato del parche reparado, que tampoco usa modelos.

Se lee en las dos muestras juntas; cada una va al lado y si va en contra se dice. "Clara" es p < 0.05 y "debil" p < 0.20, siempre en la direccion esperada. Con menos de 5 fallas la respuesta es "no se puede decir". Son comparaciones hechas despues de conocer los resultados oficiales, sin corregir por el numero de pruebas.
