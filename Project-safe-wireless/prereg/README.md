# Decisiones de cada versión

Un archivo por versión de [`../experiments/`](../experiments/README.md). Cada uno dice qué se fijó y **cuándo**: antes de correr (con la huella SHA-256 del protocolo original) o después.

Estos archivos se escribieron el 26 de diciembre de 2026, reuniendo lo que ya estaba escrito en las carpetas de trabajo. Escribirlos no convierte en preregistrado nada que no lo fue: el campo `estado` lo dice en cada caso.

| Versión | Estado de las reglas | Protocolo original |
|---|---|---|
| v0 | Diseño escrito antes (propuesta V1); una sola semilla | Sin huella |
| v1 | Ajustes del modelo fijados antes; las líneas base se añadieron después de ver el bosque | Sin huella |
| v2 | **Fijado antes** de la comparación | `PROTOCOLO.json`, sha256 `74cdbc44…` |
| v3 | **Fijado antes** del ajuste; retrospectivo (trayectorias ya vistas) | `T05_PROTOCOLO_TRANSFERENCIA_CONGELADO.md` |
| v4 | **Fijado antes** de ejecutar, con la lectura de cada resultado posible | `PROTOCOLO.md`, sha256 `1b01eb7b…` |
| v5 | Exploratorio | Sin protocolo |
| v6 | **Predicción registrada antes** de capturar; dos análisis añadidos después | Declaración, sha256 `7b4e9519…`, y dos adendas |
| v7 | **Fijado antes** de calcular ventanas; ablación en adenda posterior | `PROTOCOLO_PRESENCIA_v1.md`, sha256 `80c28d8f…`; adenda `53e19199…` |
| v8 | Mediciones deterministas; sin hipótesis previa | Sin huella |
| v9 | Diseño fijado y auditado; **no se corrió** | `DISENO_REPLICAS_v2.md` |

## Regla desde ahora (igual que en Project-Vul4py)

1. Antes de correr una versión nueva se escribe `decisiones_vN.txt` con la pregunta, los datos, las particiones, la medida principal, la regla para afirmar y lo que ya se había visto.
2. Camilo hace commit de ese archivo **antes** de lanzar. El commit es la marca de tiempo.
3. Un cambio posterior entra solo como adenda con fecha, sin editar lo anterior.
4. Lo que se diseña después de ver resultados se marca como exploratorio.
5. `parameter_body = null` mientras no haya un parámetro corporal validado.
