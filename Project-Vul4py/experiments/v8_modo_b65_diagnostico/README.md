# v8: Modo B en los 65 casos de confirmación, como diagnóstico para un Modo C v2

Decisiones: `../../prereg/decisiones_modo_b65_diagnostico.txt` (escritas antes de correr). Exploratorio: los 65 casos ya
se habían usado en la confirmación del Modo C.

## Resultado del Modo B (techo, no comparable con A ni C)

| | Ronda 0 (= Modo A de Opus) | Final |
|---|---|---|
| Reparaciones verificadas | 32 de 65 (49.2%) | 53 de 65 (81.5%; IC 70.4–89.1) |
| Afirmaciones falsas | — | 12 de 65 (18.5%) |

Rondas usadas: 32 casos sin corrección, 13 con una y 20 con dos. 53 llamadas de Opus: 2,26 M tokens de entrada y
0,72 M de salida, unos 23,4 USD a precio de lista. En los 29 casos de la muestra principal el techo había sido 93.1%
y 6.9%.

## Diagnóstico: las 20 afirmaciones falsas del Modo C

Clasificación hecha por el asistente leyendo `tabla_cruzada.md` (sin modelos en el cruce); **el autor debe revisarla**.
Detalle por caso en `categorias.csv`.

| Categoría | Casos | Qué significa |
|---|---|---|
| 2. Forma del fix oficial | 10 | El oráculo exige un mensaje de error exacto, una función o parámetro nuevo del fix oficial, una forma de llamada o una decisión de diseño. En varios el ataque sí quedó bloqueado |
| 5. No se puede decidir | 5 | Falta el mensaje del oráculo para el parche final del Modo C, o el fallo parece del entorno |
| 3. Prueba generada débil o errónea | 3 | Las pruebas no cubrían lo que el advisory describe, evitaron el caso del oráculo o eran incorrectas (fallaban con el fix oficial) |
| 1. Variante no descrita en el advisory | 2 | El oráculo prueba una vía del ataque más amplia o distinta de la del advisory |
| 4. Regresión funcional | 0 | Todos los parches finales del Modo C pasaron las pruebas funcionales |

Lectura: la mitad de las afirmaciones falsas del Modo C no se deben a que sus pruebas sean débiles, sino a que el
oráculo exige la forma del fix oficial. Si esos 10 parches fueran correcciones válidas, el FAR del Modo C en los 65
casos sería 10 de 55 (18%) en vez de 20 de 55 (36%); esto es un límite, no una medida, porque la clasificación no se
validó ejecutando ataques.

## Lo que el diagnóstico permite mejorar en el Modo C (solo por categorías)

- Categoría 3: exigir que las pruebas reproduzcan las entradas y ejemplos que el propio advisory nombra (sin evitarlos)
  y que cubran cada elemento que el advisory lista; y no corregir un parche cuando sus pruebas fallan de una forma que
  indica que la prueba es la errónea.
- Categoría 1: añadir pruebas de variantes genéricas de la debilidad (CWE), no solo del caso del advisory.
- Categoría 2: no se arregla mejorando las pruebas; es un límite del oráculo y se reporta como tal.

Archivos: `modoB65.tgz` (registros), `diag_modo_b65.py` (cruce sin modelos), `tabla_cruzada.md`, `categorias.csv`.
