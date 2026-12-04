# Revisión por pares (borrador de trabajo) — nivel de exigencia tipo Nature

**Manuscrito:** *A Claim Is Not Evidence: False Assurance in LLM-Based Vulnerability Repair* — C. Vasquez (versión del 3 dic 2026, 19 págs., plantilla MDPI *AI*)
**Materiales evaluados:** PDF del manuscrito; repositorio local `Ai-Yachay-2026/Project-Vul4py` (prerregistros, resúmenes por caso, `meta_overrides`, auditoría, historial git).
**Fecha de revisión:** 3 dic 2026
**Naturaleza:** borrador generado con asistencia de IA para el propio autor (autorización: el autor es el dueño del material). No es una decisión editorial.

---

## 0. Herramientas usadas y no disponibles

| Usada | Para qué |
|---|---|
| Skill `investigacion-cientifica:peer-review` | Estructura de la revisión (mapa afirmación–evidencia, estadística, reproducibilidad, canales separados). Sus scripts de *intake* no se ejecutaron: no es una revisión confidencial de terceros, sino una autoevaluación del autor. |
| Python (scipy, statsmodels) | Recalcular todos los IC de Wilson, Fisher, McNemar y potencia. |
| Shell en tu equipo (repo) | Contrastar el texto con `prereg/`, `experiments/v7_evidence_loops/*summary.json`, `code/dataset/meta_overrides/`, `results/audit/` y `git log`. |
| Búsqueda web | Verificar existencia y contenido de referencias clave (Vul4Py, Xu et al., Lin et al.). |

No disponibles: API de arXiv/OpenAlex desde el sandbox (bloqueada por proxy), por eso la verificación bibliográfica fue por muestreo y no exhaustiva; no se re-ejecutó ningún experimento (no hay reproducción, solo recálculo a partir de conteos y logs).

---

## 1. Resumen del manuscrito (mapa neutral)

- **Pregunta:** ¿con qué frecuencia la afirmación “arreglado” de un LLM que repara vulnerabilidades es falsa (FAR), y qué la reduce?
- **Sistema/unidad:** 100 casos Python de Vul4Py; unidad = caso; oráculo V = aplica · funcionales · exploit.
- **Intervenciones:** C0 (reparador solo), C0g (puerta mecánica), C1 (analista + jurado + debate), retrieval para modelo barato, *brief* (Modo A), oráculo en el bucle (Modo B, techo), pruebas escritas desde el aviso (Modo C), regla de cobertura de la pista.
- **Afirmaciones principales:** (i) 43–66 % de las afirmaciones son falsas; (ii) revisar el parche (programa o jurado) no lo reduce de forma detectable; (iii) retrieval no ayuda al modelo barato; (iv) atar la afirmación a evidencia ejecutada sí lo reduce (62 → 27 % en la muestra de diseño; 51 → 36 % no confirmado en 65 casos nuevos).

---

## 2. Valoración global

El trabajo es **honesto, transparente y numéricamente consistente** — mucho más que la media de su categoría. Recalculé 24 cifras inferenciales (IC de Wilson, Fisher, McNemar, conteos de rendimiento seguro) y **todas reproducen** (§4). Reporta un resultado confirmatorio negativo sin maquillarlo, separa diseño y confirmación y declara los costos.

Sin embargo, a nivel de una revista de alto impacto, la contribución principal **no sobrevive intacta** a un examen adversarial por cinco razones:

1. El único resultado positivo desplegable (Modo C) **no se confirmó** en la muestra independiente, y su reducción de FAR se logra en buena parte **absteniéndose** (el rendimiento seguro en los 65 casos sube solo de 49,2 % a 53,8 %, cifra que el manuscrito no reporta).
2. La comparación Modo C vs. Modo A está **confundida**: el Modo C recibe hasta dos rondas extra de corrección; falta el control “Modo A + 2 rondas sin pruebas”.
3. Falta el *baseline* más obvio de predicción selectiva: **umbralizar la propia confianza del reparador** (AUROC 0,76 según el propio texto).
4. El carácter “fijado antes de correr” de las etapas **no es verificable** con el historial público: los archivos de decisiones aparecen en git después de las corridas que gobiernan.
5. Validez externa estrecha: un benchmark, un lenguaje, ubicación del fix entregada como pista, CVE públicos con memorización documentada (41/95 *briefs*), una sola corrida por configuración.

**Ningún problema es un *fatal flaw* demostrable** (no hay errores de cálculo ni contradicciones que invaliden los datos), pero hay **4 problemas críticos** que impiden sostener la conclusión práctica tal como está formulada.

---

## 3. Originalidad e impacto

- **Novedad:** moderada. Medir la discrepancia afirmación–oráculo ya está en Xu et al. [10] (19 casos Java, una sola arquitectura) y Lin et al. [25] (SWE-bench). El aporte real es medirla **con oráculo de exploit, en varios modelos y estrategias, con costo**. Eso es incremental-metodológico, no conceptual.
- **Modo C** reutiliza una idea establecida: generar pruebas que reproducen el fallo a partir del reporte (LIBRO, Kang et al., ICSE 2023; SWT-Bench, Mündler et al., NeurIPS 2024; Issue2Test, Nashid et al., 2026; PoCGen [26]). El manuscrito solo cita PoCGen; la novedad de “usar la prueba como evidencia de la afirmación” es real pero estrecha y debe posicionarse contra esa línea.
- **Contribución 1 (18 → 100 casos con oráculo válido):** útil para la comunidad, pero es ingeniería de benchmark; además deselecciona pruebas (ver M-1).
- **Impacto:** la pregunta es relevante para la práctica (confianza en parches de IA). El mensaje (“verifique con pruebas ejecutadas”) es razonable pero esperado; un lector de Nature preguntará qué cambia respecto al consenso de que el *self-report* de LLMs no es fiable [23,27].
- **¿Exagera?** Moderadamente: la lista de contribuciones dice “with its confirmation on unused cases” cuando la confirmación **falló** (C-1).

---

## 4. Auditoría estadística (verificada con cálculo)

| Cifra del manuscrito | Recalculado | Estado |
|---|---|---|
| C0 VRR 16/29 = 55,2 % (37,5–71,6); FAR 12/28 = 42,9 % (26,5–60,9) | idéntico | ✔ |
| C0g FAR 14/28 (32,6–67,4); C1 FAR 12/26 (28,8–64,5) | idéntico | ✔ |
| C0 no usados: VRR 22/63 (24,3–47,2), FAR 40/61 = 65,6 % | idéntico | ✔ |
| Regla de cobertura: Fisher unilateral p = 0,024 (12/21 vs 11/40) | 0,0237 | ✔ |
| Haiku vs Haiku+RAG McNemar unilateral p = 0,73 (5 vs 6) | 0,726 | ✔ |
| Modo C principal: McNemar 8–0 p = 0,008; Fisher FAR p = 0,009 | 0,0078; 0,0091 | ✔ |
| Modo C 65: McNemar 7–2 p = 0,18; Fisher FAR p = 0,081 | 0,180; 0,0807 | ✔ |
| Agregado 94: FAR p = 0,004 | 0,0042 | ✔ |
| Modo B FAR 2/29 (1,9–22,0); Modo C 7/26 (13,7–46,1) | idéntico | ✔ |
| Sensibilidad 6 %: 27 % → ~31 %; 66 % → ~68 % | 31,3 %; 67,6 % | ✔ |
| Tabla 5: totales de llamadas, tokens y USD | suman exactamente | ✔ |

**Problemas estadísticos (no de aritmética, sino de diseño del análisis):**

- **Fisher sobre FAR con datos pareados.** Modo A y Modo C se aplican a los *mismos* casos; las afirmaciones del Modo C son un subconjunto de esos casos. Fisher supone muestras independientes. Además, el FAR tiene denominadores distintos (afirmaciones), así que un sistema baja el FAR solo con abstenerse. Ver C-2.
- **Potencia.** Con ~27 afirmaciones por brazo, la potencia para detectar 43 % → 30 % es 0,17, y para 43 % → 20 % es 0,46 (cálculo propio, aproximación normal). Para 43 % → 25 % con 80 % de potencia harían falta ~107 afirmaciones por brazo. El texto lo reconoce cualitativamente (“cannot rule out a moderate improvement”), lo cual es correcto; pero la conclusión “reviewing the patch did not work” debe formularse como **ausencia de evidencia**, idealmente con IC de la diferencia (p. ej., Newcombe) y no con IC por brazo.
- **Multiplicidad.** Hay >30 comparaciones; solo 4 confirmatorias. Está bien declarado, pero el *abstract* y las conclusiones mezclan resultados exploratorios (tester, grafo de llamadas, piloto local) con confirmatorios sin marca visible.
- **Una sola corrida por configuración** con modelos no deterministas. El propio caso CVE-2025-1944 cambió de veredicto entre corridas. La cita [48] sobre que repetir corridas estrecha los IC “a lo sumo 23 %” no cubre la otra cara: la **varianza entre corridas puede ser del orden de los efectos** (ganados/perdidos de 2–8 casos).

---

## 5. Observaciones clasificadas

### CRITICAL ISSUES

**C-1. La contribución práctica principal se presenta como confirmada cuando no lo está.**
- *Ubicación:* Introducción, contribución 3 (l. 57–59); Conclusiones (l. 454–457).
- *Fragmento:* “with its confirmation on unused cases”.
- *Problema:* la confirmación prerregistrada en 65 casos **no se cumplió** (McNemar p = 0,18; Fisher p = 0,081). El *abstract* sí lo dice; la lista de contribuciones no.
- *Consecuencia:* el lector se lleva una afirmación más fuerte que la evidencia.
- *Acción:* reescribir como “a preregistered confirmation on 65 unused cases, in which both effects went in the same direction but did not reach the fixed threshold”.
- *Resuelto cuando:* ninguna frase del manuscrito califique el Modo C como confirmado.

**C-2. El FAR como métrica principal premia la abstención; falta el rendimiento seguro del Modo C en los 65 casos.**
- *Ubicación:* §3.2, §4.8, Tabla 6, *abstract*.
- *Evidencia (repo, `modoC65_copus_summary.json` y adenda):* Modo C hizo 55 afirmaciones en 65 casos (10 sin afirmación); rendimiento seguro 35/65 = 53,8 % frente a 32/65 = 49,2 % del Modo A. **No aparece en el manuscrito.** En la muestra principal el rendimiento seguro sí sube fuerte (37,9 → 65,5 %).
- *Problema:* en los casos nuevos, la mayor parte de la caída del FAR (50,8 → 36,4 %) proviene de no afirmar, no de afirmar mejor. El texto reconoce el riesgo en §3.2 pero no lo aplica al resultado central.
- *Acción:* (a) reportar rendimiento seguro y número de abstenciones en todas las filas del Modo C; (b) definir para el futuro un *endpoint* conjunto: falsas afirmaciones por caso (pareado, McNemar) **y** no inferioridad en rendimiento seguro con margen fijado; (c) presentar curvas riesgo–cobertura [24].
- *Nota:* un McNemar pareado sobre “falsa afirmación por caso” daría p ≈ 0,001 (principal) y p < 0,001 (65), pero es **post hoc** y está inflado por la abstención; no debe sustituir al análisis prerregistrado.

**C-3. Confusión en Modo C vs. Modo A: más iteraciones y más cómputo.**
- *Ubicación:* §3.4, Algoritmo 3, §4.8.
- *Problema:* Modo C = Modo A + generación de pruebas + hasta 2 rondas de corrección con retroalimentación. La ganancia de VRR (y parte de la de FAR) puede venir solo de **iterar**, no de la evidencia del aviso.
- *Acción:* añadir los controles (i) Modo A + 2 rondas de auto-revisión sin pruebas (mismo presupuesto de tokens); (ii) “solo veto”: usar las pruebas generadas para vetar la afirmación de la ronda 0 sin bucle (se puede calcular **con datos existentes** a partir de la ronda 0 registrada). Esto separa “evidencia que filtra afirmaciones” de “evidencia que mejora parches”.
- *Resuelto cuando:* se reporten ambos controles o se reformule la conclusión como efecto del paquete completo.

**C-4. El carácter prerregistrado no es verificable con el historial público.**
- *Ubicación:* §3.5 (“Each stage was fixed in writing before it ran”), §3.6, `prereg/README.md` (“written and committed before the run it governs”).
- *Evidencia (git log):* `decisiones_v1`, `v3` y `v4` se añadieron al repositorio el 2026-11-26 18:35 (−05), después de la corrida principal (25 nov). `decisiones_modo_c.txt` (con su adenda de confirmación) y el resultado se añadieron juntos el 2026-11-29 20:49 (−05); la corrida de 65 casos terminó a las 11:11 UTC de ese día. Los sellos de tiempo `redactado_utc` están dentro de los propios archivos (autodeclarados).
- *No es una acusación:* los archivos son internamente coherentes, incluyen hashes de scripts y reportan resultados negativos, lo cual es señal de buena fe. Pero un revisor no puede distinguir pre- de post-especificación.
- *Acción:* (a) reformular como “decisiones documentadas con marcas de tiempo propias antes de cada corrida”; (b) si hay commits locales anteriores, publicarlos o aportar evidencia externa; (c) en trabajos futuros, registrar en OSF/AsPredicted o con un commit firmado/etiquetado antes de cada corrida.

### MAJOR ISSUES

**M-1. “Without changing any test” es engañoso: se deseleccionaron pruebas funcionales.**
- *Ubicación:* contribución 1 (l. 52–53) vs. §4.1 (l. 214–215) y Limitaciones (l. 418–419).
- *Evidencia:* `code/dataset/meta_overrides/`: 91 archivos; 26 con `_oracle_repair_deselected`, 28 con `drop`, 19 con `drop_prefix`; conté al menos 123 identificadores deseleccionados en 29 casos (conteo propio, verificar).
- *Acción:* cambiar a “without editing any test or expected value; N tests in K cases were deselected because they fail even with the official fix” y añadir una tabla suplementaria por caso. Analizar si las regresiones en pruebas deseleccionadas podrían inflar VRR.

**M-2. Falta el baseline de confianza autodeclarada.**
- *Ubicación:* §4.9 (“worse than the repairer's own confidence (0.76)”), §1 (picklescan, “86 % confidence”).
- *Problema:* si la confianza del reparador separa parches verificados con AUROC 0,76, un umbral sobre ella es un filtro de costo cero que puede bajar el FAR. Sin esa línea base no se sabe si el Modo C supera lo trivial. Tampoco se explica cómo se deriva la afirmación binaria *c* de la respuesta (¿campo explícito?, ¿umbral sobre confianza?).
- *Acción:* definir *c* exactamente; reportar FAR/rendimiento seguro con umbrales de confianza (p. ej., fijados en la muestra principal y aplicados en los 65) y curvas riesgo–cobertura, junto con calibración (ECE, diagrama de fiabilidad).

**M-3. La pista es la huella del fix oficial; la regla de cobertura es parcialmente circular.**
- *Ubicación:* §3.1, Algoritmo 2, §4.6, Discusión.
- *Problema:* la regla compara el parche con las líneas que cambiaron los mantenedores. Su confirmación (p = 0,024) mide similitud con el fix oficial, no seguridad. El manuscrito lo reconoce, pero las Conclusiones la presentan como “a simple localization rule did lower it, confirmed”.
- *Acción:* en Conclusiones, añadir “using locations derived from the official fix”; idealmente, probarla con ubicaciones de una fuente independiente (Semgrep/Bandit, funciones nombradas en el aviso).

**M-4. Memorización no analizada para el Modo C.**
- *Ubicación:* §4.5 (41 de 95 *briefs* con líneas que solo existen en el fix oficial) y §4.8.
- *Problema:* el Modo C parte del intento congelado del Modo A, que usa ese *brief*. La ganancia del Modo C podría depender de casos memorizados.
- *Acción:* repetir el análisis del Modo C excluyendo esos 41 casos (datos existentes).

**M-5. Varianza entre corridas no cuantificada.**
- *Ubicación:* Limitaciones (l. 432–434); demo CVE-2025-1944.
- *Acción:* repetir al menos C0 y Modo C (3–5 semillas o corridas) en un subconjunto, y reportar la tasa de cambio de veredicto por caso. Si no es posible, moderar las comparaciones con diferencias de 2–8 casos.

**M-6. Inconsistencia de costos en el Modo C de confirmación.**
- *Ubicación:* Tabla 6 (“loop: 12.2; tests: 14.2 USD”) vs. §4.8 l. 311–312 (“The 32 calls cost about 16.7 USD at list price”).
- *Evidencia:* tokens del resumen: 1 137 069 entrada + 381 115 salida → a 4/20 USD por M = **12,17 USD** (coincide con la tabla). Los 16,72 USD son el `api_equivalent_usd` del cliente de suscripción, que §3.6 dice explícitamente no usar. Lo mismo ocurre en la muestra principal: tabla 5,5 USD (lista) vs. 7,57 USD (estimación de suscripción) en el resumen. Revisar también los “about 7 USD” del Modo B y los 18,13/19,76 USD de tester y grafo en el repo.
- *Acción:* recalcular todos los costos con la misma regla; además, la leyenda de la Tabla 10 remite el costo de escribir las pruebas del Modo C a la Tabla 6, que no lo trae para la muestra principal (la Tabla 5 dice que no se registró).

**M-7. Mezcla de parche inicial y final sin aviso.**
- *Ubicación:* §4.5, l. 249–250 (“Sonnet repaired 16 points less (CI −26.9 to −5.2)”) y l. 252 (“FAR stayed between 54 % and 73 %”).
- *Evidencia:* la Tabla 9 (parche final) da 29,8 % vs. 40,4 % (−10,6 puntos) y FAR máximo 67,1 %. Los −16,3 puntos y el ~71–73 % provienen del parche **inicial** (`v6/analisis.md`).
- *Acción:* indicar en cada cifra si es inicial o final, o mostrar ambas columnas.

**M-8. La conclusión “el límite está en el oráculo” excede la evidencia.**
- *Ubicación:* §4.8 (l. 331–335), Discusión, Conclusiones.
- *Problema:* se apoya en dos análisis exploratorios en 33 casos, diseñados tras ver los datos, con un mismo resultado de 8 parches. Las alternativas (las pruebas desde el aviso cubren una variante; los parches son realmente incompletos) no se separaron: el propio texto admite que no se inspeccionaron a mano “por falta de tiempo”.
- *Acción:* inspeccionar manualmente los 8 casos (es barato y decisivo) o reformular como hipótesis.

**M-9. Validez externa y escenario de uso.**
- El modelo recibe la ubicación exacta del fix; los CVE son públicos y anteriores al corte de los modelos; un solo lenguaje y benchmark. Además, el Modo C requiere un aviso público, que suele publicarse junto con el fix: el caso de uso real es *backport*/código vendorizado, no día cero. Discutirlo explícitamente.

### MINOR ISSUES

- **m-1.** Cifras de Vul4Py: el manuscrito dice “agentic system repaired 41 cases and best directly prompted LLM, 4”; la versión de arXiv 2608.00692 consultada dice que los agentes pasan el oráculo en 24–43 de 100 y la petición directa en a lo sumo 5. Verificar contra la versión citada y precisar qué configuración se cita.
- **m-2.** Discrepancia en C1: el prerregistro v4 usa 13/27 = 48,1 % y el manuscrito 12/26 = 46,2 %. Probablemente es afirmación del reparador vs. del jurado; aclararlo en una nota.
- **m-3.** “The jury multiplied the cost by 9.4”: por reparación verificada da 1,96/0,21 = 9,3. Indicar la base del cociente.
- **m-4.** Modo B como “techo”: con el oráculo en el bucle, el FAR bajo es casi definicional (la afirmación pasa a depender del oráculo). Presentarlo como cota de la *reparación* con retroalimentación oficial, no de la fiabilidad de la afirmación.
- **m-5.** Tabla 11: GPT-6 Luna aparece entre los “seis modelos principales” siendo modelo piloto.
- **m-6.** El conjunto JEV (388 parches) y su comparación de AUROC con la confianza del reparador necesitan prueba de DeLong o bootstrap pareado.
- **m-7.** El selector del reparador principal (torneo en 5 casos piloto) tiene muy poca potencia; reconocerlo.
- **m-8.** `results/audit/audit_summary.json` (609/610 PASS) audita una versión anterior del manuscrito (cita Tablas 12–14, Figs. 9–10 y números de línea de `main.tex` que ya no corresponden). No debe presentarse como verificación de esta versión; regenerarla.

### EDITORIAL ISSUES

- **e-1.** Restos de versión interna, contra la indicación del profesor: Tabla 5, nota “(v5.1)”, “stage 5b”; “JEV” aparece en la Tabla 5 antes de definirse (§4.9); “the instance” (EC2) sin presentar.
- **e-2.** Faltan secciones obligatorias MDPI: *Funding*, *Institutional Review Board Statement* (“Not applicable”), *Conflicts of Interest*, y la declaración de uso de IA generativa (el estudio usó Claude Code para ejecutar y analizar experimentos; MDPI exige declararlo).
- **e-3.** Referencias: “In Proceedings of the Proceedings of …” repetido (refs. 1, 2, 11–14, 25, 27, 29, 31, 34–35, 45–46); campos BibTeX duplicados (“[2108.09293]. arXiv:2108.09293”).
- **e-4.** La Tabla 6 mezcla filas con métricas heterogéneas (texto libre en la fila de entornos y en la de confirmación). Dividirla o normalizarla.
- **e-5.** Figura 1: la leyenda depende del color (“Blue: claims backed by executed tests”); añadir un marcador redundante. Combina muestras distintas en un mismo eje; separarlas con paneles.
- **e-6.** Campos “Received/Revised/Accepted” vacíos; revista “AI” en la cabecera.
- **e-7.** El *abstract* es claro para no especialistas pero omite cifras de incertidumbre; añadir al menos los IC del resultado central.

---

## 6. Sección por sección (resumen)

| Sección | Valoración |
|---|---|
| Título/Abstract | Título preciso y memorable. El *abstract* es fiel salvo “Giving the model more context ... improved its fixes”: solo Opus en parche inicial fue significativo (+12,1 pp); en parche final +4,3 pp, dentro del ruido. Moderar. |
| Introducción | Brecha real pero estrecha (ver Xu et al., Lin et al.). Las RQ están bien formuladas; las hipótesis no son explícitas. |
| Métodos | Buenos: oráculo validado, división única, prompts fijos. Débiles: definición de *c*, controles del Modo C, varianza, deselección de pruebas, verificabilidad del prerregistro. |
| Resultados | Consistentes con texto y tablas (verificado). Faltan rendimiento seguro de los 65 y separación inicial/final. |
| Discusión | Limitaciones honestas y concretas (sensibilidad del 6 %). Sobreinterpreta el “límite del oráculo” con datos exploratorios. |
| Conclusiones | Mezclan confirmatorio y exploratorio; “confirmed” solo debe aplicarse a la regla de cobertura (con su salvedad de circularidad). |

---

## 7. Integridad, ética y estándares de reporte

- **Ética:** no hay sujetos humanos ni datos personales; IRB no aplica (declararlo). Hay contenido de **doble uso** (pruebas que reproducen ataques de CVE reales); el riesgo es bajo porque son CVE públicos y parcheados, pero conviene una frase sobre divulgación responsable.
- **Datos y código:** muy buena disponibilidad (código, parches, registros, hashes). Limitación: modelos cerrados, accedidos parcialmente por un cliente de suscripción con versiones que pueden cambiar; fijar identificadores exactos y fechas.
- **Señales de alerta (sin acusación):** solo C-4 (marcas de tiempo) y M-6/m-8 (costos y auditoría desactualizados). Nada sugiere manipulación de datos: los conteos del repositorio coinciden con el texto.
- **Guías pertinentes:** ninguna de PRISMA/CONSORT/STROBE/STARD/TRIPOD+AI/PROBAST+AI/CLAIM/ARRIVE/CARE aplica (no es investigación clínica ni biomédica). Aplican: guías de Baltes et al. para estudios de ingeniería de software con LLM [37] (citadas y en gran parte cumplidas: modelos, roles, precios y tokens), *ACM SIGSOFT Empirical Standards* (benchmarking / experimentos) y principios FAIR para el artefacto (cumplidos parcialmente: falta DOI persistente, p. ej., Zenodo).

---

## 8. Auditoría bibliográfica (por muestreo)

- **Verificadas en la web:** Vul4Py (arXiv 2608.00692; ver m-1), VulnRepairEval (2509.03331), PatchEval (2511.11019), Xu et al. (2603.01257; Texas A&M, AIxCC), Lin et al. “To Run or Not to Run” (2606.26978; ISSTA 2026). Por conocimiento propio son correctas las clásicas: Pearce 2022/2023, Perry CCS 2023, Qi ISSTA 2015, Smith FSE 2015, Wilson 1927, McNemar 1947, Fisher 1922, Lewis 2020, Du ICML 2024, Verga 2024, Zheng 2023, Huang ICLR 2024.
- **No verificadas** (posteriores a mi corte de conocimiento y sin acceso a arXiv desde el sandbox): refs. 6–9, 15–21, 37, 44–48. Contrastar DOI y cifras citadas antes de enviar.
- **Omisiones relevantes:** generación de pruebas reproductoras desde reportes — LIBRO (Kang, Yoon, Yoo, ICSE 2023), SWT-Bench (Mündler et al., NeurIPS 2024), Issue2Test (Nashid et al., 2026); y “Validation Evidence in LLM Repair Agents: How Much of What Passes Actually Tests the Bug?” (arXiv 2607.28871), muy cercano a tu tesis. Calibración y predicción selectiva en código (para M-2).
- **Autocitas:** ninguna. Bien.

---

## 9. Revisión adversarial

1. **Argumento más fuerte en contra:** el resultado positivo (Modo C) es un efecto de *diseño* que no replicó en datos nuevos, y en esos datos se explica mayormente por abstención más iteraciones adicionales; el resto de hallazgos son nulos con potencia baja o descriptivos.
2. **Supuesto que, si fuera falso, invalidaría las conclusiones:** que el oráculo de Vul4Py define “arreglado”. En 12 de los 95 casos exige nombres del fix oficial y además se deseleccionaron pruebas funcionales; si una fracción sustancial de las “falsas afirmaciones” son arreglos válidos rechazados, el FAR está sobrestimado y la diferencia entre sistemas cambia. El texto lo admite como cota superior, pero no lo cuantifica.
3. **Resultado explicable sin la hipótesis:** la caída del FAR del Modo C se explica por (a) 10 abstenciones en 65 casos y (b) dos rondas extra de corrección, sin que las pruebas desde el aviso aporten información específica.
4. **Experimento decisivo:** en los 65 casos (o en un conjunto nuevo y externo), comparar con presupuesto igualado: Modo A + 2 rondas sin pruebas; Modo C solo veto; umbral de confianza; Modo C completo. *Endpoint* conjunto prerregistrado con sello externo: falsas afirmaciones por caso (McNemar) + no inferioridad en rendimiento seguro; 3 corridas por configuración; revisión manual ciega de las falsas afirmaciones para separar errores del oráculo.
5. **Razón más sólida para rechazar (en Nature):** alcance y generalidad insuficientes para una revista de alto impacto general (un benchmark, un lenguaje, pista del fix), con la contribución desplegable sin confirmar.
6. **¿Se puede corregir con los datos existentes?** En parte: C-1, C-2, M-1, M-3 (redacción), M-4, M-6, M-7 y el control “solo veto” de C-3 se resuelven con datos ya registrados. C-3 (control de iteraciones), M-2 (si no se guardó la confianza en todos los casos), M-5 y M-8 requieren nuevas corridas o inspección manual.

---

## 10. Puntuación (sobre 100)

| Criterio | Máx. | Nota | Justificación breve |
|---|---:|---:|---|
| Originalidad y novedad | 15 | 8 | Medición multi-modelo con oráculo de exploit y costo es nueva; Modo C se apoya en ideas existentes (LIBRO, SWT-Bench, PoCGen). |
| Impacto y relevancia | 10 | 6 | Pregunta práctica importante; alcance estrecho (Python, pista dada). |
| Rigor metodológico | 20 | 10 | División diseño/confirmación y oráculo validado (+); confusión de iteraciones, sin baseline de confianza, una corrida, prerregistro no verificable (−). |
| Validez estadística | 15 | 8 | Cálculos correctos y prudentes; Fisher sobre datos pareados, FAR manipulable por abstención, potencia baja. |
| Calidad de resultados | 10 | 6 | Consistentes y verificados; resultado central no replicado; costos inconsistentes. |
| Reproducibilidad y transparencia | 10 | 7 | Repositorio excelente (logs, hashes, parches); modelos cerrados y auditoría desactualizada. |
| Discusión y conclusiones | 10 | 6 | Limitaciones honestas; sobreinterpretación del “límite del oráculo” y de la confirmación. |
| Fundamentación bibliográfica | 5 | 3 | Reciente y pertinente; omisiones clave; cifra de Vul4Py por verificar. |
| Presentación | 5 | 3 | Prosa clara; Tabla 6 y Fig. 1 heterogéneas; restos de versiones; faltan secciones MDPI. |
| **Total** | **100** | **57** | **Debilidades científicas graves para una revista de alto impacto.** |

**Lectura editorial (orientativa, no es una decisión):**
- *Nature / Nature Communications:* no competitivo en su forma actual (alcance y resultado central no confirmado).
- *Revista de destino (MDPI AI) o venue de ingeniería de software (EMSE, ICSE/FSE *workshop*, JSS):* **revisión mayor** viable. Con C-1, C-2, M-1, M-6, M-7 y las secciones faltantes, el artículo sube aproximadamente a 65–70; con los controles de C-3 y M-2, a 75 o más.

---

## 11. Prioridades para la próxima versión (de mayor a menor retorno por esfuerzo)

1. Corregir la redacción de “confirmation” (C-1) y la de “without changing any test” (M-1). — minutos
2. Añadir rendimiento seguro y abstenciones del Modo C en los 65 casos; separar parche inicial y final (C-2, M-7). — 1 h
3. Unificar costos a precio de lista (M-6); regenerar la auditoría para esta versión (m-8). — 1–2 h
4. Análisis “solo veto” y Modo C sin los 41 casos memorizados, con datos existentes (C-3 parcial, M-4). — 2–3 h
5. Baseline de umbral de confianza + curva riesgo–cobertura, si la confianza está en los registros (M-2). — 2 h
6. Reformular la sección de prerregistro (C-4); añadir Funding/COI/IRB/declaración de uso de IA (e-2). — 30 min
7. Inspeccionar a mano los 8 parches aceptados por todas las pruebas generadas (M-8). — 2–4 h
8. Citar LIBRO, SWT-Bench, Issue2Test y 2607.28871; verificar las cifras de Vul4Py (m-1). — 1 h

---

### Comentarios confidenciales al editor
Ninguno: no se identificaron conflictos ni preocupaciones de integridad que requieran un canal aparte. La observación C-4 es de transparencia y se comunica abiertamente al autor.

*Borrador generado con asistencia de IA (Claude) a petición del autor. Todas las cifras recalculadas están en §4; las referencias no verificadas se marcan como tales en §8.*
