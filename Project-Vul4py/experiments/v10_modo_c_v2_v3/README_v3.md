# Modo C v3 en los 10 casos revisados (prereg/decisiones_modo_c_v3.txt). Exploratorio, de diseño

Cambios: aplicación robusta del parche (scripts/patch_fix.py) y entrega del mejor parche en vez del último. Mismas
pruebas, modelo y juez que el Modo C original. Registros: `modoC3.tgz`.

| Caso | Modo C v1 | Modo C v3 | Qué cambió |
|---|---|---|---|
| CVE-2023-32309 (pymdown) | sin reparar (el parche nunca aplicó) | **afirmación correcta** | El parche del Modo A, normalizado (CRLF), aplicó y pasó todo |
| CVE-2025-27516 (Jinja) | sin reparar (las correcciones no aplicaron) | **afirmación correcta** | La corrección normalizada aplicó y fue verificada |
| CVE-2025-58367 (pydash) | sin reparar | **reparado sin afirmar** | El parche normalizado es correcto; sin advisory válido no hay pruebas que lo respalden |
| CVE-2025-57804 (h2) | sin reparar (entregó un parche roto) | **reparado sin afirmar** | Se entregó el mejor parche en vez del último |
| CVE-2024-4340 (sqlparse) | afirmación falsa | sin reparar, sin afirmar | Las pruebas erróneas siguen rechazando el parche correcto de la ronda 0; la regla eligió una corrección que fallaba menos de esas pruebas pero no era correcta. Desaparece la afirmación falsa, pero se pierde la reparación |
| CVE-2022-24439, CVE-2024-28102, CVE-2025-10157, CVE-2025-54413, GHSA-vhmj-5q9r-mm9g | afirmación falsa | afirmación falsa | Forma o diseño del fix oficial (y una variante no descrita): no dependen del formato ni del parche entregado |

Totales en los 10 (elegidos entre fallos, así que no son tasas del sistema): verificados 0 → 4; afirmaciones correctas
0 → 2; afirmaciones falsas 6 → 5.

Coincide con lo escrito antes de correr: se recuperan los 3 casos de formato y el de la entrega; los 5 de forma, diseño
o variante no cambian. La única sorpresa es CVE-2024-4340: la regla del mejor parche usa las pruebas generadas para
elegir, y en este caso esas pruebas eran las equivocadas.

Alcance del problema de formato en los datos ya existentes: en el Modo A, 22 de 94 parches de Opus y 38 de 94 de Sonnet
no aplicaron; en el Modo C (65 casos), 12 rondas 0 no aplicaron.
