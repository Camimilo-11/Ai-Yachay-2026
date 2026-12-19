# Modo C v3 con Fable 5.2: muestra principal (30) y los 95 juntos (prereg/decisiones_modo_c_fable.txt, adenda 1)

Corrida cfable3_30: empezo el 14-12 y se detuvo por el limite semanal de Fable (20 de 30); se relanzo el 19-12 21:07 UTC
y termino 22:50 UTC (exit 0). Datos: modoC3_fable30.tgz (sha256 076c68b7...) en cf_30/. Analisis: analisis_fable_30_95.py -> resultados_fable_30_95.md.

| | VRR | Afirmaciones | Falsas | FAR (Wilson 95 %) | Rendimiento seguro |
|---|---|---|---|---|---|
| Opus, Modo C original, 30 (referencia de la adenda) | - | - | - | 26.9 % (29 completos) | - |
| Fable, Modo C v3, 30 | 25/30 = 83.3 % | 27 | 4 | 14.8 % (5.9-32.5) | 76.7 % |
| Fable, + cobertura 1.0, 30 | | 18 | 4 | 22.2 % (9.0-45.2) | 46.7 % |
| Fable, Modo C v3, 95 | 74/95 = 77.9 % | 85 | 17 | 20.0 % (12.9-29.7) | 71.6 % |
| Fable, + cobertura 1.0, 95 | | 52 | 6 | 11.5 % (5.4-23.0) | 48.4 % |
| Fable, + cobertura >= 0.75, 95 | | 68 | 11 | 16.2 % (9.3-26.7) | 60.0 % |

- La regla de cobertura NO se confirma en la muestra principal: las 4 afirmaciones falsas tienen cobertura 1.0
  (CVE-2023-47163, CVE-2024-9701, CVE-2025-54886, CVE-2025-62708), asi que la regla quita 9 correctas y ninguna falsa.
  La precision de 94.1 % de los 65 era optimista; en los 95 es 88.5 % (FAR 11.5 %), por debajo de la hipotesis de >= 90 %.
- 9701 y 54886 estan entre los casos que dependen del diseno del fix (prereg/fable_excluidos8.tsv); 47163 es el caso relajado en FAR2.
- CVE-2025-53365: la ronda 0 esta verificada por el oraculo pero no paso los tests generados; la correccion (ronda 1) dio 6 timeouts
  de 900 s seguidos y quedo incompleta. Se entrega la ronda 0 sin afirmacion (cuenta como verificado, no afirmado).
- Llamadas efectivas a Fable en el relanzamiento: 2 (40,641 tokens de entrada, 18,023 de salida, 1.37 USD equivalentes); los timeouts no estan en ese conteo.
