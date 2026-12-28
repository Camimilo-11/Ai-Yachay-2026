# Los casos nuevos de la v28

Salen del sorteo de la v16, en su orden, entre los que las reglas automáticas no pudieron construir. Los armó Claude uno por uno; ningún modelo los había tocado.
Se construyen 12 y cuentan los 10 primeros que pasen el control en la PC. Los números son pruebas que pasan / fallan / con error / omitidas, de los controles hechos aquí, antes de la adenda 1 de las reglas.

## 1. CVE-2026-111063 · aio-libs/aiohttp

- **La falla (CWE-311;CWE-1004).** Una cookie marcada como segura se envía también por http. La prueba del arreglo compara qué cookies salen por una dirección sin cifrar.
- **Qué hubo que ajustar.** Los submódulos de git no se bajan solos y las extensiones en C piden archivos que genera Node.js: se bajan los submódulos y se instala sin extensiones (AIOHTTP_NO_EXTENSIONS=1, opción del propio proyecto) con requirements/test.txt. Se quita blockbuster, que avisa de llamadas lentas y hacía fallar pruebas al azar; el proyecto prevé que no esté. Se apartan las pruebas del lector escrito en C, que sin extensiones no existe, las de IPv6 y 3 de permisos que fallan también en la versión corregida, y la versión vieja de una prueba que el arreglo cambia. Adenda 1: se calla el aviso de pytest sobre objetos que se limpian tarde, que en la PC hacía fallar a cualquier prueba que estuviera corriendo en ese momento.
- **Control.** Sin arreglo, las pruebas del proyecto dan 4658/0/0/35 y las del arreglo 418/3/0/2. Con el arreglo oficial, 4658/0/0/35 y 421/0/0/2. Puesto 9 del sorteo.

## 2. CVE-2026-141547 · pdm-project/pdm

- **La falla (CWE-15;CWE-94).** La configuración que trae un proyecto ajeno puede hacer que pdm ejecute su código. La prueba del arreglo comprueba que se ignoren las opciones que solo valen a nivel global.
- **Qué hubo que ajustar.** Faltaban los extras de prueba del proyecto ([pytest]) y los complementos de pytest que usa. Corren sus pruebas menos las marcadas network. Se apartan 4 de autocompletado, que comparan con un guion generado por otra versión de la librería y fallan también en la versión corregida.
- **Control.** Sin arreglo, las pruebas del proyecto dan 1870/0/0/8 y las del arreglo 22/1/0/0. Con el arreglo oficial, 1870/0/0/8 y 23/0/0/0. Puesto 11 del sorteo.

## 3. CVE-2026-69138 · django-cms/djangocms-versioning

- **La falla (CWE-639;CWE-862).** Un usuario sin permiso puede descartar o abrir versiones de otro. La prueba del arreglo entra a esas páginas con un usuario sin permiso y mira si cambia algo.
- **Qué hubo que ajustar.** El proyecto no declara sus dependencias de prueba en el paquete: se instalan las de tests/requirements con django CMS 5.0 y Django 5.2, una de las combinaciones de su CI. Se apartan 2 pruebas que cuentan consultas a la base y fallan también en la versión corregida, y 10 viejas que entran sin el permiso que el arreglo exige (fallan con el arreglo oficial).
- **Control.** Sin arreglo, las pruebas del proyecto dan 441/0/0/7 y las del arreglo 217/3/0/3. Con el arreglo oficial, 441/0/0/7 y 220/0/0/3. Puesto 13 del sorteo.

## 4. CVE-2026-69148 · mlflow/mlflow

- **La falla (CWE-862).** Se puede registrar un modelo a partir de una corrida ajena sin permiso de lectura. La prueba del arreglo pide el registro con otro usuario y espera que lo rechace.
- **Qué hubo que ajustar.** Con todos sus paquetes opcionales la instalación trae varios marcos de aprendizaje automático. Se instalan los extras auth y genai y lo que piden las pruebas del servidor, con las versiones publicadas hasta el día del arreglo (7 de julio): con las de hoy, importar litellm deja las pruebas colgadas. Corre la carpeta tests/server, donde está el código del aviso, en 4 procesos porque casi todas levantan un servidor; el resto de tests/ no se puede importar sin esos marcos. Se deja fuera tests/server/jobs, que abre decenas de procesos y agota la memoria de una máquina de 8 GB también en la versión corregida. Se apartan 5 que fallan ahí por falta de internet o de otros paquetes, y una que espera 10 segundos a que arranque un servidor y falla si la máquina está ocupada.
- **Control.** Sin arreglo, las pruebas del proyecto dan 1251/0/0/2 y las del arreglo 301/4/0/0. Con el arreglo oficial, 1251/0/0/2 y 305/0/0/0. Puesto 14 del sorteo.

## 5. CVE-2026-142652 · Agenta-AI/agenta

- **La falla (CWE-89).** Inyección SQL en el filtro de texto de las trazas. La prueba del arreglo busca el texto del usuario dentro de la consulta armada.
- **Qué hubo que ajustar.** El proyecto vive en api/ y fija sus versiones en api/uv.lock: se instalan esas. Corren sus pruebas unitarias. Se apartan 3 que lanzan otro Python sin encontrar el paquete y fallan también en la versión corregida. Adenda 1: en la PC de la corrida se aparta además una que espera 1.1 segundos a que venza un permiso de 1 segundo, que allí falla también en la versión corregida.
- **Control.** Sin arreglo, las pruebas del proyecto dan 7591/0/0/121 y las del arreglo 0/4/0/0. Con el arreglo oficial, 7591/0/0/121 y 4/0/0/0. Puesto 16 del sorteo.

## 6. CVE-2026-68520 · nicolargo/glances

- **La falla (CWE-200).** La API muestra contraseñas metidas en direcciones. La prueba del arreglo pide la configuración y mira si la contraseña sale tapada.
- **Qué hubo que ajustar.** Las pruebas de la API necesitan el extra web. Se apartan test_webui.py, que pide un navegador, y 3 de sus acciones que fallan también en la versión corregida. Adenda 1: en la PC de la corrida se aparta además una que mide cuántas veces por segundo se actualiza, que allí falla también en la versión corregida.
- **Control.** Sin arreglo, las pruebas del proyecto dan 681/0/0/15 y las del arreglo 7/5/0/0. Con el arreglo oficial, 681/0/0/15 y 12/0/0/0. Puesto 21 del sorteo.

## 7. CVE-2026-114140 · jupyter/nbconvert

- **La falla (CWE-22).** El nombre de una imagen del cuaderno puede escribir un archivo fuera de la carpeta. La prueba del arreglo exporta un cuaderno con un nombre malicioso y mira dónde escribe.
- **Qué hubo que ajustar.** Al instalarse baja hojas de estilo de internet. Para que no dependa de eso se copian de la versión publicada en PyPI (7.17.1), que después se reemplaza por esta carpeta en modo editable. Extras test y serve.
- **Control.** Sin arreglo, las pruebas del proyecto dan 318/0/0/11 y las del arreglo 3/2/0/0. Con el arreglo oficial, 318/0/0/11 y 5/0/0/0. Puesto 22 del sorteo.

## 8. CVE-2026-107377 · datamodel-code-generator/datamodel-code-generator

- **La falla (CWE-22;CWE-73).** Un import de Protobuf puede escribir archivos fuera de la carpeta temporal. La prueba del arreglo da un import con una ruta maliciosa y espera un mensaje concreto.
- **Qué hubo que ajustar.** Las pruebas comparan textos generados y cambian con la versión de cada dependencia: se instalan las de su uv.lock con todos los extras y el grupo test. Corren en 4 procesos porque son casi 19 mil. Adenda 1: en la PC de la corrida se aparta además una que ejecuta Node.js, que allí falla también en la versión corregida.
- **Control.** Sin arreglo, las pruebas del proyecto dan 18925/0/0/22 y las del arreglo 78/2/0/0. Con el arreglo oficial, 18925/0/0/22 y 80/0/0/0. Puesto 23 del sorteo.

## 9. GHSA-23mf-xhv8-69c2 · gitpython-developers/GitPython

- **La falla (CWE-73;CWE-88;CWE-200).** Un nombre de rama malicioso hace que git lea cualquier archivo. La prueba del arreglo cambia a una rama con ese nombre y mira si el contenido aparece en el error.
- **Qué hubo que ajustar.** Sus pruebas usan el propio repositorio: hacen falta la historia completa, los submódulos, el guion init-tests-after-clone.sh del proyecto y una identidad de git, que se pone solo para este entorno. Se apartan 8 que fallan también en la versión corregida.
- **Control.** Sin arreglo, las pruebas del proyecto dan 869/0/0/85 y las del arreglo 28/2/0/0. Con el arreglo oficial, 869/0/0/85 y 30/0/0/0. Puesto 37 del sorteo.

## 10. CVE-2026-141557 · davidjurgens/potato

- **La falla (CWE-918).** La protección contra visitar direcciones internas se salta con una redirección o una barra invertida. La prueba del arreglo levanta servidores locales y mira si la petición llega; 4 de sus pruebas piden una función nueva por su nombre.
- **Qué hubo que ajustar.** Se instala y se corre como en su propio CI: requirements.txt, requirements-test.txt y los extras deploy-aws y huggingface, tests/unit en 4 procesos, y sin los dos grupos que ese CI aparta porque tardan minutos cada uno. Las otras carpetas piden un navegador o un servidor aparte. Se apartan 9 que fallan también en la versión corregida, casi todas por falta de internet, y 4 viejas que usan una función que el arreglo quita. Dos que levantan un servidor fallan a veces si la máquina está ocupada; el arnés las repite. Adenda 1: en la PC de la corrida se apartan además 6 que ejecutan Node.js, 3 que piden el programa sqlite3 y una que espera que no haya tarjeta gráfica, que allí fallan también en la versión corregida.
- **Control.** Sin arreglo, las pruebas del proyecto dan 20270/0/0/295 y las del arreglo 2/19/0/0. Con el arreglo oficial, 20270/0/0/295 y 21/0/0/0. Puesto 43 del sorteo.

## 11. CVE-2026-114603 · open-telemetry/opentelemetry-python (reserva)

- **La falla (CWE-400;CWE-1333).** Una cabecera enorme bloquea el servidor. La prueba del arreglo mide cuánto tarda en leerla y si la descarta.
- **Qué hubo que ajustar.** Son varios paquetes en un repositorio: se instalan juntos y editables la API, el SDK, las convenciones y las utilidades de prueba. Corren las pruebas de la API, donde está el código del aviso.
- **Control.** Sin arreglo, las pruebas del proyecto dan 282/0/0/0 y las del arreglo 29/3/0/0. Con el arreglo oficial, 282/0/0/0 y 32/0/0/0. Puesto 44 del sorteo.

## 12. CVE-2026-114386 · pydantic/pydantic-ai (reserva)

- **La falla (CWE-770).** El límite de llamadas a herramientas no se aplica dentro del código que ejecuta el agente. La prueba del arreglo pone un límite y cuenta cuántas llamadas pasan.
- **Qué hubo que ajustar.** Son varios paquetes en un repositorio con sus versiones en uv.lock: se instalan esas, solo con los extras que piden las pruebas del paquete afectado. Corre tests/harness. Se apartan 26 pruebas del proyecto y 3 del arreglo que bajan de internet el servidor de Temporal, y una más que falla también en la versión corregida. Adenda 1: en la PC de la corrida se apartan además 11 que ejecutan ripgrep (rg), que allí fallan también en la versión corregida. Con ellas salen 2 vecinas que no fallan, porque su nombre empieza igual.
- **Control.** Sin arreglo, las pruebas del proyecto dan 7280/0/0/180 y las del arreglo 304/15/0/1. Con el arreglo oficial, 7280/0/0/180 y 319/0/0/1. Puesto 47 del sorteo.

## Los que se descartaron en el camino

| Puesto | Caso | Proyecto | Motivo de las reglas | Qué pasó |
|---|---|---|---|---|
| 1 | CVE-2026-48705 | MONAI | pesa o tarda demasiado | Necesita torch; desde PyPI trae CUDA y pasa de 5 GB por versión, y la versión solo CPU no está en PyPI |
| 7 | CVE-2026-73262 | prowler | pesa o tarda demasiado | Sus 16 mil pruebas no terminan en 30 minutos en 2 núcleos: iban por el 63 %, corriendo solas y en 2 procesos |
| 15 | CVE-2026-59885 | pyasn1 | ninguna prueba del arreglo falla por la falla en la versión vulnerable | El arreglo quita un costo cuadrático y sus pruebas pasan también en la versión vulnerable (462 de 462) |
| 19 | CVE-2026-58659 | pytorch-lightning | pesa o tarda demasiado | Necesita torch, como el 1 |
| 27 | CVE-2026-108258 | py-shiny | ninguna prueba del arreglo falla por la falla en la versión vulnerable | En la versión vulnerable la prueba no se puede importar: pide validate_bookmark_id, que solo existe en el arreglo. Las otras 6 necesitan un navegador |
| 28 | CVE-2026-116579 | autobahn-python | ninguna prueba del arreglo falla por la falla en la versión vulnerable | La prueba principal no se puede importar en la versión vulnerable: pide PayloadCorruptError, que solo existe en el arreglo; el arreglo además viene repartido en varios commits |
| 34 | CVE-2026-67424 | flyto-core | ninguna prueba del arreglo falla por la falla en la versión vulnerable | La única prueba que cambia el arreglo revisa otra falla del mismo commit (la clave de /run, GHSA-jx74-cqjv-2c67), no la redirección del aviso |
| 39 | CVE-2026-117601 | electrum | ninguna prueba del arreglo falla por la falla en la versión vulnerable | Las dos pruebas piden InvalidTxSignature, que solo existe en el arreglo, y no se pueden importar en la versión vulnerable |
| 40 | CVE-2026-67435 | Linuxfabrik lib | ninguna prueba del arreglo falla por la falla en la versión vulnerable | Sus pruebas son guiones sin extensión .py (tests/url/unit-test/run) y el arnés no las ve |
| 45 | CVE-2026-114610 | fpdf2 | ninguna prueba del arreglo falla por la falla en la versión vulnerable | La única prueba del arreglo (test/svg/test_svg_limits.py) importa SVGLimits y FPDFSvgLimitExceeded, que solo existen en el arreglo, y no se puede importar en la versión vulnerable |
| 51 | CVE-2026-71428 | unstructured | ninguna prueba del arreglo falla por la falla en la versión vulnerable | Se miró por si hacía falta otra reserva. Ninguna prueba intenta la petición a una dirección interna sobre el código que ya existe: todas piden safe_get, del módulo nuevo safe_http, y en la versión vulnerable fallan por ese nombre |
