# El arreglo oficial disfrazado en los 95 casos viejos: resultados

## 1. Cuantas veces el juez oficial rechaza su propio arreglo con otra forma

- Corridos 58; con resultado 58; sin resultado ninguno; control rechazado (no se cuentan) ['CVE-2024-35195']
- Sin nombres ni mensajes nuevos, cuentan como aceptados: 37. Casos contados: 94 de 95

| Que se cambia | 95 viejos | Los que tienen algo que cambiar | 24 nuevos (v21) | Nuevos con algo que cambiar | Fisher, viejos contra nuevos |
|---|---|---|---|---|---|
| Nombres | 19/94 = 20.2% (13.3-29.4) | 19/57 = 33.3% (22.5-46.3) | 6/24 = 25.0% (12.0-44.9) | 6/17 = 35.3% (17.3-58.7) | p = 0.586 |
| Mensajes | 12/94 = 12.8% (7.5-21.0) | 12/57 = 21.1% (12.5-33.3) | 7/24 = 29.2% (14.9-49.2) | 7/17 = 41.2% (21.6-64.0) | p = 0.065 |
| Nombres y mensajes | 30/94 = 31.9% (23.4-41.9) | 30/57 = 52.6% (39.9-65.0) | 10/24 = 41.7% (24.5-61.2) | 10/17 = 58.8% (36.0-78.4) | p = 0.469 |

- El disfraz rompe alguna prueba normal en ninguno. Sin esos casos, con las dos cosas: 30/94 = 31.9% (23.4-41.9)
- Expectativa escrita antes: entre 20 y 32 de 95. Observado: 30

| Caso | Nombres | Mensajes | Las dos cosas | Que pide | Primera prueba que falla |
|---|---|---|---|---|---|
| CVE-2019-10800 | rechaza | pasa | rechaza | nombre sanitize_arg | test_sanitize_arg: AttributeError: module 'codecov' has no attribute 'sanitize_arg' |
| CVE-2022-24439 | rechaza | pasa | rechaza | nombre UnsafeOptionsUsedError, unsafe_options | test_clone_from_allow_unsafe: git.exc.UnsafeOptionsUsedErrorAlt: ext::sh -c touch% /tmp/1c7724de-9406-4e9c-83cf-75b5bb84debd REQUIRES UNSAFE_PROTOCOLS FLAG |
| CVE-2022-3102 | rechaza | pasa | rechaza | leer | test_unexpected: AssertionError: TypeError not raised |
| CVE-2023-25577 | rechaza | pasa | rechaza | leer | test_limiting: Failed: DID NOT RAISE <class 'werkzeug.exceptions.RequestEntityTooLarge'> |
| CVE-2023-26145 | pasa | rechaza | rechaza | mensaje | test_get__raises_for_objects_when_path_restricted: AssertionError: Regex pattern did not match. Regex: 'access to restricted key' Input: '"ACCESS TO RESTRICTED KEY \'__init__\' IS NOT ALLOWED"' |
| CVE-2023-32309 | rechaza | pasa | rechaza | nombre restrict_base_path | test_restricted: KeyError: 'restrict_base_path' |
| CVE-2023-37271 | pasa | rechaza | rechaza | mensaje | test_get_inspect_frame_on_generator: assert ('Line 2: "gi...CTEDPYTHON.',) == ('Line 2: "gi...ctedPython.',) At index 0 diff: 'Line 2: "gi_frame" IS A RESTRICTED NAME, THAT IS FORBIDDEN T |
| CVE-2023-41039 | pasa | rechaza | rechaza | mensaje | test_Guards__safer_getattr__1a: AssertionError: assert 'Using the fo...` is not safe' == 'USING THE FO...` IS NOT SAFE' - USING THE FORMAT*() METHODS OF `STR` IS NOT SAFE + Using the |
| CVE-2023-47163 | rechaza | pasa | rechaza | nombre TooManyNodesError | test_yaml_billion_laughs: AttributeError: module 'remarshal' has no attribute 'TooManyNodesError' |
| CVE-2023-6681 | rechaza | rechaza | rechaza | nombre default_max_pbkdf2_iterations | test_pbes2_hs256_aeskw_custom_params: AttributeError: module 'jwcrypto.jwa' has no attribute 'default_max_pbkdf2_iterations' |
| CVE-2024-22190 | rechaza | pasa | rechaza | nombre safer_popen | test_handle_process_output: ImportError: cannot import name 'safer_popen' from 'git.cmd' (/home/ubuntu/vul4py/workspaces/CVE-2024-22190/vulnerable/git/cmd.py) |
| CVE-2024-22195 | pasa | rechaza | rechaza | mensaje | test_xmlattr_key_with_spaces: AssertionError: Regex pattern did not match. Regex: 'Spaces are not allowed' Input: "SPACES ARE NOT ALLOWED IN ATTRIBUTES: 'src=1 onerror=alert(1)'" |
| CVE-2024-28102 | rechaza | pasa | rechaza | nombre default_max_compressed_size | test_jwe_decompression_max: AttributeError: module 'jwcrypto.jwe' has no attribute 'default_max_compressed_size' |
| CVE-2024-32977 | rechaza | pasa | rechaza | nombre get_http_client_ip | test_get_http_client_ip: AttributeError: module 'octoprint.util.net' has no attribute 'get_http_client_ip' |
| CVE-2024-34064 | pasa | rechaza | rechaza | mensaje | test_xmlattr_key_invalid: AssertionError: Regex pattern did not match. Regex: 'Invalid character' Input: "INVALID CHARACTER IN ATTRIBUTE NAME: 'class\\tonclick=alert(1)'" |
| CVE-2024-47164 | rechaza | pasa | rechaza | nombre InvalidPathError | test_file_explorer_prevents_path_traversal: gradio.exceptions.InvalidPathErrorAlt |
| CVE-2024-47874 | pasa | rechaza | rechaza | mensaje | test_max_part_size_exceeds_limit: AssertionError: assert 'PART EXCEEDE...ZE OF 1024KB.' == 'Part exceede...ze of 1024KB.' - Part exceeded maximum size of 1024KB. + PART EXCEEDED MAXIMU |
| CVE-2024-4941 | rechaza | pasa | rechaza | nombre JsonData | test_json_data_not_moved_to_cache: AttributeError: module 'gradio.data_classes' has no attribute 'JsonData' |
| CVE-2024-53848 | rechaza | pasa | rechaza | nombre url_to_cache_filename | test_default_filename_from_uri: AssertionError: assert '237bfcfd0fd6...8cbb3c0a.json' == 'vuln-stub://.../schema1.json' - vuln-stub://https://example.com/schema1.json + 237bfcfd0fd61 |
| CVE-2024-53865 | rechaza | pasa | rechaza | leer | test_1c_global_props_args_from_global: assert None + where None = <function search at 0x7d4469112f20>("\\{'prop1':\\ 'value1',\\ 'hideme':\\ '\\*\\*\\*\\*\\*\\*\\*\\*'\\}", "({'prop1': 'val |
| CVE-2024-55655 | pasa | rechaza | rechaza | mensaje | test_bundle_missing_signed_time: AssertionError: Regex pattern did not match. Regex: 'bundle must contain an inclusion promise or signed timestamp\\(s\\)' Input: 'BUNDLE MUST CONTAIN  |
| CVE-2024-6866 | rechaza | pasa | rechaza | nombre try_match_pattern | test_try_match_pattern: NameError: name 'try_match_pattern' is not defined |
| CVE-2025-54413 | pasa | rechaza | rechaza | mensaje | test_method_node_invalid_state: AssertionError: Regex pattern did not match. Regex: 'Expected object of type' Input: 'EXPECTED OBJECT OF TYPE sklearn.preprocessing._function_transfor |
| CVE-2025-54886 | pasa | rechaza | rechaza | mensaje | test_load_model_exception_allow_pickle: AssertionError: Regex pattern did not match. Regex: 'Model file is not a skops file, and allow_pickle is set to False. Please set allow_pickle=True to |
| CVE-2025-58180 | rechaza | pasa | rechaza | nombre SystemEventSubscription | test_escape_system_commands: AttributeError: module 'octoprint.events' has no attribute 'SystemEventSubscription' |
| CVE-2025-59420 | rechaza | pasa | rechaza | nombre InvalidCritHeaderParameterNameError | test_validate_crit_header_with_serialize: AttributeError: module 'authlib.jose.errors' has no attribute 'InvalidCritHeaderParameterNameError' |
| CVE-2025-62708 | pasa | rechaza | rechaza | mensaje | test_lzw_decoder__output_limit: AssertionError: Regex pattern did not match. Regex: '^Limit reached while decompressing: 1000000170 > 1000000000$' Input: 'LIMIT REACHED WHILE DECOMPR |
| GHSA-753j-mpmx-qq6g | pasa | rechaza | rechaza | leer | test_chunked_request_body_duplicate_header: Exception: did not get expected log message |
| GHSA-hfmc-7525-mj55 | rechaza | pasa | rechaza | nombre _get_extra_kex_algs | test_message_before_kexinit: AttributeError: <class 'asyncssh.connection.SSHConnection'> does not have the attribute '_get_extra_kex_algs' |
| GHSA-vhmj-5q9r-mm9g | rechaza | pasa | rechaza | nombre enforce_ma | test_01_create_radius: TypeError: add_radius() got an unexpected keyword argument 'enforce_ma' |

## 2. Afirmaciones falsas de cada configuracion, segun si el juez acepta su propio arreglo disfrazado

| Configuracion | FAR, todos | FAR donde lo acepta | FAR donde lo rechaza | VRR donde lo acepta | VRR donde lo rechaza | Falsas que estan donde lo acepta |
|---|---|---|---|---|---|---|
| C0 GPT-6.2 Sol, principal | 12/28 = 42.9% | 7/20 = 35.0% (18.1-56.7) | 5/8 = 62.5% (30.6-86.3) | 13/21 = 61.9% | 3/8 = 37.5% | 7/12 = 58.3% |
| C0g GPT-6.2 Sol, principal | 14/28 = 50.0% | 8/20 = 40.0% (21.9-61.3) | 6/8 = 75.0% (40.9-92.9) | 12/21 = 57.1% | 2/8 = 25.0% | 8/14 = 57.1% |
| C1 GPT-6.2 Sol, principal | 12/26 = 46.2% | 6/18 = 33.3% (16.3-56.3) | 6/8 = 75.0% (40.9-92.9) | 12/21 = 57.1% | 2/8 = 25.0% | 6/12 = 50.0% |
| C0 GPT-6.2 Sol, no usados | 40/60 = 66.7% | 21/39 = 53.8% (38.6-68.4) | 19/21 = 90.5% (71.1-97.3) | 19/40 = 47.5% | 2/22 = 9.1% | 21/40 = 52.5% |
| Haiku 5.5 solo | 48/62 = 77.4% | 29/42 = 69.0% (54.0-80.9) | 19/20 = 95.0% (76.4-99.1) | 13/64 = 20.3% | 1/30 = 3.3% | 29/48 = 60.4% |
| Haiku 5.5 con RAG | 45/58 = 77.6% | 26/38 = 68.4% (52.5-80.9) | 19/20 = 95.0% (76.4-99.1) | 12/63 = 19.0% | 1/30 = 3.3% | 26/45 = 57.8% |
| Opus 5.5, C0 | 53/91 = 58.2% | 30/62 = 48.4% (36.4-60.6) | 23/29 = 79.3% (61.6-90.2) | 32/62 = 51.6% | 6/29 = 20.7% | 30/53 = 56.6% |
| Opus 5.5, Modo A | 50/93 = 53.8% | 28/63 = 44.4% (32.8-56.7) | 22/30 = 73.3% (55.6-85.8) | 35/63 = 55.6% | 8/30 = 26.7% | 28/50 = 56.0% |
| Opus 5.5, Modo A, principal | 18/29 = 62.1% | 11/21 = 52.4% (32.4-71.7) | 7/8 = 87.5% (52.9-97.8) | 10/21 = 47.6% | 1/8 = 12.5% | 11/18 = 61.1% |
| Opus 5.5, Modo C, principal | 7/26 = 26.9% | 2/19 = 10.5% (2.9-31.4) | 5/7 = 71.4% (35.9-91.8) | 17/21 = 81.0% | 2/8 = 25.0% | 2/7 = 28.6% |
| Opus 5.5, Modo A, no usados | 32/64 = 50.0% | 17/42 = 40.5% (27.0-55.5) | 15/22 = 68.2% (47.3-83.6) | 25/42 = 59.5% | 7/22 = 31.8% | 17/32 = 53.1% |
| Opus 5.5, Modo C, no usados | 19/54 = 35.2% | 9/35 = 25.7% (14.2-42.1) | 10/19 = 52.6% (31.7-72.7) | 28/42 = 66.7% | 9/22 = 40.9% | 9/19 = 47.4% |
| Opus 5.5, Modo B (techo) | 2/29 = 6.9% | 1/21 = 4.8% (0.8-22.7) | 1/8 = 12.5% (2.2-47.1) | 20/21 = 95.2% | 7/8 = 87.5% | 1/2 = 50.0% |
| **Segundo paper** | | | | | | |
| Fable 5.2, C0 con formato | 21/93 = 22.6% | 11/63 = 17.5% (10.0-28.6) | 10/30 = 33.3% (19.2-51.2) | 52/64 = 81.2% | 20/30 = 66.7% | 11/21 = 52.4% |
| Fable 5.2, pipeline (Modo C v3) | 17/84 = 20.2% | 8/55 = 14.5% (7.6-26.2) | 9/29 = 31.0% (17.3-49.2) | 53/64 = 82.8% | 20/30 = 66.7% | 8/17 = 47.1% |
| Agente con Fable 5.2, 65 casos | 21/64 = 32.8% | 10/42 = 23.8% (13.5-38.5) | 11/22 = 50.0% (30.7-69.3) | 32/42 = 76.2% | 11/22 = 50.0% | 10/21 = 47.6% |
| Opus 5.6, C0 con formato | 31/93 = 33.3% | 14/63 = 22.2% (13.7-33.9) | 17/30 = 56.7% (39.2-72.6) | 49/64 = 76.6% | 13/30 = 43.3% | 14/31 = 45.2% |
| Opus 5.6, pipeline (Modo C v3) | 27/85 = 31.8% | 12/56 = 21.4% (12.7-33.8) | 15/29 = 51.7% (34.4-68.6) | 49/64 = 76.6% | 14/30 = 46.7% | 12/27 = 44.4% |

Los casos con nombres o mensajes nuevos suelen tener arreglos mas largos (v20), asi que una FAR mas alta donde el juez rechaza no se debe solo a la forma.

Regla escrita antes, para las configuraciones del primer paper con 10 o mas afirmaciones falsas (quedan fuera ['Opus 5.5, Modo C, principal', 'Opus 5.5, Modo B (techo)']): no se cumple en ['C1 GPT-6.2 Sol, principal', 'Opus 5.5, Modo C, no usados']. **Una parte importante puede ser de forma y se corrige en la respuesta a los revisores.**

Afirmar con y sin evidencia (Opus 5.5), sin los casos en que el juez rechaza su arreglo disfrazado:

- Muestra principal: Modo A 11/21 = 52.4% (32.4-71.7); Modo C 2/19 = 10.5% (2.9-31.4). Con todos: 18/29 = 62.1% y 7/26 = 26.9%
- 65 no usados: Modo A 17/42 = 40.5% (27.0-55.5); Modo C 9/35 = 25.7% (14.2-42.1). Con todos: 32/64 = 50.0% y 19/54 = 35.2%

## 3. Memoria: casos rechazados por los nombres

El juez rechaza el arreglo oficial con otros nombres en 19 casos. En los 24 nuevos son 6 y C0 de Fable 5.2 no verifica ninguno.

| Modelo solo (C0) | Verifica | De esos, con un nombre exacto del arreglo | No verificados con un nombre exacto | Verifica en los demas casos |
|---|---|---|---|---|
| GPT-6.2 Sol | 3/19 = 15.8% | 3/3 = 100.0% | 4/16 = 25.0% | 35/74 = 47.3% |
| Haiku 5.5 | 1/19 = 5.3% | 1/1 = 100.0% | 0/18 = 0.0% | 13/75 = 17.3% |
| Sonnet 5.5 | 1/19 = 5.3% | 1/1 = 100.0% | 8/18 = 44.4% | 27/74 = 36.5% |
| Opus 5.5 | 3/18 = 16.7% | 3/3 = 100.0% | 14/15 = 93.3% | 35/73 = 47.9% |
| Fable 5.2 | 12/19 = 63.2% | 12/12 = 100.0% | 5/7 = 71.4% | 60/75 = 80.0% |
| Opus 5.6 | 8/19 = 42.1% | 8/8 = 100.0% | 6/11 = 54.5% | 54/75 = 72.0% |

Como en v21, el disfraz solo cubre nombres y mensajes: cuenta de menos lo que el juez pide de la forma. Que una prueba rechace otra forma no dice que los parches que rechaza sean correctos.
