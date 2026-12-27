# Borrador de respuesta a los revisores

> **Notas en español (bórralas antes de enviar).**
>
> - Este borrador se escribió **antes** de recibir comentarios. No hay ninguno inventado: donde va un comentario real, dice `[pega aquí el comentario]`.
> - La parte A son las correcciones que encontramos nosotros. Conviene contarlas aunque nadie las pida.
> - La parte B son respuestas listas para preguntas probables. **Usa solo las que te hagan**, con el texto del revisor delante, y borra el resto.
> - Todas las cifras están en la versión corregida y pasaron la auditoría. Si cambias una, cámbiala también en el paper.
> - Los números de sección, tabla y figura son los de `A_Claim_Is_Not_Evidence_revision.pdf`. Los de línea cambian al compilar: añádelos al final.

---

Dear Editor and Reviewers,

Thank you for the time spent on the manuscript *A Claim Is Not Evidence: False Assurance in LLM-Based Vulnerability Repair*. The revised version is attached,
with a copy that marks every change. Part A lists the corrections we found ourselves while preparing the revision, and the material we added (A11). Part B answers each comment.

## Part A. Corrections we found ourselves

After submission we recomputed every number in the paper from the raw records (model answers, test results, call logs) with a new program that does not use the
code of the study. The measured rates, intervals and *p*-values were reproduced. We also checked the sentences that explain them, and several did not hold.
These are the corrections, from the most to the least important.

**A1. What lowers the false claims (Abstract, Sections 4.5, 4.8, 5 and 6; Tables 6, 9 and 10; Figure 1).**
The first version said that the tests written by the model explain the fall in false claims of Mode C. We had not compared Mode C with its simplest part: requiring
only that the patch applies and passes the project's own tests. That control needs no model call. It leaves 35.3% false claims on the main sample (6 of 17) and
34.7% on the unused cases (17 of 49), against 62.1% and 50.8% on the model's word. Most of the fall comes from running the patch at all. The generated tests lower the
rate a little more (30.8% and 27.0%; but see A3), and the revisions add correct and false claims in similar numbers (18 and 13). The paper now reports each part separately,
says that the check barely helps with GPT-6.2 Sol (59.3% to 55.4%), and reports what happens when only the format of the diff is repaired. We computed these controls
after seeing the results, and the paper marks them as exploratory. A comparison planned in advance on new cases gives the generated tests a larger part (A11).

**A2. What a "false" claim means (Abstract, Sections 1, 3.2, 3.4, 4.9 and 4.10; Tables 6, 11 and 12).**
The first version said that "the flaw was still there". What we measured is that the security tests of the official fix still failed. The two are not the same, because
those tests can reject a valid fix. We measured how often: we gave the official fixes other names and messages, without changing what they do, and the official tests
rejected 30 of 94. Section 4.9 is new and reports it. On the other 64 cases every false-claim rate is lower and the order of the rules does not change.
We then measured whether the flaw itself was still there. A model that repaired nothing in the study wrote new attack tests for 94 cases. Each test had to fail on the vulnerable code and pass with the official
fix, also under other names, and all were frozen before measuring any patch. With them, the flaw was still there in 7.1% and 18.3% of the claims of GPT-6.2 Sol (Section 4.10, also new). The main conclusion holds:
with Mode C the share of claims that leave the flaw falls from 41.4% to 0% and from 29.7% to 5.5%. Two other results become weaker with these tests, and the paper says so: the coverage rule does not reduce the flaws,
and the advantage of Opus 5.5 over GPT-6.2 Sol, once the format of its diffs is repaired, shrinks from 20 cases to 7.

**A3. Patches applied only in part (Sections 3.1, 4.5, 4.8 and 5; Tables 9 and 10).**
The benchmark's procedure applies a patch with `git apply` or GNU `patch` and trusts the exit code. When a model miscounts the lines of a hunk, the tool can skip what follows and still report
success, so the tests judge half a patch. We found this while reading patches by hand and then checked the stored patches: 81 of the 1,367 that counted as applied had gone in only in part, one of them from
GPT-6.2 Sol. The figures as delivered keep the rule of the benchmark, and four rows of Table 9 would lose one verified repair each without it. The figures with the format of the diff repaired now
use the whole patches. Two readings changed. We can no longer say that the generated tests tell apart the patches that pass the project's tests (*p* = 0.041 as run, 0.19 without those patches). And the
repair brief does help Sonnet 5.5 once the format of its diffs is repaired (52 verified repairs against 41 of 94, *p* = 0.007).

**A4. Three examples that were wrong (Section 5).**
The first version said that three of the remaining false claims of Mode C were real flaws, because the messages of the failed tests looked like it. We ran them and none is a flaw: one test lowers
Python's recursion limit, one expects an error where the patch ignores a late message, and one looks for the mask of a password in a log line that is cut before it. The sentence is corrected, and the
two claims in which the flaw is really still there are now named.

**A5. The coverage hint (Sections 3.4 and 4.5; Tables 2, 6 and 9; Figure 1).**
Sonnet 5.5 and Opus 5.5 had a second call when their first patch left a hinted line range untouched. The first version named this step only once and called these rows "C0".
They are now "C0 + coverage hint", the step is described, and Table 9 gives the results with a single call. With one call each, Opus and Sonnet verified fewer repairs
than GPT-6.2 Sol (−10.9 points, 95% CI −21.6 to +0.2, and −16.3 points, −26.9 to −5.2).

**A6. The coverage rule (Algorithm 2, Section 4.6).**
Algorithm 2 did not describe exactly the rule that we ran. The rule looks at whole hunks of the diff, with their context lines. The algorithm is corrected, and Section 4.6 now
shows that the first result depends on one case (*p* = 0.024 as run, 0.051 if only changed lines count). When all 65 cases completed, *p* is 0.007 and 0.017.
With the independent attack tests of A2 the rule does not reduce the flaws, and Section 4.10 says it.

**A7. Results that we had not reported.**
Section 4.4 adds a second design of the retrieval experiment, which the first version listed only in the cost table. It changed nothing (17 against 16 repairs on 93 cases).
Section 4.3 adds two other readings of the jury (its verdict before the revision, and a rule with a confidence threshold fixed before the run), Section 4.6 the looser version of the coverage rule, and Section 4.12 a small trial on the five slowest cases.
Section 3.5 reports an interrupted first attempt at stage 3, whose outputs were set aside, the second evaluation of the GPT-6.2 Sol patches, and the calls of stage 6 that a usage
limit stopped and that were run again.

**A8. Refusals (Sections 2, 4.8 and 6).**
The first version said that only Sonnet 5.5 left two cases without attack tests. Opus 5.5 also left two, because it refused or its safety filter cut off the answer.

**A9. Counting errors.**
Table 5 counted 98 calls twice; the total is 1,996 calls and 293.53 USD, not 2,094 and 318.51. One cost in Table 6 was 2.20 USD, not 1.65. The numbers of generated tests included entries that
the model did not write. In one of the 65 cases our harness also ran the project's style check as if it were a generated test, so Mode C made no claim; without it, Mode C would have made one more
false claim (21 of 56 instead of 20 of 55). The paper keeps the numbers of the run and reports this in Section 4.8.

**A10. Smaller corrections.**
The study measured claims on 95 cases, not 100. The comparison with Vul4Py now uses the patches that pass its oracle (43 and 5 of 100) next to those confirmed by hand (41 and 4).
The analyst of C1 is named (GPT-6 Luna). Figure 1 now has 26 configurations and does not rely on colour alone. Two statements whose logs we could not find were removed.

**A11. New material (Sections 3.4 to 3.6, 4.7, 4.8, 4.10 and 4.11; Tables 6, 13 and 14; Figure 4).**
Some questions could not be answered with the 95 public cases, whose fixes the models may remember, so we added 24 vulnerabilities fixed after the training cutoff. The rules to choose them were written before building any.
(a) With a newer model (Claude Fable 5.2), the official tests reject 14 of the 21 claims of Mode C, against the hypothesis that we had written, and the independent tests find no working attack against any of them.
(b) With three more models and two hypotheses written before the run, Mode C leaves the flaw in 1 of 55 claims, against 21 of 49 on the model's word (*p* < 0.001) and 13 of 48 with the project's tests alone once the format of the diff
is repaired (*p* = 0.020). (c) We measured what the independent tests miss, by removing one block at a time from the official fixes: they notice an estimated 96% of what the advisory names and 66% of what the official fix closes.
The paper gives the limits next to each result: the generated tests and the independent ones come from the same advisory, and 9 of the 13 patches that Mode C corrected still do less than the official fix.

> **Notas.** A1 y A2 son las que cambian el mensaje: cuéntalas primero y sin suavizarlas. Si el editor pide una carta corta, deja A1 a A6 y A11 y resume el resto en una frase. A11 es trabajo nuevo, no una corrección: dilo así, y pregunta al editor si prefiere que vaya como material suplementario. A3 y A4 son
> errores nuestros que nadie vio: contarlos así da más confianza que esperar a que los encuentren.
> La lista completa, con el texto de antes y de ahora, está en `CAMBIOS.md`.

---

## Part B. Answers to the reviewers

### Plantilla para cada comentario real

> **Reviewer N, Comment M:** `[pega aquí el comentario]`
>
> **Response:** `[qué hicimos y por qué]`
>
> **Change:** `[sección, página y líneas; o "no change", con el motivo]`

### Likely questions (use only the ones that are asked)

**B1. Does the effect come from the generated tests, or from running anything at all?**
Mostly from running the patch. Requiring only that the patch applies and passes the project's tests leaves 35% false claims in both samples. The generated tests add a smaller part: among
the 66 patches that pass that check, they accept 36 of the 43 correct ones and 14 of the 23 wrong ones (one-sided Fisher, *p* = 0.041, exploratory), but without four patches that had been applied only in
part the difference is no longer clear (*p* = 0.19). Sections 4.8, 4.10 and 5 say so. On 24 new cases, with three models and a plan written before the run, the generated tests do make a clear difference: 13 of 48 claims
that pass the project's tests leave the flaw, against 1 of 55 with Mode C (*p* = 0.020, Section 4.11).

**B2. Then what is Mode C for?**
As a filter, the generated tests alone, without revisions, left the lowest rate on the unused cases (27.0%), at the cost of 7 correct claims over the two samples. They are also the only
part that looks at the attack, and that matters when patches already apply: with GPT-6.2 Sol the project's tests alone leave 55.4%. On the new cases, where the comparison was planned, the generated tests
noticed the 13 flaws that the project's tests had let through with three Claude models, and one correction fixed each of them. We did not run Mode C with GPT-6.2 Sol. As a way to get more repairs, Mode C is not clearly better than a program that repairs the format of the diff and runs the
project's tests without any model (78 right repairs against 82 of 93 by the independent attack tests), and Sections 4.8 and 4.10 say so.

> **Nota.** En los 94 casos viejos no digas que el Modo C es más fiable que la comprobación simple: 33.3 contra 34.8 %, y con el juez independiente 3 de 81 contra 8 de 66, pero 4 de
> esas 8 son parches aplicados a medias. En los 24 nuevos sí se puede decir, con el juez independiente (1 de 55 contra 13 de 48, planeado). Con las pruebas oficiales, no: 80.0 contra 81.2 %.

**B3. Does the oracle reject valid fixes?**
Yes, and Sections 4.9 and 4.10 measure it. The official tests reject the official fix itself, with other names or messages, in 30 of 94 cases (31.9%, 95% CI 23.4–41.9). Of the 295 different patches that they
reject only for their exploit tests, independent attack tests find no working attack in 194 (65.8%). We read 20 of those at random: in 13 the official test asks for something that is not the flaw, in 6 the official
fix also closes something that the advisory does not mention, and in 1 the repair is incomplete. So the official rate is probably too high and the independent one too low, and the paper gives both.

**B4. Is the comparison between GPT-6.2 Sol and the Claude models fair?**
In the first version it was not clear. Opus and Sonnet had a second call in part of the cases, and they were called through a command-line client, not through an API. Table 9 now gives the result with a
single call, where neither beats GPT-6.2 Sol, and the result with the format of the diff repaired, where Opus verifies 58 of 92 cases and GPT-6.2 Sol 38. By the independent attack tests that difference is smaller (76 against 69
right repairs in the same 89 cases, *p* = 0.065, Section 4.10). The client is listed as a limitation.

**B5. The only confirmed hypothesis depends on one case.**
It does in the first evaluation, and Section 4.6 now says it. On the evaluation in which all 65 cases completed, *p* is 0.007 with whole hunks and 0.017 with changed lines. We also show that the
repairer's own confidence does at least as well, and that with independent attack tests the rule does not reduce the flaws (18.2% against 18.3%), so we do not recommend it as a method of its own.

**B6. Why should we believe that the plans were written before the runs?**
The record has no external timestamp, and Section 3.6 says so. The repository keeps the plans, their later addenda and the results that went against us, such as the retrieval test and the
confirmation of Mode C, which failed. For the last stage (three more models and the check of the
independent tests) the plans were on GitHub before the runs started. In future work we will register the plan with a third party before running.

> **Nota.** Si preguntan por el historial de Git: varios planes se subieron después de correr. No digas que se subieron antes. Los de la etapa 9 sí: el commit 4b647777 llegó a GitHub unos minutos antes de lanzar. La última frase es una promesa tuya: déjala solo si lo vas a hacer.

**B7. The models may have seen these vulnerabilities in training.**
They may have. In 41 of the 95 briefs the analyst wrote lines or messages of the official fix that it had not been shown. Without those cases the advantage of the brief remained (+15.4 points on the first
patch), and on the unused cases false claims were 40.0% on the model's word, 22.2% with the project's tests and 17.2% with Mode C. This does not rule out memory in the repairer. That is why
we added 24 vulnerabilities fixed after the training cutoff (Section 4.11). There, names that only the official fix defines, which a newer model had written in 39 of 47 old cases, appear in 3 of 16, and the official tests reject
many more claims, but the independent tests find almost no flaw left with Mode C.

**B8. The samples are small and each configuration ran once.**
Yes. Every rate carries its interval, and we avoid claims that the intervals do not support: the jury and the gate "did not detectably lower" the rate, and the confirmation of Mode C on the 65 cases failed. On the new cases the two
planned comparisons held, with 24 cases and three models, tested case by case because the three models repair the same ones. More cases would
help more than more runs, but we have no estimate of the variation of Mode C from run to run.

**B9. The hint comes from the official fix, so the setting is not realistic.**
We followed the protocol of Vul4Py. Sections 3.1, 5 and 6 say where the hint comes from, that the task is easier than real repair, and that outside the benchmark the location would have to come from the
advisory or a scanner.

**B10. The same model wrote the brief, the tests and the patches.**
In Mode C, yes, and it is a limitation. We tried another model as the test writer, with real security tests as examples, on the 33 unused cases that Mode A did not repair. The result did not change: 18
false claims of 23, against 19 of 26 (Section 4.8). On the new cases Opus wrote the tests and three models repaired; without the patches of Opus the result also holds (*p* = 0.002 and 0.047, Section 4.11).

**B11. How were tests left out of the oracle?**
Nearly all of them fail even with the official fix. In the 95 cases the oracle leaves out 2,018 functional tests and 65 test files, against about 71,000 tests that run, and 81 exploit tests and 3 files,
against about 8,600 (Section 4.1). We did not edit any test.

**B12. An AI assistant helped to write a paper that evaluates models of the same company.**
It is disclosed in the Acknowledgments and in the conflict of interest statement. No model decides a result: every patch was frozen before it was tested, and the verdict comes from tests that run. The main results use
the official tests. The independent attack tests were written by a Claude model, which the paper states as a limit, and they were frozen before measuring any patch. The numbers can be recomputed from the raw
records without any model.

> **Nota.** Antes de enviar, confirma la frase de los Acknowledgments (ver `CAMBIOS.md`, sección 7).

**B13. Can the numbers be reproduced?**
Yes. One command recomputes them from the raw records in seconds, with Python and no other package. Running the experiments again needs the models and the environments, and the answers will vary.

> **Nota.** El comando está en el `README.md` de esta carpeta. Si el revisor lo pide, dale el enlace del repositorio, que ya está en el paper.

**B14. Why should we trust attack tests written by a model?**
Each test had to fail on the vulnerable code and pass with the official fix, also under other names and messages, in three runs, and all were frozen before measuring. The writer saw no patch and no verdict. We read the 11 patches of
GPT-6.2 Sol that apply and in which these tests still find the flaw, and in all of them the flaw is real. They also miss some gaps (one in the 20 disagreements that we read), so passing them does not prove that a patch is safe.
We measured how much they miss with official fixes from which we had removed one block (Section 4.10): they notice an estimated 96% of what the advisory names (95% CI 83–99) and 66% of everything that the official fix closes (58–75). The
paper treats their rate as a lower bound and the official one as an upper bound.

> **Nota.** El único rechazo equivocado que encontramos fue en una prueba de uso normal (CVE-2024-22190). No cambia ninguna cifra de "la falla sigue ahí".

**B15. The generated tests of Mode C and the independent tests come from the same advisory. Is the result circular?**
In part, and Section 4.11 says so. A patch could pass both without being a good fix. We therefore read the 13 patches that Mode C corrected and ran variants of the attack or of normal use on 11. All of them close the flaw that the advisory
describes with a general change, and none is fitted to the input of a test. But 9 do less than the official fix: 6 leave a variant of the attack, 2 lack a second barrier and 2 refuse a legitimate address (one is in two groups). The official
tests reject the 13. The result is that Mode C fixes what the advisory names, not that it closes every variant.

**B16. The planned comparison used cases that had already been used with another model.**
Yes. The 24 cases had been measured with Claude Fable 5.2, and the plan says it. No prompt, test, judge or rule was changed after seeing those results, and no patch of the three new models existed. So the result extends to other models, not to
other cases, and the paper lists it as a limitation.

> **Nota.** B15 es la crítica más probable a lo nuevo. No la suavices: el propio texto la dice primero.
