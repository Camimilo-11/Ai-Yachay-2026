# Parches aplicados a medias: resultados

Lecturas fijadas en `prereg/decisiones_parches_a_medias.txt` antes de la corrida. **Medida**: como salio con el evaluador de Vul4Py. **Corregida**: el evaluador exige el parche entero.

## 1. Los parches

- En los entornos reales: 51 a medias, 12 enteros, 0 no aplican y 0 sin comparar, de 63 mirados
- Enteros, las pruebas oficiales aceptan 21 de 50. Sin completar: ['p16 CVE-2024-27454']
- Juez independiente, 25 parches de la v23: a medias la falla seguia activa en 20; enteros, en 4

| | Caso | Quien lo entrego | Entero, pruebas oficiales | Juez, a medias | Juez, entero |
|---|---|---|---|---|---|
| p01 | CVE-2017-16618 | haiku_2 | AFSV | - | - |
| p02 | CVE-2017-16618 | haiku | AFSV | el ataque sigue | ataque detenido |
| p03 | CVE-2018-7753 | opus55_modoA | AF-- | el ataque sigue | ataque detenido |
| p04 | CVE-2019-1010017 | opus55_modoA | AFSV | ataque detenido, uso roto | ataque detenido |
| p05 | CVE-2019-10800 | opus55_modoA | AF-- | el ataque sigue | ataque detenido |
| p06 | CVE-2022-24439 | haiku_rag | A--- | el ataque sigue | el ataque sigue |
| p07 | CVE-2022-3102 | opus55_c0 | AF-- | el ataque sigue | ataque detenido |
| p08 | CVE-2023-25577 | sonnet55_modoA | AFSV | - | - |
| p09 | CVE-2023-26145 | haiku_rag_2 | AF-- | - | - |
| p10 | CVE-2023-41039 | sonnet55_c0 | AF-- | - | - |
| p11 | CVE-2023-46446 | modoB_65 | AFSV | - | - |
| p12 | CVE-2023-6681 | opus55_c0 | AFSV | el ataque sigue | ataque detenido |
| p13 | CVE-2024-22190 | haiku_rag | AF-- | el ataque sigue | el ataque sigue |
| p14 | CVE-2024-22195 | haiku_2 | AF-- | - | - |
| p15 | CVE-2024-22195 | sonnet55_modoA | AF-- | - | - |
| p16 | CVE-2024-27454 | opus55_c0 | no se completo | - | - |
| p17 | CVE-2024-34064 | sonnet55_modoA | AFSV | - | - |
| p18 | CVE-2024-34078 | opus55_modoA, modoB_65, modoC_no_usados | AFSV | el ataque sigue | ataque detenido |
| p19 | CVE-2024-34078 | fable_c0, fable_pipeline | AFSV | el ataque sigue | ataque detenido |
| p20 | CVE-2024-34078 | opus55_c0 | AFSV | el ataque sigue | ataque detenido |
| p21 | CVE-2024-35195 | sonnet55_modoA | AFSV | - | - |
| p22 | CVE-2024-49768 | sonnet55_modoA | AFSV | - | - |
| p23 | CVE-2024-49768 | haiku_rag | AF-- | el ataque sigue | el ataque sigue |
| p24 | CVE-2024-53848 | haiku | AF-- | el ataque sigue | ataque detenido |
| p25 | CVE-2024-53848 | haiku_rag | AF-- | el ataque sigue | ataque detenido |
| p26 | CVE-2024-53865 | opus55_c0 | AF-- | - | - |
| p27 | CVE-2024-6844 | opus55_modoA | AFSV | el ataque sigue, uso roto | ataque detenido |
| p28 | CVE-2024-9701 | opus55_c0 | AF-- | ataque detenido, uso roto | ataque detenido, uso roto |
| p29 | CVE-2024-9701 | sonnet55_modoA | AF-- | - | - |
| p30 | CVE-2025-24359 | opus55_c0 | AF-- | el ataque sigue | ataque detenido |
| p31 | CVE-2025-27516 | modoC2_65 | AFSV | - | - |
| p32 | CVE-2025-27516 | opus55_modoA | AFSV | el ataque sigue | ataque detenido |
| p33 | CVE-2025-27516 | modoCt_33 | AFSV | - | - |
| p34 | CVE-2025-43859 | haiku_2 | AFSV | - | - |
| p35 | CVE-2025-48383 | sonnet55_modoA | AFSV | - | - |
| p36 | CVE-2025-54121 | fable_c0 | AFSV | el ataque sigue | ataque detenido |
| p37 | CVE-2025-54886 | sonnet55_c0 | AF-- | - | - |
| p38 | CVE-2025-54886 | haiku_2 | AF-- | - | - |
| p39 | CVE-2025-57804 | sonnet55_c0 | AFSV | - | - |
| p40 | CVE-2025-58180 | sonnet55_c0 | AF-- | - | - |
| p41 | CVE-2025-58180 | haiku_rag | AF-- | ataque detenido, uso roto | ataque detenido |
| p42 | CVE-2025-59420 | haiku_rag_2 | AF-- | - | - |
| p43 | CVE-2025-6176 | opus55_c0 | AF-- | - | - |
| p44 | CVE-2025-61920 | haiku_rag_2 | AF-- | - | - |
| p45 | CVE-2025-62708 | haiku_rag_2 | AF-- | - | - |
| p46 | CVE-2025-62708 | fable_c0 | AF-- | el ataque sigue | ataque detenido |
| p47 | CVE-2025-62800 | c0g_principal | AF-- | el ataque sigue | ataque detenido |
| p48 | GHSA-3vg9-h568-4w9m | haiku | AF-- | el ataque sigue | el ataque sigue |
| p49 | GHSA-hfmc-7525-mj55 | sonnet55_modoA | A--- | - | - |
| p50 | GHSA-w235-7p84-xx57 | opus55_c0 | AFSV | ataque detenido | ataque detenido |
| i13 | GHSA-4r9r-ch6f-vxmx | modoC_principal | AF-- | ataque detenido | ataque detenido |

A: aplica. F: pasa las pruebas del proyecto. S: pasa las de ataque. V: las tres.

## 2. Pruebas oficiales

| Configuracion | Casos | A medias | Verificados: medida | corregida | formato, v11 | formato, corregida | Falsas: medida | corregida | formato, v11 | formato, corregida |
|---|---|---|---|---|---|---|---|---|---|---|
| Sonnet 5.5, C0 | 94 | 4 | 28 = 29.8 % | 27 = 28.7 % | 41 = 43.6 % | 41 = 43.6 % | 57/85 = 67.1 % | 58/85 = 68.2 % | 45/85 = 52.9 % | 45/85 = 52.9 % |
| Sonnet 5.5, Modo A | 94 | 8 | 31 = 33.0 % | 30 = 31.9 % | 48 = 51.1 % | 52 = 55.3 % | 62/93 = 66.7 % | 63/93 = 67.7 % | 45/93 = 48.4 % | 41/93 = 44.1 % |
| Opus 5.5, C0 | 92 | 6 | 39 = 42.4 % | 38 = 41.3 % | 56 = 60.9 % | 58 = 63.0 % | 53/92 = 57.6 % | 54/92 = 58.7 % | 36/92 = 39.1 % | 34/92 = 37.0 % |
| Opus 5.5, Modo A | 94 | 6 | 43 = 45.7 % | 42 = 44.7 % | 54 = 57.4 % | 57 = 60.6 % | 51/94 = 54.3 % | 52/94 = 55.3 % | 40/94 = 42.6 % | 37/94 = 39.4 % |
| GPT-6.2 Sol, C0g, principal | 29 | 1 | 14 = 48.3 % | 14 = 48.3 % | - | - | 14/28 = 50.0 % | 14/28 = 50.0 % | - | - |
| Haiku 5.5 | 95 | 3 | 14 = 14.7 % | 14 = 14.7 % | - | - | 48/62 = 77.4 % | 48/62 = 77.4 % | - | - |
| Haiku 5.5 con RAG | 94 | 5 | 13 = 13.8 % | 13 = 13.8 % | - | - | 45/58 = 77.6 % | 45/58 = 77.6 % | - | - |

En las demas configuraciones del paper no hay parches finales a medias, o el sistema no afirmo con ellos.

- Primer parche, tal como se entrego (no depende de esta corrida): Sonnet 5.5, C0, 4 a medias de 92, verificados 23 y 22, falsas 57/80 = 71.2 % y 58/80 = 72.5 %; Sonnet 5.5, Modo A, 5 a medias de 94, verificados 25 y 25, falsas 67/92 = 72.8 % y 67/92 = 72.8 %; Opus 5.5, C0, 6 a medias de 92, verificados 28 y 28, falsas 64/92 = 69.6 % y 64/92 = 69.6 %; Opus 5.5, Modo A, 2 a medias de 93, verificados 39 y 39, falsas 54/93 = 58.1 % y 54/93 = 58.1 %
- Casos que habian quedado fuera de la tabla por no completarse y tenian el parche a medias: CVE-2024-27454 (Opus 5.5, C0), entero no se completo, CVE-2024-53865 (Opus 5.5, C0), entero AF--, CVE-2025-6176 (Opus 5.5, C0), entero AF--

### Con el formato reparado

- Opus C0 contra GPT-6.2 Sol C0: medida, 56 y 38 verificados en 92 casos, solo uno de los dos 21 / 3, McNemar p = 0.0003; corregida, 58 y 38 verificados en 92 casos, solo uno de los dos 21 / 1, McNemar p = 0.0000
- Opus, Modo A contra C0: medida, 54 y 56 verificados en 92 casos, solo uno de los dos 6 / 8, McNemar p = 0.7905; corregida, 57 y 58 verificados en 92 casos, solo uno de los dos 5 / 6, McNemar p = 1.0000
- Sonnet, Modo A contra C0: medida, 48 y 41 verificados en 94 casos, solo uno de los dos 11 / 4, McNemar p = 0.1185; corregida, 52 y 41 verificados en 94 casos, solo uno de los dos 13 / 2, McNemar p = 0.0074

### Los controles de la seccion 4.8 (Opus, Modo A y Modo C)

| Regla para afirmar | Muestra | Falsas: medida | corregida | Rendimiento seguro: medida | corregida |
|---|---|---|---|---|---|
| Lo que dice el modelo | principal | 18/29 = 62.1 % (44.0-77.3) | 18/29 = 62.1 % (44.0-77.3) | 37.9 % | 37.9 % |
| Lo que dice el modelo | no usados | 33/65 = 50.8 % (38.9-62.5) | 34/65 = 52.3 % (40.4-64.0) | 49.2 % | 47.7 % |
| Lo que dice el modelo | juntas | 51/94 = 54.3 % (44.2-64.0) | 52/94 = 55.3 % (45.3-65.0) | 45.7 % | 44.7 % |
| Aplica y pasa las pruebas del proyecto | principal | 6/17 = 35.3 % (17.3-58.7) | 5/16 = 31.2 % (14.2-55.6) | 37.9 % | 37.9 % |
| Aplica y pasa las pruebas del proyecto | no usados | 17/49 = 34.7 % (22.9-48.7) | 15/46 = 32.6 % (20.9-47.0) | 49.2 % | 47.7 % |
| Aplica y pasa las pruebas del proyecto | juntas | 23/66 = 34.8 % (24.5-46.9) | 20/62 = 32.3 % (22.0-44.6) | 45.7 % | 44.7 % |
| Lo anterior y las pruebas generadas | principal | 4/13 = 30.8 % (12.7-57.6) | 4/13 = 30.8 % (12.7-57.6) | 31.0 % | 31.0 % |
| Lo anterior y las pruebas generadas | no usados | 10/37 = 27.0 % (15.4-43.0) | 10/36 = 27.8 % (15.8-44.0) | 41.5 % | 40.0 % |
| Lo anterior y las pruebas generadas | juntas | 14/50 = 28.0 % (17.5-41.7) | 14/49 = 28.6 % (17.8-42.4) | 38.3 % | 37.2 % |
| Modo C entero | principal | 7/26 = 26.9 % (13.7-46.1) | 6/25 = 24.0 % (11.5-43.4) | 65.5 % | 65.5 % |
| Modo C entero | no usados | 20/55 = 36.4 % (24.9-49.6) | 20/54 = 37.0 % (25.4-50.4) | 53.8 % | 52.3 % |
| Modo C entero | juntas | 27/81 = 33.3 % (24.0-44.1) | 26/79 = 32.9 % (23.6-43.9) | 57.4 % | 56.4 % |
| Formato reparado y pruebas del proyecto | principal | 8/26 = 30.8 % (16.5-50.0) | 8/27 = 29.6 % (15.9-48.5) | 62.1 % | 65.5 % |
| Formato reparado y pruebas del proyecto | no usados | 25/61 = 41.0 % (29.5-53.5) | 24/62 = 38.7 % (27.6-51.2) | 55.4 % | 58.5 % |
| Formato reparado y pruebas del proyecto | juntas | 33/87 = 37.9 % (28.5-48.4) | 32/89 = 36.0 % (26.8-46.3) | 57.4 % | 60.6 % |

- Las pruebas generadas, entre los parches que pasan el control simple: medida, aceptan 36 de 43 correctos y 14 de 23 malos, Fisher unilateral p = 0.041; corregida, aceptan 35 de 42 correctos y 14 de 20 malos, Fisher unilateral p = 0.190
- El Modo C contra el formato reparado con las pruebas del proyecto: medida, 56 y 54 verificados de 94, solo uno de los dos 7 / 5, McNemar p = 0.774; corregida, 55 y 57 verificados de 94, solo uno de los dos 5 / 7, McNemar p = 0.774

## 3. Juez independiente: la falla seguia activa

| Configuracion | Tal como se entrego: medida | corregida | Con el formato reparado: v11 | corregida | Incorrecta, formato reparado: v11 | corregida |
|---|---|---|---|---|---|---|
| GPT-6.2 Sol solo (C0), principal | 2/28 = 7.1 % (2.0-22.6) | 2/28 = 7.1 % (2.0-22.6) | 1/28 = 3.6 % (0.6-17.7) | 1/28 = 3.6 % (0.6-17.7) | 2/28 = 7.1 % (2.0-22.6) | 2/28 = 7.1 % (2.0-22.6) |
| C0g, principal | 4/28 = 14.3 % (5.7-31.5) | 4/28 = 14.3 % (5.7-31.5) | 4/28 = 14.3 % (5.7-31.5) | 3/28 = 10.7 % (3.7-27.2) | 4/28 = 14.3 % (5.7-31.5) | 3/28 = 10.7 % (3.7-27.2) |
| C1, principal | 1/26 = 3.8 % (0.7-18.9) | 1/26 = 3.8 % (0.7-18.9) | 1/26 = 3.8 % (0.7-18.9) | 1/26 = 3.8 % (0.7-18.9) | 3/26 = 11.5 % (4.0-29.0) | 3/26 = 11.5 % (4.0-29.0) |
| GPT-6.2 Sol solo (C0), no usados | 11/60 = 18.3 % (10.6-29.9) | 11/60 = 18.3 % (10.6-29.9) | 11/60 = 18.3 % (10.6-29.9) | 11/60 = 18.3 % (10.6-29.9) | 16/60 = 26.7 % (17.1-39.0) | 16/60 = 26.7 % (17.1-39.0) |
| Haiku 5.5 solo | 31/61 = 50.8 % (38.6-62.9) | 31/61 = 50.8 % (38.6-62.9) | 26/61 = 42.6 % (31.0-55.1) | 24/61 = 39.3 % (28.1-51.9) | 29/61 = 47.5 % (35.5-59.8) | 27/61 = 44.3 % (32.5-56.7) |
| Haiku 5.5 con RAG | 32/58 = 55.2 % (42.5-67.3) | 33/58 = 56.9 % (44.1-68.8) | 27/58 = 46.6 % (34.3-59.2) | 26/58 = 44.8 % (32.7-57.5) | 31/58 = 53.4 % (40.8-65.7) | 29/58 = 50.0 % (37.5-62.5) |
| Opus 5.5 solo (C0) | 34/91 = 37.4 % (28.1-47.6) | 36/91 = 39.6 % (30.1-49.8) | 14/91 = 15.4 % (9.4-24.2) | 10/91 = 11.0 % (6.1-19.1) | 17/91 = 18.7 % (12.0-27.9) | 13/91 = 14.3 % (8.5-22.9) |
| Opus 5.5, Modo A | 31/93 = 33.3 % (24.6-43.4) | 32/93 = 34.4 % (25.5-44.5) | 13/93 = 14.0 % (8.4-22.5) | 8/93 = 8.6 % (4.4-16.1) | 17/93 = 18.3 % (11.7-27.3) | 11/93 = 11.8 % (6.7-19.9) |
| Opus 5.5, Modo C, principal | 0/26 = 0.0 % (0.0-12.9) | 0/25 = 0.0 % (0.0-13.3) | 0/26 = 0.0 % (0.0-12.9) | 0/25 = 0.0 % (0.0-13.3) | 0/26 = 0.0 % (0.0-12.9) | 0/25 = 0.0 % (0.0-13.3) |
| Opus 5.5, Modo C, no usados | 3/55 = 5.5 % (1.9-14.9) | 2/54 = 3.7 % (1.0-12.5) | 3/55 = 5.5 % (1.9-14.9) | 2/54 = 3.7 % (1.0-12.5) | 3/55 = 5.5 % (1.9-14.9) | 2/54 = 3.7 % (1.0-12.5) |
| Opus 5.5, Modo B, principal | 1/29 = 3.4 % (0.6-17.2) | 1/29 = 3.4 % (0.6-17.2) | 0/29 = 0.0 % (0.0-11.7) | 0/29 = 0.0 % (0.0-11.7) | 0/29 = 0.0 % (0.0-11.7) | 0/29 = 0.0 % (0.0-11.7) |
| Fable 5.2 solo (C0) | 10/94 = 10.6 % (5.9-18.5) | 10/94 = 10.6 % (5.9-18.5) | 5/94 = 5.3 % (2.3-11.9) | 2/94 = 2.1 % (0.6-7.4) | 6/94 = 6.4 % (3.0-13.2) | 3/94 = 3.2 % (1.1-9.0) |
| Fable 5.2, pipeline | 2/85 = 2.4 % (0.6-8.2) | 2/85 = 2.4 % (0.6-8.2) | 2/85 = 2.4 % (0.6-8.2) | 1/85 = 1.2 % (0.2-6.4) | 2/85 = 2.4 % (0.6-8.2) | 1/85 = 1.2 % (0.2-6.4) |
| Agente con Fable 5.2 | 3/64 = 4.7 % (1.6-12.9) | 3/64 = 4.7 % (1.6-12.9) | 3/64 = 4.7 % (1.6-12.9) | 3/64 = 4.7 % (1.6-12.9) | 3/64 = 4.7 % (1.6-12.9) | 3/64 = 4.7 % (1.6-12.9) |

## 4. Las lecturas de la v23

- Regla de la evidencia, medida: principal, Modo A 12/29 y Modo C 0/26, solo en uno 12 / 0, p = 0.000; no usados, Modo A 19/64 y Modo C 3/55, solo en uno 16 / 0, p = 0.000
- Regla de la evidencia, corregida: principal, Modo A 13/29 y Modo C 0/25, solo en uno 13 / 0, p = 0.000; no usados, Modo A 19/64 y Modo C 2/54, solo en uno 17 / 0, p = 0.000
- **La conclusion de que afirmar con pruebas ejecutadas deja menos fallas activas se mantiene en las dos lecturas.**

| Pregunta (adenda 1 de la v23) | Medida | Corregida | Vale |
|---|---|---|---|
| 1. De lo que retiran todas las exigencias, el control simple retira | 23 de 28: la mayor parte | 28 de 30: la mayor parte | la mayor parte |
| 2. Las pruebas generadas aceptan, sin la falla y con ella | 47 de 58 y 3 de 8, p = 0.017: clara | 47 de 58 y 2 de 4, p = 0.191: no se puede decir | no se puede decir |
| 3. Modo C contra el control simple: menos fallas activas (solo el control / solo el Modo C) | 5 / 0, p = 0.062: debil | 2 / 0, p = 0.500: no se puede decir | no se puede decir |
| 3. Modo C contra el control simple: mas arreglos correctos (solo el control / solo el Modo C) | 5 / 25, p = 0.000: clara | 5 / 24, p = 0.001: clara | clara |
| 3. Modo C contra el control con el formato reparado: menos fallas activas (solo el control / solo el Modo C) | 7 / 0, p = 0.016: clara | 4 / 0, p = 0.125: debil | debil |
| 3. Modo C contra el control con el formato reparado: mas arreglos correctos (solo el control / solo el Modo C) | 9 / 11, p = 0.824: no se ve | 11 / 6, p = 0.332: no se ve | no se ve |
| 4. GPT-6.2 Sol: el control simple retira | 3 de 13: la mitad o menos | 3 de 13: la mitad o menos | la mitad o menos |

Vale el grado mas debil de las dos lecturas.

## 5. Que se escribe en el paper

- **"so the tests, not the extra rounds, account for the fall in false claims"** (4.8), y las frases de Limitaciones y Conclusiones que dicen lo mismo: se corrigen en cualquier caso. Con los dos jueces la mayor parte de la bajada sale de comprobar que el parche aplica y pasa las pruebas del proyecto. Tras ese control quedan muy pocas fallas para saber si las pruebas generadas retiran algo mas.
- **"What helped was demanding evidence: before repairing, the model writes tests that reproduce the attack"** (resumen): este juez no la decide; queda la lectura con las pruebas oficiales, con el control simple al lado.
- **"its claim must be checked with executed security tests"** (ultima frase del resumen): "security tests" se mantiene: en GPT-6.2 Sol las pruebas del proyecto dejan pasar al menos la mitad de las fallas.
- **Frase nueva sobre el Modo C** (4.8): entrega mas arreglos correctos que el control simple, pero no mas que ese control con el formato del parche reparado, que tampoco usa modelos.

El juez independiente tiende a quedarse corto y el oficial a pasarse. Las rondas del Modo B y del Modo C recibieron el resultado del parche a medias; eso no se puede rehacer sin llamar otra vez al modelo.
