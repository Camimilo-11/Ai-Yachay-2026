# Modo C v3 de Opus en los 65 casos de confirmacion (prereg/decisiones_modo_c_v3_65.txt)

Corrida: 13-14 de diciembre de 2026, termino 02:57 UTC. Datos en `modoC3_65.tgz` (`c3_65/`). 20 llamadas a Opus 5.5,
0.59 M tokens de entrada y 0.25 M de salida, 9.72 USD al precio de API (por el plan).

| Medida | Modo C original | Modo C v3 | Pareado (McNemar exacto) |
|---|---|---|---|
| Verificados, 65 casos | 37/65 = 56.9 % | 42/65 = 64.6 % (52.5-75.1) | solo v3 6, solo original 1, p = 0.125 |
| Afirmaciones / falsas | 55 / 20 | 57 / 20 | |
| FAR, 65 casos | 36.4 % | 35.1 % (24.0-48.1) | |
| Rendimiento seguro | 35/65 | 37/65 | |
| Verificados, sin los 10 del piloto (55) | 37/55 = 67.3 % | 36/55 = 65.5 % | solo v3 0, solo original 1, p = 1 |
| FAR, sin los 10 del piloto | 14/49 = 28.6 % | 16/50 = 32.0 % | |

Lectura:
- Toda la ganancia esta en los 10 casos con los que se diseno el v3 (CVE-2023-32309, CVE-2024-28102, CVE-2024-4340,
  CVE-2025-27516, CVE-2025-57804, CVE-2025-58367). Fuera de ellos el v3 no mejora: verifica 36 frente a 37.
- La diferencia en los 65 casos no es significativa (p = 0.125).
- El v3 introduce 2 afirmaciones falsas nuevas fuera del piloto: CVE-2025-59420 (el parche del Modo A, que antes no
  aplicaba, ahora aplica con el formato reparado, pasa los tests generados y se afirma, pero el oraculo lo rechaza;
  el original lo habia corregido en la ronda 1 y verificado) y CVE-2024-47164 (una correccion que pasa los tests
  generados y no el oraculo). Quita 2 del piloto (CVE-2024-28102 ahora verificado, CVE-2024-4340 ahora sin afirmar).
- Resultado frente a lo escrito antes: la VRR quedo en el rango esperado (60-66 %) y la FAR casi no cambio, pero la
  mejora no se sostiene fuera de los casos de diseno. El formato ayuda a reparar; no ayuda a afirmar mejor, y puede
  hacer que un parche incorrecto llegue a pasar tests generados debiles.

Entregas: 41 casos con el parche del Modo A tal como estaba, 10 con el parche del Modo A normalizado, 14 con una
correccion. Casos sin evidencia (sin tests generados que reproduzcan): CVE-2017-16618, CVE-2025-58180, CVE-2025-58367,
GHSA-w235-7p84-xx57.
