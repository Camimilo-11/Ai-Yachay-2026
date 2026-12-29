# Experiments

One folder per version of the study, in the order they were numbered. Each folder's README says what ran, the main result and
which files hold the evidence; the decisions fixed before each run are in [`../prereg/`](../prereg/). The notes of v8-v28 are in
Spanish.

## Final paper (v0-v7)

| Folder | Dates (2026) | What it holds |
|---|---|---|
| [`v0_mvp/`](v0_mvp/) | Oct 12-14 | Pilot of the proposal: one model through NVIDIA's API on 5 cases, its harness, answers and verdicts |
| [`v1_environment/`](v1_environment/) | to Nov 24 | Scan reports per build round and the oracle control of the 100 cases |
| [`v2_pilot_tournament/`](v2_pilot_tournament/) | Nov 25 | Repairer tournament, the two pipeline pilots and the two juror calibrations |
| [`v3_main/`](v3_main/) | Nov 25-26 | Main sample (C0, C0g, C1) with every claim rule, and the GPT benchmark |
| [`v4_evigate_confirmation/`](v4_evigate_confirmation/) | Nov 26 | evigate on the 29 C1 patches and the confirmatory run of the coverage rule (65 cases) |
| [`v5_rag/`](v5_rag/) | Nov 26-27 | Knowledge base of the retrieval step, development check, main run (H1 not confirmed) and its case records |
| [`v5_1_context_cwe/`](v5_1_context_cwe/) | Nov 27 | Exploratory follow-up of v5: related project code, coverage check and retrieval keyed by the case's CWE |
| [`v6_newer_models_modeA/`](v6_newer_models_modeA/) | Nov 27-29 | Claude Sonnet 5.5 and Opus 5.5, the repair brief written from retrieval (Mode A), JEV as a second judge and the bytecode pilot |
| [`v7_evidence_loops/`](v7_evidence_loops/) | Nov 29 | Claims backed by executed tests: Mode B (upper bound), Mode C with its 65-case confirmation, the tester, the call graph and the local model pilot |

## Follow-up (v8-v28)

| Folder | Dates (2026) | What it holds |
|---|---|---|
| [`v8_modo_b65_diagnostico/`](v8_modo_b65_diagnostico/) | Dec 4 | Mode B on the 65 confirmation cases and the classification of Mode C's 20 false claims |
| [`v9_casos_modo_c/`](v9_casos_modo_c/) | Dec 12 | Ten cases read one by one, with their advisory, tests, patches and official fix |
| [`v10_modo_c_v2_v3/`](v10_modo_c_v2_v3/) | Dec 4-19 | Mode C v2 and v3 with Opus 5.5, v3 with Fable 5.2 on the 95 cases, and two stricter claim rules |
| [`v11_reeval_formato/`](v11_reeval_formato/) | Dec 12-13 | Every frozen patch that did not apply, evaluated again with only its format repaired |
| [`v12_far2/`](v12_far2/) | Dec 13 | FAR2: the official exploit tests relaxed with fixed rules, their control and the new evaluation |
| [`v13_fable/`](v13_fable/) | Dec 13-14 | Fable 5.2 alone on the 95 cases, and with the official tests as feedback on those it failed |
| [`v14_atacante_ds/`](v14_atacante_ds/) | Dec 19 | DeepSeek v4 Pro attacks the 58 patches that Mode C with Fable 5.2 claimed |
| [`v15_revision_falsas/`](v15_revision_falsas/) | Dec 19 | Reading of the 17 false claims of Mode C with Fable 5.2, and its correction of Dec 26 |
| [`v16_casos_nuevos/`](v16_casos_nuevos/) | Dec 19-22 | The new cases: draw, builds, run of the three systems and reading of the false claims. `tareas/` has the instructions given to Claude Code for the builds |
| [`v17_agente_cc/`](v17_agente_cc/) | Dec 20 | Baseline: Claude Code as a general agent with Fable 5.2 on the 65 cases |
| [`v18_pipeline_completo/`](v18_pipeline_completo/DISENO.md) | Dec 21 | Design of the pipeline that also prepares the project's environment; not run on its own, it is level 3 of v28 |
| [`v19_opus56/`](v19_opus56/) | Dec 21-22 | Opus 5.6 as repairer, alone and in Mode C v3, on the 95 cases |
| [`v20_memoria/`](v20_memoria/) | Dec 22 | Traces of the official fix in the answers of six models, and the control with the new cases |
| [`v21_juez/`](v21_juez/) | Dec 22 | The official fix in disguise and the independent judge on the 24 new cases, with its frozen tests |
| [`v22_disfraz95/`](v22_disfraz95/) | Dec 23 | The official fix in disguise on the 95 old cases |
| [`v23_juez_viejos/`](v23_juez_viejos/) | from Dec 24 | The independent judge on the patches of the final paper: frozen tests, measurements, results and the reading by hand of its disagreements |
| [`v24_parches_a_medias/`](v24_parches_a_medias/) | from Dec 26 | Patches that the evaluator applied only in part (81 of the 1,367 model patches it counted as applied), measured whole |
| [`v25_mas_modelos/`](v25_mas_modelos/) | Dec 27 | Opus 5.5, Sonnet 5.5 and Haiku 5.5 on the 24 new cases, alone and with Mode C, with two hypotheses written before the run; reading of the 13 patches that Mode C corrected |
| [`v26_juez_estricto/`](v26_juez_estricto/) | Dec 27 | What the independent judge misses: official fixes with one piece removed, given to both judges, and the reading of those that only the official tests reject |
| [`v27_segunda_lectura/`](v27_segunda_lectura/) | Dec 27 | The page with which the author reads the 31 patches of Section 4.10 again, without seeing the first reading, and the analysis written before; the reading is pending |
| [`v28_entorno/`](v28_entorno/) | Dec 27-29 | The same model with more and more environment: alone, asked again, with a pipeline that sets up its own environment, and with the official tests until they pass. Ten new cases built by hand, one by one, with their recipes and the ones discarded; records, results and a check by hand of the cases that decide |

The records of v17, `agente_cc.tgz` and `agente_reeval.tgz`, stay at this level because two scripts fixed by hash read them from
here: `v22_disfraz95/analisis_disfraz95.py` and `v23_juez_viejos/armar_parches.py`.
