# v16: casos nuevos (prereg/decisiones_casos_nuevos.txt)

- adv_all.json: 1371 advisories de pip (GitHub Advisory Database, publicados 2026-07-01..2026-12-20, consultados el 2026-12-19).
- candidatos.csv: 491 candidatos de 163 repositorios tras los filtros del prereg (un commit de fix, con tests y fuente Python, sin otros lenguajes, <= 1500 lineas).
- sorteo.py -> sorteo_orden.csv: un caso por repositorio, semilla 20261219.
- fechas_fix.csv: fecha del commit del fix de los primeros 125; 53 anteriores a julio de 2026, descartados.
- nuevos_lote1.csv: los primeros 45 no descartados (copia en code/dataset/). Se construyen en la instancia; los 30 primeros que pasen el control del oraculo forman la muestra.
- cand.json / cand_ok.json: pasos intermedios (755 commits unicos antes de los filtros; los 491 candidatos en JSON).
