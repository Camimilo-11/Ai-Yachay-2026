# v11: reevaluación, solo de formato, de los parches congelados que no aplicaron

> **Desde el 27 de diciembre, la columna "formato" que usa el paper es la de la [`v24`](../v24_parches_a_medias/).** Aquí solo se repararon los parches que no
> aplicaban. La v24 añade los que habían entrado a medias: Sonnet Modo A pasa de 48 a 52 verificados, Opus C0 de 56 a 58 y Opus Modo A de 54 a 57.

Decisiones: `../../prereg/decisiones_reeval_formato.txt`. Sin llamadas a modelos. Cada parche con apply_ok = false se
normalizó con `code/scripts/patch_fix.py` (bloques reubicados en el archivo real sin usar conteos ni números de línea,
respetando los saltos de línea; nunca inventa código) y se evaluó con el mismo arnés y oráculo. Registros: `reeval.tgz`.
190 parches; casi todos los bloques se ubicaron por coincidencia exacta.

"Orig" = tal como lo entregó el modelo (lo reportado en el paper). "Formato" = con el formato del parche corregido.
Las afirmaciones no cambian (son las del modelo); FAR = afirmaciones falsas / afirmaciones. IC 95 % de Wilson.

| Configuración | N | VRR orig | VRR formato | Afirm. | FAR orig | FAR formato |
|---|---|---|---|---|---|---|
| Modo A Opus, final | 94 | 45.7 (36.0–55.8) | **57.4 (47.4–67.0)** | 94 | 54.3 (44.2–64.0) | **42.6 (33.0–52.6)** |
| Modo A Sonnet, final | 94 | 33.0 (24.3–43.0) | **51.1 (41.1–60.9)** | 93 | 66.7 (56.6–75.4) | **48.4 (38.5–58.4)** |
| Modo A Opus, inicial | 94 | 41.5 (32.1–51.6) | 44.7 (35.0–54.7) | 94 | 58.5 (48.4–67.9) | 55.3 (45.3–65.0) |
| Modo A Sonnet, inicial | 94 | 26.6 (18.7–36.3) | 39.4 (30.1–49.5) | 92 | 72.8 (63.0–80.9) | 59.8 (49.6–69.2) |
| C0 Opus | 92 | 42.4 (32.8–52.6) | **60.9 (50.7–70.2)** | 92 | 57.6 (47.4–67.2) | **39.1 (29.8–49.3)** |
| C0 Sonnet | 94 | 29.8 (21.5–39.7) | **43.6 (34.0–53.7)** | 85 | 67.1 (56.5–76.1) | **52.9 (42.4–63.2)** |
| C0 GPT-6.2 Sol (95 casos) | 94 | 40.4 (31.1–50.5) | 40.4 | 91 | 59.3 (49.1–68.9) | 59.3 |
| Haiku | 95 | 14.7 (9.0–23.2) | 15.8 (9.8–24.4) | 62 | 77.4 | 75.8 |
| Haiku con retrieval | 94 | 13.8 (8.3–22.2) | 16.0 (9.9–24.7) | 58 | 77.6 | 74.1 |
| GPT C0, muestra principal | 29 | 55.2 | 55.2 | 28 | 42.9 | 42.9 |
| GPT C0, confirmación | 63 | 34.9 | 34.9 | 61 | 65.6 | 65.6 |

En la confirmación, CVE-2024-52804 se verifica tras normalizar, pero ese caso no estaba entre los 63 completos.

## Lectura

1. El fallo de formato se concentra en los modelos usados a través de Claude Code (Opus y Sonnet). GPT-6.2 Sol, por API,
   casi no tuvo parches mal formados (2 de 94) y sus cifras no cambian: RQ1 y RQ2 quedan igual.
2. Cambia la comparación de RQ3b. En los 92 casos comunes, Opus C0 frente a GPT-6.2 Sol C0: tal como se entregaron,
   39 frente a 38 verificados (McNemar exacto p = 1,0); con el formato corregido, 56 frente a 38 (21 casos solo de Opus,
   3 solo de GPT; p = 0,0003).
3. Haiku sigue débil aun con el formato corregido (~16 %): su límite es de capacidad, no de formato.
4. El FAR también baja para Opus y Sonnet, porque esos parches contaban como afirmaciones falsas; el FAR de las
   configuraciones con GPT no cambia.
5. Ambas lecturas son válidas: un parche que no aplica es un fallo real del sistema tal como se entrega; el formato
   corregido mide lo que el modelo sabe reparar. Se propone reportarlo en el paper como análisis de sensibilidad.

## Adenda 1: rondas del Modo B y del Modo C de Opus (13 de diciembre de 2026, `reeval_bc.tgz`, `analisis_bc.py`)

Tabla completa en `modos_b_c_formato.md`. "Formato final" = la ronda entregada con el formato reparado; "alguna ronda" = cualquier ronda verificada (en el Modo B es lo que habria pasado, porque el bucle se detiene al verificar; en el Modo C es una cota superior).

| Configuracion | Casos | VRR original | Formato, ronda final | Formato, alguna ronda | FAR original | FAR con formato |
|---|---|---|---|---|---|---|
| Modo B Opus (29) | 29 | 93.1% | 93.1% | 93.1% | 6.9% | 6.9% |
| Modo B Opus (65) | 65 | 81.5% | 86.2% | 87.7% | 18.5% | 13.8% |
| Modo C Opus (30) | 29 | 65.5% | 72.4% | 72.4% | 26.9% | 26.9% |
| Modo C Opus (65) | 65 | 56.9% | 61.5% | 64.6% | 36.4% | 36.4% |
| Modo C v2 Opus (65) | 65 | 60.0% | 61.5% | 66.2% | 36.4% | 36.4% |
| Modo C + puerta (Cg, 33 dificiles) | 33 | 21.2% | 24.2% | 24.2% | 73.1% | 73.1% |
| Modo C + tester (Ct, 33 dificiles) | 33 | 18.2% | 24.2% | 30.3% | 78.3% | 78.3% |
| Fable 5.2 C0 (95) | 95 | 71.6% | 76.8% | 76.8% | 27.7% | 22.3% |
| Fable 5.2 C0 (los 65 de confirmacion) | 65 | 70.8% | 73.8% | 73.8% | 28.1% | 25.0% |
| Fable 5.2 Modo B (95; 8 excluidos cuentan como no reparados) | 95 | 89.5% | 90.5% | 90.5% | 9.6% | 8.5% |
| Fable 5.2 Modo B (los 65 de confirmacion) | 65 | 87.7% | 89.2% | 89.2% | 10.9% | 9.4% |

Fable: C0 viene de v13 (un intento, sin rondas, asi que "ronda final" y "alguna ronda" coinciden). El Modo B de Fable solo corrio en los 14 casos reparables que fallo en C0, siempre con el formato reparado. Su columna "original" sale de la corrida sin normalizador (bfable_orig, adenda 1 de decisiones_modo_b_fable.txt): los 5 casos que en C0 solo fallaban por formato se repararon en la ronda 1 y CVE-2024-47164 no se reparo en la ronda 2; los 8 casos excluidos antes de correr (diseno del fix o error de datos) cuentan como no reparados. Sobre los 59 reparables de la confirmacion: 58/59.

En el Modo C la FAR no cambia: un parche que no aplicaba nunca paso los tests generados, asi que nunca se afirmo; los que ahora se verifican quedan como reparaciones no afirmadas. Para saber cuantos se habrian afirmado hay que volver a correr los tests generados con el formato reparado, que es lo que hace el Modo C v3.
