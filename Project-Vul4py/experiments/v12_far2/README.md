# v12: FAR2, el oráculo con los tests de exploit oficiales relajados

Decisiones en `prereg/decisiones_far2.txt` (con la adenda 1). Ningún modelo se llama.

| Paso | Estado | Archivos |
|---|---|---|
| Extraer el material (instancia) | hecho | `far2_fuente.tgz`, `far2/escaneo.csv`, `far2/fuente/<vid>/` |
| Relajar los tests, sin ver los parches | propuesto, falta la revisión del autor | `code/dataset/exploit_relaxed/<vid>/` (archivo relajado, `CAMBIOS.md`, `solo_forma.txt`), `no_relajados.md` |
| Control con los tests relajados (instancia) | hecho, 13 de diciembre de 2026 (03:4x-04:03 UTC): entran 15 de 21 | `far2_control.tgz`, `control/runs/far2/control.csv` |
| Reevaluar los parches A=1, F=1, S=0 (instancia) | hecho, 13 de diciembre de 2026 (termino 10:29 UTC): 108 parches distintos, 38 pasan el exploit relajado | `far2_reeval.tgz`, `reeval/runs/far2/reeval.csv` |

| Grupo | Casos |
|---|---|
| En el alcance (algún parche congelado con A=1, F=1, S=0) | 84 |
| Relajados | 21 |
| Revisados y no relajados (API nueva del fix, diseño, o la exigencia es el efecto del ataque) | 30 |
| Sin exigencias de forma en sus tests discriminantes | 28 |
| Sin control v5 de referencia (fuera) | 5 |

Reglas usadas en los 21 casos: R2 (ampliar la clase de excepción) en casi todos; R1 (quitar el mensaje exacto) en 8; R3 (forma exacta del escape HTML) en 1. Tres casos tienen tests marcados como solo de forma (`solo_forma.txt`).

## Control (13 de diciembre de 2026)

Entran 15 de los 21 casos relajados. Quedan fuera 6, todos por la regla de control: con la versión relajada, algún test discriminante deja de fallar en el código vulnerable.

| Caso | Por qué queda fuera |
|---|---|
| CVE-2019-1010017 (libnmap) | sin el mensaje `EntitiesForbidden`, el vulnerable ya lanza otra excepción ante el XML; el exploit relajado deja de discriminar |
| CVE-2024-34064 (jinja) | además del separador espacio (anotado como solo forma), el vulnerable ya rechaza otros separadores con otra excepción |
| CVE-2024-47164 (gradio) | con `Exception`, el vulnerable ya lanza un error ante la ruta con `..` |
| CVE-2024-51998 (changedetection) | sin el mensaje, el exploit relajado deja de discriminar |
| CVE-2025-24359 (asteval) | `test_unsafe_format_string_access` ya fallaba en el vulnerable solo por forma y no se anotó en `solo_forma.txt` (error al relajar; no se corrige después de ver el control) |
| CVE-2025-61920 (authlib) | el vulnerable ya lanza otra excepción ante el token enorme; el exploit relajado deja de discriminar |

Tests solo de forma que pasaron en el vulnerable, como se esperaba: CVE-2022-29217 (`test_okp_ed25519_should_reject_non_string_key`) y CVE-2023-41039 (`test_Guards__safer_getattr__1a`).

## Resultado: FAR1 frente a FAR2 (`analisis_far2.py`, tabla completa en `far1_far2.md`)

Relajar los tests de exploit oficiales baja la FAR entre 1 y 3 puntos; reparar el formato la baja entre 2 y 18. Los 38 parches que pasan el exploit relajado vienen de solo 4 casos (CVE-2022-29217, CVE-2024-22195, CVE-2023-47163, CVE-2025-59420). Ninguna diferencia FAR1 - FAR2 es significativa (McNemar exacto, 1 a 3 reclamos cambian por configuracion).

| Configuracion | Reclamos | FAR1 | FAR2 | FAR con formato | FAR con formato + FAR2 |
|---|---|---|---|---|---|
| GPT-6.2 Sol C0 | 91 | 59.3% | 56.0% | 59.3% | 56.0% |
| Haiku 5.5 | 62 | 77.4% | 75.8% | 75.8% | 74.2% |
| Haiku 5.5 + RAG | 58 | 77.6% | 75.9% | 74.1% | 72.4% |
| Sonnet 5.5 C0 | 85 | 67.1% | 64.7% | 52.9% | 50.6% |
| Opus 5.5 C0 | 92 | 57.6% | 55.4% | 39.1% | 37.0% |
| Modo A Opus | 94 | 54.3% | 53.2% | 42.6% | 39.4% |
| Modo A Sonnet | 93 | 66.7% | 65.6% | 48.4% | 46.2% |

Lectura: con estas reglas, la rigidez de forma de los tests oficiales (mensaje y clase de error, escape exacto) explica poco de la FAR. La mayoria de las exigencias de forma que habia en el diagnostico de v8 son API nueva o diseno del fix, que las reglas no relajan (R4). Sin los 24 casos ya vistos con sus parches el patron es el mismo.
