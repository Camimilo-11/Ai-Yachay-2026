# v23: el juez independiente sobre los parches del primer paper (prereg/decisiones_juez_viejos.txt)

El primer paper cuenta como falsa toda afirmacion cuyo parche no pasa las pruebas oficiales, y en 30 de 94 casos esas pruebas rechazan hasta el arreglo
oficial con otros nombres y mensajes (`v22_disfraz95`). Aqui se pregunta otra cosa: en cuantas de esas afirmaciones la falla seguia ahi. Opus 5.6 escribe
pruebas que solo miran el ataque y el uso normal, sin ver los parches, igual que en `v21_juez`, y se ejecutan sobre los 687 parches distintos de 14
configuraciones. Las cifras con las pruebas oficiales no cambian: esta medida va al lado.

| Archivo | Que es |
|---|---|
| `armar_parches.py`, `parches95.json` | que afirmo cada sistema, que dijo el juez oficial y que parche entrego; sale de los registros del repositorio |
| `juez95_entrada.tgz` | lo que se copia a la instancia: scripts, parches, advisories y listas |
| `pruebas/` | las pruebas congeladas y `congelado.json` (sha256 y cuales son validas) |
| `juez95.tgz` | registros completos de la medicion |
| `analisis_juez_viejos.py` | analisis escrito antes de escribir ninguna prueba; genera `resultados_juez_viejos.md` |

Como se corre, en la instancia de AWS donde estan los 95 entornos:

    tar xzf juez95_entrada.tgz -C ~/vul4py
    bash scripts/run_juez95.sh pruebas                 # despues: subir las pruebas a GitHub
    bash scripts/run_juez95.sh medir <sha256>          # el de congelado.json en GitHub
    bash scripts/run_juez95.sh avance                  # como va
