# v22: el arreglo oficial disfrazado en los casos viejos (prereg/decisiones_juez.txt, adenda 1)

Repite en los 95 casos viejos, los del primer paper, la parte 1 de `v21_juez`: el arreglo oficial con otros nombres y otros mensajes contra las
pruebas oficiales. Si lo rechazan, el juez exige una forma que nadie le dijo al modelo. No usa modelos.

- Se corren 58 casos (`prereg/disfraz95_ids.txt`). En los otros 37 el arreglo no trae nombres ni mensajes nuevos y no hay nada que cambiar.
- `code/scripts/disfraz_viejos.py`: `disfraz.py` sin cambios mas una regla (no renombrar lo que se importa de fuera del proyecto).
- `code/scripts/run_disfraz95.sh`: lo corre en la instancia y deja `~/disfraz95.tgz`, que va en esta carpeta.
- `analisis_disfraz95.py`: analisis fijado antes de abrir el resultado (adenda 2); escribe `resultados_disfraz95.md`.
