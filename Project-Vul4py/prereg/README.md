# Decisions written before each run

Each decisions file (in Spanish) was written before the run it governs: models, cases, conditions, primary test and
analysis. Later changes enter only as dated addenda inside the same file.

**What the history proves.** The files of v1-v7 were committed later, often together with their results, so the repository alone
does not prove that they came first. From v8 on, every file says when it was written, and its first commit is earlier than the
first record of its run. For v16, the only confirmatory run of the follow-up, the file and its six addenda were committed before
any model ran. The exceptions are:

- `decisiones_modo_b_fable.txt` (v13) was committed after its run.
- `decisiones_modo_c_fable.txt` and `regla_afirmacion_calibrada.txt` (v10) were committed during the run, before its records were
  opened.
- `regla_afirmacion_advisory.txt` (v10) and the part of `decisiones_memoria.txt` about the old cases (v20) were committed after
  their results. Both analyze records that already existed.
- Addendum 1 of `decisiones_juez.txt` (v22) was committed after the run, before its result was opened.
- Addendum 2 of `decisiones_juez_viejos.txt` and the frozen tests (v23) were committed 10 seconds before the measurement started, and
  the push reached GitHub about a minute after it. Nobody had seen a result.
- `decisiones_parches_a_medias.txt` (v24) was committed 16 seconds before its run started. The push arrived within the next minute.
- Some addenda about a run in progress (v10, v13 and v17) were committed after the work they describe had started.

Commit times come from the author's computer. The hashes quoted in the files identify the scripts and data as they were used: the
versions that an addendum replaced are in the history, and the hashes of the CSV files of v16 are of their copy with Windows line
endings.

## Decisions files

| File | Governs | Version |
|---|---|---|
| `decisiones_v1.txt` | First main run with a jury of GPT models (stopped when the API credit ran out) and the C0 and C0g conditions | v3 |
| `decisiones_v2.txt` | Juror calibration v2, the cross-family jury and the main C1 run | v2-v3 |
| `decisiones_v3.txt` | evigate (executable evidence) on the 29 C1 patches | v4 |
| `decisiones_v4.txt` | Confirmatory test of the hint-coverage rule on the 65 unused cases | v4 |
| `decisiones_v5.txt` | Retrieval for a cheaper model and the rule for v6 | v5 |
| `decisiones_v5_1.txt` | Exploratory: related project code, coverage check and retrieval keyed by the case's CWE | v5.1 |
| `decisiones_v5_2.txt` | Exploratory: Claude Sonnet 5.5 and Opus 5.5 as repairers; pilot on the five slowest cases (C0, C0g, C1) and the 95 cases with C0 plus the coverage hint | v6 |
| `decisiones_modo_a.txt` | Exploratory, Mode A: an analyst (Claude Opus 5.5) reads the v5.1 retrieval and writes one frozen repair brief per case; Sonnet 5.5 and Opus 5.5 repair with it. An addendum fixes Mode B | v6, v7 |
| `decisiones_jev.txt` | Exploratory: JEV (TypeSafe AI), a model that answers with a probability, as a second judge of the frozen patches of v5 and v5.1 | v6 |
| `decisiones_modo_c.txt` | Mode C: tests written from the public advisory decide the claim; step 1, step 2, the 65-case confirmation with its fixed reading, and the exploratory tester and call-graph addenda, each followed by its result | v7 |
| `decisiones_local.txt` | Pilot of Mode C with a local open model (Qwen 3.5 9B) on three cases, and its result | v7 |
| `decisiones_modo_b65_diagnostico.txt` | Exploratory: Mode B on the 65 confirmation cases, only to diagnose what Mode C's tests missed | v8 |
| `decisiones_modo_c_v2.txt` | Exploratory: Mode C v2 on the 65 confirmation cases, with test-writing rules taken from that diagnosis | v10 |
| `decisiones_modo_c_v3.txt` | Exploratory: Mode C v3 on 10 reviewed cases: robust patch application and best-patch delivery | v10 |
| `decisiones_modo_c_v3_65.txt` | Exploratory: Mode C v3 with Opus 5.5 on the 65 confirmation cases, against the original Mode C | v10 |
| `decisiones_modo_c_fable.txt` | Exploratory: Mode C v3 with Claude Fable 5.2 on the 65 confirmation cases (round 0 = its frozen C0 patch, same tests as Opus); addendum 1 extends it to the main sample | v10 |
| `regla_afirmacion_calibrada.txt` | Secondary claim rule for that run: the coverage rule of v4, unchanged | v10 |
| `regla_afirmacion_advisory.txt` | Exploratory claim rule that uses the names in the advisory instead of the line hint | v10 |
| `decisiones_reeval_formato.txt` | Exploratory: every frozen patch that did not apply, evaluated again with only its format repaired (no model calls) | v11 |
| `decisiones_far2.txt` | Exploratory: FAR2, the same oracle with the official exploit tests relaxed under fixed rules; blind to the patches, with a control before any new evaluation (no model calls) | v12 |
| `decisiones_v5_3_fable.txt` | Exploratory: Claude Fable 5.2 as repairer in C0 with the coverage hint on the 95 cases, before and after repairing only the patch format | v13 |
| `decisiones_modo_b_fable.txt` | Exploratory: Mode B with Claude Fable 5.2 on the 14 repairable cases it failed in C0; 8 cases excluded beforehand | v13 |
| `decisiones_atacante.txt` | Exploratory: an independent attacker against the 58 patches that Mode C with Fable 5.2 claimed; planned with Opus 5.5 and changed to DeepSeek v4 Pro in addendum 1, before any test | v14 |
| `decisiones_casos_nuevos.txt` | **Confirmatory:** the new cases (source, filters, draw, builds, the three systems) and the hypothesis that at least 90% of the pipeline's claims are correct | v16 |
| `decisiones_agente_cc.txt` | Exploratory baseline: Claude Code as a general agent with Claude Fable 5.2 on the 65 confirmation cases | v17 |
| `decisiones_pipeline_completo.txt` | Draft: the system also prepares the project's environment; not run, replaced by `decisiones_entorno.txt` | v18 |
| `decisiones_opus56.txt` | Exploratory: Claude Opus 5.6 as repairer, in C0 and Mode C v3, on the 95 cases | v19 |
| `decisiones_memoria.txt` | Do the models remember the official fix? Definitions for the 95 old cases, and the control with the new ones (no model calls) | v20 |
| `decisiones_juez.txt` | Post hoc: the official fix in disguise and the independent judge on the 24 new cases; addenda 1-2 repeat the disguise on the old cases | v21, v22 |
| `decisiones_juez_viejos.txt` | Post hoc: the independent judge on the patches of the final paper (v0-v7); addendum 1 fixes how to read the control that uses no generated test, addendum 2, written after reading the frozen tests, the count without the 11 cases that a fallback model wrote, and addendum 3 records the timing and a defect found after measuring | v23 |
| `decisiones_parches_a_medias.txt` | Post hoc: the evaluator had applied some patches only in part; the same patches measured whole (no model calls); addendum 1 records the timing and what came out | v24 |
| `decisiones_mas_modelos.txt` | Two hypotheses: with Opus 5.5, Sonnet 5.5 and Haiku 5.5 on the 24 new cases, Mode C's claims leave the flaw less often than the model's word, and less often than the project's tests after repairing the diff format | v25 |
| `decisiones_juez_estricto.txt` | Descriptive: how many incomplete fixes the independent judge notices, against the official tests (no model calls) | v26 |
| `decisiones_segunda_lectura.txt` | How the author reads again the 31 patches of Section 4.10, and what the paper says depending on the agreement (no model calls) | v27 |
| `decisiones_entorno.txt` | Part 1: how the ten new cases are chosen, built and discarded, written before building them. Part 2: the same model with four levels of environment, three hypotheses, written before any patch | v28 |
| `decisiones_entorno_adenda2.txt` | Second addendum, written while the run was going and before any result: file permissions of the frozen patches, two attack tests partly written by another model, and one case that failed the control | v28 |
| `decisiones_entorno_adenda3.txt` | Third addendum, written while the run was going: our script crashed in one case while the system was building its own environment; how that case is finished without asking again for what the model had already answered | v28 |

v9 and v15 are readings of existing records and have no decisions file.

## Case lists

| File | Cases | Use |
|---|---|---|
| `split.json` | 100 | The single split of the valid cases, made before any run of v2-v5 (seeds 7 and 42) |
| `oracle_valid.txt` | 100 | Cases that passed the oracle control |
| `pilot_ids.txt` | 5 | Pilot cases (seed 7): tournament, pilots, calibration, v5 development check |
| `main_ids.txt` | 30 | Main sample (seed 42): v3, v4 evigate, v5 and later |
| `confirm65_ids.txt` | 65 | The cases never used before v4: confirmatory test, v5 and later |
| `confirm30_ids.txt` | 30 | Alternative confirmation sample, fixed in case of low API credit; not used |
| `v5_ids.txt` | 95 | Main sample plus confirmation cases, from v5 on |
| `hard5_ids.txt` | 5 | The five cases with the slowest evaluation in v5 and v5.1, for the v6 pilot |
| `tester33_ids.txt` | 33 | Confirmation cases that Mode A did not repair, for the tester and call-graph runs of v7 (copy in its records) |
| `casos10_ids.txt` | 10 | The cases read one by one in v9, used to design Mode C v3 |
| `fable_fallos14_ids.txt`, `fable_excluidos8.tsv` | 14, 8 | Mode B with Fable 5.2 (v13): the cases that ran, and those excluded beforehand with the reason |
| `fable_orig6_ids.txt` | 6 | The cases of that run where the patch format had been repaired, run again without repairing it (v13) |
| `atacante_ids.txt` | 58 | Cases that Mode C with Fable 5.2 claimed, for the attacker (v14) |
| `agente_piloto5_ids.txt` | 5 | Pilot of the general agent (seed 20261220, v17) |
| `pc_piloto5_ids.txt` | 5 | Pilot of the pipeline that prepares its environment (seed 20261221, v18); not run |
| `disfraz95_ids.txt` | 58 | Old cases whose official fix brings new names or messages (v22) |

The new cases of v16 are in `experiments/v16_casos_nuevos/` and `code/dataset/nuevos_lote*.csv`.
