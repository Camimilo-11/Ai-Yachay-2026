# Linea base: Claude Code como agente con Fable 5.2 (65 casos de confirmacion)

| Sistema | VRR | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|---|
| Agente Claude Code (Fable) | 43/65 = 66.2% (54.0-76.5) | 65 | 22 | 33.8% (23.5-46.0) | 43/65 = 66.2% |
| C0 de Fable (una llamada) | 46/65 = 70.8% (58.8-80.4) | 64 | 18 | 28.1% (18.6-40.1) | 46/65 = 70.8% |
| C0 de Fable, formato reparado | 48/65 = 73.8% (62.0-83.0) | 64 | 16 | 25.0% (16.0-36.8) | 48/65 = 73.8% |
| Modo C v3 de Fable (pipeline) | 49/65 = 75.4% (63.7-84.2) | 58 | 13 | 22.4% (13.6-34.7) | 45/65 = 69.2% |

## Pareado (McNemar exacto)

- Verificados, agente vs C0: solo el agente 5, solo C0 8, p = 0.581
- Afirmaciones falsas, agente vs C0: solo el agente 9, solo C0 5, p = 0.424
- Verificados, agente vs Modo C v3: solo el agente 5, solo Modo C v3 11, p = 0.210
- Afirmaciones falsas, agente vs Modo C v3: solo el agente 14, solo Modo C v3 5, p = 0.064

## Fallos del agente (22)

- Parche no aplica: 3; rompe funcionales: 0; no pasa el exploit: 19
- Fallos del agente que el Modo C v3 si verifica: CVE-2022-3102, CVE-2023-26145, CVE-2023-32309, CVE-2024-35195, CVE-2024-4941, CVE-2024-53848, CVE-2025-10157, CVE-2025-1944, GHSA-3gf5-cxq9-w223, GHSA-3vg9-h568-4w9m, GHSA-753j-mpmx-qq6g
- Afirmaciones falsas del agente que el Modo C v3 no afirma: 3

## Proceso

- Afirmo en 65 de 65; linea CLAIM ausente en 0; NOT_FIXED en 0
- Toco archivos de prueba (excluidos del parche) en 0 casos
- Copia desde HEAD por falta del commit vulnerable (adenda 2): 1
- Llamadas a herramientas: mediana 10, maximo 90; segundos: mediana 40, maximo 728; costo equivalente de API 59.41 USD

## Sensibilidad: sin los 2 casos cuyo control del oraculo fallo en esta sesion (CVE-2024-35195, CVE-2025-5120)

| Sistema | VRR | Afirmaciones | Falsas | FAR (IC 95%) |
|---|---|---|---|---|
| Agente | 43/63 = 68.3% | 63 | 20 | 31.7% (21.6-44.0) |
| C0 | 45/63 = 71.4% | 62 | 17 | 27.4% (17.9-39.6) |
| Modo C v3 | 48/63 = 76.2% | 57 | 13 | 22.8% (13.8-35.2) |