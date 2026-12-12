# Modo C v2 en los 65 casos de confirmación (prereg/decisiones_modo_c_v2.txt). Exploratorio

Mismo ciclo que el Modo C; solo cambian las reglas para escribir las pruebas (ejemplos del advisory tal cual, cubrir
todo lo que lista, 2 variantes genéricas, 5 pruebas en vez de 3). Registros: `modoC2.tgz`.

| | Modo C v1 | Modo C v2 |
|---|---|---|
| Pruebas generadas / reproducen / discriminan | 190 / 180 / 146 | 345 / 328 / 271 |
| Casos con al menos una prueba que discrimina | 53 | 56 |
| Verificados (de 65) | 37 (56.9%) | 39 (60.0%; IC 47.9–71.0) |
| Afirmaciones / falsas (FAR) | 55 / 20 (36.4%) | 55 / 20 (36.4%) |
| Rendimiento seguro | 35 (53.8%) | 35 (53.8%) |

Lectura: el v2 escribe casi el doble de pruebas, pero las afirmaciones falsas no bajan; los errores cambian de lugar.
De las 20 afirmaciones falsas del v1, el v2 elimina 3 (CVE-2024-28102 y CVE-2024-4340 pasan a afirmaciones correctas;
CVE-2024-53848 queda sin afirmar) y crea 3 nuevas (CVE-2023-34457, CVE-2024-55655, CVE-2025-58180). Gana 3 afirmaciones
correctas (CVE-2017-16618, CVE-2025-57804, GHSA-w235-7p84-xx57) y pierde 4 que pasan a "reparado sin afirmar" porque las
pruebas más exigentes rechazaron parches correctos (CVE-2023-37271, CVE-2024-47532, CVE-2024-6844, GHSA-753j-mpmx-qq6g).
Coincide con lo escrito antes de correr: como mucho 5 de las 20 estaban en categorías atacables y no se esperaba una
mejora grande.

Corrección del diagnóstico: CVE-2025-10157 se había clasificado como "prueba débil" porque las pruebas del v1 evitaban
`asyncio.unix_events`. En el v2 las pruebas sí usan ese módulo, las 5 discriminan y el parche las pasa, pero el oráculo
sigue fallando: su archivo de prueba es un zip que el escáner no logra leer (el fix oficial desactiva la comprobación de
CRC). Es una variante que el advisory no describe (categoría 1), no una prueba débil.
