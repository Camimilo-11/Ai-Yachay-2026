# v9: diez casos, uno por uno: por qué el Modo C falló donde el Modo B acertó

Exploratorio, de diseño. Casos de la confirmación (65) en que el Modo B (con la devolución de las pruebas oficiales)
reparó el caso y el Modo C no. Sorteo con semilla 2026: 6 de las 14 afirmaciones falsas del Modo C y los 4 casos que
el Modo C dejó sin afirmar ni reparar. No se corrió nada nuevo: todo sale de `v7_evidence_loops/registros_modoC65.tgz`,
`v8_modo_b65_diagnostico/modoB65.tgz` y `v6_newer_models_modeA/registros_v52_modoA.tgz`. En `fichas/` está, por caso,
el advisory, las pruebas generadas y su estado por ronda, los fallos del oráculo sobre el parche final del Modo C,
el parche final del Modo C, la primera devolución del Modo B, su parche final y el fix oficial.

Análisis hecho por el asistente leyendo las fichas; el autor debe revisarlo.

| Caso | Qué pasó | Causa | ¿Se puede mejorar en el Modo C? |
|---|---|---|---|
| CVE-2022-24439 (GitPython) | El parche bloquea `ext::` y URLs con `-`; el oráculo llama a `Repo.unsafe_options` y a parámetros `allow_unsafe_*` que solo existen en el fix oficial | Forma: API del fix oficial | No |
| CVE-2024-28102 (jwcrypto) | El parche limita el tamaño comprimido como el fix oficial y además el descomprimido (64 MB); la prueba oficial espera poder descomprimir más | Diseño más estricto que el oficial | No (el parche es seguro) |
| CVE-2024-4340 (sqlparse) | El parche de la ronda 0 era correcto (verificado). Las pruebas generadas lo rechazaron porque la excepción venía encadenada desde un `RecursionError`, que es justo lo que hace el fix oficial; el ciclo lo reescribió y rompió la seguridad | Prueba generada errónea (demasiado estricta) | Sí |
| CVE-2025-10157 (picklescan) | Las pruebas evitaron a propósito el ejemplo del advisory (`asyncio.unix_events`), y el parche hace fallar el escaneo justo en ese archivo | Prueba generada débil | Sí (ya lo ataca el v2) |
| CVE-2025-54413 (skops) | El parche marca el árbol como no confiable en la auditoría; el oráculo exige `ValueError` al construir el nodo | Diseño: dónde y con qué excepción se rechaza | No |
| GHSA-vhmj-5q9r-mm9g (eduMFA) | El parche verifica el Message-Authenticator; la prueba oficial espera otro comportamiento según la opción `enforce_ma` del fix oficial | Diseño de la configuración | No |
| CVE-2023-32309 (pymdown) | El parche no se pudo aplicar en ninguna de las 3 rondas; nunca se ejecutaron pruebas | Formato del parche | Sí |
| CVE-2025-27516 (Jinja) | Las pruebas eran buenas y rechazaron el parche de la ronda 0; los parches de las rondas 1 y 2 no se pudieron aplicar | Formato del parche | Sí |
| CVE-2025-57804 (h2) | El parche de la ronda 0 era correcto (verificado). Las pruebas pedían más de lo que exige el fix oficial; el ciclo siguió corrigiendo y la ronda 2 rompió las pruebas funcionales. El sistema entregó ese último parche | Prueba generada demasiado estricta + el ciclo entrega el último parche, no el mejor | Sí |
| CVE-2025-58367 (pydash) | Problema de datos: Vul4Py asocia este CVE al código de pydash, pero el advisory descargado es el de DeepDiff (CVE-2025-58367). Opus escribió las pruebas para el código que veía (pydash), sin un advisory que las respaldara, y ninguna reprodujo. El parche de la ronda 0 tampoco aplicó | Advisory equivocado + formato del parche | Formato sí; el advisory hay que corregirlo en los datos |

## Resumen

- No mejorables con pruebas (forma o diseño del fix oficial): 4 de 10.
- Mejorables: 6 de 10, por cuatro causas:
  1. Parches que no aplican (3 casos): corregir el formato automáticamente o pedir la función completa en vez de un diff.
  2. Pruebas demasiado estrictas que rechazan un parche correcto (2 casos): reglas de escritura (aceptar cualquier
     excepción propia de la librería, también encadenada; no exigir más de lo que describe el advisory) y que el ciclo
     entregue el mejor parche (por ejemplo, el de la ronda 0 si las correcciones no pasan), no el último.
  3. Un advisory equivocado en los datos (1 caso, CVE-2025-58367): revisar que cada advisory corresponda al proyecto del caso.
  4. Pruebas que evitan el ejemplo del advisory (1 caso): usar el ejemplo tal cual (ya está en el v2).
