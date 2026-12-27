# Que tan estricto es el juez independiente: los 94 casos de Vul4Py

Al arreglo oficial de cada caso se le quita una pieza. Se cuenta quien lo nota.

## Los arreglos incompletos

- 228 arreglos incompletos en 75 de 94 casos. Piezas que no se podian quitar: {'no se puede leer': 20, 'no cambia el codigo': 76, 'deja un nombre sin definir': 159, 'es todo el arreglo': 13}
- Casos en que no se pudieron armar: ninguno. Piezas elegidas que no quedaron como debian al aplicarlas: 0
- No cuentan: 0 de casos cuyo arreglo oficial completo no pasa hoy sus pruebas, 0 sin medir y 61 que rompen el uso normal
- **Base: 167 en 68 casos**

## Quien lo nota

| | El juez encuentra un ataque | No lo encuentra |
|---|---|---|
| Las pruebas oficiales lo rechazan | 34 | 41 |
| Las pruebas oficiales lo aceptan | 15 | 77 |

- De los que rechazan las pruebas oficiales, el juez nota 34/75 = 45.3 % (34.6-56.6); remuestreando casos, 33.3-58.7
  - donde las pruebas oficiales aceptan su propio arreglo con otra forma: 21/48 = 43.8 % (30.7-57.7); donde lo rechazan: 13/27 = 48.1 % (30.7-66.0)
- De los que nota el juez, las pruebas oficiales rechazan 34/49 = 69.4 % (55.5-80.5)

## Lectura a mano de los que solo nota el oficial

- Leidos 30 de 41: 1 incompleto, 12 cierra menos, 10 forma, 7 otro cambio
- Sensibilidad para lo que el aviso nombra: **96 %** (83-99)
- Contando tambien lo que el arreglo cierra y el aviso no nombra: **66 %** (58-75)
- La falla que queda en el paper, corregida por esa sensibilidad: GPT-6.2 Sol principal 2/28 = 7.1 % pasaria a 7.4 %; GPT-6.2 Sol no usados 11/60 = 18.3 % pasaria a 19.1 %; Modo C no usados 3/55 = 5.5 % pasaria a 5.7 %
