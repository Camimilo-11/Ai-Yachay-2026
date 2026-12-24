# v13 (v5.3): Claude Fable 5.2 como reparador en C0 + pista de cobertura

Decisiones en `prereg/decisiones_v5_3_fable.txt` (con la adenda 1: 63 casos rehechos tras el error de limite del plan).
Corrida: 13 de diciembre de 2026, 04:08-06:28 UTC (primera parte) y 12:53-16:07 UTC (reanudacion). `v53_fable_completo.tgz`
tiene todo; `v53_fable.tgz` es la primera parte, incompleta, que se conserva como registro. `tabla_resultados_vul4py.png` es un resumen
de v8, v10, v11 y v13 hecho el 14 de diciembre; la regla de cobertura que resalta no se confirmo despues (`../v10_modo_c_v2_v3/README_fable_30_95.md`).

## Resultado (95 casos completos, 94 reclamos)

| Medida | Original | Con formato reparado |
|---|---|---|
| VRR | 68/95 = 71.6% (61.8-79.7) | 73/95 = 76.8% (67.4-84.2) |
| FAR | 26/94 = 27.7% (19.6-37.4) | 21/94 = 22.3% (15.1-31.8) |

Comparacion pareada en los casos completos de ambos (McNemar exacto):

| Frente a | Casos | Fable | El otro | Solo Fable | Solo el otro | p |
|---|---|---|---|---|---|---|
| Opus 5.5 C0, original | 92 | 68 (73.9%) | 39 (42.4%) | 30 | 1 | 3e-08 |
| Opus 5.5 C0, con formato | 92 | 72 (78.3%) | 56 (60.9%) | 17 | 1 | 0.00014 |
| Sonnet 5.5 C0, original | 94 | 68 (72.3%) | 28 (29.8%) | 44 | 4 | 1.5e-09 |
| Sonnet 5.5 C0, con formato | 94 | 72 (76.6%) | 41 (43.6%) | 32 | 1 | 7.9e-09 |

El formato le afecta mucho menos que a Opus y Sonnet: recupera 5 reparaciones (Opus 17, Sonnet 13).

## Tokens y costo (precio de API que informa Claude Code; por el plan no se cobra aparte)

| Brazo | Llamadas | Entrada | Salida | Costo | Por reparacion verificada (original / con formato) |
|---|---|---|---|---|---|
| Fable 5.2 C0 | 146 | 4.71 M | 2.05 M | 154.40 USD | 2.27 / 2.12 USD |
| Fable 5.2, llamadas perdidas por el limite | 3 | 0.51 M | 0.06 M | 10.49 USD | (2.42 USD por verificada si se suman) |
| Opus 5.5 C0 (v5.2) | 146 | 4.62 M | 1.20 M | 61.07 USD | 1.57 / 1.09 USD |
| Sonnet 5.5 C0 (v5.2) | 158 | 4.84 M | 1.08 M | 30.11 USD | 1.08 / 0.73 USD |

Precio de lista de Fable 5.2: 8/40 USD por millon de tokens de entrada/salida (Opus 5.5 4/20, Sonnet 5.5 2/10).
Detalle por llamada en `completo/runs/v53/tokens_c0fable.csv`.


## FAR2 (exploit oficial relajado, v12)

Solo un parche final de Fable puede cambiar con FAR2: CVE-2023-47163 (el mismo sha256 ya reevaluado en v12, pasa el exploit relajado). VRR 69/95 = 72.6 %, FAR 25/94 = 26.6 %; con formato + FAR2: VRR 74/95 = 77.9 %, FAR 20/94 = 21.3 %.

## Modo B con Fable en los 14 casos que fallo en C0 (`prereg/decisiones_modo_b_fable.txt`, 13 de diciembre de 2026, 19:52-21:26 UTC)

Retroalimentacion del oraculo (tests que fallaron), hasta 2 correcciones, formato reparado en cada ronda. Mide un techo de capacidad, no un sistema desplegable. Se excluyeron antes de correr 8 casos (`prereg/fable_excluidos8.tsv`: 7 dependen del diseno del fix oficial, 1 error de datos).

| Resultado | Casos |
|---|---|
| Reparados en la ronda 1 | 13 |
| No reparado tras 2 correcciones | 1 (CVE-2025-5120: bloquea el exploit, rompe 1 test funcional) |

| Medida | Valor (Wilson 95 %) |
|---|---|
| Casos reparables (87): C0 con formato | 73/87 = 83.9 % (74.8-90.2) |
| Casos reparables (87): con retroalimentacion | 86/87 = 98.9 % (93.8-99.8) |
| Los 95 casos (8 excluidos como no reparados) | 86/95 = 90.5 % (83.0-94.9) |
| Afirmaciones en los 14 | 14, 1 falsa (CVE-2025-5120) |

Costo: 15 llamadas, 0.74 M tokens de entrada y 0.37 M de salida, 26.62 USD al precio de API (por el plan). Datos en `modoB_fable14.tgz` y `modoB/`.

## Modo B "original", sin normalizador (bfable_orig, 14 de diciembre de 2026, 00:5x-01:17 UTC)

Los 6 casos donde intervino el normalizador, con modo_b.py sin cambios: los 5 que en C0 fallaban solo por formato se reparan en la ronda 1; CVE-2024-47164, continuando su registro desde la ronda 1 sin normalizar, no se repara en la ronda 2 (rompe 1 test funcional y fallan 3 de exploit).

| Modo B de Fable | Original (sin normalizador) | Con formato reparado |
|---|---|---|
| 95 casos (8 excluidos como no reparados) | 85/95 = 89.5% (81.7-94.2) | 86/95 = 90.5% (83.0-94.9) |
| 87 reparables | 85/87 = 97.7% (92.0-99.4) | 86/87 = 98.9% (93.8-99.8) |
| 65 de confirmacion | 57/65 = 87.7% (77.5-93.6) | 58/65 = 89.2% (79.4-94.7) |
| FAR, 95 casos (94 reclamos) | 9/94 = 9.6% (5.1-17.2) | 8/94 = 8.5% |
| FAR, 65 casos (64 reclamos) | 7/64 = 10.9% (5.4-20.9) | 6/64 = 9.4% |
