# Afirmaciones falsas en los casos nuevos: lectura caso por caso

Tabla completa: `falsas_nuevos.csv` (42 filas: pipeline 14, agente 12, C0 con formato reparado 16). Mismo criterio que v15, previsto en
`prereg/decisiones_casos_nuevos.txt`. La hizo Claude leyendo el advisory, el fix oficial, el parche y las pruebas que fallan, **despues de ver los
resultados. Falta un segundo revisor.** No cambia ninguna cifra de `resultados_nuevos.md`.

- **forma**: el parche corta el ataque descrito, pero la prueba oficial pide un nombre, un mensaje, un limite o una decision del fix oficial.
- **incompleto**: el ataque, o una variante, sigue funcionando.

| Sistema | Afirmaciones | Falsas segun el juez oficial | De forma (certeza alta / media) | Incompletas (certeza alta / baja) |
|---|---|---|---|---|
| Pipeline | 21 | 14 | 13 (8 / 5) | 1 (0 / 1) |
| Agente | 24 | 12 | 12 (9 / 3) | 0 |
| C0 con formato reparado | 22 | 16 | 13 (7 / 6) | 3 (2 / 1) |

En los 95 casos viejos la misma lectura dio 11 de forma, 5 incompletas y 1 que no se puede decidir, de 17 (v15). Corregido el 26 de diciembre: 13 de forma, 2 que
cierran menos que el oficial, 1 incompleta y 1 que no se puede decidir (`../v15_revision_falsas/correccion.md`). Las lecturas de esta tabla si se contrastaron con
lo ejecutado en la v21: coinciden 40 de 42.

Ejemplos:

- CVE-2026-85725 (LightRAG): mismo diseno que el fix oficial. La prueba usa la constante `_DUMMY_VERIFY_SPEC` y el parche la llamo `DUMMY_PASSWORD_HASH`.
- CVE-2026-64855 (soapbar): exige un certificado de confianza, como el fix. La prueba usa el parametro `trusted_certs` y el parche lo llamo `trusted_certificates`.
- CVE-2026-76825 (RestrictedPython), agente: bloquea lo mismo que el fix y con el mismo tipo de error. Solo cambia el texto del mensaje.
- CVE-2026-123369 (compose-lint), agente: genera un token aleatorio de 64 digitos. La prueba pide exactamente 48.

## Que hizo el pipeline con la evidencia

En 5 casos las pruebas de ataque generadas fallaron contra el primer parche. En 3 la alarma era buena y en 2 la prueba era demasiado estricta: el fix
oficial tampoco la pasa (`validation.json` de cada caso; el pipeline no usa ese dato).

| Caso | La prueba pasa con el fix oficial | Que paso | Juez oficial |
|---|---|---|---|
| CVE-2026-75515 | si | el ataque seguia; corregido en la ronda 1 | verificado |
| CVE-2026-132277 | si | el ataque seguia; corregido en la ronda 2 | verificado |
| CVE-2026-123369 | si | el ataque seguia; corregido en la ronda 1 | no verificado (forma) |
| CVE-2026-132275 | no: pide menos de 3 s | el primer parche ya acotaba el ataque; la correccion bajo el limite | no verificado (forma) |
| CVE-2026-97688 | no | la correccion agoto el tiempo las 3 veces: caso incompleto | el primer parche ya estaba verificado |

En 2 casos el pipeline se quedo sin evidencia y no afirmo, y el juez tampoco verifica esos parches. En CVE-2026-119286 la prueba generada no se
pudo importar. En CVE-2026-113718 las 3 pruebas eran validas (fallan en el codigo vulnerable y pasan con el fix oficial), pero `modo_c_pocs.py` las marco
como rotas porque el mensaje de la asercion contiene la palabra AttributeError. Es un fallo nuestro; el resultado cuenta como esta.

Tiempos de CVE-2026-132275 con el ataque del advisory, 5 y 6 niveles de 10 copias (medidos aparte, fuera del prereg, en otra maquina): sin parche 41 s y mas
de 150 s; fix oficial 1.7 y 1.7 s; C0 5.3 y 5.5 s; pipeline 0.3 y 0.3 s; agente 1.6 y 1.7 s.

## Limites

- Si las de forma fueran reparaciones validas, la FAR del pipeline seria 1 de 21 (4.8 %), la del agente 0 de 24 y la de C0 3 de 22 (13.6 %).
  **Es un limite, no una medida.** Para medirlo hacen falta pruebas de ataque independientes, escritas sin ver estos parches y ejecutadas contra todos.
- Las pruebas de ataque que uso el pipeline no sirven para eso: el pipeline corrige hasta pasarlas.
- Quien leyo es un modelo de la misma familia que el reparador y ya conocia los resultados.
