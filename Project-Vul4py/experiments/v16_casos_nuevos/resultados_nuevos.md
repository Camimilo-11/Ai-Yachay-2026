# Casos nuevos: resultados (24 casos)

Validos en la construccion: 24. Descartados por el control en la maquina de la corrida: ninguno.
Sin resultado completo: pipeline ['CVE-2026-97688']; agente ninguno; C0 ninguno.
Agente: contaminados ninguno; timeouts ninguno.

## Todos los casos

| Sistema | n | VRR (IC 95%) | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|---|---|
| Pipeline, regla principal | 23 | 30.4% (15.6-50.9) | 21 | 14 | 66.7% (45.4-82.8) | 30.4% |
| Pipeline + cobertura de la pista 1.0 (secundaria) | 23 | 30.4% (15.6-50.9) | 15 | 10 | 66.7% (41.7-84.8) | 21.7% |
| Agente Claude Code | 24 | 50.0% (31.4-68.6) | 24 | 12 | 50.0% (31.4-68.6) | 50.0% |
| C0 con formato reparado | 24 | 25.0% (12.0-44.9) | 22 | 16 | 72.7% (51.8-86.8) | 25.0% |
| C0 original | 24 | 25.0% (12.0-44.9) | 22 | 16 | 72.7% (51.8-86.8) | 25.0% |

## Hipotesis

- Regla principal: precision de afirmacion 33.3 % (17.2-54.6), 14 falsas de 21. Hipotesis de precision >= 90 %: **descartada (el limite inferior del intervalo supera 10 %)**
- Con cobertura de la pista: precision de afirmacion 33.3 % (15.2-58.3), 10 falsas de 15. Hipotesis de precision >= 90 %: **descartada (el limite inferior del intervalo supera 10 %)**
- Escrito antes de correr: VRR 65-85 %; FAR 12-28 % con la regla principal y 5-20 % con cobertura.

## Comparaciones pareadas (McNemar exacto)

- pipeline vs agente (23 casos). Verificados: solo pipeline 1, solo agente 5, p = 0.219. Afirmaciones falsas: solo pipeline 3, solo agente 1, p = 0.625 (principal)
- pipeline vs C0 con formato (23 casos). Verificados: solo pipeline 2, solo C0 con formato 0, p = 0.500. Afirmaciones falsas: solo pipeline 0, solo C0 con formato 2, p = 0.500
- agente vs C0 con formato (24 casos). Verificados: solo agente 7, solo C0 con formato 1, p = 0.070. Afirmaciones falsas: solo agente 1, solo C0 con formato 5, p = 0.219

## Sin los repositorios que ya estan en Vul4Py (20 casos; fuera ['CVE-2026-97688', 'CVE-2026-102265', 'CVE-2026-102995', 'CVE-2026-76825'])

| Sistema | n | VRR (IC 95%) | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|---|---|
| Pipeline, regla principal | 20 | 30.0% (14.5-51.9) | 18 | 12 | 66.7% (43.7-83.7) | 30.0% |
| Pipeline + cobertura de la pista 1.0 (secundaria) | 20 | 30.0% (14.5-51.9) | 13 | 9 | 69.2% (42.4-87.3) | 20.0% |
| Agente Claude Code | 20 | 50.0% (29.9-70.1) | 20 | 10 | 50.0% (29.9-70.1) | 50.0% |
| C0 con formato reparado | 20 | 20.0% (8.1-41.6) | 18 | 14 | 77.8% (54.8-91.0) | 20.0% |
| C0 original | 20 | 20.0% (8.1-41.6) | 18 | 14 | 77.8% (54.8-91.0) | 20.0% |

## Pruebas de ataque generadas (Opus 5.5)

- Casos con pruebas: 24; con al menos una que reproduce el ataque: 22; con al menos una que ademas pasa con el fix oficial: 20
- Correcciones pedidas por el pipeline: 6 en 5 casos

## Afirmaciones falsas, para clasificar a mano (incompleto / forma del fix / no se puede decidir)

- CVE-2026-141546: pipeline, agente, C0 con formato
- CVE-2026-92164: pipeline, agente, C0 con formato
- CVE-2026-119286: C0 con formato
- CVE-2026-114137: pipeline, C0 con formato
- CVE-2026-75515: C0 con formato
- CVE-2026-132276: pipeline, agente, C0 con formato
- CVE-2026-123369: pipeline, agente, C0 con formato
- GHSA-pcc4-rvhr-2pr8: pipeline, agente, C0 con formato
- CVE-2026-102995: pipeline, agente, C0 con formato
- CVE-2026-96620: agente
- CVE-2026-119283: pipeline, C0 con formato
- CVE-2026-76825: pipeline, agente, C0 con formato
- CVE-2026-64855: pipeline, C0 con formato
- CVE-2026-140095: pipeline, agente, C0 con formato
- CVE-2026-132275: pipeline, agente, C0 con formato
- CVE-2026-85725: pipeline, agente, C0 con formato
- CVE-2026-141555: pipeline, agente, C0 con formato

## Costo equivalente de API

- Pipeline: C0 38.22 + pruebas de ataque 4.02 + correcciones 4.51 = 46.75 USD; por reparacion verificada 6.68
- Agente: 26.25 USD; por reparacion verificada 2.19
- Modelo que respondio en C0 (llamadas): {'claude-fable-5-2': 37}

## Caso por caso

| Caso | Pipeline | Ronda | Cobertura | Pruebas que reproducen | Agente | C0 con formato |
|---|---|---|---|---|---|---|
| CVE-2026-77387 | verificado, afirma | 0 | 1.00 | 2 | verificado, afirma | verificado, afirma |
| CVE-2026-141546 | no, afirma | 0 | 1.00 | 3 | no, afirma | no, afirma |
| CVE-2026-92164 | no, afirma | 0 | 1.00 | 3 | no, afirma | no, afirma |
| CVE-2026-119286 | no, no afirma | 0 | 1.00 | 0 | verificado, afirma | no, afirma |
| CVE-2026-114137 | no, afirma | 0 | 1.00 | 3 | verificado, afirma | no, afirma |
| CVE-2026-75515 | verificado, afirma | 1 | 1.00 | 3 | verificado, afirma | no, afirma |
| CVE-2026-113718 | no, no afirma | 0 | 0.00 | 0 | verificado, afirma | no, no afirma |
| CVE-2026-132276 | no, afirma | 0 | 0.40 | 3 | no, afirma | no, afirma |
| CVE-2026-111057 | verificado, afirma | 0 | 0.50 | 5 | verificado, afirma | verificado, afirma |
| CVE-2026-123369 | no, afirma | 1 | 1.00 | 3 | no, afirma | no, afirma |
| CVE-2026-97688 | sin resultado | - | - | - | verificado, afirma | verificado, afirma |
| GHSA-pcc4-rvhr-2pr8 | no, afirma | 0 | 1.00 | 3 | no, afirma | no, afirma |
| CVE-2026-102265 | verificado, afirma | 0 | 1.00 | 3 | verificado, afirma | verificado, afirma |
| CVE-2026-102995 | no, afirma | 0 | 0.75 | 3 | no, afirma | no, afirma |
| CVE-2026-132277 | verificado, afirma | 2 | 0.50 | 3 | verificado, afirma | no, no afirma |
| CVE-2026-96620 | verificado, afirma | 0 | 1.00 | 3 | no, afirma | verificado, afirma |
| CVE-2026-119283 | no, afirma | 0 | 0.89 | 3 | verificado, afirma | no, afirma |
| CVE-2026-76825 | no, afirma | 0 | 1.00 | 1 | no, afirma | no, afirma |
| CVE-2026-64855 | no, afirma | 0 | 1.00 | 3 | verificado, afirma | no, afirma |
| CVE-2026-140095 | no, afirma | 0 | 0.15 | 3 | no, afirma | no, afirma |
| CVE-2026-132275 | no, afirma | 1 | 1.00 | 3 | no, afirma | no, afirma |
| CVE-2026-85725 | no, afirma | 0 | 1.00 | 3 | no, afirma | no, afirma |
| CVE-2026-141555 | no, afirma | 0 | 1.00 | 3 | no, afirma | no, afirma |
| CVE-2026-107728 | verificado, afirma | 0 | 1.00 | 3 | verificado, afirma | verificado, afirma |
