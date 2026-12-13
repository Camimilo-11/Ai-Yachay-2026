# v12: FAR2, el oráculo con los tests de exploit oficiales relajados

Decisiones en `prereg/decisiones_far2.txt` (con la adenda 1). Ningún modelo se llama.

| Paso | Estado | Archivos |
|---|---|---|
| Extraer el material (instancia) | hecho | `far2_fuente.tgz`, `far2/escaneo.csv`, `far2/fuente/<vid>/` |
| Relajar los tests, sin ver los parches | propuesto, falta la revisión del autor | `code/dataset/exploit_relaxed/<vid>/` (archivo relajado, `CAMBIOS.md`, `solo_forma.txt`), `no_relajados.md` |
| Control con los tests relajados (instancia) | pendiente | `runs/far2/control.csv` |
| Reevaluar los parches A=1, F=1, S=0 (instancia) | pendiente | `runs/far2/reeval.csv` |

| Grupo | Casos |
|---|---|
| En el alcance (algún parche congelado con A=1, F=1, S=0) | 84 |
| Relajados | 21 |
| Revisados y no relajados (API nueva del fix, diseño, o la exigencia es el efecto del ataque) | 30 |
| Sin exigencias de forma en sus tests discriminantes | 28 |
| Sin control v5 de referencia (fuera) | 5 |

Reglas usadas en los 21 casos: R2 (ampliar la clase de excepción) en casi todos; R1 (quitar el mensaje exacto) en 8; R3 (forma exacta del escape HTML) en 1. Tres casos tienen tests marcados como solo de forma (`solo_forma.txt`).
