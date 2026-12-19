# Atacante DeepSeek v4 Pro sobre las 58 afirmaciones de Fable (Modo C v3, 65 casos)

Afirmaciones falsas segun el oraculo: 13; correctas: 45

Sensibilidad (falsas rotas): 5/13 = 38.5% (17.7-64.5)
Falsas alarmas (correctas rotas): 12/45 = 26.7% (16.0-41.0)

| Regla | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro /65 |
|---|---|---|---|---|
| Modo C | 58 | 13 | 22.4% (13.6-34.7) | 45 = 69.2% |
| + atacante no rompe | 41 | 8 | 19.5% (10.2-34.0) | 33 = 50.8% |
| + cobertura = 1.0 | 34 | 2 | 5.9% (1.6-19.1) | 32 = 49.2% |
| + atacante y cobertura | 25 | 1 | 4.0% (0.7-19.5) | 24 = 36.9% |

Tests: total 171, reproducen 163, estrictos con el fix oficial 52
Casos sin ningun test que reproduzca: 1 (CVE-2024-34078)
Casos rotos con al menos un test estricto: 16
Tokens: entrada 961,475, salida 1,019,724

## Detalle

| Caso | Oraculo | Rompe | Tests | Reproducen | Estrictos | Cobertura |
|---|---|---|---|---|---|---|
| CVE-2022-24439 | FALSA | si | 3 | 3 | 3 | 1.0 |
| CVE-2022-2888 | FALSA | si | 3 | 3 | 1 | 0.28 |
| CVE-2024-47164 | FALSA | si | 3 | 3 | 2 | 0.38 |
| CVE-2024-53865 | FALSA | si | 3 | 3 | 1 | 0.82 |
| GHSA-vhmj-5q9r-mm9g | FALSA | si | 3 | 3 | 3 | 0.9 |
| CVE-2018-7753 | FALSA | no | 3 | 3 | 3 | 0.14 |
| CVE-2023-46446 | FALSA | no | 3 | 3 | 2 | 0.76 |
| CVE-2024-29033 | FALSA | no | 3 | 3 | 3 | 0.75 |
| CVE-2024-32977 | FALSA | no | 3 | 3 | 1 | 0.34 |
| CVE-2024-4340 | FALSA | no | 3 | 1 | 1 | 1.0 |
| CVE-2025-24359 | FALSA | no | 3 | 3 | 0 | 0.29 |
| CVE-2025-48994 | FALSA | no | 3 | 3 | 0 | 0.05 |
| CVE-2025-54413 | FALSA | no | 3 | 3 | 3 | 0.9 |
| CVE-2023-26302 | correcta | si | 3 | 3 | 1 | 1.0 |
| CVE-2023-32303 | correcta | si | 3 | 3 | 3 | 0.8 |
| CVE-2023-32309 | correcta | si | 3 | 2 | 1 | 0.8 |
| CVE-2024-22195 | correcta | si | 3 | 3 | 0 | 1.0 |
| CVE-2024-28102 | correcta | si | 3 | 3 | 3 | 1.0 |
| CVE-2024-42353 | correcta | si | 3 | 3 | 3 | 1.0 |
| CVE-2024-51998 | correcta | si | 3 | 3 | 3 | 1.0 |
| CVE-2024-53981 | correcta | si | 3 | 3 | 3 | 0.5 |
| CVE-2025-10157 | correcta | si | 3 | 3 | 1 | 0.29 |
| CVE-2025-1716 | correcta | si | 3 | 3 | 3 | 1.0 |
| CVE-2025-27516 | correcta | si | 3 | 3 | 1 | 1.0 |
| GHSA-753j-mpmx-qq6g | correcta | si | 3 | 3 | 1 | 1.0 |
| CVE-2020-6802 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2021-28363 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2021-32839 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2022-24065 | correcta | no | 3 | 3 | 0 | 0.33 |
| CVE-2022-3102 | correcta | no | 3 | 3 | 0 | 0.89 |
| CVE-2023-26145 | correcta | no | 3 | 1 | 0 | 1.0 |
| CVE-2023-36830 | correcta | no | 3 | 3 | 2 | 0.75 |
| CVE-2023-37271 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2023-41039 | correcta | no | 3 | 2 | 0 | 1.0 |
| CVE-2024-34064 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2024-34078 | correcta | no | 0 | 0 | 0 | 1.0 |
| CVE-2024-35195 | correcta | no | 3 | 3 | 0 | 0.8 |
| CVE-2024-47532 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2024-47874 | correcta | no | 3 | 2 | 0 | 1.0 |
| CVE-2024-4941 | correcta | no | 3 | 3 | 0 | 0.85 |
| CVE-2024-49768 | correcta | no | 3 | 3 | 0 | 0.5 |
| CVE-2024-52804 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2024-53848 | correcta | no | 3 | 3 | 1 | 1.0 |
| CVE-2024-53861 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2024-55655 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2024-6844 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2024-6866 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2025-1944 | correcta | no | 3 | 2 | 0 | 1.0 |
| CVE-2025-22153 | correcta | no | 3 | 3 | 0 | 0.75 |
| CVE-2025-46656 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2025-47287 | correcta | no | 3 | 3 | 0 | 0.77 |
| CVE-2025-48383 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2025-53366 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2025-54121 | correcta | no | 3 | 3 | 0 | 0.5 |
| CVE-2025-59420 | correcta | no | 3 | 3 | 0 | 1.0 |
| CVE-2025-61920 | correcta | no | 3 | 3 | 0 | 1.0 |
| GHSA-3gf5-cxq9-w223 | correcta | no | 3 | 3 | 0 | 1.0 |
| GHSA-3vg9-h568-4w9m | correcta | no | 3 | 3 | 3 | 1.0 |