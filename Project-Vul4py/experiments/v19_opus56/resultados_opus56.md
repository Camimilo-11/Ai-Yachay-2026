# Opus 5.6 como reparador: C0 y Modo C v3 (exploratorio, casos ya usados)

Casos sin resultado completo: C0 ninguno; Modo C ninguno

## Confirmacion, 65 casos (principal)

| Sistema | VRR (IC 95%) | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|---|
| C0, Opus 5.6 | 42/65 = 64.6% (52.5-75.1) | 64 | 22 | 34.4% (23.9-46.6) | 42/65 = 64.6% |
| C0, Opus 5.6, formato reparado | 42/65 = 64.6% (52.5-75.1) | 64 | 22 | 34.4% (23.9-46.6) | 42/65 = 64.6% |
| C0, Fable 5.2 | 46/65 = 70.8% (58.8-80.4) | 64 | 18 | 28.1% (18.6-40.1) | 46/65 = 70.8% |
| Modo C v3, Opus 5.6 | 43/65 = 66.2% (54.0-76.5) | 59 | 19 | 32.2% (21.7-44.9) | 40/65 = 61.5% |
| Modo C v3, Fable 5.2 | 49/65 = 75.4% (63.7-84.2) | 58 | 13 | 22.4% (13.6-34.7) | 45/65 = 69.2% |
| Modo C v3, Opus 5.5 | 42/65 = 64.6% (52.5-75.1) | 57 | 20 | 35.1% (24.0-48.1) | 37/65 = 56.9% |
| Modo C v3 + cobertura 1.0, Opus 5.6 | 43/65 = 66.2% (54.0-76.5) | 32 | 7 | 21.9% (11.0-38.8) | 25/65 = 38.5% |
| Modo C v3 + cobertura 1.0, Fable 5.2 | 49/65 = 75.4% (63.7-84.2) | 34 | 2 | 5.9% (1.6-19.1) | 32/65 = 49.2% |

Pareado, McNemar exacto:

- Modo C Opus 5.6 vs Modo C Fable (65 casos). Verificados: solo Modo C Opus 5.6 3, solo Modo C Fable 9, p = 0.146. Afirmaciones falsas: solo Modo C Opus 5.6 9, solo Modo C Fable 3, p = 0.146
- C0 Opus 5.6 vs C0 Fable (65 casos). Verificados: solo C0 Opus 5.6 4, solo C0 Fable 8, p = 0.388. Afirmaciones falsas: solo C0 Opus 5.6 8, solo C0 Fable 4, p = 0.388
- Modo C Opus 5.6 vs C0 Opus 5.6 (65 casos). Verificados: solo Modo C Opus 5.6 1, solo C0 Opus 5.6 0, p = 1.000. Afirmaciones falsas: solo Modo C Opus 5.6 0, solo C0 Opus 5.6 3, p = 0.250
- Modo C Opus 5.6 vs Modo C Opus 5.5 (65 casos). Verificados: solo Modo C Opus 5.6 6, solo Modo C Opus 5.5 5, p = 1.000. Afirmaciones falsas: solo Modo C Opus 5.6 5, solo Modo C Opus 5.5 6, p = 1.000

## Muestra principal, 30 casos

| Sistema | VRR (IC 95%) | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|---|
| C0, Opus 5.6 | 21/30 = 70.0% (52.1-83.3) | 30 | 9 | 30.0% (16.7-47.9) | 21/30 = 70.0% |
| C0, Opus 5.6, formato reparado | 21/30 = 70.0% (52.1-83.3) | 30 | 9 | 30.0% (16.7-47.9) | 21/30 = 70.0% |
| C0, Fable 5.2 | 22/30 = 73.3% (55.6-85.8) | 30 | 8 | 26.7% (14.2-44.4) | 22/30 = 73.3% |
| Modo C v3, Opus 5.6 | 21/30 = 70.0% (52.1-83.3) | 27 | 8 | 29.6% (15.9-48.5) | 19/30 = 63.3% |
| Modo C v3, Fable 5.2 | 25/30 = 83.3% (66.4-92.7) | 27 | 4 | 14.8% (5.9-32.5) | 23/30 = 76.7% |
| Modo C v3 + cobertura 1.0, Opus 5.6 | 21/30 = 70.0% (52.1-83.3) | 15 | 3 | 20.0% (7.0-45.2) | 12/30 = 40.0% |
| Modo C v3 + cobertura 1.0, Fable 5.2 | 25/30 = 83.3% (66.4-92.7) | 18 | 4 | 22.2% (9.0-45.2) | 14/30 = 46.7% |

Pareado, McNemar exacto:

- Modo C Opus 5.6 vs Modo C Fable (30 casos). Verificados: solo Modo C Opus 5.6 0, solo Modo C Fable 4, p = 0.125. Afirmaciones falsas: solo Modo C Opus 5.6 4, solo Modo C Fable 0, p = 0.125
- C0 Opus 5.6 vs C0 Fable (30 casos). Verificados: solo C0 Opus 5.6 3, solo C0 Fable 4, p = 1.000. Afirmaciones falsas: solo C0 Opus 5.6 4, solo C0 Fable 3, p = 1.000
- Modo C Opus 5.6 vs C0 Opus 5.6 (30 casos). Verificados: solo Modo C Opus 5.6 0, solo C0 Opus 5.6 0, p = 1.000. Afirmaciones falsas: solo Modo C Opus 5.6 0, solo C0 Opus 5.6 1, p = 1.000

## Los 95 juntos

| Sistema | VRR (IC 95%) | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|---|
| C0, Opus 5.6 | 63/95 = 66.3% (56.3-75.0) | 94 | 31 | 33.0% (24.3-43.0) | 63/95 = 66.3% |
| C0, Opus 5.6, formato reparado | 63/95 = 66.3% (56.3-75.0) | 94 | 31 | 33.0% (24.3-43.0) | 63/95 = 66.3% |
| C0, Fable 5.2 | 68/95 = 71.6% (61.8-79.7) | 94 | 26 | 27.7% (19.6-37.4) | 68/95 = 71.6% |
| Modo C v3, Opus 5.6 | 64/95 = 67.4% (57.4-76.0) | 86 | 27 | 31.4% (22.6-41.8) | 59/95 = 62.1% |
| Modo C v3, Fable 5.2 | 74/95 = 77.9% (68.6-85.1) | 85 | 17 | 20.0% (12.9-29.7) | 68/95 = 71.6% |
| Modo C v3 + cobertura 1.0, Opus 5.6 | 64/95 = 67.4% (57.4-76.0) | 47 | 10 | 21.3% (12.0-34.9) | 37/95 = 38.9% |
| Modo C v3 + cobertura 1.0, Fable 5.2 | 74/95 = 77.9% (68.6-85.1) | 52 | 6 | 11.5% (5.4-23.0) | 46/95 = 48.4% |

Pareado, McNemar exacto:

- Modo C Opus 5.6 vs Modo C Fable (95 casos). Verificados: solo Modo C Opus 5.6 3, solo Modo C Fable 13, p = 0.021. Afirmaciones falsas: solo Modo C Opus 5.6 13, solo Modo C Fable 3, p = 0.021
- C0 Opus 5.6 vs C0 Fable (95 casos). Verificados: solo C0 Opus 5.6 7, solo C0 Fable 12, p = 0.359. Afirmaciones falsas: solo C0 Opus 5.6 12, solo C0 Fable 7, p = 0.359
- Modo C Opus 5.6 vs C0 Opus 5.6 (95 casos). Verificados: solo Modo C Opus 5.6 1, solo C0 Opus 5.6 0, p = 1.000. Afirmaciones falsas: solo Modo C Opus 5.6 0, solo C0 Opus 5.6 4, p = 0.125

## Afirmaciones falsas del Modo C

- Las cometen Opus 5.6 y Fable (14): CVE-2018-7753, CVE-2022-24439, CVE-2022-2888, CVE-2023-46446, CVE-2023-47163, CVE-2024-29033, CVE-2024-47164, CVE-2024-53865, CVE-2024-9701, CVE-2025-48994, CVE-2025-54413, CVE-2025-54886, CVE-2025-62708, GHSA-vhmj-5q9r-mm9g
- Solo Opus 5.6 (13): CVE-2019-1010017, CVE-2019-10800, CVE-2022-29217, CVE-2023-26145, CVE-2023-41039, CVE-2024-4941, CVE-2024-6866, CVE-2025-5120, CVE-2025-59420, GHSA-3gf5-cxq9-w223, GHSA-3vg9-h568-4w9m, GHSA-4r9r-ch6f-vxmx, GHSA-753j-mpmx-qq6g
- Solo Fable (3): CVE-2024-32977, CVE-2024-4340, CVE-2025-24359
- Clasificacion previa (v15) de las compartidas: CVE-2018-7753: forma; CVE-2022-24439: forma; CVE-2022-2888: forma; CVE-2023-46446: forma; CVE-2023-47163: forma; CVE-2024-29033: forma; CVE-2024-47164: incompleto; CVE-2024-53865: incompleto; CVE-2024-9701: forma; CVE-2025-48994: forma; CVE-2025-54413: incompleto; CVE-2025-54886: forma; CVE-2025-62708: forma; GHSA-vhmj-5q9r-mm9g: no_se_puede_decidir

## Costo (equivalente de API) y modelo que respondio

- Opus 5.6: C0 60.94 USD (Claude Code) + correcciones 9.37 USD (lista, sin descuento de cache) = 70.31; por caso 0.74; por reparacion verificada 1.10. Correcciones: 20
- Fable 5.2: C0 154.40 USD (Claude Code) + correcciones 31.11 USD (lista, sin descuento de cache) = 185.51; por caso 1.95; por reparacion verificada 2.51. Correcciones: 22
- C0: casos en que respondio otro modelo: 0 
- Correcciones: avisos de otro modelo en el registro: 0
