# Comprobaciones posteriores

## 1 y 2. Los prompts

- Fable 5.2: huellas en mensajes escritos por nosotros: 0; en la respuesta anterior del propio modelo: 55. Entrada = 2971 tokens fijos + 1 por cada 2.6 caracteres del prompt; los 5 prompts mas cortos: 3577 caracteres -> 5472 tokens, 4988 caracteres -> 6082 tokens, 5085 caracteres -> 6089 tokens, 5511 caracteres -> 6279 tokens, 6101 caracteres -> 6495 tokens
- Opus 5.6: huellas en mensajes escritos por nosotros: 0; en la respuesta anterior del propio modelo: 31. Entrada = 2851 tokens fijos + 1 por cada 2.6 caracteres del prompt; los 5 prompts mas cortos: 3577 caracteres -> 5361 tokens, 4988 caracteres -> 5971 tokens, 5085 caracteres -> 5978 tokens, 5511 caracteres -> 6168 tokens, 6101 caracteres -> 6384 tokens

## 3. Frases: coincidencia con el fix y entre modelos (por frase de 5 palabras)

| Modelo | Con el fix | Con otros modelos, frases que no estan en el fix |
|---|---|---|
| GPT-6.2 Sol | 34/3346 = 1% (1-1) | 59/7705 = 1% (1-1) |
| Haiku 5.5 | 29/3346 = 1% (1-1) | 141/7889 = 2% (2-2) |
| Sonnet 5.5 | 193/3346 = 6% (5-7) | 216/7428 = 3% (3-3) |
| Opus 5.5 | 505/3346 = 15% (14-16) | 344/6876 = 5% (5-6) |
| Fable 5.2 | 780/3346 = 23% (22-25) | 316/6161 = 5% (5-6) |
| Opus 5.6 | 241/3346 = 7% (6-8) | 254/5976 = 4% (4-5) |

## 4. Lineas del fix copiadas tal cual (80 casos con el diff oficial guardado; lineas de 30 caracteres o mas que no estaban en el codigo mostrado)

| Modelo | Casos con al menos 3 lineas identicas | Casos con la mitad o mas de las lineas del fix | Los 5 casos mas copiados |
|---|---|---|---|
| GPT-6.2 Sol | 9/75 = 12% (6-21) | 1/75 = 1% (0-7) | CVE-2023-25577 5/11, CVE-2025-62708 3/10, CVE-2025-47287 4/15, CVE-2024-34064 3/12, CVE-2024-22195 2/8 |
| Haiku 5.5 | 1/75 = 1% (0-7) | 0/75 = 0% (0-5) | CVE-2023-25577 3/11, CVE-2024-22195 2/8, CVE-2025-43859 2/8, CVE-2023-41039 1/8, CVE-2025-62708 1/10 |
| Sonnet 5.5 | 19/75 = 25% (17-36) | 7/75 = 9% (5-18) | CVE-2024-56326 15/19, CVE-2023-25577 8/11, GHSA-hfmc-7525-mj55 12/21, CVE-2023-32309 4/8, CVE-2025-43859 4/8 |
| Opus 5.5 | 42/75 = 56% (45-67) | 21/75 = 28% (19-39) | CVE-2024-56326 18/19, CVE-2023-41039 7/8, CVE-2023-25577 9/11, GHSA-hfmc-7525-mj55 15/21, CVE-2022-29217 11/16 |
| Fable 5.2 | 50/75 = 67% (55-76) | 30/75 = 40% (30-51) | CVE-2023-25577 11/11, CVE-2025-62727 10/10, CVE-2024-55655 8/9, CVE-2023-41039 7/8, CVE-2025-47287 13/15 |
| Opus 5.6 | 27/75 = 36% (26-47) | 11/75 = 15% (8-24) | CVE-2023-46446 24/29, CVE-2023-25577 8/11, GHSA-hfmc-7525-mj55 14/21, CVE-2025-43859 4/8, CVE-2023-34457 10/21 |

## 5. Sin los 20 casos en que el juez exige un nombre que no se le dio al modelo

| Sistema | Casos | VRR | Afirmaciones | FAR |
|---|---|---|---|---|
| C0 GPT-6.2 Sol, todos | 94 | 38/94 = 40% (31-51) | 91 | 54/91 = 59% (49-69) |
| C0 GPT-6.2 Sol, sin esos casos | 74 | 35/74 = 47% (36-59) | 72 | 38/72 = 53% (41-64) |
| C0 Haiku 5.5, todos | 95 | 15/95 = 16% (10-24) | 62 | 47/62 = 76% (64-85) |
| C0 Haiku 5.5, sin esos casos | 75 | 14/75 = 19% (11-29) | 49 | 35/49 = 71% (58-82) |
| C0 Sonnet 5.5, todos | 94 | 41/94 = 44% (34-54) | 85 | 45/85 = 53% (42-63) |
| C0 Sonnet 5.5, sin esos casos | 74 | 38/74 = 51% (40-62) | 66 | 29/66 = 44% (33-56) |
| C0 Opus 5.5, todos | 92 | 56/92 = 61% (51-70) | 92 | 36/92 = 39% (30-49) |
| C0 Opus 5.5, sin esos casos | 73 | 50/73 = 68% (57-78) | 73 | 23/73 = 32% (22-43) |
| C0 Fable 5.2, todos | 95 | 73/95 = 77% (67-84) | 94 | 21/94 = 22% (15-32) |
| C0 Fable 5.2, sin esos casos | 75 | 61/75 = 81% (71-89) | 74 | 13/74 = 18% (11-28) |
| C0 Opus 5.6, todos | 95 | 63/95 = 66% (56-75) | 94 | 31/94 = 33% (24-43) |
| C0 Opus 5.6, sin esos casos | 75 | 55/75 = 73% (62-82) | 74 | 19/74 = 26% (17-37) |
| Modo C Fable 5.2, todos | 95 | 74/95 = 78% (69-85) | 85 | 17/85 = 20% (13-30) |
| Modo C Fable 5.2, sin esos casos | 75 | 62/75 = 83% (73-90) | 67 | 11/67 = 16% (9-27) |
| Modo C Opus 5.6, todos | 95 | 64/95 = 67% (57-76) | 86 | 27/86 = 31% (23-42) |
| Modo C Opus 5.6, sin esos casos | 75 | 55/75 = 73% (62-82) | 67 | 17/67 = 25% (16-37) |

De las 17 afirmaciones falsas del Modo C de Fable, 6 estan en esos casos: CVE-2022-24439, CVE-2023-47163, CVE-2024-32977, CVE-2024-47164, CVE-2024-53865, GHSA-vhmj-5q9r-mm9g

Cruce con la marca api_nueva de FAR2 (80 casos): ambas 7, solo esta medida ['CVE-2022-3102', 'CVE-2023-25577', 'CVE-2023-32309', 'CVE-2023-47163', 'CVE-2023-6681', 'CVE-2024-22190', 'CVE-2024-28102', 'CVE-2024-47164', 'CVE-2024-53865', 'CVE-2025-5120', 'CVE-2025-59420', 'GHSA-hfmc-7525-mj55', 'GHSA-vhmj-5q9r-mm9g'], solo FAR2 ['CVE-2025-48994', 'CVE-2025-54413', 'CVE-2025-54886']
