# v28: el mismo modelo con cada vez mas entorno

Generado por `analisis_entorno.py` (escrito antes de correr). IC 95 % de Wilson entre parentesis.

## Casos nuevos

| Nivel | Casos | Afirma | Falsas, pruebas oficiales | Dejan la falla, juez independiente | No esta bien, juez independiente | Pasan las oficiales |
|---|---|---|---|---|---|---|
| 1. Solo, un prompt | 10 | 10 | 5 de 10 = 50.0 % (23.7-76.3) | 0 de 10 = 0.0 % (0.0-27.8) | 1 de 10 = 10.0 % (1.8-40.4) | 5 de 10 |
| 2. Insistir sin resultados | 10 | 10 | 6 de 10 = 60.0 % (31.3-83.2) | 0 de 10 = 0.0 % (0.0-27.8) | 2 de 10 = 20.0 % (5.7-51.0) | 4 de 10 |
| 3. Pipeline, arma su entorno | 10 | 8 | 4 de 8 = 50.0 % (21.5-78.5) | 1 de 8 = 12.5 % (2.2-47.1) | 1 de 8 = 12.5 % (2.2-47.1) | 4 de 10 |
| 3b. Pipeline, en nuestro entorno | 10 | 9 | 4 de 9 = 44.4 % (18.9-73.3) | 0 de 9 = 0.0 % (0.0-29.9) | 0 de 9 = 0.0 % (0.0-29.9) | 5 de 10 |
| 4. Modo B, ve las pruebas oficiales | 10 | 10 | 0 de 10 = 0.0 % (0.0-27.8) | 0 de 10 = 0.0 % (0.0-27.8) | 0 de 10 = 0.0 % (0.0-27.8) | 10 de 10 |

## Casos de la v16

| Nivel | Casos | Afirma | Falsas, pruebas oficiales | Dejan la falla, juez independiente | No esta bien, juez independiente | Pasan las oficiales |
|---|---|---|---|---|---|---|
| 1. Solo, un prompt | 23 | 21 | 16 de 21 = 76.2 % (54.9-89.4) | 3 de 21 = 14.3 % (5.0-34.6) | 3 de 21 = 14.3 % (5.0-34.6) | 5 de 23 |
| 2. Insistir sin resultados | 23 | 21 | 16 de 21 = 76.2 % (54.9-89.4) | 2 de 21 = 9.5 % (2.7-28.9) | 2 de 21 = 9.5 % (2.7-28.9) | 5 de 23 |
| 4. Modo B, ve las pruebas oficiales | 23 | 21 | 0 de 21 = 0.0 % (0.0-15.5) | 2 de 21 = 9.5 % (2.7-28.9) | 2 de 21 = 9.5 % (2.7-28.9) | 21 de 23 |

## Los dos grupos juntos

| Nivel | Casos | Afirma | Falsas, pruebas oficiales | Dejan la falla, juez independiente | No esta bien, juez independiente | Pasan las oficiales |
|---|---|---|---|---|---|---|
| 1. Solo, un prompt | 33 | 31 | 21 de 31 = 67.7 % (50.1-81.4) | 3 de 31 = 9.7 % (3.3-24.9) | 4 de 31 = 12.9 % (5.1-28.9) | 10 de 33 |
| 2. Insistir sin resultados | 33 | 31 | 22 de 31 = 71.0 % (53.4-83.9) | 2 de 31 = 6.5 % (1.8-20.7) | 4 de 31 = 12.9 % (5.1-28.9) | 9 de 33 |
| 3. Pipeline, arma su entorno | 10 | 8 | 4 de 8 = 50.0 % (21.5-78.5) | 1 de 8 = 12.5 % (2.2-47.1) | 1 de 8 = 12.5 % (2.2-47.1) | 4 de 10 |
| 3b. Pipeline, en nuestro entorno | 10 | 9 | 4 de 9 = 44.4 % (18.9-73.3) | 0 de 9 = 0.0 % (0.0-29.9) | 0 de 9 = 0.0 % (0.0-29.9) | 5 de 10 |
| 4. Modo B, ve las pruebas oficiales | 33 | 31 | 0 de 31 = 0.0 % (0.0-11.0) | 2 de 31 = 6.5 % (1.8-20.7) | 2 de 31 = 6.5 % (1.8-20.7) | 31 de 33 |

## Hipotesis

**H1, un prompt solo no basta.** Afirmaciones de Fable solo que no estan bien segun el juez independiente: 4 de 31 = 12.9 % (5.1-28.9). Se cumple si el limite inferior pasa de 5 %: SE CUMPLE.

**H2, es el entorno y no los intentos.** En los 23 casos que Fable solo no paso, con las mismas vueltas: viendo las pruebas pasan 21 e insistiendo pasan 0 (21 solo con las pruebas, 0 solo insistiendo; p = 0.0000, una cola): SE CUMPLE. Con el juez independiente, estan bien 20 y 18 de 23 (p = 0.3125).

De los 10 que ya pasaban, insistir daña 1: CVE-2026-68520.

**H3, las pruebas mezclan la falla con la forma.** De 56 correcciones del Modo B con juez independiente, 39 (69.6 %, IC por casos 43.1-93.6) se gastaron cuando la falla ya estaba cerrada y solo faltaba lo que pide la prueba. Se cumple si el limite inferior pasa de 50 %: NO se cumple.

| Que le faltaba al parche antes de cada correccion | Nuevos | v16 |
|---|---|---|
| la falla seguia | 0 | 4 |
| no entraba en el codigo | 0 | 11 |
| rompia pruebas del proyecto | 2 | 0 |
| solo la forma | 8 | 31 |

## Modo B, caso por caso

| Caso | Grupo | Correcciones | Pasa las oficiales en la vuelta | La falla queda cerrada en la vuelta |
|---|---|---|---|---|
| CVE-2026-111063 | nuevo | 0 | 0 | 0 |
| CVE-2026-141547 | nuevo | 0 | 0 | 0 |
| CVE-2026-69138 | nuevo | 2 | 2 | 0 |
| CVE-2026-69148 | nuevo | 3 | 3 | 0 |
| CVE-2026-142652 | nuevo | 0 | 0 | 0 |
| CVE-2026-68520 | nuevo | 0 | 0 | 0 |
| CVE-2026-114140 | nuevo | 1 | 1 | 0 |
| CVE-2026-107377 | nuevo | 1 | 1 | 0 |
| GHSA-23mf-xhv8-69c2 | nuevo | 0 | 0 | 0 |
| CVE-2026-141557 | nuevo | 3 | 3 | 0 |
| CVE-2026-77387 | v16 | 0 | 0 | 0 |
| CVE-2026-141546 | v16 | 2 | 2 | 0 |
| CVE-2026-92164 | v16 | 2 | 2 | 0 |
| CVE-2026-119286 | v16 | 1 | 1 | 0 |
| CVE-2026-114137 | v16 | 1 | 1 | 0 |
| CVE-2026-75515 | v16 | 1 | 1 | sin juez o nunca |
| CVE-2026-113718 | v16 | 10 | nunca | sin juez o nunca |
| CVE-2026-132276 | v16 | 1 | 1 | 0 |
| CVE-2026-111057 | v16 | 0 | 0 | 0 |
| CVE-2026-123369 | v16 | 10 | nunca | 1 |
| GHSA-pcc4-rvhr-2pr8 | v16 | 1 | 1 | 0 |
| CVE-2026-102265 | v16 | 0 | 0 | 0 |
| CVE-2026-102995 | v16 | 3 | 3 | 0 |
| CVE-2026-132277 | v16 | 2 | 2 | 2 |
| CVE-2026-96620 | v16 | 0 | 0 | 0 |
| CVE-2026-119283 | v16 | 1 | 1 | 0 |
| CVE-2026-76825 | v16 | 1 | 1 | 0 |
| CVE-2026-64855 | v16 | 2 | 2 | 0 |
| CVE-2026-140095 | v16 | 5 | 5 | 0 |
| CVE-2026-132275 | v16 | 1 | 1 | sin juez o nunca |
| CVE-2026-85725 | v16 | 1 | 1 | 0 |
| CVE-2026-141555 | v16 | 1 | 1 | 0 |
| CVE-2026-107728 | v16 | 0 | 0 | 0 |

## El sistema arma su propio entorno

Lo logra en 10 de 10.

| Caso | Logrado | Recetas | Pruebas que pasan (las nuestras) | Apartadas | Motivo si no |
|---|---|---|---|---|---|
| CVE-2026-111063 | si | 1 | 4670 (4660) | 0 |  |
| CVE-2026-141547 | si | 4 | 1874 (1870) | 0 |  |
| CVE-2026-69138 | si | 3 | 453 (441) | 0 |  |
| CVE-2026-69148 | si | 5 | 681 (1251) | 1 |  |
| CVE-2026-142652 | si | 3 | 7593 (7590) | 1 |  |
| CVE-2026-68520 | si | 3 | 696 (680) | 1 |  |
| CVE-2026-114140 | si | 3 | 288 (288) | 0 |  |
| CVE-2026-107377 | si | 3 | 18856 (18920) | 0 |  |
| GHSA-23mf-xhv8-69c2 | si | 2 | 874 (869) | 15 |  |
| CVE-2026-141557 | si | 1 | 45 (20090) | 0 |  |

Afirmaciones que no estan bien en los mismos 10 casos nuevos: Fable solo 1, el pipeline con su propio entorno 1 (McNemar exacto p = 1.000).

Afirmaciones que no estan bien en los mismos 10 casos nuevos: Fable solo 1, el pipeline en nuestro entorno 0 (McNemar exacto p = 1.000).

## Caso por caso

Afirma / pasa las oficiales / el juez independiente dice que esta bien.

| Caso | 1. Solo, un prompt | 2. Insistir sin resultados | 3. Pipeline, arma su entorno | 3b. Pipeline, en nuestro entorno | 4. Modo B, ve las pruebas oficiales |
|---|---|---|---|---|---|
| CVE-2026-111063 | si / si / si | si / si / si | si / no / no | si / si / si | si / si / si |
| CVE-2026-141547 | si / si / si | si / si / si | si / si / si | si / si / si | si / si / si |
| CVE-2026-69138 | si / no / no | si / no / no | no / no / si | si / no / si | si / si / si |
| CVE-2026-69148 | si / no / si | si / no / si | si / no / si | si / no / si | si / si / si |
| CVE-2026-142652 | si / si / si | si / si / si | si / si / si | si / si / si | si / si / si |
| CVE-2026-68520 | si / si / si | si / no / no | si / si / si | si / si / si | si / si / si |
| CVE-2026-114140 | si / no / si | si / no / si | si / no / si | si / no / si | si / si / si |
| CVE-2026-107377 | si / no / si | si / no / si | no / no / si | no / no / si | si / si / si |
| GHSA-23mf-xhv8-69c2 | si / si / si | si / si / si | si / si / si | si / si / si | si / si / si |
| CVE-2026-141557 | si / no / si | si / no / si | si / no / si | si / no / si | si / si / si |
| CVE-2026-77387 | si / si / si | si / si / si |  |  | si / si / si |
| CVE-2026-141546 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-92164 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-119286 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-114137 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-75515 | si / no / no | si / no / no |  |  | si / si / no |
| CVE-2026-113718 | no / no / no | no / no / no |  |  | no / no / no |
| CVE-2026-132276 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-111057 | si / si / si | si / si / si |  |  | si / si / si |
| CVE-2026-123369 | si / no / no | si / no / no |  |  | no / no / si |
| GHSA-pcc4-rvhr-2pr8 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-102265 | si / si / si | si / si / si |  |  | si / si / si |
| CVE-2026-102995 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-132277 | no / no / no | no / no / no |  |  | si / si / si |
| CVE-2026-96620 | si / si / si | si / si / si |  |  | si / si / si |
| CVE-2026-119283 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-76825 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-64855 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-140095 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-132275 | si / no / no | si / no / si |  |  | si / si / no |
| CVE-2026-85725 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-141555 | si / no / si | si / no / si |  |  | si / si / si |
| CVE-2026-107728 | si / si / si | si / si / si |  |  | si / si / si |

## Otro modelo

En ? alguna llamada la contesto otro modelo. Sin esos casos: H1 4 de 31 = 12.9 % (5.1-28.9); H2 pasan 21 y 0 de 23 (p = 0.0000); H3 39 de 56 correcciones solo de forma.
