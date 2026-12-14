# Decisions written before each run

Each decisions file (in Spanish) was written before the run it governs: models, cases, conditions, primary test and
analysis. Later changes enter only as dated addenda inside the same file. The files were committed to this repository
later, often together with their results, and they carry no external timestamp, so the repository history alone does
not prove that each decision preceded its run. The hashes quoted inside the files still match the files as committed.

| File | Governs | Version |
|---|---|---|
| `decisiones_v1.txt` | First main run with a jury of GPT models (stopped when the API credit ran out) and the C0 and C0g conditions | v3 |
| `decisiones_v2.txt` | Juror calibration v2, the cross-family jury and the main C1 run | v2-v3 |
| `decisiones_v3.txt` | evigate (executable evidence) on the 29 C1 patches | v4 |
| `decisiones_v4.txt` | Confirmatory test of the hint-coverage rule on the 65 unused cases | v4 |
| `decisiones_v5.txt` | Retrieval for a cheaper model and the rule for v6 | v5 |
| `decisiones_v5_1.txt` | Exploratory v5.1: related project code, coverage check and retrieval keyed by the case's CWE | v5.1 |
| `decisiones_v5_2.txt` | Exploratory v5.2: Claude Sonnet 5.5 and Opus 5.5 as repairers; pilot on the five slowest cases (C0, C0g, C1) and the 95 cases with C0 plus the coverage hint | v5.2 |
| `decisiones_jev.txt` | Exploratory: JEV (TypeSafe AI), a model that answers with a probability, as a second judge of the frozen patches of v5 and v5.1, measured against the oracle; question, context sent, threshold 0.90 and reading fixed before the first call | post hoc on v5, v5.1 |
| `decisiones_modo_a.txt` | Exploratory RAG mode A: an analyst (Claude Opus 5.5) reads the v5.1 retrieval and writes one frozen repair brief per case; Sonnet 5.5 and Opus 5.5 repair with it, compared with their own C0 of v5.2; memorization audit fixed before the run | modo A |
| `decisiones_modo_c.txt` | Mode C: tests written from the public advisory decide the claim; step 1, step 2, the 65-case confirmation with its fixed reading, and the exploratory tester and call-graph addenda, each followed by its result | v7 |
| `decisiones_local.txt` | Pilot of Mode C with a local open model (Qwen 3.5 9B) on three cases, and its result | v7 |
| `decisiones_modo_b65_diagnostico.txt` | Exploratory: Mode B on the 65 confirmation cases, used only as a diagnosis (categories of what Mode C's tests missed) for a Mode C v2 | v8 |
| `decisiones_modo_c_v2.txt` | Exploratory: Mode C v2 on the 65 confirmation cases, with test-writing rules taken from the diagnosis categories (advisory examples used exactly, every listed item covered, two generic variants) | v8 |
| `decisiones_modo_c_v3.txt` | Exploratory: Mode C v3 on 10 reviewed cases (`casos10_ids.txt`): robust patch application and best-patch delivery | v10 |
| `decisiones_reeval_formato.txt` | Exploratory: re-evaluation, with only the patch format repaired, of every frozen patch that did not apply (no model calls) | v11 |
| `decisiones_v5_3_fable.txt` | Exploratory v5.3: Claude Fable 5.2 as repairer in C0 with the coverage hint on the 95 cases, VRR and FAR before and after repairing only the patch format, tokens and cost per call | v13 |
| `decisiones_modo_b_fable.txt` | Exploratory: Mode B (oracle feedback, up to 2 corrections) with Claude Fable 5.2 on the 14 repairable cases it failed in C0; 8 cases excluded beforehand (7 depend on the official fix design, 1 data error) | v14 |
| `decisiones_modo_c_v3_65.txt` | Exploratory: Mode C v3 (robust patch application, best-patch delivery) of Opus on the 65 confirmation cases, against the original Mode C on the same cases | v15 |
| `decisiones_modo_c_fable.txt` | Exploratory: Mode C v3 with Claude Fable 5.2 on the 65 confirmation cases (round 0 = its frozen C0 patch, same generated tests as Opus); calibrated claim rule fixed separately before opening its records | v16 |
| `decisiones_atacante.txt` | Exploratory: independent attacker (Opus) writing attack variants against the 58 patches that Mode C with Fable claimed; the attacker breaking a patch blocks the claim | v17 |
| `decisiones_far2.txt` | Exploratory: FAR2, the same oracle with the official exploit tests relaxed under fixed rules (form of the error, exact output, new API); blind to the patches, control before any re-evaluation (no model calls) | v12 |

| Case list | Cases | Use |
|---|---|---|
| `split.json` | 100 | The single split of the valid cases, made before any run of v2-v5 (seeds 7 and 42) |
| `oracle_valid.txt` | 100 | Cases that passed the oracle control |
| `pilot_ids.txt` | 5 | Pilot cases (seed 7): tournament, pilots, calibration, v5 development check |
| `main_ids.txt` | 30 | Main sample (seed 42): v3, v4 evigate, v5 |
| `confirm65_ids.txt` | 65 | The cases never used before v4: confirmatory test, v5 |
| `confirm30_ids.txt` | 30 | Alternative confirmation sample, fixed in case of low API credit; not used |
| `v5_ids.txt` | 95 | Main sample plus confirmation cases, for v5 |
| `hard5_ids.txt` | 5 | The five cases with the slowest evaluation in v5 and v5.1, for the v5.2 pilot |
| `tester33_ids.txt` | 33 | Confirmation cases that Mode A did not repair, for the tester and call-graph runs (copy in `experiments/v7_evidence_loops/` records) |
