# Que tan estrictas son las pruebas en los casos nuevos

## Las pruebas oficiales contra su propio arreglo con otra forma

Es el mismo arreglo oficial, con otros nombres y otros mensajes; lo que hace no cambia.

| Que cambia | Lo rechazan | Casos |
|---|---|---|
| solo los nombres | 2/10 = 20.0 % (5.7-51.0) | CVE-2026-141557, CVE-2026-69148 |
| solo los mensajes | 1/10 = 10.0 % (1.8-40.4) | CVE-2026-107377 |
| los dos | 3/10 = 30.0 % (10.8-60.3) | CVE-2026-107377, CVE-2026-141557, CVE-2026-69148 |

En 3 de 10 el arreglo oficial no trae nombres ni mensajes propios que cambiar: CVE-2026-111063, CVE-2026-142652, GHSA-23mf-xhv8-69c2.

## Arreglos incompletos. Que tan estricto es el juez independiente: los 10 casos nuevos de la v28

Al arreglo oficial de cada caso se le quita una pieza. Se cuenta quien lo nota.

### Los arreglos incompletos

- 21 arreglos incompletos en 7 de 10 casos. Piezas que no se podian quitar: {'no se puede leer': 0, 'no cambia el codigo': 10, 'deja un nombre sin definir': 12, 'es todo el arreglo': 3}
- Casos en que no se pudieron armar: ninguno. Piezas elegidas que no quedaron como debian al aplicarlas: 0
- No cuentan: 0 de casos cuyo arreglo oficial completo no pasa hoy sus pruebas, 0 sin medir y 5 que rompen el uso normal
- **Base: 16 en 7 casos**

### Quien lo nota

| | El juez encuentra un ataque | No lo encuentra |
|---|---|---|
| Las pruebas oficiales lo rechazan | 8 | 4 |
| Las pruebas oficiales lo aceptan | 0 | 4 |

- De los que rechazan las pruebas oficiales, el juez nota 8/12 = 66.7 % (39.1-86.2); remuestreando casos, 40.0-90.0
- De los que nota el juez, las pruebas oficiales rechazan 8/8 = 100.0 % (67.6-100.0)

### Lectura a mano de los que solo nota el oficial

- Leidos 4 de 4: 1 incompleto, 1 cierra menos, 1 forma, 1 otro cambio
- Sensibilidad para lo que el aviso nombra: **89 %** (74-98)
- Contando tambien lo que el arreglo cierra y el aviso no nombra: **80 %** (70-93)
- La falla que queda en el paper, corregida por esa sensibilidad: GPT-6.2 Sol principal 2/28 = 7.1 % pasaria a 8.0 %; GPT-6.2 Sol no usados 11/60 = 18.3 % pasaria a 20.6 %; Modo C no usados 3/55 = 5.5 % pasaria a 6.1 %
