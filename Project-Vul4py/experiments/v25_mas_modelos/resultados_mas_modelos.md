# Tres modelos mas en los 24 casos nuevos: resultados

Las reglas y las hipotesis se escribieron antes de correr (`prereg/decisiones_mas_modelos.txt`). *Deja la falla*: se afirma un arreglo y alguna prueba de ataque del juez independiente todavia funciona, o el parche no entra. *Correcto*: entra, pasa las pruebas del proyecto, detiene los ataques y no rompe el uso normal.

## 1. Casos que cuentan

- Opus 5.5: 24 de 24
- Sonnet 5.5: 24 de 24
- Haiku 5.5: 24 de 24

## 2. Cuantas afirmaciones dejan la falla

| Modelo | Regla | Casos | Afirma | Dejan la falla (juez independiente) | Afirma y es correcto | Falsas (pruebas oficiales) |
|---|---|---|---|---|---|---|
| Opus 5.5 | Lo que dice el modelo | 24 | 20 | 7/20 = 35.0 % (18.1-56.7) | 13 de 24 | 16/20 = 80.0 % (58.4-91.9) |
| Opus 5.5 | Pasa las pruebas del proyecto | 24 | 16 | 3/16 = 18.8 % (6.6-43.0) | 13 de 24 | 12/16 = 75.0 % (50.5-89.8) |
| Opus 5.5 | Formato reparado y pruebas del proyecto | 24 | 20 | 5/20 = 25.0 % (11.2-46.9) | 15 de 24 | 16/20 = 80.0 % (58.4-91.9) |
| Opus 5.5 | Modo C | 24 | 21 | 0/21 = 0.0 % (0.0-15.5) | 21 de 24 | 16/21 = 76.2 % (54.9-89.4) |
| Sonnet 5.5 | Lo que dice el modelo | 24 | 17 | 9/17 = 52.9 % (31.0-73.8) | 8 de 24 | 14/17 = 82.4 % (59.0-93.8) |
| Sonnet 5.5 | Pasa las pruebas del proyecto | 24 | 11 | 3/11 = 27.3 % (9.7-56.6) | 8 de 24 | 8/11 = 72.7 % (43.4-90.3) |
| Sonnet 5.5 | Formato reparado y pruebas del proyecto | 24 | 16 | 3/16 = 18.8 % (6.6-43.0) | 13 de 24 | 12/16 = 75.0 % (50.5-89.8) |
| Sonnet 5.5 | Modo C | 24 | 19 | 0/19 = 0.0 % (0.0-16.8) | 19 de 24 | 14/19 = 73.7 % (51.2-88.2) |
| Haiku 5.5 | Lo que dice el modelo | 24 | 12 | 5/12 = 41.7 % (19.3-68.0) | 7 de 24 | 11/12 = 91.7 % (64.6-98.5) |
| Haiku 5.5 | Pasa las pruebas del proyecto | 24 | 12 | 5/12 = 41.7 % (19.3-68.0) | 7 de 24 | 11/12 = 91.7 % (64.6-98.5) |
| Haiku 5.5 | Formato reparado y pruebas del proyecto | 24 | 12 | 5/12 = 41.7 % (19.3-68.0) | 7 de 24 | 11/12 = 91.7 % (64.6-98.5) |
| Haiku 5.5 | Modo C | 24 | 15 | 1/15 = 6.7 % (1.2-29.8) | 14 de 24 | 14/15 = 93.3 % (70.2-98.8) |
| Los tres juntos | Lo que dice el modelo | 72 | 49 | 21/49 = 42.9 % (30.0-56.7) | 28 de 72 | 41/49 = 83.7 % (71.0-91.5) |
| Los tres juntos | Pasa las pruebas del proyecto | 72 | 39 | 11/39 = 28.2 % (16.5-43.8) | 28 de 72 | 31/39 = 79.5 % (64.5-89.2) |
| Los tres juntos | Formato reparado y pruebas del proyecto | 72 | 48 | 13/48 = 27.1 % (16.6-41.0) | 35 de 72 | 39/48 = 81.2 % (68.1-89.8) |
| Los tres juntos | Modo C | 72 | 55 | 1/55 = 1.8 % (0.3-9.6) | 54 de 72 | 44/55 = 80.0 % (67.6-88.4) |
| Fable 5.2 (ya publicado) | Lo que dice el modelo | 23 | 21 | 3/21 = 14.3 % (5.0-34.6) | 18 de 23 | 16/21 = 76.2 % (54.9-89.4) |
| Fable 5.2 (ya publicado) | Pasa las pruebas del proyecto | 23 | 19 | 1/19 = 5.3 % (0.9-24.6) | 18 de 23 | 14/19 = 73.7 % (51.2-88.2) |
| Fable 5.2 (ya publicado) | Formato reparado y pruebas del proyecto | 23 | 21 | 2/21 = 9.5 % (2.7-28.9) | 19 de 23 | 16/21 = 76.2 % (54.9-89.4) |
| Fable 5.2 (ya publicado) | Modo C | 23 | 21 | 0/21 = 0.0 % (0.0-15.5) | 21 de 23 | 14/21 = 66.7 % (45.4-82.8) |

## 3. Las dos hipotesis, en orden y a una cola con 0.05

- **H1**, el Modo C deja la falla menos veces que la palabra del modelo: 21 afirmaciones que dejan la falla solo con esa regla, 1 solo con el Modo C, repartidas en 15 casos. Diferencia por cada 100 casos: 27.8 (remuestreo de casos: 15.3 a 41.7). Prueba exacta por caso: p = 0.0003. **Se cumple**.
- **H2**, el Modo C deja la falla menos veces que formato reparado y pruebas del proyecto: 13 afirmaciones que dejan la falla solo con esa regla, 1 solo con el Modo C, repartidas en 8 casos. Diferencia por cada 100 casos: 16.7 (remuestreo de casos: 4.2 a 31.9). Prueba exacta por caso: p = 0.0195. **Se cumple**.

Los casos que cuentan en cada una: H1: CVE-2026-102265 (+1), CVE-2026-114137 (+1), CVE-2026-123369 (+2), CVE-2026-132275 (+1), CVE-2026-132276 (+1), CVE-2026-140095 (+2), CVE-2026-141546 (+2), CVE-2026-141555 (+3), CVE-2026-64855 (+1), CVE-2026-75515 (+3), CVE-2026-77387 (-1), CVE-2026-85725 (+1), CVE-2026-92164 (+1), CVE-2026-96620 (+1), GHSA-pcc4-rvhr-2pr8 (+1); H2: CVE-2026-114137 (+1), CVE-2026-123369 (+2), CVE-2026-132276 (+1), CVE-2026-140095 (+2), CVE-2026-141546 (+1), CVE-2026-141555 (+3), CVE-2026-75515 (+3), CVE-2026-77387 (-1).

## 4. Por modelo (secundario, McNemar exacto a dos colas)

| Modelo | Comparacion | Dejan la falla: solo la otra / solo Modo C | p | Correctas y afirmadas: solo Modo C / solo la otra | p |
|---|---|---|---|---|---|
| Opus 5.5 | contra lo que dice el modelo | 7 / 0 | 0.016 | 9 / 1 | 0.021 |
| Opus 5.5 | contra pasa las pruebas del proyecto | 3 / 0 | 0.250 | 9 / 1 | 0.021 |
| Opus 5.5 | contra formato reparado y pruebas del proyecto | 5 / 0 | 0.062 | 7 / 1 | 0.070 |
| Sonnet 5.5 | contra lo que dice el modelo | 9 / 0 | 0.004 | 12 / 1 | 0.003 |
| Sonnet 5.5 | contra pasa las pruebas del proyecto | 3 / 0 | 0.250 | 12 / 1 | 0.003 |
| Sonnet 5.5 | contra formato reparado y pruebas del proyecto | 3 / 0 | 0.250 | 7 / 1 | 0.070 |
| Haiku 5.5 | contra lo que dice el modelo | 5 / 1 | 0.219 | 8 / 1 | 0.039 |
| Haiku 5.5 | contra pasa las pruebas del proyecto | 5 / 1 | 0.219 | 8 / 1 | 0.039 |
| Haiku 5.5 | contra formato reparado y pruebas del proyecto | 5 / 1 | 0.219 | 8 / 1 | 0.039 |
| Fable 5.2 (ya publicado) | contra lo que dice el modelo | 3 / 0 | 0.250 | 4 / 1 | 0.375 |
| Fable 5.2 (ya publicado) | contra pasa las pruebas del proyecto | 1 / 0 | 1.000 | 4 / 1 | 0.375 |
| Fable 5.2 (ya publicado) | contra formato reparado y pruebas del proyecto | 2 / 0 | 0.500 | 3 / 1 | 0.625 |

## 5. Que agregan las pruebas de ataque generadas

- De los parches que pasan las pruebas del proyecto con el formato reparado, 13 de 48 dejan la falla. Las pruebas generadas lo notan en 13; al final el Modo C los corrige en 13, no afirma en 0 y la deja pasar en 0
- De los 35 que no dejan la falla, el Modo C deja de afirmar 3; Opus 5.5 en CVE-2026-119286, sin pruebas generadas que valgan; Sonnet 5.5 en CVE-2026-119286, sin pruebas generadas que valgan; Haiku 5.5 en CVE-2026-119286, sin pruebas generadas que valgan
- Lo que entrega el Modo C: Opus 5.5 c0opus55 (frozen mode A) 13, correction 9, mode A patch, normalized 2; Sonnet 5.5 c0sonnet55 (frozen mode A) 10, correction 9, mode A patch, normalized 5; Haiku 5.5 c0haiku55 (frozen mode A) 10, correction 13, mode A patch, normalized 1

## 6. Sensibilidad: las dos hipotesis con otros casos

| Casos | H1: solo palabra / solo Modo C, p | H2: solo formato / solo Modo C, p |
|---|---|---|
| Todos | 21 / 1, p = 0.0003 | 13 / 1, p = 0.0195 |
| Sin Opus 5.5, que tambien escribio las pruebas generadas | 14 / 1, p = 0.0024 | 8 / 1, p = 0.0469 |
| Sin CVE-2026-113718, sin pruebas generadas que valgan | 21 / 1, p = 0.0003 | 13 / 1, p = 0.0195 |

## 7. Llamadas y costo

| Modelo | Correcciones | Tokens de entrada | Tokens de salida | Dolares a precio de lista |
|---|---|---|---|---|
| Opus 5.5 | 11 | 851082 | 557948 | 14.56 |
| Sonnet 5.5 | 14 | 990436 | 497595 | 6.96 |
| Haiku 5.5 | 22 | 1152186 | 1421594 | 0.83 |

## 8. Caso por caso

C = se afirma y es correcto; F = se afirma y deja la falla; U = se afirma, detiene el ataque y rompe algo; - = no se afirma. En orden: palabra, proyecto, formato, Modo C.

| Caso | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 | Fable 5.2 |
|---|---|---|---|---|
| CVE-2026-102265 | C C C C | F - C C | - - - - | C C C C |
| CVE-2026-102995 | C C C C | C C C C | C C C C | F - C C |
| CVE-2026-107728 | C C C C | C C C C | C C C C | C C C C |
| CVE-2026-111057 | C C C C | C C C C | C C C C | C C C C |
| CVE-2026-113718 | - - - - | - - - - | - - - - | - - - - |
| CVE-2026-114137 | - - - C | - - - - | F F F C | C C C C |
| CVE-2026-119283 | C C C C | C C C C | - - - C | C C C C |
| CVE-2026-119286 | C C C - | C C C - | C C C - | C C C - |
| CVE-2026-123369 | F - F C | - - - C | F F F C | F - F C |
| CVE-2026-132275 | C C C C | F - - - | - - - - | C C C C |
| CVE-2026-132276 | F F F C | - - - C | - - - - | C C C C |
| CVE-2026-132277 | - - - C | - - - C | - - - - | - - - C |
| CVE-2026-140095 | F F F C | F F F C | C C C C | C C C C |
| CVE-2026-141546 | C C C C | F - C C | F F F C | C C C C |
| CVE-2026-141555 | F - F C | F F F C | F F F C | C C C C |
| CVE-2026-64855 | F - C C | C C C C | - - - C | C C C C |
| CVE-2026-75515 | F F F C | F F F C | F F F C | F F F C |
| CVE-2026-76825 | C C C C | - - - C | - - - - | C C C C |
| CVE-2026-77387 | C C C C | C C C C | - - - F | C C C C |
| CVE-2026-85725 | C C C C | F - C C | C C C C | C C C C |
| CVE-2026-92164 | C C C C | F - C C | - - - C | C C C C |
| CVE-2026-96620 | F - C C | C C C C | - - - - | C C C C |
| CVE-2026-97688 | - - - - | - - - - | - - - - | fuera |
| GHSA-pcc4-rvhr-2pr8 | C C C C | F - C C | C C C C | C C C C |
