# Modo C v3 con Fable 5.2: muestra principal (30) y los 95 juntos

## Muestra principal (cfable3_30): 30 casos, VRR 25/30 = 83.3% (66.4-92.7)

| Regla | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|
| Modo C | 27 | 4 | 14.8% (5.9-32.5) | 23/30 = 76.7% |
| + cobertura = 1.0 | 18 | 4 | 22.2% (9.0-45.2) | 14/30 = 46.7% |
| + cobertura >= 0.75 | 21 | 4 | 19.0% (7.7-40.0) | 17/30 = 56.7% |

## Confirmacion (cfable3_65): 65 casos, VRR 49/65 = 75.4% (63.7-84.2)

| Regla | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|
| Modo C | 58 | 13 | 22.4% (13.6-34.7) | 45/65 = 69.2% |
| + cobertura = 1.0 | 34 | 2 | 5.9% (1.6-19.1) | 32/65 = 49.2% |
| + cobertura >= 0.75 | 47 | 7 | 14.9% (7.4-27.7) | 40/65 = 61.5% |

## Los 95 juntos: 95 casos, VRR 74/95 = 77.9% (68.6-85.1)

| Regla | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|
| Modo C | 85 | 17 | 20.0% (12.9-29.7) | 68/95 = 71.6% |
| + cobertura = 1.0 | 52 | 6 | 11.5% (5.4-23.0) | 46/95 = 48.4% |
| + cobertura >= 0.75 | 68 | 11 | 16.2% (9.3-26.7) | 57/95 = 60.0% |

Afirmaciones falsas en los 30: CVE-2023-47163 (cob 1.0), CVE-2024-9701 (cob 1.0), CVE-2025-54886 (cob 1.0), CVE-2025-62708 (cob 1.0)
Verificados sin afirmacion en los 30: CVE-2024-27454, CVE-2025-53365
Parches entregados no encontrados: ninguno