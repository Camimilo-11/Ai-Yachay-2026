# v21: juez independiente en los casos nuevos (prereg/decisiones_juez.txt)

Con las pruebas oficiales, 14 de las 21 afirmaciones del pipeline en los casos nuevos son falsas. Al leerlas, casi todas parecen de forma: el parche corta
el ataque y la prueba pide un nombre o un mensaje del arreglo oficial. Aqui se mide ejecutando. Es un analisis posterior: no cambia las cifras de v16.

1. **Arreglo oficial disfrazado** (`code/scripts/disfraz.py`, sin modelos). El arreglo oficial, con otros nombres y otros mensajes, contra las pruebas
   oficiales. Si lo rechazan, el juez exige una forma que nadie le dijo al modelo.
2. **Juez independiente** (`code/scripts/juez.py`). Opus 5.6, que no participa en ningun sistema, escribe 6 pruebas de ataque y 2 de uso normal por caso.
   Solo cuentan las que fallan en el codigo vulnerable y pasan con el arreglo oficial y con el disfrazado. Se congelan aqui antes de abrir ningun parche.

| Archivo | Que es |
|---|---|
| `pruebas/` | las pruebas congeladas y `congelado.json` (sha256 y cuales son validas). Las escribe `run_juez.sh pruebas` |
| `disfraz/` | resultado de la parte 1 por caso |
| `juez.tgz` | registros completos. Lo escribe `run_juez.sh medir` |
| `analisis_juez.py` | analisis escrito antes de correr; genera `resultados_juez.md` |

Como se corre, en la PC de los casos nuevos (Ubuntu en WSL):

    bash scripts/run_juez.sh pruebas      # despues: commit y push de esta carpeta
    bash scripts/run_juez.sh medir        # se niega si las pruebas no estan en GitHub
    bash scripts/run_juez.sh avance       # como va
