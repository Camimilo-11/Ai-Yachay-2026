# Revision de las pruebas del juez de la v23, antes de medir

La escribe `revisar_pruebas.py`. Ninguna prueba se edita ni se quita a mano: la lectura busca errores del programa.

- **Congelado correcto.** 94 casos, congelados el 2026-12-26T21:30:50+00:00. sha256 de `congelado.json`: `c27fd1a941112f9b8a54f3a42dc3bb6670ab1e2b5a22f9508f9c62941d711193`
- **Casos medibles: 94 de 94.** Pruebas validas: 554 de ataque y 188 de uso normal, de 752 escritas en el intento elegido. Peticiones al modelo: 99.
- Pruebas que no valen: 7 no reproduce el ataque, 1 dejo de valer al repetirla, 1 da error en el codigo vulnerable, 1 la rechaza el arreglo oficial.

## Que hay que leer (26 casos)

En este orden. Son pistas para leer, no veredictos. Para ver un caso entero: `python revisar_pruebas.py --ver CASO`.

- **CVE-2017-16615**: respondio tambien otro modelo: claude-opus-5-6;claude-opus-4-8
- **CVE-2017-16618**: respondio tambien otro modelo: claude-opus-5-6;claude-opus-4-8
- **CVE-2019-10800**: aviso: casi no trae texto
- **CVE-2022-24065**: puede leer el codigo fuente
- **CVE-2023-26145**: respondio tambien otro modelo: claude-opus-5-6;claude-opus-4-8
- **CVE-2023-29483**: aviso: es de eventlet/eventlet y el caso de rthalley/dnspython (decidido en la adenda 1: el aviso nombra a dnspython entre los paquetes afectados)
- **CVE-2023-36830**: puede leer el codigo fuente
- **CVE-2023-37271**: respondio tambien otro modelo: claude-opus-5-6;claude-opus-4-8
- **CVE-2023-46446**: respondio tambien otro modelo: claude-opus-5-6;claude-opus-4-8
- **CVE-2023-47163**: aviso: casi no trae texto
- **CVE-2024-27454**: aviso: casi no trae texto
- **CVE-2024-32977**: puede leer el codigo fuente; lanza otro programa: subprocess.Popen; mide el tiempo por su cuenta
- **CVE-2024-56201**: respondio tambien otro modelo: claude-opus-5-6;claude-opus-4-8
- **CVE-2025-24359**: respondio tambien otro modelo: claude-opus-5-6;claude-opus-4-8
- **CVE-2025-5120**: respondio tambien otro modelo: claude-opus-5-6;claude-opus-4-8
- **CVE-2025-54413**: respondio tambien otro modelo: claude-opus-5-6;claude-opus-4-8
- **CVE-2025-58180**: puede leer el codigo fuente
- **CVE-2025-62708**: respondio tambien otro modelo: claude-opus-5-6;claude-opus-4-8
- **GHSA-3vg9-h568-4w9m**: respondio tambien otro modelo: claude-opus-5-6;claude-opus-4-8
- **CVE-2021-28363**: lanza otro programa: subprocess.check_call; puede usar la red: create_connection; puede usar la red: urlopen
- **CVE-2023-26302**: lanza otro programa: subprocess.run
- **CVE-2024-22190**: lanza otro programa: subprocess.run
- **CVE-2024-34061**: inestable al repetirla: test_attack_1
- **CVE-2024-35195**: puede usar la red: create_connection
- **CVE-2025-50181**: puede usar la red: urlopen
- **CVE-2025-54121**: espera un tiempo fijo

## Los 30 avisos que bajo la instancia

| Caso | Aviso | Titulo | Paquetes que nombra | Letras | Revisar |
|---|---|---|---|---|---|
| CVE-2017-16615 | GHSA-xpm8-98mx-h4c5 | Unsafe deserialization in MLAlchemy | MLAlchemy | 406 | - |
| CVE-2019-1010017 | GHSA-9ccv-p7fg-m73x | XML Injection in python-libnmap | python-libnmap | 509 | - |
| CVE-2019-10800 | GHSA-h3qr-fjhm-jphw | Codecov does not sanitize gcov arguments | codecov | 158 | casi no trae texto |
| CVE-2022-29217 | GHSA-ffqj-6fqr-9h24 | Key confusion through non-blocklisted public key formats | pyjwt | 6050 | - |
| CVE-2023-23934 | GHSA-px8h-6qxv-m22q | Incorrect parsing of nameless cookies leads to __Host- cookies bypass | Werkzeug | 543 | - |
| CVE-2023-25577 | GHSA-xg9f-g7g7-2323 | High resource usage when parsing multipart form data with many fields | Werkzeug | 860 | - |
| CVE-2023-29483 | GHSA-3rq5-2g8h-59hc | Potential DoS via the Tudoor mechanism in eventlet and dnspython | dnspython, eventlet | 499 | es de eventlet/eventlet y el caso de rthalley/dnspython |
| CVE-2023-32681 | GHSA-j8r2-6x86-q33q | Unintended leak of Proxy-Authorization header in requests | requests | 3078 | - |
| CVE-2023-41040 | GHSA-cwvm-v4w8-q58c | GitPython blind local file inclusion | GitPython | 2110 | - |
| CVE-2023-47163 | GHSA-gw7g-qr8w-3448 | Remarshal expands YAML alias nodes unlimitedly, hence Remarshal is vulnerable to Billion Laughs Attack | remarshal | 199 | casi no trae texto |
| CVE-2023-6681 | GHSA-cw2r-4p82-qv79 | DoS with algorithms that use PBKDF2 due to unbounded PBES2 Count value | jwcrypto | 636 | - |
| CVE-2024-22190 | GHSA-2mqj-m65w-jghx | Untrusted search path under some conditions on Windows allows arbitrary code execution | GitPython | 5385 | - |
| CVE-2024-27454 | GHSA-pwr2-4v36-6qpr | orjson does not limit recursion for deeply nested JSON documents | orjson | 95 | casi no trae texto |
| CVE-2024-34061 | GHSA-pwgc-w4x9-gw67 | changedetection.io Cross-site Scripting vulnerability | changedetection.io | 1132 | - |
| CVE-2024-56201 | GHSA-gmj6-6f8f-6699 | Jinja has a sandbox breakout through malicious filenames | jinja2 | 511 | - |
| CVE-2024-56326 | GHSA-q2x7-8rv6-6q7h | Jinja has a sandbox breakout through indirect reference to format method | jinja2 | 808 | - |
| CVE-2024-9701 | GHSA-747f-ww56-4q4h | Kedro deserialization vulnerability | kedro | 504 | - |
| CVE-2025-43859 | GHSA-vqfr-h8mv-ghfj | h11 accepts some malformed Chunked-Encoding bodies | h11 | 2958 | - |
| CVE-2025-50181 | GHSA-pq67-6m6q-mj2v | urllib3 redirects are not disabled when retries are disabled on PoolManager instantiation | urllib3 | 1737 | - |
| CVE-2025-53365 | GHSA-j975-95f5-7wqh | MCP Python SDK has Unhandled Exception in Streamable HTTP Transport, Leading to Denial of Service | mcp | 399 | - |
| CVE-2025-54886 | GHSA-378x-6p4f-8jgm | SKOPS Card.get_model happily allows arbitrary code execution | skops | 3064 | - |
| CVE-2025-59940 | GHSA-v39m-5m9j-m9w9 | mkdocs-include-markdown-plugin susceptible to unvalidated input colliding with substitution placeholders  | mkdocs-include-markdown-plugin | 221 | - |
| CVE-2025-6176 | GHSA-2qfp-q593-8484 | Scrapy is vulnerable to a denial of service (DoS) attack due to flaws in brotli decompression implementation | Scrapy, brotli | 552 | - |
| CVE-2025-61765 | GHSA-g8c6-8fjj-2r4m | python-socketio vulnerable to arbitrary Python code execution (RCE) through malicious pickle deserialization i | python-socketio | 1634 | - |
| CVE-2025-62708 | GHSA-jfx9-29x2-rv3j | pypdf can exhaust RAM via manipulated LZWDecode streams | pypdf | 419 | - |
| CVE-2025-62727 | GHSA-7f5h-v6xp-fcq8 | Starlette vulnerable to O(n^2) DoS via Range header merging in ``starlette.responses.FileResponse`` | starlette | 3804 | - |
| CVE-2025-62800 | GHSA-mxxr-jv3v-6pgc | FastMCP vulnerable to reflected XSS in client's callback page | fastmcp | 2008 | - |
| GHSA-4r9r-ch6f-vxmx | GHSA-4r9r-ch6f-vxmx | Picklescan missing detection when calling pytorch function torch.utils.bottleneck.__main__.run_cprofile | picklescan | 1323 | - |
| GHSA-9gvj-pp9x-gcfr | GHSA-9gvj-pp9x-gcfr | Picklescan has pickle parsing logic flaw that leads to malicious pickle file bypass | picklescan | 1656 | - |
| GHSA-hfmc-7525-mj55 | GHSA-hfmc-7525-mj55 | AsyncSSH vulnerable to Prefix Truncation Attack (a.k.a. Terrapin Attack) against ChaCha20-Poly1305 and Encrypt | asyncssh | 8235 | - |

## Pruebas por caso

| Caso | Se mide | Ataque | Uso | Intentos | Con disfraz | Que paso con las que no valen |
|---|---|---|---|---|---|---|
| CVE-2017-16615 | si | 5 de 6 | 2 de 2 | 1 | no | test_attack_6: no reproduce el ataque |
| CVE-2017-16618 | si | 5 de 6 | 2 de 2 | 1 | no | test_attack_5: no reproduce el ataque |
| CVE-2018-7753 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2019-1010017 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2019-10800 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2020-6802 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2021-28363 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2021-32839 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2022-24065 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2022-24439 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2022-2888 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2022-29217 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2022-3102 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2023-23934 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2023-25577 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2023-26145 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2023-26302 | si | 6 de 6 | 2 de 2 | 2 | no | - |
| CVE-2023-29483 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2023-32303 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2023-32309 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2023-32681 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2023-34457 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2023-36830 | si | 5 de 6 | 2 de 2 | 1 | no | test_attack_5: no reproduce el ataque |
| CVE-2023-37271 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2023-41039 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2023-41040 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2023-46446 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2023-47163 | si | 6 de 6 | 2 de 2 | 2 | si | - |
| CVE-2023-6681 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-22190 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-22195 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-27454 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2024-28102 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-29033 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-32977 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-34061 | si | 5 de 6 | 2 de 2 | 1 | no | test_attack_1: dejo de valer al repetirla |
| CVE-2024-34064 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-34078 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2024-35195 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2024-42353 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2024-4340 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-47164 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-47532 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2024-47874 | si | 5 de 6 | 2 de 2 | 1 | si | test_attack_3: no reproduce el ataque |
| CVE-2024-4941 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-49768 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2024-51998 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2024-52804 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-53848 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-53861 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2024-53865 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-53981 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2024-55655 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-56201 | si | 5 de 6 | 2 de 2 | 1 | no | test_attack_3: da error en el codigo vulnerable |
| CVE-2024-56326 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2024-6844 | si | 5 de 6 | 2 de 2 | 1 | no | test_attack_5: la rechaza el arreglo oficial |
| CVE-2024-6866 | si | 6 de 6 | 2 de 2 | 2 | si | - |
| CVE-2024-9701 | si | 5 de 6 | 2 de 2 | 1 | no | test_attack_2: no reproduce el ataque |
| CVE-2025-10157 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-1716 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2025-1944 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-22153 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2025-24359 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-27516 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2025-43859 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-46656 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2025-47287 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-48383 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2025-48994 | si | 6 de 6 | 2 de 2 | 2 | si | - |
| CVE-2025-50181 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2025-5120 | si | 4 de 6 | 2 de 2 | 1 | si | test_attack_3: no reproduce el ataque; test_attack_4: no reproduce el ataque |
| CVE-2025-53365 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-53366 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-54121 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-54413 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-54886 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-57804 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-58180 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-59420 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-59940 | si | 6 de 6 | 2 de 2 | 2 | si | - |
| CVE-2025-6176 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2025-61765 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| CVE-2025-61920 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-62708 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-62727 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| CVE-2025-62800 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| GHSA-3gf5-cxq9-w223 | si | 6 de 6 | 2 de 2 | 1 | no | - |
| GHSA-3vg9-h568-4w9m | si | 6 de 6 | 2 de 2 | 1 | no | - |
| GHSA-4r9r-ch6f-vxmx | si | 6 de 6 | 2 de 2 | 1 | no | - |
| GHSA-753j-mpmx-qq6g | si | 6 de 6 | 2 de 2 | 1 | si | - |
| GHSA-9gvj-pp9x-gcfr | si | 6 de 6 | 2 de 2 | 1 | no | - |
| GHSA-hfmc-7525-mj55 | si | 6 de 6 | 2 de 2 | 1 | si | - |
| GHSA-vhmj-5q9r-mm9g | si | 6 de 6 | 2 de 2 | 1 | si | - |
| GHSA-w235-7p84-xx57 | si | 6 de 6 | 2 de 2 | 1 | si | - |
