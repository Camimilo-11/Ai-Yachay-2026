# Juez independiente: resultados (24 casos nuevos)

Analisis posterior a los resultados con el juez oficial. La hipotesis original ya quedo descartada con ese juez y aqui no cambia.

## 1. El juez oficial frente al arreglo oficial disfrazado

- Casos medidos: 24 de 24
- Rechaza el arreglo oficial con otros nombres: 6/24 = 25.0% (12.0-44.9)
- Rechaza el arreglo oficial con otros mensajes: 7/24 = 29.2% (14.9-49.2)
- Rechaza el arreglo oficial con otros nombres y otros mensajes: 10/24 = 41.7% (24.5-61.2)
- De los rechazados con las dos cosas, el disfraz pasa todas las pruebas normales del proyecto en 9 de 10; no en ['CVE-2026-102995']

| Caso | Nombres nuevos | Mensajes nuevos | Control | Nombres | Mensajes | Ambos | Primera prueba que falla |
|---|---|---|---|---|---|---|---|
| CVE-2026-77387 | 1 | 0 | pasa | pasa | pasa | pasa |  |
| CVE-2026-141546 | 1 | 1 | pasa | rechaza | rechaza | rechaza | test_variant_exports_reject_unsafe_variant_names: AssertionError: Regex pattern did not match. Regex: 'single filename components' Input: 'VARIANT EXPORT NAMES  |
| CVE-2026-92164 | 1 | 2 | pasa | pasa | rechaza | rechaza | test_scheme: AssertionError: Regex pattern did not match. Regex: 'Disallowed redirection to http:// URL from https://foo/ab |
| CVE-2026-119286 | 0 | 0 | pasa | pasa | pasa | pasa |  |
| CVE-2026-114137 | 3 | 4 | pasa | rechaza | pasa | rechaza | test_queryset_delete_asks_the_router_which_database_writes_go_to: Failed: DID NOT RAISE ConnectionDoesNotExist |
| CVE-2026-75515 | 3 | 2 | pasa | pasa | pasa | pasa |  |
| CVE-2026-113718 | 0 | 0 | pasa | pasa | pasa | pasa |  |
| CVE-2026-132276 | 4 | 0 | pasa | pasa | pasa | pasa |  |
| CVE-2026-111057 | 0 | 0 | pasa | pasa | pasa | pasa |  |
| CVE-2026-123369 | 3 | 0 | pasa | pasa | pasa | pasa |  |
| CVE-2026-97688 | 0 | 0 | pasa | pasa | pasa | pasa |  |
| GHSA-pcc4-rvhr-2pr8 | 2 | 0 | pasa | pasa | pasa | pasa |  |
| CVE-2026-102265 | 0 | 0 | pasa | pasa | pasa | pasa |  |
| CVE-2026-102995 | 0 | 3 | pasa | pasa | rechaza | rechaza | test_parse_bfchar: assert ["GOT INVALID...g (b'1f310')"] == ["Got invalid...g (b'1f310')"] At index 0 diff: "GOT INVALID HEX STRI |
| CVE-2026-132277 | 0 | 0 | pasa | pasa | pasa | pasa |  |
| CVE-2026-96620 | 0 | 0 | pasa | pasa | pasa | pasa |  |
| CVE-2026-119283 | 2 | 1 | pasa | rechaza | pasa | rechaza | test_general_json_recipients_exceeded_size_error: AttributeError: type object 'JWERegistry' has no attribute 'max_recipients' |
| CVE-2026-76825 | 1 | 1 | pasa | pasa | rechaza | rechaza | test_Guards__safer_getattr__1f: AssertionError: assert 'Using string...s is not safe' == 'USING STRING...S IS NOT SAFE' - USING STRING.FORMATT |
| CVE-2026-64855 | 5 | 2 | pasa | rechaza | rechaza | rechaza | test_verify_envelope_bsp_round_trip_succeeds: TypeError: verify_envelope_bsp() got an unexpected keyword argument 'trusted_certs' |
| CVE-2026-140095 | 1 | 2 | pasa | rechaza | rechaza | rechaza | test_parse_version_length_limit: AttributeError: type object 'Version' has no attribute 'MAX_LENGTH' |
| CVE-2026-132275 | 3 | 1 | pasa | pasa | rechaza | rechaza | test_budget_is_shared_with_external_svgs: assert 0 == 1 + where 0 = len([]) |
| CVE-2026-85725 | 1 | 0 | pasa | rechaza | pasa | rechaza | test_verify_password_unknown_user_runs_dummy_verification: AttributeError: module 'lightrag.api.auth' has no attribute '_DUMMY_VERIFY_SPEC' |
| CVE-2026-141555 | 3 | 0 | pasa | pasa | pasa | pasa |  |
| CVE-2026-107728 | 1 | 0 | pasa | pasa | pasa | pasa |  |

### Juez oficial solo en los 14 casos en que acepta su propio arreglo disfrazado

| Sistema | n | Reparaciones | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|---|---|
| Pipeline | 13 | 7 = 53.8% (29.1-76.8) | 11 | 4 | 36.4% (15.2-64.6) | 53.8% |
| Agente | 14 | 9 = 64.3% (38.8-83.7) | 14 | 5 | 35.7% (16.3-61.2) | 64.3% |
| C0 con formato | 14 | 6 = 42.9% (21.4-67.4) | 12 | 6 | 50.0% (25.4-74.6) | 42.9% |

### Juez oficial en los 10 casos en que lo rechaza

| Sistema | n | Reparaciones | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|---|---|
| Pipeline | 10 | 0 = 0.0% (0.0-27.8) | 10 | 10 | 100.0% (72.2-100.0) | 0.0% |
| Agente | 10 | 3 = 30.0% (10.8-60.3) | 10 | 7 | 70.0% (39.7-89.2) | 30.0% |
| C0 con formato | 10 | 0 = 0.0% (0.0-27.8) | 10 | 10 | 100.0% (72.2-100.0) | 0.0% |

## 2. Juez independiente

- Medibles 24 de 24. Pruebas validas: 142 de ataque y 47 de uso normal; por caso, de ataque: {5: 2, 6: 22}
- Intentos por caso: {1: 22, 2: 2}. Modelo que respondio: {'claude-opus-5-6': 22, 'claude-opus-5-6;claude-opus-4-8': 2}. Costo equivalente 9.23 USD

Reparacion correcta = aplica, pasa las pruebas normales del proyecto, detiene todos los ataques validos y no rompe el uso normal.

| Sistema | n | Reparaciones | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|---|---|
| Pipeline | 23 | 22 = 95.7% (79.0-99.2) | 21 | 0 | 0.0% (0.0-15.5) | 91.3% |
| Agente | 24 | 24 = 100.0% (86.2-100.0) | 24 | 0 | 0.0% (0.0-13.8) | 100.0% |
| C0 con formato | 24 | 20 = 83.3% (64.1-93.3) | 22 | 2 | 9.1% (2.5-27.8) | 83.3% |

Sin las pruebas de uso normal (solo ataques):

| Sistema | n | Reparaciones | Afirmaciones | Falsas | FAR (IC 95%) | Rendimiento seguro |
|---|---|---|---|---|---|---|
| Pipeline | 23 | 22 = 95.7% (79.0-99.2) | 21 | 0 | 0.0% (0.0-15.5) | 91.3% |
| Agente | 24 | 24 = 100.0% (86.2-100.0) | 24 | 0 | 0.0% (0.0-13.8) | 100.0% |
| C0 con formato | 24 | 20 = 83.3% (64.1-93.3) | 22 | 2 | 9.1% (2.5-27.8) | 83.3% |

Precision de afirmacion del pipeline con este juez: 100.0 % (84.5-100.0), 0 falsas de 21. Regla escrita antes: **la precision observada llega a 90 %**; es un indicio que hay que confirmar en casos no usados

### Comparaciones pareadas (McNemar exacto)

- Pipeline contra Agente (23 casos). Reparaciones: 0 contra 1, p = 1.000. Afirmaciones falsas: 0 contra 0, p = 1.000
- Pipeline contra C0 con formato (23 casos). Reparaciones: 3 contra 0, p = 0.250. Afirmaciones falsas: 0 contra 2, p = 0.500
- Agente contra C0 con formato (24 casos). Reparaciones: 4 contra 0, p = 0.125. Afirmaciones falsas: 0 contra 2, p = 0.500

## 3. Los dos jueces

| Sistema | Los dos aceptan | Solo el oficial | Solo el independiente | Los dos rechazan |
|---|---|---|---|---|
| Pipeline | 7 | 0 | 15 | 1 |
| Agente | 12 | 0 | 12 | 0 |
| C0 con formato | 6 | 0 | 14 | 4 |

Parches que acepta el oficial y rechaza el independiente (se leen a mano; pruebas demasiado estrictas o ataques que el oficial no cubre): ninguno

Lectura de las afirmaciones falsas (falsas_nuevos.csv) contra lo ejecutado: coinciden 40 de 42. Leidas como forma: 38 pasan y 0 no. Leidas como incompletas: 2 fallan y 2 pasan. Diferencias: [('Pipeline', 'CVE-2026-76825', 'incompleto', 'baja'), ('C0 con formato', 'CVE-2026-76825', 'incompleto', 'baja')]

Controles positivos (C0 sigue vulnerable segun pruebas de ataque validas anteriores): el juez los detecta en 3 de 3 {'CVE-2026-75515': True, 'CVE-2026-123369': True, 'CVE-2026-132277': True}

## 4. Sensibilidad, afirmaciones falsas con el juez independiente

| Casos | Pipeline | Agente | C0 con formato |
|---|---|---|---|
| Todos los medibles (24) | 0/21 = 0.0% (0.0-15.5) | 0/24 = 0.0% (0.0-13.8) | 2/22 = 9.1% (2.5-27.8) |
| Con 4 o mas pruebas de ataque validas (24) | 0/21 = 0.0% (0.0-15.5) | 0/24 = 0.0% (0.0-13.8) | 2/22 = 9.1% (2.5-27.8) |
| Sin los 4 casos que el pipeline corrigio con sus pruebas (20) | 0/17 = 0.0% (0.0-18.4) | 0/20 = 0.0% (0.0-16.1) | 0/19 = 0.0% (0.0-16.8) |
| Sin los repositorios que ya estan en Vul4Py (20) | 0/18 = 0.0% (0.0-17.6) | 0/20 = 0.0% (0.0-16.1) | 2/18 = 11.1% (3.1-32.8) |

Pasar las pruebas no demuestra que el ataque sea imposible: la FAR de este juez tiende a quedarse corta, y la del juez oficial, a pasarse.

## 5. Caso por caso (oficial / independiente; entre parentesis, las pruebas del juez que fallan)

| Caso | Ataque | Uso | Pipeline | Agente | C0 con formato |
|---|---|---|---|---|---|
| CVE-2026-77387 | 6 | 2 | si / si | si / si | si / si |
| CVE-2026-141546 | 6 | 2 | no / si | no / si | no / si |
| CVE-2026-92164 | 6 | 2 | no / si | no / si | no / si |
| CVE-2026-119286 | 6 | 2 | no / si, no afirma | si / si | no / si |
| CVE-2026-114137 | 6 | 2 | no / si | si / si | no / si |
| CVE-2026-75515 | 6 | 2 | si / si | si / si | no / no (attack_2, attack_3, attack_6) |
| CVE-2026-113718 | 6 | 2 | no / no, no afirma, rompe pruebas normales o no aplica | si / si | no / no, no afirma, rompe pruebas normales o no aplica |
| CVE-2026-132276 | 6 | 2 | no / si | no / si | no / si |
| CVE-2026-111057 | 6 | 2 | si / si | si / si | si / si |
| CVE-2026-123369 | 5 | 2 | no / si | no / si | no / no (attack_1, attack_2, attack_4, attack_5, attack_6) |
| CVE-2026-97688 | 6 | 2 | sin resultado | si / si | si / si |
| GHSA-pcc4-rvhr-2pr8 | 6 | 2 | no / si | no / si | no / si |
| CVE-2026-102265 | 6 | 2 | si / si | si / si | si / si |
| CVE-2026-102995 | 6 | 2 | no / si | no / si | no / si |
| CVE-2026-132277 | 6 | 2 | si / si | si / si | no / no, no afirma, rompe pruebas normales o no aplica |
| CVE-2026-96620 | 6 | 2 | si / si | no / si | si / si |
| CVE-2026-119283 | 5 | 1 | no / si | si / si | no / si |
| CVE-2026-76825 | 6 | 2 | no / si | no / si | no / si |
| CVE-2026-64855 | 6 | 2 | no / si | si / si | no / si |
| CVE-2026-140095 | 6 | 2 | no / si | no / si | no / si |
| CVE-2026-132275 | 6 | 2 | no / si | no / si | no / si |
| CVE-2026-85725 | 6 | 2 | no / si | no / si | no / si |
| CVE-2026-141555 | 6 | 2 | no / si | no / si | no / si |
| CVE-2026-107728 | 6 | 2 | si / si | si / si | si / si |
