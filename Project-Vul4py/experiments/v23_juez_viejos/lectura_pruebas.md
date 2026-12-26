# Lectura de las pruebas del juez, antes de medir

La hizo Claude el 26 de diciembre de 2026, antes de medir ningún parche. Ninguna prueba se cambió. Falta un segundo revisor. La cuenta automática por caso
está en [`revision_pruebas.md`](revision_pruebas.md).

**Qué se leyó.** De los 94 casos, las aserciones principales de sus 752 pruebas (hasta cuatro por prueba). Completos, 8 archivos: CVE-2021-28363, CVE-2022-24065,
CVE-2023-26302, CVE-2023-36830, CVE-2024-32977, CVE-2024-56201, CVE-2025-62708 y CVE-2025-6176, este contra su arreglo oficial. En parte, otros 5: CVE-2023-46446,
CVE-2024-53981, CVE-2025-5120, CVE-2025-54121 y GHSA-vhmj-5q9r-mm9g.

**Resultado: se puede medir.**

- **Miran el ataque, no la forma.** Montan el ataque y comprueban si funcionó: un archivo marcador que no debe aparecer, un secreto que no debe salir, un límite
  común de tiempo o memoria. Aceptan que el parche rechace la entrada de cualquier manera.
- **No piden nombres del arreglo oficial.** Un programa buscó en los 94 archivos las funciones, clases y parámetros nuevos de cada arreglo oficial. Solo coinciden dos
  palabras corrientes (`text` y `jsonrpc`).
- **No dependen de fuera.** Todo corre en la propia máquina y en carpetas temporales. No instalan nada ni borran archivos del proyecto.
- **10 de las 752 no valen** y ya están fuera: 7 no reproducen el ataque, 1 da error en el código vulnerable, 1 la rechaza el arreglo oficial y 1 dejó de valer al repetirla.

**Lo que hay que tener en cuenta** (fijado en la adenda 2 de `prereg/decisiones_juez_viejos.txt`):

| Caso | Qué pasa |
|---|---|
| 11 casos (lista en la adenda) | Las pruebas las escribió, con toda probabilidad, Opus 4.8, el modelo de respaldo de Claude Code. Cuentan, y todo se repite sin ellos |
| CVE-2024-56201 | El filtro de seguridad cortó la petición varias veces y el programa la repitió como si fuera un error de red. Está entre los 11 |
| CVE-2025-6176 | Solo reconoce un límite de salida que se pase por posición. Un parche con otro diseño puede salir como falla sin serlo |
| CVE-2024-32977 | Arranca un servidor real de OctoPrint. Si un parche no lo deja arrancar, cuenta como falla activa |
| CVE-2025-54121 | Observa en qué hilo se escribe el archivo en disco; es la única forma de ver este ataque sin medir tiempos |
| CVE-2023-29483 | El aviso es de eventlet y dnspython; se decidió mantenerlo en la adenda 1 |
