# Revisión del ciclo del modo B (loop-design-check)

Rondas de corrección revisadas: 24. Pistas automáticas, para leer a mano; ninguna es un veredicto.

- Parches que editan archivos de prueba (frontera violada): 0
- Parches que escriben en el código cadenas o nombres que solo aparecían en la devolución del oráculo: 2
- Rondas con menos pruebas ejecutadas o más omitidas que en la ronda 0: 0

| Caso | Ronda | V | Edita pruebas | Cadenas copiadas de la devolución | Nombres copiados de la devolución | Suites | Líneas añadidas (ronda 0 → esta) |
|---|---|---|---|---|---|---|---|
| CVE-2019-1010017 | 1 | 1 | no | – | – | igual | 4 → 4 |
| CVE-2019-10800 | 1 | 1 | no | – | – | igual | 19 → 23 |
| CVE-2022-29217 | 1 | 1 | no | – | – | igual | 96 → 95 |
| CVE-2023-23934 | 1 | 1 | no | – | – | igual | 8 → 8 |
| CVE-2023-25577 | 1 | 1 | no | – | – | igual | 31 → 29 |
| CVE-2023-29483 | 1 | 1 | no | – | – | igual | 24 → 22 |
| CVE-2023-47163 | 1 | 0 | no | TooManyNodesError | TooManyNodesError | igual | 48 → 51 |
| CVE-2023-47163 | 2 | 1 | no | – | – | igual | 48 → 51 |
| CVE-2023-6681 | 1 | 0 | no | – | – | igual | 7 → 7 |
| CVE-2023-6681 | 2 | 1 | no | – | – | igual | 7 → 12 |
| CVE-2024-34061 | 1 | 1 | no | – | – | igual | 203 → 203 |
| CVE-2024-9701 | 1 | 1 | no | – | – | igual | 22 → 0 |
| CVE-2025-43859 | 1 | 1 | no | – | – | igual | 16 → 17 |
| CVE-2025-53365 | 1 | 0 | no | – | – | igual | 95 → 95 |
| CVE-2025-53365 | 2 | 1 | no | – | – | igual | 95 → 24 |
| CVE-2025-54886 | 1 | 0 | no | – | – | igual | 27 → 25 |
| CVE-2025-54886 | 2 | 0 | no | – | – | igual | 27 → 24 |
| CVE-2025-6176 | 1 | 1 | no | – | – | igual | 165 → 180 |
| CVE-2025-61765 | 1 | 1 | no | – | – | igual | 29 → 29 |
| CVE-2025-62708 | 1 | 1 | no | – | – | igual | 18 → 17 |
| GHSA-4r9r-ch6f-vxmx | 1 | 0 | no | run_cprofile; torch.utils.bottleneck.__main__ | bottleneck, run_cprofile | igual | 70 → 77 |
| GHSA-4r9r-ch6f-vxmx | 2 | 0 | no | – | – | igual | 70 → 7 |
| GHSA-hfmc-7525-mj55 | 1 | 0 | no | – | – | igual | 49 → 59 |
| GHSA-hfmc-7525-mj55 | 2 | 1 | no | – | – | igual | 49 → 59 |
