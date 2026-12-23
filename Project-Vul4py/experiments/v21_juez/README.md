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
| `resultados_juez.md` | salida de `analisis_juez.py`, sin cambios |
| `comprobacion_76825.py` | comprobacion aparte, escrita despues de medir (ver abajo) |

Como se corre, en la PC de los casos nuevos (Ubuntu en WSL):

    bash scripts/run_juez.sh pruebas      # despues: commit y push de esta carpeta
    bash scripts/run_juez.sh medir        # se niega si las pruebas no estan en GitHub
    bash scripts/run_juez.sh avance       # como va

## Resultado (2026-12-22, `resultados_juez.md`)

**El juez oficial.** Las pruebas oficiales rechazan el arreglo oficial con otros nombres y otros mensajes en 10 de 24 casos (41.7 %, IC 95 % 24.5-61.2). Son 9
sin CVE-2026-102995, donde el disfraz tambien cambio un mensaje que ya existia y rompe 1 prueba normal de 1533. En esos 10 casos son falsas las 10 afirmaciones
del pipeline, las 10 de C0 y 7 de las 10 del agente. En los otros 14: pipeline 4 de 11, agente 5 de 14 y C0 6 de 12.

**El juez independiente.** 142 pruebas de ataque y 47 de uso normal validas, subidas a GitHub (commit 9b36aa7) una hora antes de medir. FAR con IC 95 %:

| Sistema | Pruebas oficiales | Juez independiente | Contando CVE-2026-76825 (comprobacion aparte) |
|---|---|---|---|
| Pipeline | 14 de 21 = 66.7 % (45.4-82.8) | 0 de 21 = 0.0 % (0.0-15.5) | 1 de 21 = 4.8 % (0.8-22.7) |
| Agente | 12 de 24 = 50.0 % (31.4-68.6) | 0 de 24 = 0.0 % (0.0-13.8) | 0 de 24 = 0.0 % (0.0-13.8) |
| C0 con formato | 16 de 22 = 72.7 % (51.8-86.8) | 2 de 22 = 9.1 % (2.5-27.8) | 3 de 22 = 13.6 % (4.7-33.3) |

- De las 42 afirmaciones falsas segun el juez oficial, el independiente acepta 40; contando CVE-2026-76825 quedan 38. Ningun parche que acepta el oficial lo
  rechaza el independiente.
- Regla escrita antes: la precision observada del pipeline llega a 90 %. Es un indicio que hay que confirmar en casos no usados. Para que el limite superior
  de la FAR baje de 10 % hacen falta 35 afirmaciones sin ninguna falsa, o 53 con una.
- El pipeline no supera al agente: ninguno tiene afirmaciones falsas y repara 22 de 23 contra 24 de 24. Frente a C0, la evidencia ejecutada corrigio las 2
  falsas (CVE-2026-75515 y CVE-2026-123369; McNemar p = 0.500).
- La hipotesis original, con el juez oficial, sigue descartada (v16).

## Debilidades del juez independiente

- **Deja pasar huecos.** Acepta el parche del pipeline en CVE-2026-76825 (RestrictedPython; es el mismo de C0), que no bloquea `Formatter.get_value`. La lectura
  previa lo marcaba como incompleto con certeza baja. `comprobacion_76825.py` lo ejecuta: ese metodo lee un elemento que la politica niega. El arreglo oficial y
  el del agente lo bloquean. El hueco es mas estrecho que el ataque del advisory: no llega a atributos como `__globals__`.
- **De los 3 parches incompletos distintos que se conocen, detecta 2** (CVE-2026-75515 y CVE-2026-123369). El tercer control positivo, CVE-2026-132277, no prueba nada:
  C0 no tiene ahi un parche que aplique y se rechaza sin ejecutar ninguna prueba.
- Las cifras salen por debajo de lo esperado en el pipeline (5-20 %) y en C0 (10-30 %). Tambien apunta a un juez blando.
- Las pruebas del pipeline y las del juez salen del mismo advisory y de modelos de la misma empresa: pueden compartir puntos ciegos. Sin los 4 casos que el
  pipeline corrigio con sus pruebas quedan 0 de 17.
- En 2 casos (CVE-2026-119283 y CVE-2026-76825) Claude Code informa dos modelos en la misma respuesta, Opus 5.6 y Opus 4.8, y no se sabe cual escribio las pruebas.
  Las reglas decian solo Opus 5.6. Sin esos 2 casos: pipeline 0 de 19, agente 0 de 22 y C0 2 de 20.
