# Cambios de la versión corregida

Compara el paper enviado (`papers/final/paper/main.tex`, 3 de diciembre de 2026) con `revision/paper/main.tex`.
El enviado y su PDF no se tocaron.

- `cambios_marcados.pdf` muestra todo: rojo = quitado, azul = nuevo. En tablas y algoritmos solo se marca en azul lo nuevo; las notas al pie
  de las tablas y las figuras no llevan marca.
- Los códigos H01 a H24 son los de `../auditoria/INFORME.md` (H23 y H24 aparecieron después, su sección 9). Los códigos X1 a X12 son cosas que
  aparecieron al preparar la revisión; X12 es el juez independiente. X13 a X16 son lo que se agregó el 27 de diciembre: los casos nuevos, los modelos más
  nuevos y dos corridas planeadas. La versión sin X13 a X16 está en el commit c3801c5.
  X17 es un defecto nuestro que apareció el 29 de diciembre.
- De dónde sale cada cifra: `auditoria/paper_marcado.txt` (la cuenta) y `auditoria/comprobaciones.csv` (impreso, recalculado y registro).
  Cada frase comprobada, con su línea y el hallazgo que corrige: `auditoria/afirmaciones.csv`.

## 1. Lo que cambia el mensaje del paper

1. La mayor parte de la bajada de afirmaciones falsas no necesita pruebas generadas: con solo exigir que el parche aplique y pase las pruebas
   del proyecto quedan 35 % en las dos muestras (H01).
2. Las pruebas generadas añaden algo (28 % en los 94 casos), pero las revisiones lo devuelven a 33 %. El Modo C completo no es más fiable que la
   comprobación simple (34.8 %); lo que gana son reparaciones, y un programa que solo arregla el formato del diff consigue casi las mismas
   (60.6 contra 59.6 %) (H01).
3. Con GPT-6.2 Sol, cuyos parches casi siempre aplican, la comprobación simple casi no ayuda: de 59 % a 55 % (H01).
4. Con una sola llamada, Sonnet y Opus reparan menos que GPT-6.2 Sol (en Opus el intervalo llega justo al cero). Con el formato del diff arreglado,
   Opus lo supera con claridad según las pruebas oficiales (58 contra 38 de 92). El informe del analista deja de ayudar a Opus, pero ayuda a Sonnet: 52 contra
   41 de 94 (p = 0.007) (H01, H02, H23).
5. Las pruebas oficiales rechazan el propio arreglo oficial, con otros nombres o mensajes, en 30 de 94 casos. "Falso" significa "no pasó las
   pruebas oficiales", no "la falla sigue ahí" (H04, H05).
6. **Con pruebas de ataque independientes quedan muchas menos fallas que afirmaciones falsas.** Cuando GPT-6.2 Sol afirma un arreglo, la falla sigue en
   7.1 y 18.3 % de los casos, no en 43 y 66 % (X12).
7. **Lo principal se mantiene con ese juez:** ejecutar el parche también baja las fallas, de 41 a 0 % y de 30 a 5 % con el Modo C (X12).
8. **Una cosa no se mantiene y otra pierde fuerza.** La regla de cobertura deja la misma proporción de fallas (18.2 contra 18.3 %). Y la ventaja de Opus sobre
   GPT-6.2 Sol con el formato arreglado baja de 20 casos a 7: 76 contra 69 arreglos bien hechos en los mismos 89 casos (p = 0.065) (X12).
9. El evaluador del benchmark aplicó a medias 81 de 1367 parches y los contó como aplicados. Las tablas cambian poco, pero en los casos viejos ya no se puede
   decir que las pruebas generadas distingan los parches que pasan la comprobación simple: p pasa de 0.041 a 0.19 (H23).
10. **En 24 casos nuevos, arreglados después del corte de entrenamiento, las pruebas oficiales rechazan dos tercios de lo que afirma el Modo C con Fable 5.2, y no hay
    ataque que funcione contra ninguna de esas afirmaciones** (X13). La hipótesis que habíamos escrito (90 % correctas) quedó rechazada, y el paper lo dice.
11. **En esos casos las pruebas generadas sí sirven, y se comprobó con un plan escrito antes.** Con Opus 5.5, Sonnet 5.5 y Haiku 5.5, la falla queda en 42.9 % de las
    afirmaciones con la palabra del modelo, en 27.1 % con las pruebas del proyecto y en 1.8 % con el Modo C (X16).
12. El juez independiente nota casi todo lo que el aviso nombra (96 %) y dos tercios de lo que cierra el arreglo oficial (X15).

La idea central sigue igual: lo que baja las afirmaciones falsas es ejecutar el parche, no pedirle otra opinión a un modelo.

## 2. Los 24 hallazgos

### H01. Qué parte aporta cada exigencia del Modo C

- **Dónde:** resumen; contribuciones 2 y 3; 3.4 ("Controls added afterwards"); Tablas 3, 6, 9 y 10; Figura 1; 4.5 ("The format of the diff");
  4.8 ("What each part of Mode C adds"); 5 ("What did not work", "What worked", "Limitations"); 6.
- **Decía (4.8):** "so the tests, not the extra rounds, account for the fall in false claims". **(6):** "support that the gain comes from the tests
  themselves".
- **Dice:**
  - 4.8, solo las pruebas del proyecto: 6 de 17 falsas (35.3 %) y 17 de 49 (34.7 %). "Most of the fall in false claims therefore comes from running
    the patch at all." También avisa que esa regla no puede quitar una afirmación correcta, porque el oráculo exige las mismas pruebas.
  - 4.8, más las pruebas generadas: 30.8 % y 27.0 %. Aceptan 36 de 43 parches correctos y 14 de 23 malos (p = 0.041), pero sin cuatro
    que se habían aplicado a medias son 35 de 42 y 14 de 20 (p = 0.19): "we cannot say that these tests tell the remaining patches apart" (H23).
  - 4.8, más las revisiones: 18 afirmaciones correctas y 13 falsas de más; de 28.0 % vuelve a 33.3 %.
  - 4.8 y 4.5, solo el formato del diff arreglado, sin modelos: 60.6 % de rendimiento seguro en los 94 casos (Modo C, 57.4 %), y Opus C0
    58 contra 38 de GPT-6.2 Sol (p < 0.001). El informe pierde su ventaja en Opus (57 con él, 58 sin él) y ayuda a Sonnet (52 contra 41). Estas
    cifras cuentan enteros los parches que habían entrado a medias (H23).
  - 6: "The project's own tests alone left 35% false claims in both samples, so most of the fall comes from running the patch at all."
- **Tabla 10:** pasa de 3 filas a 11, con las dos muestras y sus intervalos. **Tabla 6 y Figura 1:** filas del control nuevo, con †.
- **Evidencia:** `v7_evidence_loops` (registros_modoC y modoC65), `v11_reeval_formato/reeval.tgz`, `v5_rag/main/c0`.

### H02. La pista de cobertura y las cifras con una sola llamada

- **Dónde:** Tabla 2 (fila nueva "C0 + coverage hint"); 3.4 ("Coverage hint"); Tablas 6 y 9; Figura 1; 4.5; 6.
- **Decía:** no explicaba el paso; las Tablas 6 y 9 lo llamaban "C0". En 6: "Opus 5.5 alone 57.6%, GPT-6.2 Sol 59.3%".
- **Dice (3.4):** "If the first patch left a hinted line range untouched, the model was told which ranges were missing, and nothing else, and it answered
  once more. This happened in 37 to 63 of the 95 cases". La Tabla 9 tiene una columna con el primer parche: Sonnet 25.0 / 71.2 % y 26.6 / 72.8 %,
  Opus 30.4 / 69.6 % y 41.9 / 58.1 %. En 4.5: con una llamada, Opus repara 10.9 puntos menos que GPT-6.2 Sol (IC −21.6 a +0.2) y Sonnet 16.3 menos
  (−26.9 a −5.2). En 6: 69.6 % contra 59.3 %, "with one call each".
- **Evidencia:** `v6_newer_models_modeA/registros_v52_modoA.tgz` (grupos `__initial`).

### H03. El Algoritmo 2 y la sensibilidad de la regla de cobertura

- **Dónde:** Algoritmo 2; 4.6 ("How sensitive is this result?"); Figura 3.
- **Decía:** "the patch changes no line inside the range (allowing 3 lines of margin)".
- **Dice:** "no hunk of the patch (its changed lines and their context) overlaps the range, extended by 3 lines on each side". En 4.6: depende de
  CVE-2025-53366 (p = 0.051 si se cuentan solo las líneas cambiadas); con los 65 casos completos, 0.007 y 0.017; sin los dos casos de la etapa 0,
  0.042, 0.086, 0.013 y 0.032.
- **Evidencia:** `prereg/decisiones_v4.txt`, `v4_evigate_confirmation/confirm/c0`, `v5_rag/main/c0`.
- **Corrección al INFORME:** su tabla de H03 pone p = 0.043 en "Etapa 4, sin los 2 casos". El valor es 0.0425 (0.04246), que se redondea a 0.042.

### H04. Lo que mide el oráculo

- **Dónde:** resumen; primer párrafo; 3.2; primer párrafo de 6.
- **Decía:** "the flaw was still there"; en 6, "patches that broke nothing but did not stop the attack".
- **Dice:** "For 43% to 66% of a strong model's claims, the security tests of the official fix still failed. Those tests also reject valid fixes: with
  independent attack tests, the flaw remained in 7% to 18%." En 3.2: "That is not the same as knowing that the flaw is still there". Es exacto: en las 52 afirmaciones falsas de GPT-6.2 Sol fallaron las pruebas de ataque.
- **Evidencia:** `v3_main/final/c0`, `v4_evigate_confirmation/confirm/c0`.

### H05. El arreglo oficial con otros nombres y mensajes

- **Dónde:** contribución 4; sección nueva 4.9 con la Tabla 11; 4.5 ("Memorization"); 5; 6.
- **Decía:** "in 12 of the 95 cases the exploit tests use functions or classes that exist only in the official fix".
- **Dice (4.9):** las pruebas oficiales rechazan el arreglo cambiado en 30 de 94 casos (31.9 %, IC 23.4 a 41.9): 19 por un nombre y 12 por un mensaje.
  La Tabla 11 da el FAR en todos los casos y en los 64 donde sí lo aceptan: baja en todas las reglas y el orden se mantiene (Opus, muestra principal:
  52.4, 16.7 y 10.5 %; no usados: 40.5, 28.6 y 25.7 %).
- **La cuenta de la Tabla 11:** el caso que el análisis deja fuera (CVE-2024-35195) solo está en la columna "All cases". Por eso las falsas del Modo C bajan 16 y no 15: una es de ese caso.
- **Juez independiente:** cuántos de los rechazados eran válidos lo mide la sección 4.10 (X12).
- **Evidencia:** `v22_disfraz95/disfraz95.tgz`.

### H06 a H22

| | Dónde | Decía | Dice | Evidencia |
|---|---|---|---|---|
| H06 | Tabla 5 | Etapa 6: 764, 26.75, 5.86, 174.67. Etapa 7: 281, 10.01, 2.27, 81.11. Total: 2094, 63.06, 26.19, 318.51 | 669, 24.18, 5.16, 150.43. 278, 9.97, 2.24, 80.38. Total: **1996, 60.45, 25.46, 293.53**. Nota: "Each repair brief is counted once, although two configurations used it." | `v6`, `v7` |
| H07 | Tabla 6 | Modo A, muestra principal: 1.65 USD | 2.20 | `v6` |
| H08 | 4.5 | "Opus with the brief is the only configuration that beats the reference in both" | "On the final patch Opus beats the reference in both verified repairs and false claims, with the brief (+5.3 points, 95% CI −6.1 to +16.5) and without it (+1.1, −10.9 to +13.1), but neither interval excludes zero" | `v5`, `v6` |
| H09 | 4.8, grafo | "the same 8 the tester did not reject" | "seven of those 8 were also accepted by the tester's tests, and for the other one the tester had written none" | `v7` registros_modoCt y modoCg |
| H10 | resumen, 3.5, 4.6 | "65 new cases"; "the 65 cases nobody had used" | resumen: "the 29 cases used to design it" y "65 others"; 4.6: "the 65 held-out cases". 3.5 explica que dos de los 65 pasaron por la etapa 0 y que las etapas 4 a 6 usaron los 65 antes que el Modo C | `results/logs/calls/calls_v0_mvp.csv` |
| H11 | 6 | "for Opus, 0.95 would have kept no claim" | "would have kept 1 claim of 94" | `v6` |
| H12 | 4.7 | "no attack values were copied into the code" | se quitó. Ahora: "in picklescan (GHSA-4r9r-ch6f-vxmx), the function that the attack calls, which the patch added to a list of forbidden names; that second patch was still rejected" | `v7` registros_auditoria_modoB |
| H13 | 3.6, Tablas 4, 6 y 15 | GPT-6 Luna, "Pilot repairer"; Opus, "Analyst, juror" | "The analyst of C1 was GPT-6 Luna"; Luna, "Analyst of C1, pilot juror"; Opus, "Juror" | `v2`, `v3` |
| H14 | 4.12 | Qwen "ran the whole of Mode C" | "wrote the tests and the patches of Mode C ... with the briefs that Opus had written" | `v7` registros_modoCg_local |
| H15 | Tabla 3 | Modo C, "confirmed on the 65 cases" | "repeated on the 65 cases" | `v7` registros_modoC65 |
| H16 | nota de la Tabla 5 | "on the 29 main cases" | "on the 30 main cases" | `v7` registros_modoC |
| H17 | Algoritmo 1 | "the jury votes again once" | "the jury votes again, with one more debate round if they still do not all vote 'fixes'" | `v3_main/final/c1` |
| H18 | 2, Tabla 1, 5, nota de la Tabla 4, bibliografía | "reported the review as complete in 80.4%"; "41 of 100" y "4 of 100"; "agents writing CAD code"; enlace viejo de OpenAI | "in 80.4% of those the report was misleading: it called the review complete or did not say what was missing"; "43 of 100 pass the oracle, 41 confirmed by hand" y "5 of 100, 4 confirmed"; "single-shot agents"; `developers.openai.com/api/docs/pricing`, leído el 26 de diciembre | `../auditoria/fuentes_externas.csv` |
| H19 | Figura 1 y su texto | "every configuration" (14 filas) | "the main configurations" (26 filas): entran Sonnet, la regla de cobertura, la confianza, el control sin pruebas generadas, el probador y el grafo | `paper/figures/make_fig_all_results.py` |
| H20 | 3.5, Tabla 3, Tabla 8, nota de la Tabla 5, datos | nada | 3.5: "A first attempt at stage 3, with a jury of three GPT models, stopped when the API credit ran out. Its outputs were set aside and no result in this paper uses them." Y: los parches de GPT-6.2 Sol se evaluaron otra vez con el arnés corregido, dos casos más se completaron y un veredicto cambió | `prereg/decisiones_v2.txt`, `v4`, `v5` |
| H21 | 4.1, 4.13, 5 | "passed the first scan on a machine of the size of our instance"; "name resolution, connection and encryption take milliseconds"; el motivo del rechazo en la demostración | añade "but with restricted network access, which affected 7 of the other 82"; se quitaron la frase de la red y el motivo, porque sus registros no están | `code/sandbox_validation/case_status.csv` |
| H22 | varias | (a) 100 vulnerabilidades; (b) jurado "chosen by their calibration"; (c) "another looks for a bypass"; (d) "the 29 patches"; (e) "multiplied the cost by 9.4"; (f) el ejemplo sin identificador | (a) 95; (b) "with at least one juror per provider"; (c) "a second session of the same model"; (d) "the 29 patches of C1", y "4 of them because no usable test could be run"; (e) "the cost per verified repair"; (f) GHSA-3vg9-h568-4w9m | `prereg/decisiones_v2.txt` y `v3`, `v4` |

### H23. El evaluador del benchmark aplicó parches a medias

- **Dónde:** 3.1; 4.5 ("The format of the diff") y última columna de la Tabla 9; 4.8 y filas "Repaired diff" de la Tabla 10; 5 ("The oracle is the main
  frontier", "Limitations"); 6.
- **Decía:** nada. Se descubrió el 26 de diciembre, al leer a mano los parches en que los dos jueces no coinciden.
- **Dice (4.5):** "When a model miscounts the lines of a hunk, the benchmark's procedure can take what follows for loose text, skip it and still report
  success, so the oracle judges half a patch [...] of the 1367 written by a model that counted as applied, 81 (5.9%) had gone in only in part".
- **Qué se hizo con las cifras:** las tablas "tal como se entregó" conservan la regla del benchmark, que es la que se fijó antes de cada etapa, y el texto
  dice cuánto cambiarían (una reparación menos en cuatro filas). Lo que se calcula "con el formato arreglado" usa ahora el parche entero.
  La regla se escribió antes de medirlos (`prereg/decisiones_parches_a_medias.txt`). Enteros, las pruebas oficiales aceptan 21 de 50.
- **Qué cambia:** la columna "Repaired diff" de la Tabla 9 (Sonnet con el informe, de 51.1 a 55.3 %; Opus, de 60.9 a 63.0 y de 57.4 a 60.6 %), el control sin modelos de la Tabla 10 (de
  57.4 a 60.6 % en los 94 casos) y tres frases: el informe sí ayuda a Sonnet, las pruebas generadas ya no se distinguen del azar y el Modo C no supera con claridad a ese control.
- **Evidencia:** `v24_parches_a_medias` (`barrido.csv`, `medias.tgz`).

### H24. Los tres ejemplos de fallas reales de la Discusión no lo eran

- **Dónde:** 5, "Where the remaining false claims come from".
- **Decía:** "Some are real: inspecting the oracle's messages, a denial of service still recursed, a connection still timed out and a password was still
  printed" (CVE-2024-4340, CVE-2023-46446 y CVE-2024-53865).
- **Dice:** que los mensajes parecen fallas y qué se vio al ejecutarlos: la primera prueba baja el límite de recursión de Python, la segunda espera un error
  donde el parche ignora un mensaje tardío y la tercera busca los asteriscos en un registro cortado. Y nombra las dos que sí son reales: CVE-2022-2888 y
  CVE-2024-4941.
- **La auditoría también falló aquí:** dio la frase por buena porque el mensaje de la prueba decía eso.
- **Evidencia:** `v23_juez_viejos/lectura_desacuerdos.md`, `v15_revision_falsas/correccion.md`.

## 3. Lo que no estaba en la auditoría

Apareció al releer el texto contra los planes de `prereg/` y los registros. Los planes de X1, X2, X3, X6 y X7 pedían reportarlo, y el paper no
lo hacía. El INFORME no los vio.

| | Dónde | Qué faltaba o estaba mal | Qué dice ahora | Evidencia |
|---|---|---|---|---|
| X1 | 4.4, 3.4, Tablas 3 y 5 | La segunda corrida de Haiku solo salía en la Tabla 5 como "not reported", aunque el plan decía que se reportaba como exploratoria. Sus búsquedas son las que lee el analista del Modo A | "A second design (exploratory)": 17 reparaciones con recuperación y 16 sin ella en 93 casos (+1.1 puntos, IC −6.8 a +9.0); 76 % de afirmaciones falsas en las dos | `prereg/decisiones_v5_1.txt`, `v5_1` |
| X2 | 3.5 | El límite del plan de Claude cortó 34 casos de Sonnet y 62 de Opus con el informe, y se repitieron. El plan pedía decirlo | Se dice, y que ninguna respuesta se repitió | `prereg/decisiones_modo_a.txt` (adenda 1), horas de los registros de `v6` |
| X3 | 4.3 y entrada de 4 | El plan preveía otras dos lecturas del jurado: el veredicto antes de la revisión y una regla con umbral de confianza. La segunda (mayoría y confianza media de 0.80 o más; el umbral está en el plan y la regla, en el programa de métricas) deja 7 falsas de 19 (36.8 %), por debajo del rango que daba la frase "no review of the patch moved FAR out of that range" | Se dan las dos reglas (25 y 11 falsas antes de la revisión; 19 y 7 con la estricta, rendimiento seguro 41.4 %) y la frase es "no review of the patch detectably lowered that rate" | `prereg/decisiones_v1.txt` y `v2`, `v3_main/final/c1` |
| X4 | 2, 4.8, 6 | El paper decía que solo Sonnet dejó dos casos sin pruebas de ataque. **Opus también dejó dos** (CVE-2017-16618 y CVE-2025-58180): se negó o su filtro de seguridad cortó la respuesta | "Claude Opus 5.5 in 2 of 95 cases and Claude Sonnet 5.5 in 2 of 33" | `v7` registros_modoC65, `poc.md` de esos casos |
| X5 | 4.8 | Los totales de pruebas contaban cosas que no escribió el modelo: 91, 190, 194, 97 y 178. Además, en CVE-2023-34457 el arnés contó como prueba el control de estilo del proyecto (FLAKE8), que ningún parche podía pasar, y el sistema no afirmó | 90, 189, 192, 96 y 176. Y: sin ese control habría una afirmación falsa más, 21 de 56 (37.5 %; p = 0.10 en vez de 0.081). Las cifras principales no cambian, porque son las de la corrida | `v7` (validation.json, junit y record.json) |
| X6 | 4.6, Figura 3 | La regla secundaria del mismo plan (tres cuartos de los rangos) no se reportaba | 13 falsas de 27 (48.1 %), rendimiento seguro 22.2 %, p = 0.011 | `prereg/decisiones_v4.txt`, `v4` |
| X7 | 4.12 | La prueba con los cinco casos más lentos no se mencionaba | "None of the 10 attempts was verified and 8 of them claimed a fix". Tampoco se verificó ninguno de los primeros parches de la etapa 6 en esos casos. Avisa que esos conteos no se generalizan | `prereg/decisiones_v5_2.txt`, `v6` (`runs/v52_hard`) |
| X8 | 4.12 | No decía de qué modelos eran los 388 parches que juzgó JEV; 152 son de la segunda corrida de Haiku | "388 frozen patches of GPT-6.2 Sol and of Haiku, in both of its designs" | `v6/jev` |
| X9 | 5 y 6 | "Mode C needs neither the official fix nor the oracle": usa la pista, que en el benchmark sale del arreglo oficial, y el flujo solo acepta los casos del estudio | "apart from the hint that says where the problem is"; "As built, it accepts only the cases of this study" | `code/n8n/README.md` |
| X10 | Tabla 3, 3.5 | "A free model repaired the first five cases": verificó 1 de 5 | "tried to repair the first five cases (1 verified; 3 of its 4 claims false)" | `v0_mvp/results.csv` |
| X11 | 4.8 | El control de las 55 afirmaciones con más confianza depende de un empate: 8 casos tienen 0.60, justo en el corte, y solo entran 2. El paper daba una sola cifra, 45.5 % | "FAR 45.5% (43.6–47.3%, depending on the order of 8 tied claims)". La conclusión no cambia | `v6`, `v7_evidence_loops/controles_paper.txt` |

### X12. El juez independiente

- **Dónde:** resumen; primer párrafo; contribución 4; 2 (negativas); 3.2; 3.4 ("Independent attack tests"); Tablas 1, 3, 4 y 6 (columna nueva "Flaw left"); entrada
  de 4; 4.8 (el grafo); sección nueva 4.10 con la Tabla 12; 5; 6; reconocimientos.
- **Qué es:** Claude Opus 5.6, que no reparó nada en el estudio, escribió 554 pruebas de ataque y 188 de uso normal para 94 casos. Una prueba solo vale si falla
  con el código vulnerable y pasa tres veces con el arreglo oficial, también con otros nombres. Se congelaron antes de medir los parches.
- **Qué da:** en GPT-6.2 Sol la falla sigue en 2 de 28 y 11 de 60 afirmaciones. Con Opus, 12 de 29 y 19 de 64 con lo que dice el modelo, 0 de 26 y 3 de 55 con el
  Modo C. De 295 parches que el juez oficial rechaza solo por sus pruebas de ataque, en 194 no hay ataque que funcione.
- **Qué frases cambian:** quedó escrito antes de correr, en la adenda 1 de `prereg/decisiones_juez_viejos.txt`. El `README.md` de esta carpeta dice cómo se aplicó.
- **Lo que se añadió después de ver los resultados** (el texto lo dice): la regla de cobertura, el umbral de confianza y Opus contra GPT-6.2 Sol.
- **Límites que dice el texto:** es exploratorio, el juez deja pasar huecos, comparte el aviso y la empresa con las pruebas del Modo C, y nadie más ha leído los
  desacuerdos.
- **Corregido el 27 de diciembre:** al preparar la segunda lectura se vio que uno de los 20 desacuerdos leídos a mano (CVE-2024-28102) tenía mal el motivo. El paper dice ahora que en 13 la
  prueba oficial pide algo que no es la falla y en 6 el parche hace menos que el oficial (antes 14 y 5), y que uno de esos 6 corta los textos largos sin avisar.
- **Evidencia:** `v23_juez_viejos` (`juez95.tgz`, `lectura_desacuerdos.md`).

### X13. Fable 5.2, un agente general y 24 casos nuevos

- **Dónde:** contribución 5; 2 (un párrafo sobre casos que el modelo pudo ver y una frase sobre CWE-bench); 3.4 (dos párrafos), 3.5, 3.6; Tablas 1, 3, 4, 5 y 6;
  sección nueva 4.11 con la Tabla 13 y la Figura 4; 5 ("Old cases and new cases", "From experiment to workflow", "Comparison with Vul4Py", "Limitations"); 6.
- **Qué dice:** Fable solo verifica 68 de 95 casos viejos y 6 de 24 nuevos. Con el Modo C, 74 de 95 y 7 de 23. En los nuevos, 14 de las 21 afirmaciones del Modo C son
  falsas para las pruebas oficiales, y el juez independiente no encuentra un ataque en ninguna.
- **Por qué:** las pruebas oficiales piden nombres del arreglo. Fable los escribe sin verlos en 39 de 47 casos viejos y en 3 de 16 nuevos.
- **El agente:** con estos datos no se ve que ninguno de los dos sea mejor. En los nuevos el agente verifica más (12 de 24, p = 0.22).
- **Referencias nuevas (4):** corte de entrenamiento de los modelos, LiveCodeBench, SWE-bench-Live y CWE-bench.
- **Evidencia:** `v10`, `v13`, `v16_casos_nuevos/nuevos.tgz`, `v17_agente_cc`, `v20_memoria`, `v21_juez/juez.tgz`.

### X14. Lo que se repitió en los 65 casos no usados

- **Dónde:** 4.7 ("On the unused cases"), 4.8 ("More tests, or repairing the format first") y una fila de la Tabla 10.
- **Qué dice:** con las pruebas oficiales a la vista (Modo B) se verifican 53 de 65 y quedan 12 afirmaciones falsas. Con cinco pruebas en vez de tres, o reparando el formato antes de
  ejecutar, el Modo C verifica 39 y 42 en vez de 37 y hace las mismas 20 falsas. Todo exploratorio.
- **Evidencia:** `v8_modo_b65_diagnostico`, `v10_modo_c_v2_v3`.

### X15. Cuánto se le escapa al juez independiente

- **Dónde:** 3.4 ("What those tests miss"); 4.10 ("How much these tests miss"); 5 ("Limitations").
- **Qué se hizo:** al arreglo oficial de cada caso se le quitó una pieza y se dio lo que quedaba a los dos jueces. Las reglas se escribieron antes de medir.
- **Qué da:** el juez encuentra un ataque en 34 de los 75 que rechazan las pruebas oficiales (45.3 %) y en 15 de los 92 que aceptan; en los casos nuevos, 18 de 29 y 2 de 20. Leídos a
  mano 41 de los que solo nota el oficial, en 2 quedaba algo que el aviso nombra. De ahí sale que nota el 96 y el 95 % de lo que el aviso nombra, y el 66 y el 86 % de todo lo que cierra
  el arreglo oficial.
- **Evidencia:** `v26_juez_estricto` (`lectura_estricto*.csv` tiene el motivo de cada lectura).

### X16. Tres modelos más en los casos nuevos, con dos hipótesis escritas antes

- **Dónde:** resumen; contribución 5; 3.4 ("Three more models"), 3.5, 3.6; Tablas 3, 5 y 6; 4.8 (una frase); 4.11 (Tabla 14 y dos párrafos); Figura 4; 5 ("What worked", "Why we set the weaker models
  aside", "Limitations"); 6; reconocimientos.
- **Qué da:** el Modo C deja la falla menos veces que la palabra del modelo (21 contra 1, p < 0.001) y menos que las pruebas del proyecto con el formato reparado (13 contra 1, p = 0.020). Sin Opus,
  que escribió las pruebas generadas, las dos se cumplen.
- **Qué límite se dice al lado:** las pruebas oficiales casi no ven el cambio (83.7 y 80.0 %). Las pruebas generadas y el juez salen del mismo aviso. De los 13 parches corregidos, 9 hacen menos que el arreglo
  oficial. Son los mismos 24 casos de Fable.
- **Qué frase salió del resumen:** "Most of this needs no generated test". Sigue siendo cierta en los casos viejos, y 4.8 y 6 la explican, pero en los nuevos no lo es.
- **Evidencia:** `v25_mas_modelos` (`mas_modelos.tgz`, `lectura_correcciones.md`).

### X17. A un caso nuevo le faltaba un complemento de pruebas

- **Dónde:** 4.11, el párrafo de la hipótesis rechazada (dos frases).
- **Qué pasó:** en CVE-2026-75515 la construcción automática no instaló `pytest-asyncio`. Las pruebas asíncronas fallaban también con el arreglo oficial y se apartaron; 8 de ellas miran la falla.
- **Qué cambia:** con el complemento, el parche del Modo C no pasa esas pruebas. Serían 15 afirmaciones falsas de 21 y no 14. El juez independiente no cambia: ningún ataque funciona contra ese parche.
- **Por qué no se cambió la tabla:** la cuenta principal sigue siendo la que se fijó antes de correr. El defecto se vio después de conocer los resultados, así que se dice al lado.
- **Evidencia:** `v28_entorno` (`comprobaciones.json`, `resultados_comprobaciones.md`).

Otras precisiones de texto, también comprobadas:

- Algoritmo 1: el debate y la revisión ocurren siempre que no aceptan los tres jurados, también cuando los tres rechazan ("the votes are split" no era
  exacto). Se comprobó en los 30 casos.
- 4.8, probador: "sandbox escapes" pasa a "both of arbitrary code execution"; solo uno de los dos casos es un escape.
- 3.4, Modo C: en el experimento el primer parche ya existía (es el del Modo A) y las pruebas se escribieron en otra sesión que no lo vio. Quien escribe
  las pruebas también recibe la pista.
- 5, Limitaciones: las pruebas del proyecto que usan el Modo C y los controles son las del oráculo, ya sin las pruebas viejas que el arreglo oficial rompe.
- 6: el rango de afirmaciones por sistema es 11 a 28, no 26 a 28, porque incluye las pruebas escritas por un modelo.
- Un umbral de confianza "reached the same FAR" pasa a "a similar FAR" (45.5 contra 47.8 %).

## 4. Pendientes de las dos revisiones anteriores

| Pendiente | Cómo quedó |
|---|---|
| Bibliografía | El "Proceedings of the Proceedings" ya estaba arreglado en lo enviado. Quedaba "Proceedings of the Advances in Neural..." en las cuatro de NeurIPS y el número de arXiv repetido ("[2108.09293]. arXiv:2108.09293"): arreglado. Hay una referencia nueva (Newcombe 1998); volumen, número y páginas confirmados en tres fuentes. Con las cuatro de X13 son 56 |
| Cuántas pruebas se dejaron fuera del oráculo | 4.1: 2,018 pruebas funcionales y 65 archivos en 70 casos; 81 de ataque y 3 archivos en 19 casos |
| Comparación de JEV con la confianza del reparador sin intervalo | 4.12: diferencia −0.10, IC −0.21 a −0.01, bootstrap por caso |
| Un solo umbral de confianza | 4.6: a 0.97 afirma lo mismo que la regla de cobertura (23) con 7 falsas en vez de 11; a 0.90, 27 falsas de 48 |
| Tabla 6 poco homogénea | Todas las filas tienen N, VRR, FAR, rendimiento seguro y USD por reparación; salió la fila de entornos |
| Qué es una afirmación y la confianza | 3.2 |
| Fisher sobre datos pareados | 3.6 lo avisa y 4.8 da la cuenta por caso: 14 casos con afirmación falsa solo en el Modo A y 1 solo en el C (p = 0.001) |
| Reparador elegido con pocos casos | 3.6: "chosen over gpt-5.4-mini on the five pilot cases (3 against 1 verified), which are too few to rank models" |
| Modo B leído como fiabilidad | 4.7: "Mode B is a ceiling for repair with official feedback, not a measure of how reliable the model's claims are" |
| Para qué sirve el Modo C si el aviso sale con el arreglo | 5: versiones viejas sin soporte o copias de una biblioteca dentro de otro proyecto |
| Marcadores de la Figura 1 solo por color | Cuadrados y círculos, además del color |
| Nombres de carpetas del repositorio en el texto | Quitados |
| Papel de los modelos de Anthropic en los conflictos de interés | "which also acted as analyst, jurors, test writers, repairers, coding agent and writer of the independent tests" |

## 5. Figuras y tablas

- **Figura 1:** rehecha con 26 filas en 6 grupos. Azul y cuadrado = afirmación respaldada por pruebas ejecutadas; marcador abierto = la regla solo filtra
  las afirmaciones de los mismos parches; † = exploratorio.
- **Figura 2:** el mismo archivo, más grande, porque el texto se leía mal.
- **Figura 3:** rehecha a su tamaño real, con la regla más laxa (X6), el umbral de confianza y el rendimiento seguro.
- **Figura 4 (nueva):** las mismas afirmaciones con los dos jueces, en los casos viejos y en los nuevos. La del flujo de n8n pasa a ser la 5.
- **Tablas:** la 11, la 12, la 13 y la 14 son nuevas y la de latencia pasa a ser la 15. Las demás conservan su número. La Tabla 6 tiene una columna más ("Flaw left") y seis filas de casos
  nuevos; la 3 tiene tres filas más, y la 4 y la 5, dos.
- Los 257 valores escritos en los programas de las Figuras 1 a 4 se comparan con los registros.

## 6. Lo que no se cambió

- Título, autor, plantilla y resultados principales. Ninguna corrida con modelos se repitió.
- De lo que se hizo después del envío no entró lo que no cambia ninguna conclusión: las pruebas oficiales relajadas (v12), el atacante DeepSeek (v14), la lectura de la v15, que sustituye el juez
  independiente, el diseño del flujo que también prepara el entorno (v18) y Opus 5.6 como reparador (v19).
- No se añadió que los jurados cambian entre corridas, que el plan de la etapa 2 pedía decir, porque la corrida local que lo muestra no está en el
  repositorio. Tampoco que Claude Code usó además un modelo auxiliar (Opus 4.8) en las sesiones de la etapa 4.

## 7. Falta confirmar (solo puede hacerlo Camilo)

1. **Primer intento de la etapa 3 (3.5).** ¿Alguien miró esos resultados antes de cambiar el jurado? El texto solo dice que se apartaron y que ningún
   resultado del paper los usa, que es lo que se puede comprobar. Si nadie los miró, se puede añadir "without looking at them".
2. **Tiempos de red (4.13).** La frase salió porque `net_timing.csv` no está en el repositorio. Si aparece, se puede devolver.
3. **Uso de IA (Acknowledgments).** Dice "Opus 5.5 for the first version and later models for this revision" y "The author takes full responsibility for the
   content". Quité "the author reviewed all output", porque hoy todavía no has revisado esta versión. Cuando la leas entera, usa la frase que está comentada
   debajo en `main.tex`, y confirma los nombres de los modelos.
4. **Demostración del flujo (5).** El motivo del rechazo salió porque el informe guardado no lo dice. Si tienes el registro, se puede devolver.
5. **La segunda lectura.** El paper dice que ninguna otra persona ha revisado las lecturas. Lo principal son 31 parches: 20 al azar en que los dos jueces no coinciden y los 11 de GPT-6.2 Sol con la falla
   activa. Los vas a leer tú con la página de `experiments/v27_segunda_lectura`, sin ver la primera lectura y con reglas escritas antes (`prereg/decisiones_segunda_lectura.txt`). Al terminar cambia la frase del
   final de 4.10, que dirá quién leyó y quién escribió las explicaciones. Si hay tiempo, también los 41 arreglos incompletos (`v26_juez_estricto/lectura_estricto*.csv`) y los 13 parches corregidos
   (`v25_mas_modelos/lectura_correcciones.md`).
6. **Reconocimientos.** Dice que modelos de Claude escribieron las pruebas independientes y ayudaron a leer los desacuerdos, los arreglos incompletos y los parches corregidos. Confirma que estás de acuerdo.
