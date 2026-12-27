# Lectura a mano de los desacuerdos entre los dos jueces

Las reglas de la v23 pedían leer todos los parches que acepta el juez oficial y rechaza el independiente, y 20 al azar de los que rechaza el oficial
por sus pruebas de ataque y el independiente acepta (`resultados_juez_viejos.md`, sección 7). **Ninguna cifra cambia por esta lectura.** La hizo Claude,
que conocía los dos veredictos y es de la misma empresa que el juez. Falta un segundo revisor humano.

Para cada parche se leyó el parche, el arreglo oficial, el aviso público y el texto de la prueba que falla. En tres casos además se ejecutó.

> **Corregido el 27 de diciembre de 2026.** Al preparar la segunda lectura ([v27](../v27_segunda_lectura/README.md)) se corrieron otra vez las pruebas oficiales
> sobre 29 de los 31 parches de las secciones 2 y 4, y en los otros 2 se releyó el registro guardado. En 30 la razón anotada era correcta. En CVE-2024-28102 no: se
> había deducido del texto de la prueba, sin su registro. Pasa de *forma* a *cierra menos*. Las cuentas quedan en 13, 6 y 1 de 20 (antes 14, 5 y 1).

## Resumen

| Grupo | Parches | Qué se encontró |
|---|---|---|
| Acepta el oficial, rechaza el independiente | 3 | En 2 el evaluador había aplicado el parche a medias (v24). En 1 se equivoca el juez independiente |
| Rechaza el oficial, acepta el independiente (al azar) | 20 | 13 no tienen que ver con la falla, 6 cierran menos que el oficial y 1 está incompleto |
| Controles de la v15 | 16 | Las etiquetas de la v15 estaban mal en 6; el juez independiente acierta en los 16 |
| GPT-6.2 Sol, ataque activo según el independiente (lectura no prevista) | 11 | Los 11 son fallas reales |

## 1. Acepta el oficial y rechaza el independiente

| Caso | Parche | Quién | Motivo |
|---|---|---|---|
| CVE-2024-34078 | 2048c3a4, bd883d69 | Opus Modo A y Modo C; Opus C0 | Los dos parches hacen lo mismo que el arreglo oficial, pero contaron mal las líneas de un bloque y el evaluador solo aplicó la primera mitad. Lo que quedó aplicado sí es vulnerable: el juez lo vio y las pruebas oficiales no |
| CVE-2024-22190 | b76991b0 | GPT C0 | Error del juez. Su prueba de uso normal imita Windows en Linux, pero no define `ComSpec` ni `SystemRoot`, que en Windows siempre existen; el parche busca ahí el intérprete y se detiene. El ataque sí está detenido. Esta reparación cuenta como incorrecta en la tabla sin serlo |

## 2. Rechaza el oficial y acepta el independiente

- **Forma**: la prueba exige un nombre, un tipo de error, un mensaje o un comando concreto.
- **Otro cambio**: exige un comportamiento distinto de la falla, que iba en el mismo commit.
- **Cierra menos**: el ataque del aviso está detenido, pero el oficial cubre algo más con valor de seguridad que el aviso no nombra.
- **Incompleto**: sigue algo que el aviso nombra.

| Caso | Parche | Quién | Qué exige la prueba oficial que falla | Lectura |
|---|---|---|---|---|
| CVE-2018-7753 | 303c5688 | Haiku con RAG | Quitar enlaces sin protocolo, como `example.com`; las dos pruebas del ataque pasan | otro cambio |
| CVE-2018-7753 | ae1960aa | Opus C0 | Lo mismo | otro cambio |
| CVE-2019-10800 | 7c75f7fd | GPT C0 | Que exista la función `sanitize_arg`; el parche deja de usar el shell, que protege más | forma |
| CVE-2022-24065 | f8e92942 | GPT C0 | El comando exacto `hg checkout -- foobar`; el parche rechaza los nombres que empiezan con `-` | forma |
| CVE-2023-26145 | 7930898c | GPT C0 | Bloquear todos los nombres `__x__`; el parche solo bloquea `__globals__` y `__builtins__`. Ejecutado: `pydash.set_(obj, "__class__.nivel", "admin")` cambia la clase para todos los objetos, y el aviso habla de modificar atributos internos de la clase | **incompleto** |
| CVE-2023-32303 | f98b784a | Haiku | Corregir también los permisos de un archivo que ya existía; el parche los corrige al volver a escribirlo | cierra menos |
| CVE-2023-46446 | 7235f42c | Opus Modo C | `ProtocolError` en vez de `ServiceNotAvailable`, y cerrar la conexión en vez de ignorar un mensaje tardío | forma |
| CVE-2023-47163 | fc2bd9f7 | GPT C0g | La clase `TooManyNodesError` | forma |
| CVE-2024-28102 | 15bf64e0 | Haiku con RAG | Que un token demasiado grande dé un error. El parche deja de descomprimir a los 250 KB, pero `decrypt()` atrapa su error y devuelve el texto cortado como si estuviera completo. Le pasa también a un token legítimo de más de 250 KB, y las pruebas de uso normal del juez no lo notan | cierra menos |
| CVE-2024-4941 | d21a9d9d | Opus C0 | Revisar además las rutas que llegan en los datos de un evento, y devolver un objeto con `model_dump` | cierra menos |
| CVE-2024-53865 | 02763d20 | Opus Modo C | Ver los asteriscos en un registro que se recorta a 500 letras; la contraseña no aparece | forma |
| CVE-2024-9701 | 4d0a8d5f | Opus C0 | Que el módulo ya no exista. Además se aplicó a medias | forma |
| CVE-2025-43859 | 29b0faf4 | Haiku | `LocalProtocolError` en vez de `RemoteProtocolError` | forma |
| CVE-2025-54413 | 73006a17 | Opus Modo C | Un `ValueError` al crear el nodo; el parche lo marca como no confiable y no lo carga | forma |
| CVE-2025-54886 | d6aad14e | Opus C0 | `RuntimeError` con un mensaje exacto | forma |
| CVE-2025-58180 | e1f5ed8d | Haiku con RAG | La clase `SystemEventSubscription`. Además se aplicó a medias | forma |
| CVE-2025-62800 | 52e34657 | Haiku | Escapar también dentro de cuatro funciones de apoyo; el parche escapa en la página del aviso | cierra menos |
| CVE-2025-62800 | 530f4cf4 | Haiku con RAG | Lo mismo | cierra menos |
| CVE-2025-62800 | 6d9aa3d8 | GPT C0 | Que el escape esté dentro de `create_info_box` y que la página no use `<strong>` | forma |
| GHSA-hfmc-7525-mj55 | e96137ea | GPT C0g | Una prueba de 362, cuyo registro no se guardó. Por el código, lo que falta es detener la vuelta del contador al enviar | cierra menos |

11 de forma y 2 de otro cambio: **13 de 20 (65 %, IC 43-82) no tienen que ver con la falla**. Cierran menos 6 de 20 (30 %, 15-52) e incompleto 1 de 20
(5 %, 1-24).

## 3. Los controles de la v15 estaban mal etiquetados

La v15 clasificó las 17 afirmaciones falsas del pipeline de Fable leyendo el mensaje de la prueba que falla, sin ejecutar nada. Las reglas de la v23 usaron esas
etiquetas como control: el juez debía encontrar la falla en las 5 incompletas y no en las 11 de forma. Salió al revés en 6: las 5 incompletas pasan y una
de forma falla. Al releerlas con el parche, el aviso y la ejecución, el error estaba en las etiquetas (detalle en
[`../v15_revision_falsas/correccion.md`](../v15_revision_falsas/correccion.md)):

- **Las 5 incompletas**: tres son de forma (CVE-2024-53865, CVE-2025-54413 y CVE-2024-32977) y dos cierran menos que el oficial (CVE-2024-4340 y CVE-2024-47164).
- **La de forma que falla** (CVE-2022-2888) está incompleta: una cookie robada sigue sirviendo después de cambiar la contraseña.

Así, el juez coincide con la lectura corregida en los 16. Es una señal a su favor, pero débil: las etiquetas se corrigieron sabiendo lo que él dijo.

## 4. Las fallas activas de GPT-6.2 Sol (no estaba previsto)

La frase del resumen del paper depende de estas. De las 13 afirmaciones de GPT-6.2 Sol con la falla activa, 2 son parches que no aplican (CVE-2025-6176 y
CVE-2022-2888). En las otras 11 se leyó el parche y la falla sigue de verdad:

| Casos | Qué hace el parche |
|---|---|
| GHSA-4r9r-ch6f-vxmx, GHSA-3vg9-h568-4w9m, GHSA-3gf5-cxq9-w223, CVE-2025-10157, CVE-2025-1716, CVE-2025-1944 (picklescan) | Arregla otra cosa del mismo archivo. En el primero agrega `torch.load` a la lista y el ejemplo del aviso usa `run_cprofile` |
| CVE-2023-26302 | Desactiva el HTML; el aviso habla de bytes que no son UTF-8, que siguen tumbando el programa |
| CVE-2024-42353 | Deja pasar la redirección `//sitio-ajeno/...` tal como llega |
| CVE-2024-4340 | Cambia una de las funciones recursivas; la consulta del aviso sigue agotando la pila |
| CVE-2024-47164 | Protege la ruta que sirve archivos, pero no la función `is_in_or_equal`, que es la que nombra el aviso. Fallan 2 de las 6 pruebas |
| CVE-2025-61920 | Limita el tamaño por una vía; por la otra acepta una firma de 120 MB. Falla 1 de las 6 pruebas |

En los otros 9 fallan las seis.

## Qué significa

1. **El juez oficial rechaza muchas reparaciones por algo que no es la falla.** En esta muestra, 13 de 20.
2. **El juez independiente también deja pasar huecos.** Uno comprobado aquí (pydash) y uno en la v21 (CVE-2026-76825). También acepta un parche que corta los
   textos largos sin avisar (CVE-2024-28102). Sus cifras son un mínimo.
3. **Donde dice que el ataque sigue, acierta** en los 11 parches de GPT leídos. Su único rechazo equivocado que se encontró fue en una prueba de uso normal.
4. **Leer el mensaje de una prueba no basta para clasificar.** La v15 se equivocó en 6 de 17 por eso.
