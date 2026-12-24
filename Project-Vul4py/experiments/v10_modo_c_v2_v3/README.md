# v10: Modo C v2 y v3

| Que se probo | Fechas (2026) | Resultado | Detalle |
|---|---|---|---|
| Modo C v2 con Opus 5.5 (mas pruebas y mejores reglas), 65 casos | 4 dic | La FAR no cambia: 36.4 % | [`README_v2.md`](README_v2.md) |
| Modo C v3 con Opus 5.5 (repara el formato del parche y entrega el mejor), los 10 casos de v9 | 12 dic | De 0 a 4 verificados; son los casos con los que se diseno | [`README_v3.md`](README_v3.md) |
| Modo C v3 con Opus 5.5, 65 casos | 14 dic | VRR 64.6 %, FAR 35.1 %; no mejora fuera de esos 10 casos | [`README_v3_65.md`](README_v3_65.md) |
| Modo C v3 con Fable 5.2, 65 casos, y dos reglas de afirmacion mas estrictas | 14 dic | VRR 75.4 %, FAR 22.4 %; con la regla de cobertura 5.9 % | [`README_fable_modoC.md`](README_fable_modoC.md) |
| Modo C v3 con Fable 5.2, muestra principal y los 95 juntos | 14-19 dic | VRR 77.9 %, FAR 20.0 %; la regla de cobertura no se confirma (11.5 %) | [`README_fable_30_95.md`](README_fable_30_95.md) |

"El pipeline" en las versiones siguientes es el Modo C v3. Estos 95 casos ya se habian usado y parte del resultado puede ser memoria
(`../v20_memoria/`).
