# v15: revision de las 17 afirmaciones falsas del Modo C v3 con Fable (65 + 30)

> **Corregido el 26 de diciembre de 2026.** Al contrastarla con el juez independiente de la v23, 6 de las 17 etiquetas de abajo estaban mal: solo 1 reparacion esta
> incompleta, no 5. El detalle esta en [`correccion.md`](correccion.md) y la tabla corregida en `clasificacion_corregida.csv`. Lo de abajo queda como se escribio.

Material: extraer.py -> material_revision.md (pruebas oficiales del exploit que fallan, su mensaje y el parche entregado).
Clasificacion en clasificacion.csv, hecha por el asistente leyendo ese material, sin ejecutar ataques. **El autor debe revisarla.**

| Categoria | Casos | Certeza alta / media / baja |
|---|---|---|
| Incompleto: el ataque o una variante sigue funcionando | 5 (4340, 47164, 53865, 54413, 32977) | 3 / 2 / 0 |
| Forma o diseno del fix oficial: API, mensaje, limite o decision distinta | 11 | 3 / 5 / 3 |
| No se puede decidir | 1 (GHSA-vhmj) | |

Lectura: unas dos terceras partes de las afirmaciones falsas de Fable no son ataques que sigan funcionando, sino diferencias con
la forma del fix oficial. Si las 11 de forma fueran reparaciones validas, la FAR del Modo C con Fable en los 95 seria
6 de 85 (7.1 %) en vez de 17 de 85 (20.0 %). Es un limite, no una medida: 3 de las 11 tienen certeza baja y la
clasificacion no se valido ejecutando ataques. FAR2 (relajar pruebas por reglas fijas) solo movio 1-3 puntos porque
muchas de estas diferencias (API nueva, decision de diseno, limite) no son relajables.

Relacion con lo anterior: la regla de cobertura no detecta ninguna de las 4 falsas de la muestra de 30 (todas con
cobertura 1.0). El atacante DeepSeek (solo en los 65) rompe 2 de las 5 incompletas (47164, 53865), no rompe 4340, 54413 ni 32977,
y rompe 2 de las 8 de forma (24439, 2888) y el caso dudoso (GHSA-vhmj).
