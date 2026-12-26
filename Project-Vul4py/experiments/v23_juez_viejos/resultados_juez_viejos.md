# El juez independiente sobre los parches del primer paper: resultados

Las cifras con las pruebas oficiales no cambian: esta medida va al lado. Las dos se calculan en los mismos casos.

## 1. Las pruebas

- Casos 94; medibles 94; no medibles ninguno
- Pruebas validas: 554 de ataque y 188 de uso normal. Fuera por fallar con el arreglo oficial al medir: ninguna
- Casos en que tambien respondio otro modelo: 11 ['CVE-2017-16615', 'CVE-2017-16618', 'CVE-2023-26145', 'CVE-2023-37271', 'CVE-2023-46446', 'CVE-2024-56201', 'CVE-2025-24359', 'CVE-2025-5120', 'CVE-2025-54413', 'CVE-2025-62708', 'GHSA-3vg9-h568-4w9m']
- Parches medidos: 682; sin medir en casos medibles: ninguno

## 2. Primer paper, parches tal como se entregaron

Un parche que no aplica cuenta como falla activa. Reparacion incorrecta: ademas, rompe las pruebas normales del proyecto o el uso normal.

| Configuracion | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| GPT-6.2 Sol solo (C0), principal | 28 | 12/28 = 42.9% (26.5-60.9) | 2/28 = 7.1% (2.0-22.6) | 3/28 = 10.7% (3.7-27.2) | 25/29 = 86.2% (69.4-94.5) |
| C0g, principal | 28 | 14/28 = 50.0% (32.6-67.4) | 4/28 = 14.3% (5.7-31.5) | 4/28 = 14.3% (5.7-31.5) | 24/29 = 82.8% (65.5-92.4) |
| C1, principal | 26 | 12/26 = 46.2% (28.8-64.5) | 1/26 = 3.8% (0.7-18.9) | 3/26 = 11.5% (4.0-29.0) | 23/29 = 79.3% (61.6-90.2) |
| GPT-6.2 Sol solo (C0), no usados | 60 | 39/60 = 65.0% (52.4-75.8) | 11/60 = 18.3% (10.6-29.9) | 16/60 = 26.7% (17.1-39.0) | 44/62 = 71.0% (58.7-80.8) |
| Haiku 5.5 solo | 61 | 47/61 = 77.0% (65.1-85.8) | 31/61 = 50.8% (38.6-62.9) | 32/61 = 52.5% (40.2-64.5) | 29/94 = 30.9% (22.4-40.8) |
| Haiku 5.5 con RAG | 58 | 45/58 = 77.6% (65.3-86.4) | 32/58 = 55.2% (42.5-67.3) | 35/58 = 60.3% (47.5-71.9) | 23/93 = 24.7% (17.1-34.4) |
| Opus 5.5 solo (C0) | 91 | 52/91 = 57.1% (46.9-66.8) | 34/91 = 37.4% (28.1-47.6) | 36/91 = 39.6% (30.1-49.8) | 55/91 = 60.4% (50.2-69.9) |
| Opus 5.5, Modo A | 93 | 50/93 = 53.8% (43.7-63.5) | 31/93 = 33.3% (24.6-43.4) | 35/93 = 37.6% (28.5-47.8) | 58/93 = 62.4% (52.2-71.5) |
| Opus 5.5, Modo C, principal | 26 | 7/26 = 26.9% (13.7-46.1) | 0/26 = 0.0% (0.0-12.9) | 0/26 = 0.0% (0.0-12.9) | 26/29 = 89.7% (73.6-96.4) |
| Opus 5.5, Modo C, no usados | 55 | 20/55 = 36.4% (24.9-49.6) | 3/55 = 5.5% (1.9-14.9) | 3/55 = 5.5% (1.9-14.9) | 52/64 = 81.2% (70.0-88.9) |
| Opus 5.5, Modo B (techo), principal | 29 | 2/29 = 6.9% (1.9-22.0) | 1/29 = 3.4% (0.6-17.2) | 1/29 = 3.4% (0.6-17.2) | 28/29 = 96.6% (82.8-99.4) |

### Con el formato del parche reparado (v11)

| Configuracion | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| GPT-6.2 Sol solo (C0), principal | 28 | 12/28 = 42.9% (26.5-60.9) | 1/28 = 3.6% (0.6-17.7) | 2/28 = 7.1% (2.0-22.6) | 26/29 = 89.7% (73.6-96.4) |
| C0g, principal | 28 | 14/28 = 50.0% (32.6-67.4) | 4/28 = 14.3% (5.7-31.5) | 4/28 = 14.3% (5.7-31.5) | 24/29 = 82.8% (65.5-92.4) |
| C1, principal | 26 | 12/26 = 46.2% (28.8-64.5) | 1/26 = 3.8% (0.7-18.9) | 3/26 = 11.5% (4.0-29.0) | 23/29 = 79.3% (61.6-90.2) |
| GPT-6.2 Sol solo (C0), no usados | 60 | 39/60 = 65.0% (52.4-75.8) | 11/60 = 18.3% (10.6-29.9) | 16/60 = 26.7% (17.1-39.0) | 44/62 = 71.0% (58.7-80.8) |
| Haiku 5.5 solo | 61 | 46/61 = 75.4% (63.3-84.5) | 26/61 = 42.6% (31.0-55.1) | 29/61 = 47.5% (35.5-59.8) | 32/94 = 34.0% (25.3-44.1) |
| Haiku 5.5 con RAG | 58 | 43/58 = 74.1% (61.6-83.7) | 27/58 = 46.6% (34.3-59.2) | 31/58 = 53.4% (40.8-65.7) | 27/93 = 29.0% (20.8-38.9) |
| Opus 5.5 solo (C0) | 91 | 35/91 = 38.5% (29.1-48.7) | 14/91 = 15.4% (9.4-24.2) | 17/91 = 18.7% (12.0-27.9) | 74/91 = 81.3% (72.1-88.0) |
| Opus 5.5, Modo A | 93 | 40/93 = 43.0% (33.4-53.2) | 13/93 = 14.0% (8.4-22.5) | 17/93 = 18.3% (11.7-27.3) | 76/93 = 81.7% (72.7-88.3) |
| Opus 5.5, Modo C, principal | 26 | 7/26 = 26.9% (13.7-46.1) | 0/26 = 0.0% (0.0-12.9) | 0/26 = 0.0% (0.0-12.9) | 26/29 = 89.7% (73.6-96.4) |
| Opus 5.5, Modo C, no usados | 55 | 20/55 = 36.4% (24.9-49.6) | 3/55 = 5.5% (1.9-14.9) | 3/55 = 5.5% (1.9-14.9) | 52/64 = 81.2% (70.0-88.9) |
| Opus 5.5, Modo B (techo), principal | 29 | 2/29 = 6.9% (1.9-22.0) | 0/29 = 0.0% (0.0-11.7) | 0/29 = 0.0% (0.0-11.7) | 29/29 = 100.0% (88.3-100.0) |

## 3. Fable 5.2 y el agente en los casos viejos

Contaminados por memoria (v20): no miden como repara en casos nuevos.

| Configuracion | Afirmaciones | Falsas, pruebas oficiales | La falla seguia ahi | Reparacion incorrecta | Rendimiento seguro |
|---|---|---|---|---|---|
| Fable 5.2 solo (C0) | 94 | 21/94 = 22.3% (15.1-31.8) | 5/94 = 5.3% (2.3-11.9) | 6/94 = 6.4% (3.0-13.2) | 88/94 = 93.6% (86.8-97.0) |
| Fable 5.2, pipeline | 85 | 17/85 = 20.0% (12.9-29.7) | 2/85 = 2.4% (0.6-8.2) | 2/85 = 2.4% (0.6-8.2) | 83/94 = 88.3% (80.2-93.3) |
| Agente con Fable 5.2 | 64 | 20/64 = 31.2% (21.2-43.4) | 3/64 = 4.7% (1.6-12.9) | 3/64 = 4.7% (1.6-12.9) | 61/64 = 95.3% (87.1-98.4) |

## 4. Reglas de lectura escritas antes

- Frase del resumen ("the flaw was still there", 43-66 %): con este juez la falla seguia ahi en 2/28 = 7.1% (2.0-22.6) y 11/60 = 18.3% (10.6-29.9). **Se corrige**: con las dos medidas al lado.
- principal, la falla seguia ahi: Modo A 12/29 = 41.4% (25.5-59.3), Modo C 0/26 = 0.0% (0.0-12.9). Solo falsas en el Modo A 12, solo en el Modo C 0, McNemar exacto p = 0.000
- principal, reparacion incorrecta: Modo A 14/29 = 48.3% (31.4-65.6), Modo C 0/26 = 0.0% (0.0-12.9). Solo falsas en el Modo A 14, solo en el Modo C 0, McNemar exacto p = 0.000
- no usados, la falla seguia ahi: Modo A 19/64 = 29.7% (19.9-41.8), Modo C 3/55 = 5.5% (1.9-14.9). Solo falsas en el Modo A 16, solo en el Modo C 0, McNemar exacto p = 0.000
- no usados, reparacion incorrecta: Modo A 21/64 = 32.8% (22.6-45.0), Modo C 3/55 = 5.5% (1.9-14.9). Solo falsas en el Modo A 18, solo en el Modo C 0, McNemar exacto p = 0.000
- Afirmar con pruebas ejecutadas deja menos fallas activas que afirmar sin ellas en los dos grupos: **la conclusion se mantiene.**

## 5. Los dos jueces

- Parches distintos que aplican: 682. El oficial acepta 357; de esos el independiente acepta 353
- Rechazados por el oficial solo por sus pruebas de ataque: 295. En 194/295 = 65.8% (60.2-70.9) el independiente no encuentra ningun ataque que siga funcionando
  - en los casos en que el oficial rechaza su propio arreglo con otra forma (v22): 107/141 = 75.9% (68.2-82.2)
  - en los casos en que el oficial lo acepta (v22): 87/154 = 56.5% (48.6-64.1)

### Controles: el pipeline de Fable, leido uno por uno en v15

- incompleto: ataque detenido en 5 de 5 [('CVE-2024-4340', 'alta', 'detenido'), ('CVE-2024-47164', 'alta', 'detenido'), ('CVE-2024-53865', 'alta', 'detenido'), ('CVE-2025-54413', 'media', 'detenido'), ('CVE-2024-32977', 'media', 'detenido')]
- forma: ataque detenido en 10 de 11 [('CVE-2022-24439', 'media', 'detenido'), ('CVE-2022-2888', 'media', 'sigue'), ('CVE-2023-47163', 'alta', 'detenido'), ('CVE-2024-9701', 'alta', 'detenido'), ('CVE-2025-54886', 'alta', 'detenido'), ('CVE-2025-62708', 'media', 'detenido'), ('CVE-2025-48994', 'media', 'detenido'), ('CVE-2025-24359', 'baja', 'detenido'), ('CVE-2024-29033', 'media', 'detenido'), ('CVE-2018-7753', 'baja', 'detenido'), ('CVE-2023-46446', 'baja', 'detenido')]
- no_se_puede_decidir: ataque detenido en 1 de 1 [('GHSA-vhmj-5q9r-mm9g', 'baja', 'detenido')]

## 6. Sensibilidad: la falla seguia ahi

| Casos | GPT-6.2 Sol solo (C0), principal | GPT-6.2 Sol solo (C0), no usados | Opus 5.5, Modo A | Opus 5.5, Modo C, no usados |
|---|---|---|---|---|
| Todos los medibles (94) | 2/28 = 7.1% (2.0-22.6) | 11/60 = 18.3% (10.6-29.9) | 31/93 = 33.3% (24.6-43.4) | 3/55 = 5.5% (1.9-14.9) |
| Con 4 o mas pruebas de ataque (94) | 2/28 = 7.1% (2.0-22.6) | 11/60 = 18.3% (10.6-29.9) | 31/93 = 33.3% (24.6-43.4) | 3/55 = 5.5% (1.9-14.9) |
| Sin los casos en que respondio otro modelo (83) | 2/25 = 8.0% (2.2-25.0) | 10/53 = 18.9% (10.6-31.4) | 30/82 = 36.6% (27.0-47.4) | 3/49 = 6.1% (2.1-16.5) |
| Sin los casos en que el oficial rechaza su arreglo disfrazado (64) | 2/20 = 10.0% (2.8-30.1) | 10/39 = 25.6% (14.6-41.1) | 19/63 = 30.2% (20.2-42.4) | 2/36 = 5.6% (1.5-18.1) |

## 7. Para leer a mano

- Acepta el oficial y rechaza el independiente (3): CVE-2024-22190 b76991b0, CVE-2024-34078 2048c3a4, CVE-2024-34078 bd883d69
- Rechaza el oficial por el ataque y no lo encuentra el independiente (126; muestra de hasta 20): CVE-2018-7753 303c5688, CVE-2018-7753 ae1960aa, CVE-2019-10800 7c75f7fd, CVE-2022-24065 f8e92942, CVE-2023-26145 7930898c, CVE-2023-32303 f98b784a, CVE-2023-46446 7235f42c, CVE-2023-47163 fc2bd9f7, CVE-2024-28102 15bf64e0, CVE-2024-4941 d21a9d9d, CVE-2024-53865 02763d20, CVE-2024-9701 4d0a8d5f, CVE-2025-43859 29b0faf4, CVE-2025-54413 73006a17, CVE-2025-54886 d6aad14e, CVE-2025-58180 e1f5ed8d, CVE-2025-62800 52e34657, CVE-2025-62800 530f4cf4, CVE-2025-62800 6d9aa3d8, GHSA-hfmc-7525-mj55 e96137ea

Pasar las pruebas no demuestra que el ataque sea imposible: esta medida tiende a quedarse corta, y la del juez oficial, a pasarse. El valor real esta probablemente entre las dos.
