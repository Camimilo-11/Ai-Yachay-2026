# Fable 5.2 contra Opus 5.6 (Modo C v3), segun la senal de memoria

| Casos | n | Verifica Fable | Verifica Opus 5.6 | Solo Fable | Solo Opus 5.6 | p (McNemar) | Falsas de Fable | Falsas de Opus 5.6 |
|---|---|---|---|---|---|---|---|---|
| Todos | 95 | 74 | 64 | 13 | 3 | 0.021 | 17/85 | 27/86 |
| Sin senal en Fable | 41 | 31 | 32 | 1 | 2 | 1.000 | 7/35 | 6/35 |
| Sin senal en ninguno de los dos | 39 | 31 | 31 | 1 | 1 | 1.000 | 5/33 | 5/33 |
| Con senal en alguno | 56 | 43 | 33 | 12 | 2 | 0.013 | 12/52 | 22/53 |
| Sin los casos en que el juez exige un nombre que no se mostro | 75 | 62 | 55 | 9 | 2 | 0.065 | 11/67 | 17/67 |
| Casos cuyo fix no inventa nombres | 48 | 43 | 40 | 4 | 1 | 0.375 | 4/44 | 7/44 |

- De los 13 casos que solo verifica Fable, 12 tienen senal en Fable y 8 tambien en Opus 5.6. Sin senal: GHSA-3vg9-h568-4w9m
- Lineas nuevas del fix oficial (mediana): 32 en los casos con senal en Fable y 5 en los demas
- Los filtros por senal dependen de la respuesta del modelo; los dos ultimos, solo del caso.
