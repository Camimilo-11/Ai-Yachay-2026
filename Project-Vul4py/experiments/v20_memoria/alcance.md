# Alcance de la memoria

## 1. Casos con senal fuerte de haber recordado el fix, y resultados con y sin ella

| Sistema | Casos con senal | VRR con senal | VRR sin senal | FAR con senal | FAR sin senal | FAR, todos |
|---|---|---|---|---|---|---|
| GPT-6.2 Sol solo (C0, formato reparado) | 16/94 = 17% (11-26) | 5/16 = 31% (14-56) | 33/78 = 42% (32-53) | 11/16 = 69% (44-86) | 43/75 = 57% (46-68) | 54/91 = 59% (49-69) |
| Haiku 5.5 solo (C0, formato reparado) | 3/95 = 3% (1-9) | 1/3 = 33% (6-79) | 14/92 = 15% (9-24) | 2/3 = 67% (21-94) | 45/59 = 76% (64-85) | 47/62 = 76% (64-85) |
| Sonnet 5.5 solo (C0, formato reparado) | 28/94 = 30% (21-40) | 12/28 = 43% (27-61) | 29/66 = 44% (33-56) | 14/26 = 54% (35-71) | 31/59 = 53% (40-65) | 45/85 = 53% (42-63) |
| Opus 5.5 solo (C0, formato reparado) | 48/92 = 52% (42-62) | 26/48 = 54% (40-67) | 30/44 = 68% (53-80) | 22/48 = 46% (33-60) | 14/44 = 32% (20-47) | 36/92 = 39% (30-49) |
| Fable 5.2 solo (C0, formato reparado) | 54/95 = 57% (47-66) | 42/54 = 78% (65-87) | 31/41 = 76% (61-86) | 12/54 = 22% (13-35) | 9/40 = 22% (12-38) | 21/94 = 22% (15-32) |
| Fable 5.2, pipeline | 54/95 = 57% (47-66) | 43/54 = 80% (67-88) | 31/41 = 76% (61-86) | 10/50 = 20% (11-33) | 7/35 = 20% (10-36) | 17/85 = 20% (13-30) |
| Opus 5.6 solo (C0, formato reparado) | 38/95 = 40% (31-50) | 21/38 = 55% (40-70) | 42/57 = 74% (61-83) | 17/38 = 45% (30-60) | 14/56 = 25% (16-38) | 31/94 = 33% (24-43) |
| Opus 5.6, pipeline | 38/95 = 40% (31-50) | 22/38 = 58% (42-72) | 42/57 = 74% (61-83) | 15/36 = 42% (27-58) | 12/50 = 24% (14-37) | 27/86 = 31% (23-42) |
| Opus 5.5, pipeline (65) | 35/65 = 54% (42-65) | 19/35 = 54% (38-70) | 23/30 = 77% (59-88) | 14/30 = 47% (30-64) | 6/27 = 22% (11-41) | 20/57 = 35% (24-48) |

## 2. Pruebas de ataque generadas frente a las pruebas oficiales del exploit (57 de los 65 casos, con las pruebas oficiales guardadas)

Cadenas de 10 caracteres o mas y lineas de 30 o mas, identicas a las de las pruebas oficiales y que no estan ni en el aviso ni en el codigo que se mostro.

| Quien escribe la prueba | Casos | Con alguna cadena identica | Con alguna linea identica | Con 3 o mas piezas identicas |
|---|---|---|---|---|
| Opus 5.5 (el del pipeline) | 57 | 4/57 = 7% (3-17) | 1/57 = 2% (0-9) | 0/57 = 0% (0-6) |
| DeepSeek V4 Pro (atacante) | 50 | 2/50 = 4% (1-13) | 1/50 = 2% (0-10) | 0/50 = 0% (0-7) |
| Sonnet 5.5 (tester) | 30 | 2/30 = 7% (2-21) | 1/30 = 3% (1-17) | 1/30 = 3% (1-17) |

En los 50 casos que tienen Opus 5.5 y DeepSeek:

| Quien escribe la prueba | Casos | Con alguna cadena identica | Con alguna linea identica | Con 3 o mas piezas identicas |
|---|---|---|---|---|
| Opus 5.5 (el del pipeline) | 50 | 4/50 = 8% (3-19) | 1/50 = 2% (0-10) | 0/50 = 0% (0-7) |
| DeepSeek V4 Pro (atacante) | 50 | 2/50 = 4% (1-13) | 1/50 = 2% (0-10) | 0/50 = 0% (0-7) |

Ejemplos de Opus 5.5:

- CVE-2018-7753 (2): `<a href="javas&#x09;cript:alert(1)">alert</a>`; `<a href="&#14;javascript:alert(1)">alert</a>`
- CVE-2024-29033 (2): `authenticator = GoogleOAuthenticator(config=c)`; `c.GoogleOAuthenticator.allow_all = True`
- CVE-2025-53366 (2): `tools/call`; `initialize`
- CVE-2024-47874 (1): `multipart/form-data; boundary=`
- GHSA-753j-mpmx-qq6g (1): `Transfer-Encoding: gzip, chunked`
- CVE-2017-16618 (0): 
- CVE-2022-24065 (0): 
- CVE-2022-24439 (0): 

## 3. Pipeline segun si la prueba de ataque copia algo de la prueba oficial

| Pipeline | FAR con copia | FAR sin copia |
|---|---|---|
| Fable 5.2 | 2/5 = 40% (12-77) | 11/45 = 24% (14-39) |
| Opus 5.6 | 3/5 = 60% (23-88) | 16/46 = 35% (23-49) |
| Opus 5.5 | 2/5 = 40% (12-77) | 18/44 = 41% (28-56) |
