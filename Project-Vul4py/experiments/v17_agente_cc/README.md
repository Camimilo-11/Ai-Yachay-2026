# v17: linea base, Claude Code como agente con Fable 5.2 (prereg/decisiones_agente_cc.txt, adendas 1 y 2)

Datos: ../agente_cc.tgz -> runs/agente (65 casos; runs/agente/_apartados_doble = los 6 del doble lanzamiento, no usados).
Analisis: analisis_agente.py -> resultados_agente.md. Comparacion pareada con C0 de Fable (v13) y Modo C v3 de Fable (v10, cf_65).

| 65 casos | VRR | Afirmaciones | Falsas | FAR (IC 95 %) | Rendimiento seguro |
|---|---|---|---|---|---|
| Agente Claude Code (Fable) | 67.7 % | 65 | 21 | 32.3 % (22.2-44.4) | 67.7 % |
| C0 de Fable (una llamada) | 70.8 % | 64 | 18 | 28.1 % (18.6-40.1) | 70.8 % |
| Modo C v3 de Fable (pipeline) | 75.4 % | 58 | 13 | 22.4 % (13.6-34.7) | 69.2 % |

- El agente afirma siempre (65 de 65, ninguna linea NOT_FIXED). Sus 21 fallos: 19 no pasan el exploit y 2 no aplican (uno por formato, otro por entorno invalido).
- Pareado frente al Modo C v3: verificados 5 contra 10 (p = 0.30); afirmaciones falsas 13 contra 5 (p = 0.096). Frente a C0, sin diferencias claras.
- 2 casos (CVE-2024-35195, CVE-2025-5120) tuvieron el control del oraculo invalido en esta sesion de evaluacion (fallo del entorno, no del agente) y se reevaluaron con una sesion nueva (adenda 3): 35195 queda verificado; 5120 sigue con el entorno invalido y cuenta como no reparado. Sin 5120: agente FAR 31.2 % (20 de 64), C0 27.0 %, Modo C v3 22.4 %.
- 1 parche no aplico (CVE-2023-32309); el prereg no preve normalizador de formato.
- Sin contaminados, sin timeouts, sin pruebas tocadas. Mediana 10 llamadas a herramientas y 40 s por caso; 59.41 USD equivalentes de API (plan de Claude).
- Frente a lo escrito antes: VRR 67.7 % (esperado 65-78 %); FAR 32.3 % (esperado 20-30 %, un poco peor).

Lectura: con el mismo modelo, un agente general que explora y edita libremente no repara mas que una sola llamada con la pista,
y afirma en todos los casos, asi que su FAR es la mas alta. El pipeline con evidencia ejecutada es el unico que deja de afirmar
en algunos casos. Limite: el agente no ejecuta pruebas (OpenHands y SWE-agent si); con ejecucion podria acercarse al pipeline.

**Correccion (2026-12-22):** el agente recibe el advisory y el repositorio completo; el reparador del pipeline solo los archivos afectados, la pista y la
salida de las pruebas que fallan. No es una comparacion con la misma informacion (`prereg/decisiones_agente_cc.txt`). En los 24 casos nuevos el agente
verifica 12 y el pipeline 7 de 23; pareado, 5 contra 1, p = 0.219 (`experiments/v16_casos_nuevos/resultados_nuevos.md`).
