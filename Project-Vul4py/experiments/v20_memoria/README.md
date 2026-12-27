# v20: ¿los modelos recuerdan el fix oficial? (95 casos, C0)

Prereg: `prereg/decisiones_memoria.txt` (definiciones escritas antes de medir; 3 casos ya se habian visto). No usa modelos: solo lee
respuestas que ya existian. En C0 el modelo recibe el codigo vulnerable y las lineas donde esta el problema; no recibe el advisory,
el fix ni las pruebas.

**Huella**: nombre de dos o mas palabras que define el fix oficial (funcion, clase, parametro, atributo o constante) y que no existe en
ningun archivo del repositorio vulnerable ni en la biblioteca estandar de Python. 47 de los 95 casos tienen al menos una (116 nombres).

| Modelo | Casos en que escribe una huella exacta | Nombres del fix que escribe | Nombres nuevos de otros modelos que escribe | Casos con la mitad o mas de las lineas del fix iguales |
|---|---|---|---|---|
| Opus 5.5 | 40/47 = 85 % | 60 % | 18 % | 21/75 = 28 % |
| Fable 5.2 | 39/47 = 83 % | 68 % | 19 % | 30/75 = 40 % |
| Opus 5.6 | 31/47 = 66 % | 41 % | 15 % | 11/75 = 15 % |
| Sonnet 5.5 | 23/47 = 49 % | 31 % | 23 % | 7/75 = 9 % |
| GPT-6.2 Sol | 14/47 = 30 % | 17 % | 14 % | 1/75 = 1 % |
| Haiku 5.5 | 3/47 = 6 % | 3 % | 11 % | 0/75 = 0 % |

- Sin los 3 casos ya vistos: Fable 36/44 = 82 %, Opus 5.5 84 %, Opus 5.6 68 %.
- Coincidir con el fix es mucho mas frecuente que coincidir con otro modelo en Opus 5.5 (+42 puntos), Fable (+49) y Opus 5.6 (+25); los tres
  intervalos excluyen el cero. En GPT, Haiku y Sonnet la diferencia no se distingue de cero.
- Ejemplos: en CVE-2024-6866 Fable y Opus 5.5 escriben `caseSensitive`, en camelCase, dentro de un proyecto en snake_case. En CVE-2022-29217
  escriben siete nombres iguales, entre ellos `_SSH_PUBKEY_RC`.
- Lectura a mano de los 39 casos de Fable (`lectura_manual.csv`, hecha por Claude, falta un segundo revisor): 29 no se explican bien por
  casualidad y 10 podrian ser el nombre natural. En esos 29, Haiku no acierta ninguno.

## Que no es

- No es una fuga del prompt: 0 huellas en los mensajes que escribimos nosotros (Fable y Opus 5.6, `comprobaciones.md`).
- No es que el modelo leyera el fix en el disco: `claude -p --tools ""` en una carpeta vacia, y la entrada es un costo fijo igual para todos los
  casos mas el largo del prompt. Haiku corrio por la misma via y casi no reproduce nada.
- El fix usado aqui es el del arnes: coincide en los 80 casos que se pueden comparar.

## Que cambia en los resultados

- **El juez exige un nombre que no se le dio al modelo en 20 casos** (19 tras leerlos: en CVE-2025-5120 el nombre solo esta en comentarios). Todos
  los verificados ahi, de cualquier modelo, escribieron el nombre exacto. Fable verifica 12: son 12 de sus 73 reparaciones (16 %).
- Sin esos 20 casos: Modo C de Fable VRR 83 %, FAR 11/67 = 16 %; Opus 5.6 VRR 73 %, FAR 17/67 = 25 %.
- Entre los casos sin huella reproducida, el Modo C de Fable da VRR 79 % y FAR 18 %, casi igual que en todos (78 % y 20 %). Eso no demuestra que
  la memoria no influya: ahi estan los casos cuyo fix no trae nombres nuevos, donde esta medida no la puede ver.
- Las comparaciones pareadas con el mismo modelo (pipeline contra C0 o contra el agente) valen para estos casos, con un detalle: el pipeline usa ademas
  las pruebas de ataque de Opus 5.5, que podrian traer su propia memoria. Se reviso abajo.
- Lo que no se puede generalizar es el VRR y la FAR absolutos en estos 95 casos, ni la ventaja de un modelo sobre otro.

## ¿Que datos toca? (`alcance.py`, `alcance.md`, analisis posterior)

Senal fuerte: una huella estricta o 3 o mas lineas nuevas del fix copiadas tal cual.

| Sistema | Casos con senal fuerte | FAR en esos casos | FAR en los demas |
|---|---|---|---|
| Fable 5.2, pipeline | 54/95 = 57 % | 10/50 = 20 % | 7/35 = 20 % |
| Opus 5.5 solo (formato reparado) | 48/92 = 52 % | 22/48 = 46 % | 14/44 = 32 % |
| Opus 5.6, pipeline | 38/95 = 40 % | 15/36 = 42 % | 12/50 = 24 % |
| Sonnet 5.5 solo (formato reparado) | 28/94 = 30 % | 14/26 = 54 % | 31/59 = 53 % |
| GPT-6.2 Sol solo | 16/94 = 17 % | 11/16 = 69 % | 43/75 = 57 % |
| Haiku 5.5 solo (formato reparado) | 3/95 = 3 % | 2/3 | 45/59 = 76 % |

- La FAR no es menor donde hay memoria. Pero los grupos no son comparables: los casos con senal tienen fixes mucho mas largos (en Fable, mediana de
  30 lineas contra 5), porque hacen falta nombres o lineas nuevas para detectarla. Que Fable tenga la misma FAR en casos mas grandes puede ser porque
  repara mejor o porque recuerda: con estos datos no se puede separar.
- Las pruebas de ataque de Opus 5.5 no copian las pruebas oficiales: alguna cadena o linea identica en 4 de 57 casos, y ninguna con 3 o mas. DeepSeek, 2 de 50;
  Sonnet, 2 de 30. El medidor puede verlo: hay material oficial en 56 de los 57 casos, y en esos mismos casos encuentra lineas identicas en los
  parches de Fable (46) y de Opus 5.5 (39).
- Pipeline contra agente sin los casos con senal (`sin_memoria.py`, 23 de los 65): FAR 2/21 = 10 % contra 4/23 = 17 %; con senal (42): 11/37 = 30 %
  contra 17/42 = 40 %. Misma direccion en los dos grupos, sin diferencia significativa en ninguno.
- Fable contra Opus 5.6 (`modelos.py`, `modelos.md`): en los 95 gana Fable, 74 contra 64 (p = 0.021), pero 12 de los 13 casos que solo repara el tienen senal de
  memoria. En los 41 sin senal quedan 31 y 32. Los casos con senal tienen fixes mas largos, asi que no se separa memoria de habilidad.
- Nada de esto prueba que los 95 esten limpios: recordar la idea y escribirla con otras palabras no deja huella.

## Relacion con el primer paper

El primer paper ya decia que 41 de los 95 informes del analista (Opus 5.5) copiaban lineas o mensajes del fix, y que 12 casos exigian nombres del fix.
Aqui la definicion es otra (nombres que no existen en ninguna parte del repositorio), se mide en los parches de seis modelos y hay control de
coincidencia natural.

## Lo que falta: el control decisivo

En los casos nuevos (fixes desde el 2026-07-01) no puede haber memoria del fix en Fable. `huellas_nuevos.py`, escrito antes de correrlos, repite la
medida ahi. Si la tasa cae mucho, la coincidencia en los 95 es memoria. Si se mantiene, es que esos nombres son mas naturales de lo que parecen.

## Reproducir

`huellas_extraer.py` (necesita git y GitHub; ~20 min) genera un JSON por caso, juntos en `huellas95.json`; `huellas_medir.py` escribe
`resultados_memoria.md` y `coincidencias.csv`; `comprobaciones.py` necesita `V52` = carpeta `runs/v52` de `v6_newer_models_modeA/registros_v52_modoA.tgz`.
19 casos se extrajeron dos veces y salieron identicos. `alcance.py` necesita ademas `POCS` (los .tgz de v7) y usa `fix_oficial_15/`, los 15 diffs oficiales
que no estaban en v12_far2, bajados de GitHub.

## Control con casos posteriores al corte (2026-12-22, `resultados_nuevos.md`)

`huellas_nuevos.py`, escrito antes de correr los modelos, sobre los 24 casos nuevos (fixes desde el 2026-07-03; Fable 5.2 tiene corte en junio de 2026):

- Casos en que Fable escribe una huella exacta: 39/47 = 83 % en los viejos y 3/16 = 19 % en los nuevos (Fisher exacto, p = 6.7e-6).
- Nombres del fix que escribe: 68 % y 18 %. Ese 18 % es casi igual al 19 % con que coincide por casualidad con otros modelos.
- Casos con frases copiadas: 78 % y 32 % (p = 0.0001).
- El juez exige un nombre que no se le dio al modelo en 5 de los 24 (CVE-2026-119283, 140095, 141546, 64855 y 85725). C0 no verifica ninguno; en los viejos verificaba 12 de 20.
- Lo que no separa: en los demas casos C0 tambien baja, de 61/75 a 6/19. Puede ser la memoria que esta medida no ve o que las pruebas de los casos nuevos sean mas estrictas.

## Tres modelos más en los casos nuevos (2026-12-27, v25)

La misma medida en los parches de Opus 5.5, Sonnet 5.5 y Haiku 5.5 sobre los 24 casos nuevos. Los registros de los cinco sistemas (con Fable y el agente) están en
`huellas_nuevos24.json`.

| Modelo | Casos viejos en que escribe una huella | Casos nuevos |
|---|---|---|
| Opus 5.5 | 40/47 = 85 % | 4/16 = 25 % |
| Fable 5.2 | 39/47 = 83 % | 3/16 = 19 % |
| Sonnet 5.5 | 23/47 = 49 % | 2/16 = 12 % |
| Haiku 5.5 | 3/47 = 6 % | 0/16 |

Una coincidencia suelta no prueba memoria: en CVE-2026-107728 Opus 5.5 escribió `PermissionReturnedAwaitableInSyncContextError`, el mismo nombre de 45 letras que el arreglo oficial, hecho el
31 de agosto de 2026, dos meses después del corte.
