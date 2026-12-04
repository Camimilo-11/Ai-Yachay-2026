# Revisión por pares, segunda ronda (borrador de trabajo) — nivel de exigencia tipo Nature

**Manuscrito:** *A Claim Is Not Evidence: False Assurance in LLM-Based Vulnerability Repair* — C. Vasquez. Versión revisada (PDF del 3 dic 2026, 13:19; 20 págs., plantilla MDPI *AI*).
**Comparada con:** la versión de las 12:17 (19 págs.), revisada en `Revision_por_pares_A_Claim_Is_Not_Evidence.md`.
**Materiales:** ambos PDF, el repositorio local `Project-Vul4py` (resúmenes por caso, registros comprimidos del Modo A, confirmación de v4, `prereg/`, historial git).
**Naturaleza:** borrador generado con asistencia de IA para el propio autor. No es una decisión editorial.

---

## 0. Herramientas

| Usada | Para qué |
|---|---|
| Skill `investigacion-cientifica:peer-review` | Estructura (afirmación–evidencia, estadística, reproducibilidad, canales separados). Scripts de *intake* no ejecutados: es una autoevaluación del autor, no una revisión confidencial de terceros. |
| `pdftotext` + `diff` | Comparar frase por frase las dos versiones. |
| Python en tu equipo | Recalcular, a partir de los registros crudos, la nueva regla de confianza ≥ 0,95 y hacer un análisis nuevo de cobertura igualada para el Modo C. |
| Búsqueda web | Verificar las nuevas referencias (Issue2Test). |

No disponibles: API de arXiv/OpenAlex desde el sandbox (bloqueada por proxy). No se re-ejecutó ningún experimento.

**Nota de competencia/conflicto:** quien redacta este borrador es un modelo de Anthropic (Claude) y el manuscrito evalúa modelos de Anthropic frente a otros. No cambia las cifras (todas recalculadas desde tus datos), pero conviene que un revisor humano valide las valoraciones comparativas entre proveedores.

---

## 1. Qué cambió respecto a la versión anterior

| Observación de la ronda 1 | Estado | Comentario |
|---|---|---|
| C-1 “confirmation” en la contribución 3 | ✅ Resuelto | Ahora: “on unused cases its effect was smaller and not statistically confirmed”. |
| C-2 Rendimiento seguro y abstenciones del Modo C (65 casos) | ✅ Resuelto en Resultados | Añadido: “no claim in 10 of the 65 cases, and its safe yield rose only from 49.2% to 53.8%”. **Falta en el abstract** (ver R-3). |
| C-3 Confusión por las rondas extra del Modo C | 🟡 Reconocido, no resuelto | Nueva frase en Limitaciones. El control sigue sin correrse; el análisis “solo veto” (posible con los datos actuales) no se hizo. |
| C-4 Prerregistro no verificable | 🟡 Parcial | §3.6 ahora dice “not externally timestamped, and some were completed with addenda”. Pero **§3.5 sigue diciendo “Each stage was fixed in writing before it ran”** (contradicción interna, ver R-1). |
| M-1 “without changing any test” | ✅ Resuelto | “without editing any test: tests that fail even with the official fix were deselected”. Falta el número de pruebas y casos. |
| M-2 Baseline de confianza | ✅ Añadido (parcialmente) | Regla de confianza ≥ 0,95 en GPT-6.2 Sol. **Verificada** (§3). Falta la comparación equivalente para el Modo C, que es la decisiva; la hice aquí (§3). |
| M-3 Circularidad de la regla de cobertura | 🟡 Parcial | Las Conclusiones añaden “in hindsight a threshold on the model's own confidence did as well”, pero siguen llamándola “confirmed” sin decir que usa la huella del fix oficial. |
| M-4 Memorización en el Modo C | ❌ Pendiente | |
| M-5 Varianza entre corridas | ❌ Pendiente | Solo en Limitaciones. |
| M-6 Costos inconsistentes | ✅ Resuelto | 12,2 USD del bucle + 14,2 USD de las pruebas, coherente con la Tabla 6. (Los 14,2 USD no se pudieron verificar con los resúmenes disponibles.) |
| M-7 Parche inicial/final | ✅ Resuelto | Ambas cifras explícitas. |
| M-8 “El límite está en el oráculo” | ❌ Pendiente | Sigue apoyado en dos análisis exploratorios en 33 casos sin inspección manual. |
| M-9 Validez externa / caso de uso | 🟡 Sin cambios relevantes | |
| m-1 Cifras de Vul4Py (41 y 4) | ❌ Pendiente | La versión de arXiv consultada dice 24–43 y ≤ 5. |
| m-8 Auditoría desactualizada | ❌ Pendiente | `audit_summary.json` sigue refiriéndose a otra versión. |
| e-1 Restos internos | 🟡 Parcial | Quitado “v5.1” y “5b”. Siguen “JEV” en la nota de la Tabla 5 antes de definirse (§4.9) y “the instance” sin presentar. |
| e-2 Secciones MDPI | ✅ Resuelto | Funding, IRB, Consentimiento, COI y declaración de uso de IA añadidos. Bien redactados. |
| e-3 “Proceedings of the Proceedings” | ❌ Pendiente | 17 apariciones, incluidas las nuevas referencias. |
| Omisión de LIBRO, SWT-Bench, Issue2Test | ✅ Resuelto | Bien integradas. Issue2Test (32,9 %, ICSE 2026) verificada. |

**Balance:** 9 resueltas, 5 parciales, 6 pendientes. La revisión fue rápida y en la dirección correcta: el manuscrito ya no sobrevende el Modo C.

---

## 2. Valoración global de esta versión

El texto es ahora **honesto en casi todos los puntos que importan**: el abstract, la contribución y las conclusiones reconocen que la confirmación falló, la abstención aparece en Resultados y la confusión por rondas extra está declarada. Lo que queda no es retórica sino **evidencia faltante**: el control de iteraciones, la memorización y la inspección de los 8 parches.

El cambio más importante de esta ronda es el baseline de confianza, y tiene dos caras:

1. **Debilita la regla de cobertura.** Con GPT-6.2 Sol, umbralizar la propia confianza da el mismo FAR (45,5 % vs 47,8 %) con más rendimiento seguro (28,6 % vs 19,0 %), sin usar la huella del fix oficial. La regla de cobertura, aunque “confirmada”, queda dominada por una alternativa gratuita.
2. **Fortalece el Modo C, si se reporta.** Con los registros de Opus, el Modo C supera a la confianza del propio modelo a cobertura igualada (§3). El manuscrito no hace esta comparación, que es su mejor argumento a favor del Modo C.

Sigue sin haber *fatal flaw*. Bajan los problemas críticos de 4 a 2 (C-3 sin control y la contradicción del prerregistro).

---

## 3. Verificación cuantitativa de lo nuevo

### 3.1 Regla de confianza ≥ 0,95 (GPT-6.2 Sol, 63 casos no usados) — verificada

Extraje `"confidence"` de `llm_response.json` de los 63 casos completos (`experiments/v4_evigate_confirmation/confirm/c0/`):

| Regla | Afirmaciones | Falsas | FAR | Rendimiento seguro |
|---|---:|---:|---:|---:|
| Reparador | 61 | 40 | 65,6 % | 33,3 % |
| Cobertura de la pista (confirmatoria) | 23 | 11 | 47,8 % | 19,0 % |
| Confianza ≥ 0,95 (post hoc) | 33 | 15 | **45,5 %** | **28,6 %** |

Coincide exactamente con el texto (l. 253–254).

### 3.2 Análisis nuevo (post hoc, descriptivo): ¿supera el Modo C a la confianza del propio Opus?

A partir de `registros_v52_modoA.tgz` (intento congelado de Opus en Modo A = ronda 0 del Modo C):

- Las confianzas de Opus van de 0,45 a 0,96, con AUROC 0,72 (muestra principal) y 0,755 (65 casos). **El umbral 0,95 no se transfiere entre modelos:** con Opus dejaría 1 afirmación en 29 y 0 en 65. Cada modelo necesitaría su propia calibración.
- **A cobertura igualada** (afirmar solo los *k* casos de mayor confianza, con *k* = afirmaciones del Modo C):

| Muestra | Sistema | Afirmaciones | FAR | Rendimiento seguro |
|---|---|---:|---:|---:|
| Principal (29) | Opus, top-26 por confianza | 26 | 57,7 % | 37,9 % |
| | **Modo C** | 26 | **26,9 %** | **65,5 %** |
| No usados (65) | Opus, top-55 por confianza | 55 | 45,5 % | 46,2 % |
| | **Modo C** | 55 | **36,4 %** | **53,8 %** |

**Lectura:** en los 65 casos nuevos, a igual número de afirmaciones, el Modo C tiene 9 puntos menos de FAR y 7,6 puntos más de rendimiento seguro que filtrar por confianza. Eso responde en parte a la objeción “el Modo C solo gana por abstenerse”. Dos salvedades: es post hoc, y el Modo C también cambia los parches (bucle), así que no es un filtro puro. Recomiendo añadirlo como análisis exploratorio, con una curva riesgo–cobertura.

### 3.3 Cifras heredadas

Las 24 cifras inferenciales verificadas en la ronda 1 no cambiaron y siguen reproduciéndose. El reajuste de los costos del Modo C (12,2 USD a 4/20 USD por millón de tokens) coincide con los tokens del resumen.

---

## 4. Observaciones vigentes, clasificadas

### CRITICAL ISSUES

**R-1. Contradicción interna sobre el prerregistro.**
- *Ubicación:* §3.5 (“Each stage was fixed in writing before it ran: models, cases, conditions and analysis”) vs. §3.6 (“the files are not externally timestamped, and some were completed with addenda afterwards”) y Data Availability (“decisions written before each stage”).
- *Problema:* el historial git sigue mostrando los archivos de decisiones añadidos después de las corridas que gobiernan. §3.6 ya lo matiza; §3.5 no.
- *Acción:* reemplazar en §3.5 por “Before each stage we wrote down the models, cases, conditions and analysis, in files with self-reported timestamps (Section 3.6)”. Revisar `prereg/README.md`, que aún dice “written and committed before the run it governs”.
- *Resuelto cuando:* ninguna frase del paper ni del repo afirme una pre-especificación más fuerte que la verificable.

**R-2. La ganancia del Modo C sigue confundida con las rondas extra (antes C-3).**
- *Ubicación:* §4.8, Limitaciones (nueva frase).
- *Estado:* declarado, no resuelto. La declaración es honesta, pero la conclusión práctica (“A system that claims ‘fixed’ only when its own exploit tests pass ... claimed falsely less often”) depende de separar filtro y bucle.
- *Acción con datos existentes:* análisis “solo veto”, es decir, aplicar las pruebas generadas a la ronda 0 congelada y reportar FAR y rendimiento seguro sin bucle. El dato existe: el texto ya dice que 10 de las 20 falsas afirmaciones del Modo C eran parches que las pruebas aceptaban desde la ronda 0. Añadir también la comparación de cobertura igualada de §3.2.
- *Acción con datos nuevos:* Modo A + 2 rondas de auto-revisión sin pruebas, con el mismo presupuesto.

### MAJOR ISSUES

**R-3. El abstract no refleja la abstención ni el baseline de confianza.**
- *Ubicación:* abstract, “and from 51% to 36% on 65 new cases”.
- *Acción:* añadir “partly by claiming less (safe yield 49% → 54%)”. Mantener la frase “Giving the model more context ... improved its fixes”, pero calificarla: solo con Opus y solo en el parche inicial (+12,1 pp; +4,3 pp en el final, dentro del ruido).

**R-4. La regla de cobertura sigue presentada como un hallazgo positivo pese a estar dominada.**
- *Ubicación:* Conclusiones l. 383; Discusión “What worked”.
- *Problema:* (a) usa la huella del fix oficial; (b) la confianza del modelo logra el mismo FAR con más rendimiento seguro. Llamarla “confirmed” es técnicamente cierto pero engañoso como recomendación.
- *Acción:* reformular: “the coverage rule, which relies on locations from the official fix, was confirmed on unused cases, but a threshold on the model's own confidence matched its FAR with a higher safe yield; neither is a substitute for executed evidence”. Indicar que el umbral es específico de cada modelo (§3.2).

**R-5. Memorización no analizada para el Modo C (antes M-4).** Repetir el análisis del Modo C excluyendo los 41 casos con líneas memorizadas en el *brief* (datos existentes).

**R-6. Conclusión “el límite está en el oráculo” sin inspección manual (antes M-8).** Inspeccionar los 8 parches aceptados por todas las pruebas generadas y clasificar cada uno como fallo real o exigencia del oráculo. Son 8 casos; es la acción de mayor valor por hora que queda.

**R-7. Varianza entre corridas (antes M-5).** Sin cambios. Al menos repetir C0 y Modo C en un subconjunto, o moderar las comparaciones de 2–8 casos.

**R-8. Número de pruebas deseleccionadas.** La frase ya es correcta, pero conviene cuantificar: en `code/dataset/meta_overrides/` conté al menos 123 identificadores deseleccionados en 29 casos (conteo propio, verificar). Una línea en §4.1 y una tabla suplementaria bastan.

### MINOR ISSUES

- **r-1.** Vul4Py: “41 cases ... best directly prompted LLM, 4” (l. 46 y §5). La versión de arXiv 2608.00692 consultada dice 24–43 de 100 para agentes y ≤ 5 para petición directa. Precisar versión y configuración citadas.
- **r-2.** El umbral 0,95 se eligió post hoc y es específico del modelo; si se mantiene, añadir el FAR para 2–3 umbrales o la curva riesgo–cobertura completa.
- **r-3.** Nota del prerregistro v4 (13/27 en C1) vs. manuscrito (12/26): aclarar si es la afirmación del reparador o del jurado.
- **r-4.** “The jury multiplied the cost by 9.4”: por reparación verificada da 9,3; indicar la base.
- **r-5.** Modo B como “techo”: presentarlo como cota de reparación con retroalimentación oficial, no de fiabilidad de la afirmación.
- **r-6.** AUROC de JEV vs. confianza del reparador (0,66 vs 0,76): añadir prueba de DeLong o bootstrap pareado.
- **r-7.** Regenerar `results/audit/` para esta versión del manuscrito.
- **r-8.** La declaración de uso de IA y el COI están bien; añade que un modelo de Anthropic también ejecutó partes del pipeline como reparador, analista y jurado (ya consta en Métodos, pero conviene en la misma frase del COI).

### EDITORIAL ISSUES

- **e-1.** “In Proceedings of the Proceedings of …”: 17 apariciones (refs. 1, 2, 11–14, 25, 27, 28, 30, 32, 34, 37, 38, 48, 49). Es un fallo del estilo BibTeX de MDPI con el campo `booktitle`; quitar “Proceedings of the” del `booktitle`.
- **e-2.** Nota de la Tabla 5: “Stage 6 includes the JEV judge” aparece antes de definir JEV en §4.9. Añadir “(a probability-only judge, Section 4.9)”.
- **e-3.** “the instance” (l. 198, 318, 359; Fig. 2 y 4) nunca se presenta. Una frase en §3.6: “All runs used one cloud virtual machine (the instance; specifications in the repository)”.
- **e-4.** Tabla 5: las filas “5. Cheap model with RAG” y “5. Rerun of stage 5 (not reported)” comparten número; usar “5 (rerun)”.
- **e-5.** Tabla 6 sigue con filas heterogéneas (texto libre en Entornos y Modo C 65). Figura 1: leyenda dependiente del color.
- **e-6.** Campos “Received/Revised/Accepted” vacíos.

---

## 5. Sección por sección (cambios)

| Sección | Valoración actual |
|---|---|
| Título/Abstract | Fiel en el Modo C principal y la confirmación fallida. Falta la abstención en los 65 y calificar “improved its fixes”. |
| Introducción | Contribuciones ahora precisas. Brecha bien posicionada frente a LIBRO, Issue2Test y SWT-Bench; la frase sobre SWT-Bench (“the closest idea to Mode C”) es honesta y correcta. |
| Métodos | Mejor transparencia. Queda la contradicción §3.5/§3.6 y el control de iteraciones. |
| Resultados | Más completos (abstención, confianza, inicial/final). Falta la comparación del Modo C contra la confianza de Opus. |
| Discusión/Limitaciones | Más honesta (rondas extra). “El límite está en el oráculo” sigue siendo hipótesis presentada como hallazgo. |
| Conclusiones | Bien calibradas en el Modo C; la regla de cobertura sigue sobrevalorada como recomendación. |
| Declaraciones finales | Completas y adecuadas a MDPI. |

---

## 6. Integridad, ética y estándares

- Sin señales nuevas de alerta. Las cifras nuevas que pude verificar (regla de confianza, costos del Modo C, abstención) coinciden con los registros.
- Las declaraciones de financiación, IRB, COI y uso de IA cumplen lo que MDPI exige.
- Guías aplicables, sin cambios: Baltes et al. para estudios de ingeniería de software con LLM (cumplida en gran parte), *ACM SIGSOFT Empirical Standards* y FAIR (falta un DOI persistente del artefacto, p. ej., en Zenodo). No aplican las guías clínicas o biomédicas (CONSORT, TRIPOD+AI, CLAIM, etc.).

---

## 7. Revisión adversarial (actualizada)

1. **Argumento más fuerte en contra:** el efecto del Modo C en datos nuevos es pequeño (+4,6 pp de rendimiento seguro, +7,7 pp de VRR, ambos no significativos) y está confundido con dos rondas extra de corrección. El argumento se debilita algo con §3.2: a igual cobertura supera a la confianza del modelo, pero esa comparación es post hoc.
2. **Supuesto crítico:** que el oráculo define “arreglado”. Si una fracción grande de los 20 falsos positivos del Modo C en los 65 son arreglos válidos rechazados, el FAR del Modo C está sobrestimado (lo cual *favorece* al Modo C) y las conclusiones sobre el “límite del oráculo” se vuelven centrales. Sigue sin cuantificarse.
3. **Explicación alternativa:** iterar con cualquier retroalimentación (no necesariamente pruebas del aviso) mejora parches; la abstención hace el resto. Solo se descarta con el control de iteraciones y el análisis “solo veto”.
4. **Experimento decisivo:** en un conjunto nuevo o en los 65, con presupuesto igualado: Modo A + 2 rondas sin pruebas; Modo C solo veto; confianza calibrada por modelo; Modo C completo. *Endpoint* conjunto (falsas afirmaciones por caso + no inferioridad en rendimiento seguro), registrado con sello externo y con 3 corridas por configuración.
5. **Razón más sólida para rechazar (en Nature):** alcance (un benchmark, Python, pista del fix) y resultado desplegable no confirmado. No cambia con esta revisión.
6. **¿Corregible con datos existentes?** R-1, R-3, R-4, R-5, R-8, el “solo veto” de R-2, §3.2 y todos los editoriales: **sí**. R-6 requiere solo inspección manual. El control de iteraciones y R-7 requieren corridas nuevas.

---

## 8. Puntuación (sobre 100)

| Criterio | Máx. | Ronda 1 | Ronda 2 | Motivo del cambio |
|---|---:|---:|---:|---|
| Originalidad y novedad | 15 | 8 | 8 | Mejor posicionada; al citar SWT-Bench, la novedad del Modo C se ve más estrecha, lo que compensa. |
| Impacto y relevancia | 10 | 6 | 6 | Sin cambios de alcance. |
| Rigor metodológico | 20 | 10 | 11 | Baseline de confianza añadido; confusión declarada pero no controlada. |
| Validez estadística | 15 | 8 | 9 | Abstención reportada; inicial/final separados. Sigue Fisher sobre datos pareados y sin endpoint conjunto. |
| Calidad de resultados | 10 | 6 | 7 | Costos coherentes; resultados más completos. |
| Reproducibilidad y transparencia | 10 | 7 | 7 | Mejor declaración del prerregistro, pero contradicción §3.5 y auditoría desactualizada. |
| Discusión y conclusiones | 10 | 6 | 7 | Conclusión del Modo C bien calibrada; cobertura y “límite del oráculo” aún sobrevaloradas. |
| Fundamentación bibliográfica | 5 | 3 | 4 | Omisiones clave corregidas; persiste la cifra de Vul4Py. |
| Presentación | 5 | 3 | 3 | Secciones MDPI añadidas; persisten “Proceedings of the Proceedings”, JEV, “instance”. |
| **Total** | **100** | **57** | **62** | **Insuficiente para una revista de alto impacto; adecuado para revisión mayor en una revista temática.** |

**Lectura editorial orientativa (no es una decisión):**
- *Nature / Nature Communications:* sigue sin ser competitivo (alcance y resultado central).
- *MDPI AI / revista de ingeniería de software:* revisión mayor, ahora más cerca de menor. Con R-1, R-3, R-4, R-8, el análisis de §3.2 y los editoriales (todo con datos existentes, ~1 día), estimo 68–70. Con “solo veto”, memorización e inspección de los 8 casos, 72–75.

---

## 9. Prioridades para la siguiente versión

1. Corregir §3.5 y `prereg/README.md` (R-1). — 10 min
2. Añadir abstención al abstract y calificar “improved its fixes” (R-3). — 10 min
3. Reformular la regla de cobertura como dominada por la confianza (R-4). — 15 min
4. Añadir la comparación de cobertura igualada Modo C vs. confianza de Opus (§3.2), con su salvedad post hoc. — 1 h
5. Análisis “solo veto” y Modo C sin los 41 casos memorizados (R-2, R-5). — 2–3 h
6. Inspeccionar los 8 parches (R-6). — 2–4 h
7. Editoriales: BibTeX, JEV, “instance”, Tabla 5, cifras de Vul4Py, número de pruebas deseleccionadas. — 1 h
8. Regenerar la auditoría para esta versión. — 1 h

---

### Comentarios confidenciales al editor
Solo la nota de competencia de §0: el borrador fue asistido por un modelo de Anthropic y el manuscrito compara modelos de Anthropic. No hay preocupaciones de integridad.

*Borrador generado con asistencia de IA (Claude) a petición del autor. Las cifras de §3 se recalcularon desde los registros del repositorio; el análisis de §3.2 es nuevo y post hoc.*
