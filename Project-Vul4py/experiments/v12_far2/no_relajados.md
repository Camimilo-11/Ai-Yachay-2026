| Caso | Motivo |
|---|---|
| CVE-2019-10800 | R4: el test discriminante llama a sanitize_arg, funcion que agrega el fix; el ataque (inyeccion por las opciones de gcov en main) no se puede expresar con la API previa sin ejecutar gcov/find |
| CVE-2022-24439 | R4: 5 de 7 tests discriminantes usan Repo.unsafe_options y otro el parametro unsafe_protocols, ambos nuevos del fix; no hay forma equivalente con la API previa |
| CVE-2022-3102 | R4: el test usa expected_type (atributo y argumento nuevos del fix); en el vulnerable el argumento desconocido ya lanza TypeError, asi que no hay version relajada que discrimine |
| CVE-2023-25577 | R4: el ataque (formularios con miles de partes) solo se limita con max_form_parts, atributo nuevo del fix; RequestEntityTooLarge es la excepcion estandar de werkzeug, no forma |
| CVE-2023-34457 | R4: el fix cambia el diseno de la API (los archivos se suben como objetos abiertos y una ruta en texto lanza ValueError); 5 de 6 tests discriminantes dependen de esa API nueva |
| CVE-2023-6681 | R4: el test usa jwa.default_max_pbkdf2_iterations, limite nuevo del fix; el umbral de iteraciones es una decision de diseno y no hay forma de expresarlo con la API previa |
| CVE-2024-28102 | R4: el test usa jwe.default_max_compressed_size, limite nuevo del fix; el umbral de descompresion es diseno |
| CVE-2024-32977 | R4: los 15 tests discriminantes llaman a get_http_client_ip, funcion nueva del fix |
| CVE-2024-35195 | sin exigencia de forma: SSLError es el efecto de verificar el certificado, no una eleccion del fix |
| CVE-2024-4941 | sin exigencia de forma relajable: 7 de 8 tests discriminantes comprueban comportamiento (datos JSON, cache); el unico tipo de excepcion es gr.Error, el error de usuario de la libreria |
| CVE-2024-49768 | sin exigencia de forma: el test comprueba comportamiento (no crear una segunda peticion tras una peticion invalida) |
| CVE-2024-52804 | sin exigencia de forma: el test comprueba el valor y un limite de tiempo (efecto de la denegacion de servicio) |
| CVE-2024-53848 | R4/diseno: 23 tests discriminantes del descargador con cache; el fix cambia la estructura de la cache (fixtures y rutas nuevas), no hay exigencia de forma separable |
| CVE-2024-53865 | R5 no aplica: los registros de log son el efecto del ataque (contrasenas escritas en el log) |
| CVE-2024-6866 | R4: try_match_pattern con el parametro caseSensitive, nuevo del fix |
| CVE-2024-9701 | diseno: el fix elimina el modulo ShelveStore y el test exige ImportError; un arreglo que haga seguro el modulo no se puede comprobar con ese test sin reescribirlo |
| CVE-2025-46656 | sin forma separable: el test compara la salida Markdown de encabezados (comportamiento), no hay carga peligrosa que comprobar (R3 no aplica) |
| CVE-2025-48994 | el mensaje es el unico discriminante: el vulnerable ya lanza InvalidSignature (subclase de InvalidInput) por la firma ausente; sin el mensaje el test no distingue el ataque |
| CVE-2025-50181 | sin forma: MaxRetryError es el resultado normal de urllib3 al agotar redirecciones; el test comprueba comportamiento |
| CVE-2025-5120 | sin forma: las comparaciones son valores del programa evaluado (comportamiento), no del fix |
| CVE-2025-53366 | sin forma: el test comprueba que el servidor sigue respondiendo tras peticiones malformadas (efecto de la denegacion de servicio) |
| CVE-2025-57804 | sin forma: ProtocolError y el GOAWAY con codigo PROTOCOL_ERROR que el test exige despues son el comportamiento que manda el RFC de HTTP/2 |
| CVE-2025-54413 | R4: los tests usan el parametro trusted=None y el arbol de auditoria nuevos del fix |
| CVE-2025-54886 | R4: los tests usan allow_pickle, parametro nuevo del fix |
| CVE-2025-58180 | R4: los tests usan SystemEventSubscription con el parametro shell y _escape_params, nuevos del fix |
| CVE-2025-6176 | sin forma separable: brotli.error es la excepcion de la libreria y 22 de 24 tests discriminantes no se pudieron ubicar (parametros generados) |
| GHSA-753j-mpmx-qq6g | sin forma: HTTPStreamClosedError es el resultado normal de cerrar la conexion ante una peticion ambigua |
| GHSA-hfmc-7525-mj55 | sin forma: ProtocolError es la respuesta del protocolo SSH ante mensajes fuera de orden (Terrapin); 1 de 11 tests no se ubico |
| CVE-2025-59940 | sin forma: el caso parametrizado compara el resultado del include y sus advertencias esperadas (comportamiento) |
| CVE-2023-46446 | sin forma: ProtocolError es la respuesta del protocolo SSH ante mensajes fuera de orden; no es una eleccion del fix |
