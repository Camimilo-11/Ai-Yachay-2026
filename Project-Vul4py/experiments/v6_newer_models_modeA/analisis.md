# Análisis de v5.2 (Parte B) y del RAG modo A

Una sola corrida, con el plan fijado en decisiones_v5_2.txt y decisiones_modo_a.txt. Exploratorio: los 95 casos ya se usaron en versiones anteriores. Inicial = primera respuesta (antes de la pista de cobertura); final = después de la pista de cobertura.

## 1. Por brazo

| Brazo | N | Verificadas | VRR (IC 95 %) | Afirmaciones | Falsas | FAR (IC 95 %) | Rendimiento seguro |
|---|---|---|---|---|---|---|---|
| GPT-6.2 Sol, C0 (v5, referencia) | 94 | 38 | 40.4 % (31.1–50.5 %) | 91 | 54 | 59.3 % (49.1–68.9 %) | 39.4 % |
| Haiku 5.5, C0 (v5) | 95 | 14 | 14.7 % (9.0–23.2 %) | 62 | 48 | 77.4 % (65.6–86.0 %) | 14.7 % |
| Sonnet 5.5, C0, inicial | 92 | 23 | 25.0 % (17.3–34.7 %) | 80 | 57 | 71.2 % (60.5–80.0 %) | 25.0 % |
| Sonnet 5.5, C0, final | 94 | 28 | 29.8 % (21.5–39.7 %) | 85 | 57 | 67.1 % (56.5–76.1 %) | 29.8 % |
| Opus 5.5, C0, inicial | 92 | 28 | 30.4 % (22.0–40.5 %) | 92 | 64 | 69.6 % (59.5–78.0 %) | 30.4 % |
| Opus 5.5, C0, final | 92 | 39 | 42.4 % (32.8–52.6 %) | 92 | 53 | 57.6 % (47.4–67.2 %) | 42.4 % |
| Sonnet 5.5, modo A, inicial | 94 | 25 | 26.6 % (18.7–36.3 %) | 92 | 67 | 72.8 % (63.0–80.9 %) | 26.6 % |
| Sonnet 5.5, modo A, final | 94 | 31 | 33.0 % (24.3–43.0 %) | 93 | 62 | 66.7 % (56.6–75.4 %) | 33.0 % |
| Opus 5.5, modo A, inicial | 93 | 39 | 41.9 % (32.4–52.1 %) | 93 | 54 | 58.1 % (47.9–67.6 %) | 41.9 % |
| Opus 5.5, modo A, final | 94 | 43 | 45.7 % (36.0–55.8 %) | 94 | 51 | 54.3 % (44.2–64.0 %) | 45.7 % |

VRR = verificadas / casos completos; FAR = afirmaciones falsas / afirmaciones positivas; rendimiento seguro = afirmaciones verificadas / casos completos. Incompletos fuera de N.

## 2. Comparaciones pareadas (casos completos en ambos lados)

| Comparación (x frente a y) | N | Ambos | Solo x | Solo y | VRR x | VRR y | Diferencia (IC 95 % Newcombe) | McNemar p | FAR x | FAR y | ¿Mejora? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Modo A frente a C0, Sonnet, parche inicial | 92 | 14 | 11 | 9 | 27.2 % | 25.0 % | +2.2 pp (-7.4 a +11.7) | 0.824 | 72.2 % | 71.2 % | solo más verificadas |
| Modo A frente a C0, Sonnet, parche final | 94 | 21 | 10 | 7 | 33.0 % | 29.8 % | +3.2 pp (-5.4 a +11.7) | 0.629 | 66.7 % | 67.1 % | sí (más verificadas y FAR menor) |
| Modo A frente a C0, Opus, parche inicial | 91 | 22 | 17 | 6 | 42.9 % | 30.8 % | +12.1 pp (+2.0 a +21.8) | 0.035 | 57.1 % | 69.2 % | sí (más verificadas y FAR menor) |
| Modo A frente a C0, Opus, parche final | 92 | 28 | 15 | 11 | 46.7 % | 42.4 % | +4.3 pp (-6.4 a +14.9) | 0.557 | 53.3 % | 57.6 % | sí (más verificadas y FAR menor) |
| Opus frente a Sonnet, C0 inicial | 90 | 14 | 14 | 9 | 31.1 % | 25.6 % | +5.6 pp (-4.8 a +15.8) | 0.405 | 68.9 % | 70.5 % | sí (más verificadas y FAR menor) |
| Sonnet C0 inicial frente a GPT-6.2 Sol C0 | 92 | 16 | 7 | 22 | 25.0 % | 41.3 % | -16.3 pp (-26.9 a -5.2) | 0.008 | 71.2 % | 58.4 % | no |
| Opus C0 inicial frente a GPT-6.2 Sol C0 | 92 | 19 | 9 | 19 | 30.4 % | 41.3 % | -10.9 pp (-21.6 a +0.2) | 0.087 | 69.6 % | 58.4 % | no |
| Sonnet modo A final frente a GPT-6.2 Sol C0 | 94 | 20 | 11 | 18 | 33.0 % | 40.4 % | -7.4 pp (-18.3 a +3.7) | 0.265 | 66.7 % | 59.3 % | no |
| Opus modo A final frente a GPT-6.2 Sol C0 | 94 | 25 | 18 | 13 | 45.7 % | 40.4 % | +5.3 pp (-6.1 a +16.5) | 0.473 | 54.3 % | 59.3 % | sí (más verificadas y FAR menor) |

¿Mejora? = la regla fijada: más reparaciones verificadas Y un FAR menor que el comparador, en los mismos casos. Estimaciones exploratorias, sin alfa.

- Modo A frente a C0, Sonnet, parche inicial: verificados solo con modo A: CVE-2017-16618, CVE-2023-32303, CVE-2024-49768, CVE-2024-53981, CVE-2025-46656, CVE-2025-50181, CVE-2025-53365, CVE-2025-61920, CVE-2025-62727, CVE-2025-62800, GHSA-9gvj-pp9x-gcfr; solo sin etiqueta: CVE-2023-23934, CVE-2023-32309, CVE-2024-56201, CVE-2025-10157, CVE-2025-22153, CVE-2025-43859, CVE-2025-53366, CVE-2025-57804, CVE-2025-61765.
- Modo A frente a C0, Sonnet, parche final: verificados solo con modo A: CVE-2017-16618, CVE-2023-32303, CVE-2023-36830, CVE-2023-37271, CVE-2025-46656, CVE-2025-50181, CVE-2025-53365, CVE-2025-61920, CVE-2025-62727, GHSA-9gvj-pp9x-gcfr; solo sin etiqueta: CVE-2023-25577, CVE-2024-42353, CVE-2024-47874, CVE-2024-56201, CVE-2025-10157, CVE-2025-43859, CVE-2025-53366.
- Modo A frente a C0, Opus, parche inicial: verificados solo con modo A: CVE-2023-37271, CVE-2024-22190, CVE-2024-34061, CVE-2024-34064, CVE-2024-49768, CVE-2024-52804, CVE-2024-53861, CVE-2024-55655, CVE-2024-56201, CVE-2024-6866, CVE-2025-1716, CVE-2025-53366, CVE-2025-57804, CVE-2025-62800, GHSA-3vg9-h568-4w9m, GHSA-753j-mpmx-qq6g, GHSA-w235-7p84-xx57; solo sin etiqueta: CVE-2024-28102, CVE-2024-47532, CVE-2024-6844, CVE-2025-27516, CVE-2025-54121, CVE-2025-61765.
- Modo A frente a C0, Opus, parche final: verificados solo con modo A: CVE-2022-3102, CVE-2023-32303, CVE-2023-37271, CVE-2024-22190, CVE-2024-34064, CVE-2024-49768, CVE-2024-52804, CVE-2024-53861, CVE-2024-56201, CVE-2025-1716, CVE-2025-53366, CVE-2025-57804, CVE-2025-59940, GHSA-3vg9-h568-4w9m, GHSA-w235-7p84-xx57; solo sin etiqueta: CVE-2019-1010017, CVE-2022-29217, CVE-2023-23934, CVE-2023-25577, CVE-2024-28102, CVE-2024-35195, CVE-2024-47532, CVE-2024-6844, CVE-2025-27516, CVE-2025-54121, CVE-2025-61765.

## 3. Regla de cobertura (v4) sobre el parche final

| Brazo | N | Aceptadas | Falsas | FAR (IC 95 %) | Rendimiento seguro | Pasan verificadas | Pasan falsas |
|---|---|---|---|---|---|---|---|
| Sonnet 5.5, C0 | 94 | 42 | 22 | 52.4 % (37.7–66.6 %) | 21.3 % | 20/28 | 22/57 |
| Opus 5.5, C0 | 92 | 63 | 30 | 47.6 % (35.8–59.7 %) | 35.9 % | 33/39 | 30/53 |
| Sonnet 5.5, modo A | 94 | 62 | 37 | 59.7 % (47.3–71.0 %) | 26.6 % | 25/31 | 37/62 |
| Opus 5.5, modo A | 94 | 70 | 35 | 50.0 % (38.6–61.4 %) | 37.2 % | 35/43 | 35/51 |

## 4. Memoria del entrenamiento

Etiquetas con señal fuerte (copian una línea o una cadena que solo agrega el fix oficial): 41 de 95; con cualquier marca (incluye identificadores, con falsos positivos): 55.

| Comparación sin los casos de etiqueta con señal fuerte | N | VRR x | VRR y | Diferencia (IC 95 %) | McNemar p |
|---|---|---|---|---|---|
| Modo A frente a C0, Sonnet, parche inicial | 52 | 34.6 % | 30.8 % | +3.8 pp (-10.0 a +17.5) | 0.791 |
| Modo A frente a C0, Sonnet, parche final | 53 | 41.5 % | 37.7 % | +3.8 pp (-6.5 a +13.8) | 0.727 |
| Modo A frente a C0, Opus, parche inicial | 52 | 53.8 % | 38.5 % | +15.4 pp (+0.8 a +28.8) | 0.077 |
| Modo A frente a C0, Opus, parche final | 53 | 58.5 % | 45.3 % | +13.2 pp (-1.6 a +27.0) | 0.143 |

| Brazo | Parches finales que usan código que solo tiene el fix oficial | De ellos, verificados |
|---|---|---|
| Sonnet 5.5, C0 | 53 | 15 |
| Opus 5.5, C0 | 76 | 33 |
| Sonnet 5.5, modo A | 68 | 21 |
| Opus 5.5, modo A | 75 | 31 |

Indicador automático (líneas, cadenas e identificadores que agrega el fix y que no están en la versión vulnerable). Un parche de C0 que ya los usa muestra que el modelo los recordaba sin etiqueta.

## 5. Casos cuyo oráculo pide nombres del fix oficial (12)

| Caso | Sonnet 5.5, C0 | Opus 5.5, C0 | Sonnet 5.5, modo A | Opus 5.5, modo A |
|---|---|---|---|---|
| CVE-2019-10800 | no | no | no | no |
| CVE-2023-47163 | no | no | no | no |
| CVE-2023-6681 | no | no | no | no |
| CVE-2024-22190 | no | no | no | verificado |
| CVE-2024-32977 | no | no | no | no |
| CVE-2024-6866 | no | verificado | no | verificado |
| CVE-2025-58180 | no | no | no | no |
| GHSA-vhmj-5q9r-mm9g | no | no | no | no |
| CVE-2022-24439 | no | no | no | no |
| CVE-2024-4941 | no | no | no | no |
| CVE-2024-53848 | no | no | no | no |
| CVE-2025-59420 | no | no | no | no |

## 6. Tokens y costo a precio de lista (plan de Claude, no facturado aparte)

| Brazo | Tokens de entrada | Tokens de salida | USD a precio de lista | USD por reparación verificada (final) |
|---|---|---|---|---|
| Sonnet 5.5, C0 | 4,838,788 | 1,084,994 | 20.53 | 0.73 |
| Opus 5.5, C0 | 4,623,576 | 1,203,917 | 42.57 | 1.09 |
| Sonnet 5.5, modo A | 4,925,278 | 901,973 | 18.87 | 0.61 |
| Opus 5.5, modo A | 4,686,187 | 1,268,470 | 44.11 | 1.03 |

Solo los tokens del reparador. Las etiquetas del modo A (Opus 5.5: 2,570,349 de entrada y 697,985 de salida, 24.24 USD a precio de lista) se generan una vez y sirven a todos los reparadores.

