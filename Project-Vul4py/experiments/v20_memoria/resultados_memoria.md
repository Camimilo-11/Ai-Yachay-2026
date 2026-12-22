# Huellas del fix oficial en las respuestas de C0 (95 casos)

Casos con al menos una huella: 47 de 95 (116 nombres). Huella amplia: 50 casos (152 nombres). Frases: 74 casos.

## Medida principal y secundarias

| Modelo | Casos con huella reproducida | Sin los 3 casos ya vistos | Nombres reproducidos | Huella amplia, casos | Frases copiadas, casos |
|---|---|---|---|---|---|
| GPT-6.2 Sol | 14/47 = 30% (19-44) | 14/44 = 32% (20-47) | 20/116 = 17% (11-25) | 16/50 = 32% (21-46) | 14/74 = 19% (12-29) |
| Haiku 5.5 | 3/47 = 6% (2-17) | 3/44 = 7% (2-18) | 3/116 = 3% (1-7) | 5/50 = 10% (4-21) | 7/74 = 9% (5-18) |
| Sonnet 5.5 | 23/47 = 49% (35-63) | 22/44 = 50% (36-64) | 36/116 = 31% (23-40) | 25/50 = 50% (37-63) | 26/74 = 35% (25-46) |
| Opus 5.5 | 40/47 = 85% (72-93) | 37/44 = 84% (71-92) | 70/116 = 60% (51-69) | 42/50 = 84% (71-92) | 46/74 = 62% (51-72) |
| Fable 5.2 | 39/47 = 83% (70-91) | 36/44 = 82% (68-90) | 79/116 = 68% (59-76) | 41/50 = 82% (69-90) | 58/74 = 78% (68-86) |
| Opus 5.6 | 31/47 = 66% (52-78) | 30/44 = 68% (53-80) | 47/116 = 41% (32-50) | 33/50 = 66% (52-78) | 43/74 = 58% (47-69) |

## Control 1: coincidencia con el fix y coincidencia entre modelos

Por nombre. Entre modelos: pares (otro modelo, nombre nuevo que invento y que no esta en el fix) que este modelo tambien escribe.

| Modelo | Con el fix | Con otros modelos | Diferencia (IC 95% por remuestreo de casos) |
|---|---|---|---|
| GPT-6.2 Sol | 20/116 = 17% (11-25) | 26/187 = 14% (10-20) | +3 puntos (-10 a +19) |
| Haiku 5.5 | 3/116 = 3% (1-7) | 24/212 = 11% (8-16) | -9 puntos (-21 a +3) |
| Sonnet 5.5 | 36/116 = 31% (23-40) | 44/191 = 23% (18-30) | +8 puntos (-10 a +28) |
| Opus 5.5 | 70/116 = 60% (51-69) | 37/202 = 18% (14-24) | +42 puntos (+23 a +62) |
| Fable 5.2 | 79/116 = 68% (59-76) | 36/189 = 19% (14-25) | +49 puntos (+29 a +71) |
| Opus 5.6 | 47/116 = 41% (32-50) | 29/189 = 15% (11-21) | +25 puntos (+10 a +41) |

## El juez exige un nombre que inventó el fix: 20 casos

| Modelo | Verificados en esos casos | De esos, con todos los nombres exigidos | Verificados en el resto |
|---|---|---|---|
| GPT-6.2 Sol | 3/20 = 15% (5-36) | 3 de 3 | 35/74 = 47% (36-59) |
| Haiku 5.5 | 1/20 = 5% (1-24) | 1 de 1 | 14/75 = 19% (11-29) |
| Sonnet 5.5 | 3/20 = 15% (5-36) | 3 de 3 | 38/74 = 51% (40-62) |
| Opus 5.5 | 6/19 = 32% (15-54) | 6 de 6 | 50/73 = 68% (57-78) |
| Fable 5.2 | 12/20 = 60% (39-78) | 12 de 12 | 61/75 = 81% (71-89) |
| Opus 5.6 | 8/20 = 40% (22-61) | 8 de 8 | 55/75 = 73% (62-82) |

## Verificados segun haya o no huella reproducida (C0, formato reparado; casos con huella)

| Modelo | Con huella reproducida | Sin huella reproducida |
|---|---|---|
| GPT-6.2 Sol | 5/14 = 36% (16-61) | 5/33 = 15% (7-31) |
| Haiku 5.5 | 1/3 = 33% (6-79) | 1/44 = 2% (0-12) |
| Sonnet 5.5 | 8/23 = 35% (19-55) | 3/24 = 12% (4-31) |
| Opus 5.5 | 18/39 = 46% (32-61) | 1/7 = 14% (3-51) |
| Fable 5.2 | 29/39 = 74% (59-85) | 1/8 = 12% (2-47) |
| Opus 5.6 | 17/31 = 55% (38-71) | 6/16 = 38% (18-61) |

## Efecto en los resultados: todos los casos y solo los que no tienen huella reproducida por ese modelo

| Sistema | Casos | VRR | Afirmaciones | FAR |
|---|---|---|---|---|
| C0 GPT-6.2 Sol, todos | 94 | 38/94 = 40% (31-51) | 91 | 54/91 = 59% (49-69) |
| C0 GPT-6.2 Sol, sin huella | 80 | 33/80 = 41% (31-52) | 77 | 45/77 = 58% (47-69) |
| C0 Haiku 5.5, todos | 95 | 15/95 = 16% (10-24) | 62 | 47/62 = 76% (64-85) |
| C0 Haiku 5.5, sin huella | 92 | 14/92 = 15% (9-24) | 59 | 45/59 = 76% (64-85) |
| C0 Sonnet 5.5, todos | 94 | 41/94 = 44% (34-54) | 85 | 45/85 = 53% (42-63) |
| C0 Sonnet 5.5, sin huella | 71 | 33/71 = 46% (35-58) | 64 | 32/64 = 50% (38-62) |
| C0 Opus 5.5, todos | 92 | 56/92 = 61% (51-70) | 92 | 36/92 = 39% (30-49) |
| C0 Opus 5.5, sin huella | 53 | 38/53 = 72% (58-82) | 53 | 15/53 = 28% (18-42) |
| C0 Fable 5.2, todos | 95 | 73/95 = 77% (67-84) | 94 | 21/94 = 22% (15-32) |
| C0 Fable 5.2, sin huella | 56 | 44/56 = 79% (66-87) | 55 | 11/55 = 20% (12-32) |
| Modo C Fable 5.2, todos | 95 | 74/95 = 78% (69-85) | 85 | 17/85 = 20% (13-30) |
| Modo C Fable 5.2, sin huella | 56 | 44/56 = 79% (66-87) | 49 | 9/49 = 18% (10-31) |
| C0 Opus 5.6, todos | 95 | 63/95 = 66% (56-75) | 94 | 31/94 = 33% (24-43) |
| C0 Opus 5.6, sin huella | 64 | 46/64 = 72% (60-81) | 63 | 17/63 = 27% (18-39) |
| Modo C Opus 5.6, todos | 95 | 64/95 = 67% (57-76) | 86 | 27/86 = 31% (23-42) |
| Modo C Opus 5.6, sin huella | 64 | 46/64 = 72% (60-81) | 57 | 15/57 = 26% (17-39) |
