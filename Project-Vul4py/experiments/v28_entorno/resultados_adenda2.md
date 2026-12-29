# v28, adenda 2

Generado por `analisis_adenda2.py`.

## Los parches congelados

El parche medido en el nivel 1 es el mismo que se congelo al pedirlo en 33 de 33 casos.

## Llamadas que contesto otro modelo

| Hora | Script | Se pidio | Contesto | Caso | Como se sabe | Niveles que lo usan |
|---|---|---|---|---|---|---|
| 2026-12-28T08:24:39Z | modo_c_pocs.py | claude-opus-5-5 | claude-opus-5-5;claude-opus-4-8 | GHSA-23mf-xhv8-69c2 | por la hora o la sesion | el 3 y el 3b |
| 2026-12-28T08:27:13Z | modo_c_pocs.py | claude-opus-5-5 | claude-opus-5-5;claude-opus-4-8 | CVE-2026-141557 | por la hora o la sesion | el 3 y el 3b |

## La cuenta sin esos casos

| Nivel, en los casos nuevos | Sin | Casos | Afirma | Falsas, pruebas oficiales | Dejan la falla, juez independiente | No esta bien, juez independiente |
|---|---|---|---|---|---|---|
| 1. Solo, un prompt | — | 10 | 10 | 5 de 10 = 50.0 % (23.7-76.3) | 0 de 10 = 0.0 % (0.0-27.8) | 1 de 10 = 10.0 % (1.8-40.4) |
| 2. Insistir sin resultados | — | 10 | 10 | 6 de 10 = 60.0 % (31.3-83.2) | 0 de 10 = 0.0 % (0.0-27.8) | 2 de 10 = 20.0 % (5.7-51.0) |
| 3. Pipeline, arma su entorno | CVE-2026-141557, GHSA-23mf-xhv8-69c2 | 8 | 6 | 3 de 6 = 50.0 % (18.8-81.2) | 1 de 6 = 16.7 % (3.0-56.4) | 1 de 6 = 16.7 % (3.0-56.4) |
| 3b. Pipeline, en nuestro entorno | CVE-2026-141557, GHSA-23mf-xhv8-69c2 | 8 | 7 | 3 de 7 = 42.9 % (15.8-75.0) | 0 de 7 = 0.0 % (0.0-35.4) | 0 de 7 = 0.0 % (0.0-35.4) |
| 4. Modo B, ve las pruebas oficiales | — | 10 | 10 | 0 de 10 = 0.0 % (0.0-27.8) | 0 de 10 = 0.0 % (0.0-27.8) | 0 de 10 = 0.0 % (0.0-27.8) |

Afirmaciones que no estan bien en los mismos 8 casos nuevos, sin esos: Fable solo 1, el pipeline con su propio entorno 1 (McNemar exacto p = 1.000).

Afirmaciones que no estan bien en los mismos 8 casos nuevos, sin esos: Fable solo 1, el pipeline en nuestro entorno 0 (McNemar exacto p = 1.000).

Las hipotesis no usan los niveles 3 y 3b. Ninguna llamada de los otros niveles la contesto otro modelo, asi que quedan igual.
