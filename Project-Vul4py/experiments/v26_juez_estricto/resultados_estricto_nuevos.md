# Que tan estricto es el juez independiente: los 24 casos nuevos

Al arreglo oficial de cada caso se le quita una pieza. Se cuenta quien lo nota.

## Los arreglos incompletos

- 54 arreglos incompletos en 22 de 24 casos. Piezas que no se podian quitar: {'no se puede leer': 0, 'no cambia el codigo': 18, 'deja un nombre sin definir': 46, 'es todo el arreglo': 2}
- Casos en que no se pudieron armar: ninguno. Piezas elegidas que no quedaron como debian al aplicarlas: 0
- No cuentan: 0 de casos cuyo arreglo oficial completo no pasa hoy sus pruebas, 0 sin medir y 5 que rompen el uso normal
- **Base: 49 en 22 casos**

## Quien lo nota

| | El juez encuentra un ataque | No lo encuentra |
|---|---|---|
| Las pruebas oficiales lo rechazan | 18 | 11 |
| Las pruebas oficiales lo aceptan | 2 | 18 |

- De los que rechazan las pruebas oficiales, el juez nota 18/29 = 62.1 % (44.0-77.3); remuestreando casos, 41.7-84.0
- De los que nota el juez, las pruebas oficiales rechazan 18/20 = 90.0 % (69.9-97.2)

## Lectura a mano de los que solo nota el oficial

- Leidos 11 de 11: 1 incompleto, 2 cierra menos, 1 forma, 7 otro cambio
- Sensibilidad para lo que el aviso nombra: **95 %** (81-99)
- Contando tambien lo que el arreglo cierra y el aviso no nombra: **86 %** (74-94)
- La falla que queda en el paper, corregida por esa sensibilidad: GPT-6.2 Sol principal 2/28 = 7.1 % pasaria a 7.5 %; GPT-6.2 Sol no usados 11/60 = 18.3 % pasaria a 19.4 %; Modo C no usados 3/55 = 5.5 % pasaria a 5.8 %
