# v16: casos nuevos (prereg/decisiones_casos_nuevos.txt)

- adv_all.json: 1371 advisories de pip (GitHub Advisory Database, publicados 2026-07-01..2026-12-20, consultados el 2026-12-19).
- candidatos.csv: 491 candidatos de 163 repositorios tras los filtros del prereg (un commit de fix, con tests y fuente Python, sin otros lenguajes, <= 1500 lineas).
- sorteo.py -> sorteo_orden.csv: un caso por repositorio, semilla 20261219.
- fechas_fix.csv: fecha del commit del fix de los primeros 125; 53 anteriores a julio de 2026, descartados.
- nuevos_lote1.csv: los primeros 45 no descartados (copia en code/dataset/). Se construyen en la instancia; los 30 primeros que pasen el control del oraculo forman la muestra.
- cand.json / cand_ok.json: pasos intermedios (755 commits unicos antes de los filtros; los 491 candidatos en JSON).
- fechas_fix_126_163.csv: fecha del commit del fix de los ordenes 126-163 (API de GitHub); 18 descartados, 20 elegibles.
- nuevos_lote2.csv: los 47 elegibles que quedan del sorteo (ordenes 80-163; copia en code/dataset/). adv_nuevos/ tiene ahora los advisories de ambos lotes (92). Ver prereg, adenda 5.
- Corrida (prereg, adenda 6), en la PC de escritorio: `code/scripts/preparar_nuevos.sh` une los dos lotes y `code/scripts/run_nuevos_v2.sh` corre todo y espera solo cuando el plan llega al limite. `run_nuevos.sh` no se usa.
- lote1/ y lote2/: registros de las dos construcciones (control del oraculo, rondas y overrides), los escribe preparar_nuevos.sh.
- analisis_nuevos.py: analisis escrito antes de tener resultados; lee nuevos.tgz descomprimido en esta carpeta y escribe resultados_nuevos.md.
- resultados_nuevos.md: resultado de los 24 casos (2026-12-22). La hipotesis de precision >= 90 % queda descartada: pipeline FAR 14 de 21 (66.7 %), agente 12 de 24 (50.0 %), C0 con formato 16 de 22 (72.7 %).
- falsas_nuevos.csv y falsas_nuevos.md: lectura de las afirmaciones falsas con el criterio de v15 (13 de las 14 del pipeline son de forma). La hizo Claude; falta un segundo revisor.
- Esas lecturas se comprobaron ejecutando pruebas de un juez independiente: ver ../v21_juez/README.md. No cambia las cifras de esta carpeta.
- Defecto encontrado el 2026-12-29 (v28): en CVE-2026-75515 la construccion no instalo pytest-asyncio. Las pruebas asincronas fallaban tambien con el arreglo oficial y se apartaron 59 de los archivos del arreglo, 8 de ellas sobre la falla. Con el paquete, el parche del pipeline en ese caso no pasa: seria 15 de 21 y no 14. Las cifras de esta carpeta no se cambiaron. Ver ../v28_entorno/resultados_comprobaciones.md.
- tareas/: instrucciones que se dieron a Claude Code para cada construccion (TAREA_*.md); los informes las citan por su nombre.
- informe_lote2.md es el de la PC de escritorio, el lote que cuenta; informe_lote2_laptop.md es el de la construccion duplicada en la laptop (adenda 6).
