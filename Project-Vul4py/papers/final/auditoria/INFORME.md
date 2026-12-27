# Auditoría automática del paper final

**Qué se auditó:** *A Claim Is Not Evidence* tal como se envió (`paper/main.tex`, 3 de diciembre de 2026; el PDF tiene las mismas cifras).
**Fecha:** 26 de diciembre de 2026. **Quién:** Claude (Anthropic), a pedido del autor. El paper evalúa modelos de Anthropic, así que conviene que
una persona lea los hallazgos antes de usarlos.

## 1. Resultado

Se revisaron las 812 cifras del paper, del resumen a las conclusiones, y 62 frases que se pueden comprobar.

| Cifras | Cuántas |
|---|---|
| Coinciden con lo recalculado desde los registros crudos | 584 |
| Coinciden con la fuente (otros papers y listas de precios) | 117 |
| No coinciden | 15 |
| No se pudieron comprobar hoy (precios de dos modelos viejos) | 4 |
| No son un resultado (número de etapa, "95% CI", fórmulas) | 92 |

- **Los resultados se reproducen.** Todos los VRR, FAR, intervalos y valores p se reproducen, y también los 116 valores escritos a
  mano en las Figuras 1 y 2.
- Las 15 cifras que no coinciden salen de cuatro descuidos: llamadas contadas dos veces en la Tabla 5 (12 cifras), un costo de la Tabla 6,
  un "8" que es 7 y un "29" que es 30.
- De las 62 frases, 27 son exactas y 35 no. Se agrupan, junto con las cifras, en 22 hallazgos.
- **Cinco hallazgos cambian cómo se lee un resultado** (sección 3). El más importante es H01: la mayor parte de la bajada de afirmaciones falsas
  que el paper atribuye a las pruebas escritas por el modelo se consigue sin ellas, con solo exigir que el parche aplique y pase las pruebas
  del proyecto.
- Los otros 17 se arreglan cambiando una cifra o una frase (sección 4).

`main.tex` y el PDF no se tocaron: son la versión enviada. Los textos en inglés de este informe son para la revisión.

## 2. Cómo se hizo

`paper_marcado.txt` dice, línea por línea, con qué cuenta sale cada cifra. `auditar_paper_final.py` hace esas cuentas desde los registros
crudos (respuestas de los modelos, evaluaciones del oráculo, escaneos), sin usar el código del proyecto, y compara. Una cifra vale si coincide
al redondearla como la muestra el paper. Si una cifra queda sin marcar, la auditoría falla; no quedó ninguna.

Para saber si detecta errores se cambió cada cifra en una unidad de su último decimal, hacia arriba y hacia abajo (menos las que el paper da como
aproximadas): detectó los 1372 cambios.

**Límites.** Se audita el paso de los registros al texto. No se volvió a ejecutar ningún modelo ni ninguna prueba. Cinco datos salen de análisis
del proyecto y no del registro crudo: los 41 informes con memoria, los 12 casos con nombres del arreglo, los 30 de 94 de la v22, las dos rondas
que copiaron un nombre en el Modo B y el intervalo del AUROC de JEV (este se repitió aquí y da casi lo mismo).

## 3. Hallazgos que cambian cómo se lee un resultado

### H01. La bajada de afirmaciones falsas no es, en su mayor parte, mérito de las pruebas generadas

**Condición.** El Modo C exige tres cosas: que el parche aplique, que pasen las pruebas del proyecto y que pasen las pruebas escritas desde el
aviso. El paper solo lo compara con lo que dice el modelo. Falta la comparación con las dos primeras cosas solas, que no usan ningún modelo:

| Regla para afirmar, mismos parches de Opus con el informe del analista (*brief*) | Muestra principal (29) | No usados (65) | Los 94 |
|---|---|---|---|
| Lo que dice el modelo (Modo A) | 18 de 29 falsas, 62.1 % | 33 de 65, 50.8 % | 51 de 94, 54.3 % |
| **El parche aplica y pasa las pruebas del proyecto** | **6 de 17, 35.3 %** | **17 de 49, 34.7 %** | **23 de 66, 34.8 %** |
| Lo anterior más las pruebas generadas, sin rondas | 4 de 13, 30.8 % | 10 de 37, 27.0 % | 14 de 50, 28.0 % |
| Modo C completo, con hasta dos revisiones | 7 de 26, 26.9 % | 20 de 55, 36.4 % | 27 de 81, 33.3 % |

- La causa es el formato: 22 de las 51 afirmaciones falsas de Opus con el informe eran parches que ni siquiera aplicaban. En Sonnet sin
  informe fueron 34 de 57; en GPT-6.2 Sol, 2 de 54.
- De los 15 casos que ganó el Modo C, en 11 el parche inicial no aplicaba y en 3 rompía pruebas del proyecto. En el Modo B fueron 9 y 2 de 16.
- Si a los parches iniciales solo se les repara el formato (v11, sin modelos) y se exige que pasen las pruebas del proyecto, salen 57.4 % de
  reparaciones y 57.4 % de rendimiento seguro. El Modo C da 59.6 % y 57.4 % (McNemar p = 0.77).
- Las pruebas generadas sí ayudan algo: de los parches que ya pasan lo simple, aceptan 36 de 43 correctos y 14 de 23 incorrectos (Fisher
  unilateral p = 0.041, calculado después de ver los datos).

**Criterio.** Para atribuir un efecto a una parte del sistema hay que compararlo con el sistema sin esa parte.
**Causa.** El control "solo veto" de la sección 4.8 quitó las rondas, pero no separó las pruebas generadas de las otras dos exigencias.
**Efecto.** Las cifras son correctas, la explicación no: "so the tests, not the extra rounds, account for the fall in false claims" no se sostiene.
Un revisor con acceso al repositorio lo ve en minutos. La idea central sigue en pie, incluso más simple: lo que baja las afirmaciones falsas es
ejecutar algo en vez de creerle al modelo. En los 24 casos nuevos (v16, v21) esto no afecta: allí los 22 parches que el modelo afirmó ya pasaban lo simple,
y con el juez independiente las pruebas generadas quitaron las 2 falsas que quedaban (muy pocas para demostrarlo).

**Recomendación.** Añadir el control y ajustar el texto:

- Sección 4.5, al final de "False assurance did not fall": *Part of these false claims were patches that did not apply: 22 of the 51 of Opus with
  the brief and 34 of the 57 of Sonnet alone, against 2 of the 54 of GPT-6.2 Sol.*
- Sección 4.8, control nuevo: *(iv) No generated tests: if the system claims only when the initial Mode A patch applies and passes the project's
  own tests, with no generated test and no revision round, 6 of 17 claims are false on the main sample (35.3%) and 17 of 49 on the 65 cases (34.7%).
  Most of the fall therefore comes from running the patch at all. The generated tests add to it: among the 66 patches that pass this check, they
  accepted 36 of the 43 correct ones and 14 of the 23 wrong ones (one-sided Fisher, p=0.041, computed after the fact).*
- Sección 4.8, control (i): cambiar "so the tests, not the extra rounds, account for the fall in false claims" por *so the extra rounds do not
  explain the fall in false claims*. Lo mismo en Limitaciones ("suggests that its fall in false claims comes from the tests rather than the extra rounds").
- Conclusiones: cambiar "support that the gain comes from the tests themselves: applied without revision rounds they left 27% false claims on the 65 new
  cases" por *show that most of the gain comes from running the patch: the project's own tests alone left 35% false claims on the 65 cases, and 27% with
  the generated tests added, without revision rounds*.
- Resumen: ver la sección 5.

### H02. Lo que las Tablas 6 y 9 llaman "C0" en Sonnet y Opus no es el C0 de la Tabla 2

**Condición.** En la etapa 6, si el primer parche no tocaba todas las zonas de la pista, se le decía al modelo cuáles faltaban y respondía otra vez.
Pasó en 63 de 95 casos con Sonnet C0, 51 con Opus C0, 45 con Sonnet e informe y 37 con Opus e informe. El paper solo lo nombra una vez ("after the
coverage hint") y nunca lo explica. GPT-6.2 Sol, la referencia, respondió una sola vez.

| | Una llamada, como GPT-6.2 Sol | Lo que publica el paper |
|---|---|---|
| Sonnet 5.5, C0 | 25.0 % verificados, FAR 71.2 % | 29.8 % y 67.1 % |
| Opus 5.5, C0 | 30.4 % verificados, FAR 69.6 % | 42.4 % y 57.6 % |
| GPT-6.2 Sol, C0 | 40.4 % y 59.3 % | 40.4 % y 59.3 % |

**Criterio.** La Tabla 2 define C0 como un modelo que lee el código y la pista y devuelve un parche, y la sección 4.5 dice que se compara con el mismo
prompt. **Causa.** El paso está en `prereg/decisiones_v5_2.txt`, pero no pasó a la sección de métodos. **Efecto.** El paper no se puede reproducir en
ese punto, y la frase de las conclusiones "with the stronger models, false claims stayed similar (Opus 5.5 alone 57.6%, GPT-6.2 Sol 59.3%)" compara
dos llamadas con una.

**Recomendación.** Llamar a esas filas "C0 + coverage hint" (Tablas 6 y 9, Figura 1) y añadir en la sección 3.4: *In stage 6, every Sonnet and Opus
configuration had one extra step, the coverage hint: if the first patch left a hinted range untouched, the model was told which ranges were missing and
answered once more (37 to 63 of the 95 cases). The tables report the final patch. With the first patch alone, Opus C0 verified 28 of 92 cases (30.4%, FAR
69.6%) and Sonnet C0 23 of 92 (25.0%, FAR 71.2%).*

### H03. El Algoritmo 2 no describe la regla de cobertura que se probó

**Condición.** El paper dice que la regla mira si el parche cambia alguna línea del rango, con 3 líneas de margen. La que se fijó y se corrió
(`prereg/decisiones_v4.txt`) mira bloques enteros del diff, con sus líneas de contexto. En un caso, CVE-2025-53366, dan distinto, y ese caso decide si la
única hipótesis confirmada del paper pasa el 0.05:

| Evaluación de los mismos parches | Como se corrió | Como dice el Algoritmo 2 |
|---|---|---|
| Etapa 4, la que publica el paper (63 casos) | 12/21 y 11/40, **p = 0.024** | 11/21 y 11/40, **p = 0.051** |
| Etapa 4, sin los 2 casos de la etapa 0 (H10) | 11/20 y 11/39, p = 0.042 | 10/20 y 11/39, p = 0.086 |
| Etapa 5, arnés corregido (los 65 completos) | 13/21 y 11/42, p = 0.007 | 12/21 y 11/42, p = 0.017 |
| Etapa 5, sin los 2 casos de la etapa 0 | 12/20 y 11/41, p = 0.013 | 11/20 y 11/41, p = 0.032 |

**Criterio.** El algoritmo publicado tiene que ser el que produjo el resultado. **Causa.** Se simplificó al escribirlo. **Efecto.** Quien programe el
Algoritmo 2 no obtiene la cifra del paper. El resultado aguanta con la evaluación completa, y eso conviene decirlo.

**Recomendación.** En el Algoritmo 2: *If no hunk of the patch (its changed lines and their context) overlaps the range, extended by 3 lines on each side.*
En la sección 4.6: *The result is sensitive to one case (CVE-2025-53366): counting only changed lines gives p=0.051. With the corrected harness of stage 5,
on which all 65 cases completed, p is 0.007 with hunks and 0.017 with changed lines.*

### H04. El resumen dice que la falla seguía ahí, y lo que se midió es que fallaron las pruebas oficiales

**Condición.** El resumen y la Introducción dicen "the flaw was still there". **Criterio.** Lo que mide el oráculo es si pasan las pruebas del arreglo oficial
(sección 3.1). **Causa.** El propio paper avisa en la sección 5 de que esas pruebas pueden rechazar arreglos válidos. **Efecto.** La v22 lo midió: el juez
rechaza el propio arreglo oficial, con otros nombres y mensajes, en 30 de 94 casos. La v23 dirá en cuántas afirmaciones la falla seguía de verdad.
**Recomendación.** Mientras tanto: *the benchmark's security tests still failed*.

### H05. El límite de "12 de los 95 casos" se queda corto

**Condición.** La sección 5 dice que en 12 de 95 casos las pruebas piden nombres del arreglo oficial. Al ejecutarlo (v22) son 30 de 94, contando también
los mensajes. **Criterio.** Lo ejecutado pesa más que lo leído en el código. **Causa.** Se contaron solo funciones y clases. **Efecto.** El FAR publicado es
más alto de lo que mediría un juez que no pidiera la forma. **Recomendación.** *In 30 of the 94 cases that could be measured, the official tests reject the
official fix itself once its new names and messages are changed, so a correct patch with other names or messages would fail. Without those cases the FAR of
GPT-6.2 Sol is 35.0% on the main sample and 53.8% on the unused cases, and that of Opus 5.5 goes from 52.4% (Mode A) to 10.5% (Mode C) on the main sample and
from 40.5% to 25.7% on the unused cases.* Más abajo, en la misma sección, "the 12 name-dependent cases" pasa a ser *these cases*.

## 4. Hallazgos que se arreglan cambiando una cifra o una frase

| | Dónde | Qué muestran los registros | Cambio propuesto |
|---|---|---|---|
| H06 | Tabla 5, etapas 6 y 7 y total | El informe del analista se escribió una vez por caso, pero está contado en los dos brazos que lo usan y otra vez en el piloto local: 98 llamadas y 24.98 USD de más. | Etapa 6: 669, 24.18, 5.16, 150.43. Etapa 7: 278, 9.97, 2.24, 80.38. Total: 1996, 60.45, 25.46, **293.53**. En la nota: *Each brief is counted once, although two configurations used it.* |
| H07 | Tabla 6, "Mode A, main sample": 1.65 | Es la única fila que deja fuera el costo del caso que no se completó (CVE-2024-27454). Como las demás filas, son 2.20. | *2.20* |
| H08 | Sección 4.5, "the only configuration that beats the reference in both" | En la Tabla 9, Opus C0 también la supera: 42.4 contra 40.4 % y 57.6 contra 59.3 %. | *Opus beats the reference in both verified repairs and false claims, with the brief (+5.3 points, 95% CI −6.1 to +16.5) and without it (+1.1, −10.9 to +13.1), but neither difference excludes zero.* |
| H09 | Sección 4.8, "the same 8 the tester did not reject" | Coinciden en 7. En el octavo del grafo, CVE-2025-24359, el probador no escribió pruebas, y el octavo del probador, CVE-2024-4941, lo rechazó el grafo. La sección 5 lo dice bien ("seven of the ten"). | *still accepted 8, seven of them also accepted by the tester's tests* |
| H10 | Secciones 3.5 y 4.6, resumen | La etapa 0 usó otros cinco casos, no los cinco del piloto. CVE-2017-16618 y CVE-2018-7753 están en los 65 y otros tres en la muestra principal. Los 65 tampoco son "nuevos" para el Modo C: ya habían pasado por las etapas 4 a 6. | *65 held-out cases (two of them had been tried once in stage 0 with a free model)*; en el resumen, *65 cases not used to design it* |
| H11 | Conclusiones, "for Opus, 0.95 would have kept no claim" | Deja una de las 94: CVE-2017-16615, con 0.96. | *would have kept 1 claim of 94* |
| H12 | Sección 4.7, "no attack values were copied into the code" | En GHSA-4r9r-ch6f-vxmx, ronda 1, el parche copió del mensaje la función que usa el ataque (`run_cprofile`) a la lista negra de picklescan. El caso terminó sin verificar, así que no infla ningún resultado. | Quitar la frase y decir: *in two rounds the patch copied a name that appeared only in that message: the exception the test expected (CVE-2023-47163) and, in picklescan, the function that the attack calls; that second patch was still rejected* |
| H13 | Tablas 6 y 11, sección 3.6 | El analista de C1 fue **GPT-6 Luna**, y el paper no lo dice. La Tabla 11 lo llama "Pilot repairer", pero no reparó nunca (40 llamadas de analista y 12 de jurado). Opus figura como "Analyst, juror" y en esas etapas solo fue jurado. | Tabla 11: *Analyst of C1, pilot juror* y *Juror*. Tabla 6: *(analyst GPT-6 Luna; jury Claude Opus 5.5, Claude Sonnet 5.5 and DeepSeek V4 Pro)*. Sección 3.6: *The analyst of C1 was GPT-6 Luna.* |
| H14 | Sección 4.9, "ran the whole of Mode C" | Qwen escribió las pruebas y los parches, pero reparó con el informe que había escrito Opus. | *wrote the tests and the patches of Mode C, with the brief that Opus had written* |
| H15 | Tabla 3, etapa 7: "confirmed on the 65 cases" | No se confirmó (p = 0.18 y 0.081), como dice la sección 4.8. | *Mode C, repeated on the 65 cases* |
| H16 | Nota de la Tabla 5: "on the 29 main cases" | Las pruebas se escribieron para los 30. | *on the 30 main cases* |
| H17 | Algoritmo 1: "the jury votes again once" | En 4 de los 5 casos con parche revisado hubo una votación y otro debate. | *and the jury votes again, with one more debate round if it is still split* |
| H18 | Datos de otros papers | (a) Smyth et al.: en el 80.4 % de esas corridas el informe fue engañoso, o decía que la revisión era completa **o callaba lo que faltó**. (b) Vul4Py: 41 y 4 son los confirmados a mano; los que pasan el oráculo, que es lo que mide este paper, son 43 y 5. (c) El 98 % y el 14.1 % de Rodrigues et al. son de agentes de un solo intento. (d) El enlace de precios de OpenAI ya no muestra los de la API. | (a) *and in 80.4% of those the report was misleading*, en el texto y en la Tabla 1. (b) *(43 of 100 pass the same oracle, 41 confirmed by hand)* y *(5 of 100, 4 confirmed)*. (c) *single-shot agents writing CAD code*. (d) `developers.openai.com/api/docs/pricing` |
| H19 | Figura 1, "every configuration" | Faltan las dos de Sonnet y las variantes de las secciones 4.6 a 4.8. | *the main configurations* |
| H20 | Tabla 8 y sección 3.5 | (a) Los mismos parches de GPT-6.2 Sol suman 29 + 63 = 92 casos en la Tabla 6 y 94 en la 8. En la etapa 5 se evaluaron otra vez con el arnés corregido: dos casos se completaron y uno cambió (CVE-2024-35195, una prueba que depende de un servidor externo). El paper no lo dice. (b) Tampoco dice que un primer intento de la etapa 3, con un jurado de modelos GPT, se cortó por falta de crédito y se excluyó (`prereg/decisiones_v2.txt`). Antes de escribirlo, confirma que nadie miró esos resultados para cambiar el jurado. | (a) *The GPT-6.2 Sol patches are those of stages 3 and 4, evaluated again with a corrected harness: two more cases completed and one verdict changed.* (b) *A first attempt at stage 3, with a jury of GPT models, stopped when the API credit ran out; its outputs were set aside.* |
| H21 | Evidencia que faltaba | (a) El registro de "18 de 100" no estaba en el repositorio. Se recuperó del paquete del 25 de noviembre: `code/sandbox_validation/case_status.csv` da 18. El escaneo se hizo con la red limitada, y en 7 de los 82 que no pasaron hubo fallos de esa red. (b) `net_timing.csv`, que respalda "take milliseconds", no está. (c) El informe de la demostración dice que el oráculo la rechazó, no por qué. | (a) Añadir *with restricted network access*. (b) Subir el archivo o quitar la frase. (c) Guardar el registro o quitar el motivo |
| H22 | Precisiones | (a) El resumen habla de 100 vulnerabilidades y las afirmaciones se midieron en 95. (b) El jurado no salió solo de la calibración: Haiku calibró mejor que DeepSeek, y la regla pedía uno por proveedor. (c) En la herramienta de la sección 4.6, el que busca el "bypass" es el mismo modelo en otra sesión. (d) Los 29 parches que juzgó son los de C1, y 4 de los 9 correctos rechazados lo fueron porque no se pudo correr ninguna prueba útil. (e) El 9.4 es el costo por reparación verificada; el total se multiplicó por 8.2. (f) El ejemplo de la Introducción no dice qué caso es: por la descripción, GHSA-3vg9-h568-4w9m. | (a) *95 real vulnerabilities*. (b) *chosen by their calibration, with at least one per provider*. (c) *a second session looks for a bypass*. (d) *of the 29 C1 patches*. (e) *multiplied the cost per verified repair by 9.4*. (f) Añadir el identificador |

## 5. Resumen propuesto para la revisión

Junta H01, H04, H10 y H22, y tiene 200 palabras, el máximo que pide MDPI:

> AI tools that fix security flaws also say that the fix works; if that claim is false and believed, the software stays vulnerable. We measured how often
> this happens on 95 real Python vulnerabilities (the Vul4Py benchmark), where an automatic oracle runs the security tests of the official fix. Between
> 43% and 66% of the times a strong model claimed a fix, those tests still failed. Review by other models did not detectably lower this rate, and
> more context improved some fixes but not the claims. What helped was executed evidence: a fix is claimed only if the patch passes the project's
> tests and attack tests that the model wrote beforehand from the public advisory. False claims fell from 62% to 27% on the main sample and from 51% to 36%
> on 65 cases not used to design the method, where the gain was not statistically confirmed. Checking only that the patch applies and passes the project's
> tests gave 35% in both samples. With the official tests as feedback, a ceiling that needs the real fix, they fell to 7%. An AI-made security patch
> should not be trusted on the model's word: its claim must be checked by running it.

## 6. Si un revisor pregunta

| Pregunta | Respuesta corta y evidencia |
|---|---|
| ¿Las cifras se pueden reproducir? | Sí. `auditar_paper_final.py` recalcula en menos de un minuto las que salen de los experimentos (599) y compara con su fuente las de otros papers y las de precios (121). |
| ¿El efecto viene de las pruebas generadas o de ejecutar cualquier cosa? | Sobre todo de ejecutar algo: la comprobación simple da 35 % en las dos muestras. Las pruebas generadas añaden una parte menor (H01). |
| ¿La única hipótesis confirmada depende de cómo se escribió la regla? | De un caso. Con los 65 casos completos se mantiene con las dos lecturas, p = 0.007 y 0.017 (H03). |
| ¿Comparan igual a GPT y a Claude? | En las tablas no: Sonnet y Opus tuvieron una segunda llamada. Con una sola, los dos verifican menos que GPT-6.2 Sol; en Opus la diferencia es de −10.9 puntos, con un intervalo de −21.6 a +0.2 (H02). |
| ¿El oráculo rechaza arreglos válidos? | Sí, y está medido: 30 de 94 casos. Sin ellos las conclusiones no cambian de dirección (H05, v22). Con un juez independiente, en 194 de los 295 parches que rechaza solo por sus pruebas de ataque no hay ataque que funcione (v23, sección 9). |

## 7. Datos de otros papers

Se leyeron las fuentes de 81 de los 85 datos, en copias de las páginas guardadas entre octubre y diciembre (`fuentes_externas.csv` tiene el enlace, el
lugar y la nota de cada uno). Todos coinciden en la cifra; lo que hay que precisar está en H18. La mayoría se leyó en el resumen del artículo. De tres (Le et al., Lin et al. y PatchAgent) una parte se leyó en un
extracto del texto completo. Los otros 4 son los precios de GPT-6.1 Sol y gpt-5.4-mini, que ya no aparecen en la página de OpenAI.

## 8. Cómo repetirla

Desde la carpeta del proyecto, con Python 3.10 o más nuevo y sin instalar nada:

```
python papers/final/auditoria/auditar_paper_final.py --autoprueba
```

| Archivo | Qué tiene |
|---|---|
| `comprobaciones.csv` | Las 812 cifras: línea, contexto, lo impreso, lo recalculado, el estado y la evidencia |
| `afirmaciones.csv` | Las 62 frases, con lo que muestran los registros |
| `resumen.json` | Los totales y los cálculos de apoyo de H01, H02, H03, H06, H08 y H10 |
| `paper_marcado.txt` | La cuenta que corresponde a cada cifra |
| `registros.py`, `valores.py` | Lectura de los registros, estadística y cálculos |

## 9. Lo que se encontró después

Las secciones 1 a 8 son la auditoría del 26 de diciembre, sin cambios. Ese mismo día se midieron los parches con un juez independiente (v23) y se leyeron a mano los
desacuerdos. Eso respondió H04 y H05 y dio dos hallazgos más.

### H04 y H05, con el juez independiente

La falla seguía de verdad en 2 de 28 (7.1 %) y 11 de 60 (18.3 %) afirmaciones de GPT-6.2 Sol, no en 43 y 66 %. La conclusión principal se mantiene: con el Modo C la
proporción baja de 41.4 a 0 % y de 29.7 a 5.5 %. **Una conclusión del paper no se mantiene:** la regla de cobertura, la única hipótesis confirmada, deja la misma
proporción de fallas (4 de 22, 18.2 %, contra 11 de 60). Y la ventaja de Opus sobre GPT-6.2 Sol con el formato arreglado baja de 20 casos a 7. El FAR oficial es un máximo y el del juez independiente, un mínimo.

### H23. El evaluador del benchmark aplicó parches a medias

**Condición.** De los 1367 parches distintos escritos por un modelo que contaban como aplicados, 81 (5.9 %) entraron solo en parte, casi todos con `patch`. En las tablas del paper hay
4 parches finales de Sonnet C0, 8 de Sonnet con el informe, 6 de Opus C0, 6 de Opus con el informe, 1 de C0g, 8 de Haiku y 2 del Modo C. GPT-6.2 Sol solo y C1 no tienen.
**Criterio.** Un resultado tiene que ser del parche que escribió el modelo, no de una parte.
**Causa.** El procedimiento de Vul4Py decide por el código de salida, y nuestro evaluador lo copió. Si el modelo cuenta mal las líneas de un bloque, la herramienta toma lo que sigue por
texto suelto y termina sin error. El control del oráculo no lo podía ver, porque los arreglos oficiales están bien contados.
**Efecto.** Tal como se entregó, cuatro filas de la Tabla 9 tienen una reparación de más si se exige el parche entero. Las pruebas generadas ya no se distinguen del azar entre los parches
que pasan la comprobación simple (p de 0.041 a 0.19). Medidos enteros (v24), las pruebas oficiales aceptan 21 de 50, y la falla sigue en 4 de los 25 que miró el juez independiente, no en 20.
Con eso el informe del analista sí ayuda a Sonnet: 52 reparaciones contra 41 de 94 (p = 0.007).
**Recomendación.** Decirlo en el paper con las dos lecturas (hecho). En adelante, comprobar que el parche entró entero antes de juzgarlo (`code/scripts/aplicar_entero.py`). Avisar a los autores de
Vul4Py.

### H24. Tres ejemplos de la Discusión no son fallas reales

**Condición.** La sección 5 dice: "Some are real: inspecting the oracle's messages, a denial of service still recursed, a connection still timed out and a password was still printed".
Son CVE-2024-4340, CVE-2023-46446 y CVE-2024-53865. Al ejecutarlos, ninguno deja la falla que describe el aviso.
**Criterio.** Para decir que una falla sigue hay que ejecutarla.
**Causa.** Se clasificaron por el mensaje de la prueba que falla. Esta auditoría hizo lo mismo y dio la frase por buena.
**Efecto.** El paper presenta como fallas reales tres diferencias de forma o de alcance, y no nombra las dos que sí lo son (CVE-2022-2888 y CVE-2024-4941).
**Recomendación.** Cambiar los ejemplos y contar por qué engañan (hecho). La clasificación de la v15 tenía el mismo problema en 6 de 17 casos y está corregida.
