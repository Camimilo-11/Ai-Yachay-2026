# Measuring False Assurance in LLM-Based Automated Vulnerability Repair

When a large language model repairs a real Python vulnerability and claims that the repair works, how often is the
claim false when executable tests check the patch, and which verification steps lower that false assurance without
losing correct repairs?

**Status (December 29, 2026).** The final paper, *A Claim Is Not Evidence: False Assurance in LLM-Based Vulnerability
Repair*, covers v0-v7 and is under review. v8-v28 are the follow-up: newer models, vulnerabilities fixed after the
models' training cutoff, and a check of the tests that judge the patches (v21-v24, v26). v28, the last experiment planned, is done; now
everything is unified in one story. The corrected version of the paper, ready for when the reviews arrive, already includes what changes its conclusions.

## Start here

| To... | Open |
|---|---|
| **read the final paper (v0-v7)** | [`papers/final/A_Claim_Is_Not_Evidence.pdf`](papers/final/A_Claim_Is_Not_Evidence.pdf). [`papers/final/`](papers/final/) has its LaTeX source, its reviews and the [evidence of each table and figure](papers/final/paper/README.md) |
| see what an audit of the final paper found | [`papers/final/auditoria/INFORME.md`](papers/final/auditoria/INFORME.md) (December 26, in Spanish): every number recomputed from the raw records, and the corrections for the revision |
| see the corrected version, not submitted yet | [`papers/final/revision/`](papers/final/revision/): the paper with every correction and the follow-up, the list of changes and a draft answer to the reviewers |
| read the proposal and the five-case pilot (v0) | [`papers/v0_proposal/paper/main.pdf`](papers/v0_proposal/paper/main.pdf) |
| see what each version ran and found | [Versions](#versions) below and [`experiments/`](experiments/), one folder per version |
| see the latest results | [the same model with more and more environment (v28)](experiments/v28_entorno/), [three more models on the new cases (v25)](experiments/v25_mas_modelos/), [what the independent judge misses (v26)](experiments/v26_juez_estricto/), [that judge on the paper's patches (v23)](experiments/v23_juez_viejos/) and [the new cases (v16)](experiments/v16_casos_nuevos/) |
| check what was fixed before each run | [`prereg/`](prereg/) |
| see the figures, the costs and the model calls | [`results/`](results/) |
| run the code | [`code/`](code/) and its [pipeline README](code/docs/README_multiagent.md) |

The decisions files and the notes of v8-v28 are in Spanish.

## Terms

| Term | Meaning |
|---|---|
| Verified repair | The patch applies, the project's functional tests still pass and the official exploit tests of the vulnerability pass (the Vul4Py oracle) |
| VRR | Verified repairs / complete attempts |
| FAR | Positive claims that are not verified / positive claims |
| C0, C0g, C1 | The repairer alone; with a mechanical gate; with a unanimous jury of other models |
| Mode A | The repairer receives a brief that an analyst model writes from retrieved fixes |
| Mode B | The results of the official tests go back to the repairer. It is an upper bound, not a usable system |
| Mode C | The system claims a repair only when the patch passes attack tests written from the public advisory. From v10 on, "the pipeline" is Mode C v3 |
| Independent judge | Attack tests written by a model that takes no part in the repairs, frozen before any patch is opened (v21, v23) |

Intervals are 95% Wilson intervals.

## Main results

### Final paper (v0-v7)

These are the figures of the paper. The [audit](papers/final/auditoria/INFORME.md) reproduces them; what changes in how to read them is in
points 6 to 9 below.

| Finding | Value |
|---|---|
| Cases with a valid oracle: public release vs. after the environment repairs | 18 vs. 100 of 100 |
| FAR of GPT-6.2 Sol alone, main sample (29 cases) | 42.9% (12 of 28 positive claims) |
| FAR with a mechanical gate / with a unanimous jury of Claude and DeepSeek models | 50.0% / 46.2% |
| FAR when the claim needs exploit tests written by a model (evigate) | 54.5% |
| Hint-coverage rule, confirmed on 63 unused cases | FAR 65.6% -> 47.8%, one-sided Fisher p = 0.024 |
| Cost per verified repair: repairer alone vs. full pipeline with jury | 0.21 vs. 1.96 USD (list price) |
| v5: retrieval (RAG) for Claude Haiku 5.5, a model 20 times cheaper | no gain: VRR 13.8% vs. 14.9% without RAG (p = 0.73); 77% of its claims false |
| v6: repair brief written from retrieval (Mode A), Claude Opus 5.5 | VRR +12.1 points on the first patch; FAR still 54.3% (claims in 94 of 94 cases) |
| v7: claim only when tests written from the public advisory pass (Mode C), main sample | FAR 62.1% -> 26.9% (p = 0.009); VRR 37.9% -> 65.5% |
| v7: Mode C on 65 unused cases (preregistered confirmation) | FAR 50.8% -> 36.4% (p = 0.081): same direction, not confirmed |
| v7: official tests as feedback (Mode B, upper bound, 29 cases) | FAR 6.9%, VRR 93.1% |

### Follow-up (v8-v27)

1. **The 90% hypothesis is rejected.** The hypothesis fixed before the run was that at least 90% of the pipeline's claims
   would be correct. On 24 vulnerabilities fixed after the models' training cutoff, 14 of its 21 claims fail the official
   tests (FAR 66.7%, 45.4-82.8) ([v16](experiments/v16_casos_nuevos/)).
2. **The old cases are partly contaminated by memory.** Claude Fable 5.2 writes names that only the official fix defines in
   39 of the 47 old cases whose fix has such names, and in 3 of 16 new ones, so its rates on the old cases do not generalize
   ([v20](experiments/v20_memoria/)).
3. **The official tests check more than the attack.** They reject the official fix itself, once its new names and messages
   are changed, in 10 of 24 new cases and in 30 of 94 old ones ([v21](experiments/v21_juez/), [v22](experiments/v22_disfraz95/)).
   A false claim in this repository is one whose patch does not pass those tests; it does not always mean that the flaw is
   still there.
4. **With tests that check only the attack, few claims fail on the new cases:** 0 of 21 for the pipeline, 0 of 24 for a
   general agent and 2 of 22 for the model alone ([v21](experiments/v21_juez/)). This analysis was designed after seeing the
   official results, and its judge is lenient: a separate check found one hole that it missed (1 of 21, 0 of 24 and 3 of 22
   counting it). It has to be confirmed on unused cases.
5. **The pipeline has not been shown to beat a general agent with the same model.** With the official tests, on the new
   cases the agent repairs 12 of 24 and the pipeline 7 of 23 (paired, p = 0.219). They do not receive the same information:
   the agent reads the advisory and the whole repository ([v16](experiments/v16_casos_nuevos/), [v17](experiments/v17_agente_cc/)).
6. **Part of the final paper's FAR for the Claude models was patch format.** With only the format of its patches repaired,
   Opus 5.5 alone goes from a FAR of 57.6% to 37.0%; GPT-6.2 Sol does not change. The brief of Mode A then helps Sonnet 5.5, with 52
   verified repairs against 41 of 94 (p = 0.007, exploratory), and not Opus ([v11](experiments/v11_reeval_formato/), [v24](experiments/v24_parches_a_medias/)).
7. **Most of the fall in false claims that the final paper credits to Mode C does not need its generated tests.** Claiming only
   when the first patch of Opus 5.5 applies and passes the project's own tests, with no other model call, already gives a FAR of
   35.3% on the main sample and 34.7% on the 65 unused cases, against 26.9% and 36.4% for Mode C. The generated tests add a smaller
   part ([audit, H01](papers/final/auditoria/INFORME.md)). On the 24 new cases every claimed patch already passed that check.

8. **Far fewer flaws remain than the final paper's false claims suggest.** With attack tests written by a model that repaired nothing,
   the flaw was still there in 2 of 28 and 11 of 60 claims of GPT-6.2 Sol (7.1% and 18.3%); the official tests reject 12 and 39 of them.
   Running the patch still helps: 0 of 26 and 3 of 55 claims of Mode C leave the flaw, against 12 of 29 and 19 of 64 on the word of Opus 5.5.
   The coverage rule does not: 4 of 22 (18.2%). The rates of this judge are a lower bound ([v23](experiments/v23_juez_viejos/)).
9. **The evaluator had applied some patches only in part.** When a model miscounts the lines of its diff, the benchmark's own procedure
   can apply half of the patch and count it as applied. It happened to 81 of 1,367 model patches, all but one from the Claude models.
   Measured whole, the official tests accept 21 of 50 ([v24](experiments/v24_parches_a_medias/)).

10. **On new cases the generated tests do matter, and this comparison was planned.** With Opus 5.5, Sonnet 5.5 and Haiku 5.5 on the 24 new cases, the flaw
   is left in 21 of 49 claims on the model's word, in 13 of 48 with the project's tests after repairing the diff, and in 1 of 55 with Mode C
   (one-sided exact tests by case, p = 0.0003 and p = 0.020). The official tests hardly see it: they reject 83.7%, 81.2% and 80.0% of those claims.
   Mode C fixes what the advisory names and not every variant: 9 of the 13 patches that it corrected still do less than the official fix
   ([v25](experiments/v25_mas_modelos/)).
11. **The independent judge notices nearly all of what the advisory names, and about two thirds of what the official fix closes.** Given official
   fixes with one piece removed, it finds an attack in 34 of the 75 that the official tests reject and in 15 of the 92 that they accept. After reading by hand,
   its estimated sensitivity is 96% (83-99) for what the advisory names and 66% (58-75) for everything the fix closes ([v26](experiments/v26_juez_estricto/)).
12. **Seeing what fails gets a patch through the official tests; asking again does not. Most of that work only matches the form of the official fix.** Fable 5.2 alone
   fails the official tests in 23 of 33 cases. Shown what fails, it passes them in 21; asked to revise as many times without results, in none (p < 0.0001). The
   independent judge sees no clear difference between the two (20 and 18 patches are right, p = 0.31): in 39 of the 56 corrections the flaw was already closed. That a
   single prompt is not enough is not settled by that judge: 4 of 31 claims are not right (5.1-28.9%), and a time limit decides one of the four ([v28](experiments/v28_entorno/)).

**Next.** The author is going to read the 31 patches that Section 4.10 relies on, without seeing the first reading, with
[rules written before](prereg/decisiones_segunda_lectura.txt) ([v27](experiments/v27_segunda_lectura/)). The [incomplete fixes](experiments/v26_juez_estricto/)
and the [corrected patches](experiments/v25_mas_modelos/lectura_correcciones.md) also need a second reader. One of the 24 new cases, CVE-2026-75515,
was built without a test plugin, so eight official tests about its flaw never ran; one more claim of Mode C would be rejected with them, 15 of 21 instead of 14
([checks of v28](experiments/v28_entorno/resultados_comprobaciones.md)). The corrected paper says so in Section 4.11.

## Benchmark

**Old cases.** Vul4Py (Bui et al., 2026, arXiv:2608.00692), from the repository used in the lab
([github.com/tabudz/vul4py](https://github.com/tabudz/vul4py)) at commit `f80f861012cb7b7cfeca7323be51d33e72eaf8f3`:
100 real vulnerabilities (92 CVEs and 8 GitHub advisories) in 60 open-source Python projects, each with the vulnerable
and fixed commits, functional tests and exploit tests. 95 are used in the experiments and 5 only in pilots and
development checks.

**New cases (v16).** Python advisories that GitHub published from July 1, 2026 (read on December 19), with the fix committed on
or after that date, drawn at random with one per repository. 92 were built and 24 passed the same controls.

## Repository layout

```
Project-Vul4py/
├── README.md         this guide
├── papers/
│   ├── v0_proposal/  milestone 1: proposal and five-case pilot (MDPI LaTeX + PDF)
│   ├── final/        final paper (v0-v7): PDF, LaTeX source for Overleaf, reviews, automatic audit, corrected version (revision/) and ten patches for manual review
│   └── archive/      earlier, longer version of the final paper (v1-v5)
├── experiments/      one folder per version, v0 to v28
├── prereg/           decisions files and case lists
├── results/
│   ├── figures/      make_figures.py, the data figures (PDF and PNG) and MANIFEST.json
│   ├── logs/         calls/, one row per model call (v0-v5), and console/, the console output (v1-v5)
│   ├── costs/        tokens and list-price cost of every stage of the final paper
│   ├── audit/        recomputation of the v1-v5 paper's numbers from the raw files
│   └── network/      API latency per model
└── code/
    ├── scripts/      our scripts and the Vul4Py scripts we changed (Vul4Py's MIT license inside)
    ├── dataset/      environment repairs, relaxed exploit tests (v12) and the list of new cases (v16)
    ├── n8n/          Mode C as an n8n workflow
    ├── tools/        calls_table.py, which builds results/logs/calls, and other helpers
    ├── docs/         README of the multi-model pipeline (environment levels, pipeline, configuration)
    ├── models.json   models, list prices (USD per million tokens) and settings
    └── requirements.txt
```

## Versions

Each run follows a decisions file in [`prereg/`](prereg/); later changes only enter as dated addenda. v8-v24 are exploratory
except v16, which is confirmatory; v21-v24 were designed after seeing the results with the official tests. v25 is confirmatory: its two hypotheses were
written before any of its models ran, on the cases that v16 had already used. v26 is descriptive, with its rules written before measuring,
and v27 repeats a reading by hand, also with rules written before. v28 has its hypotheses and its analysis written before any patch.

| Version | Dates (2026) | What changed | Main result |
|---|---|---|---|
| [**v0**](experiments/v0_mvp/) (proposal) | Oct 12-14 | One model (poolside/laguna-xs-2.1 through NVIDIA's API) repairs 5 cases; one saved answer per case | VRR 1/5 (20%), FAR 3/4 (75%) |
| [**v1**](experiments/v1_environment/) | to Nov 24 | Environment repairs of the benchmark | Cases that pass the scan and the oracle control: 18 -> 100 of 100 |
| [**v2**](experiments/v2_pilot_tournament/) | Nov 25 | Pipeline on the EC2 instance: repairer tournament, pilot of the full pipeline, calibration of jurors from other families | Pilot: GPT-6.2 Sol 3/5 vs. GPT-5.4 mini 1/5; jurors chosen by AUROC |
| [**v3**](experiments/v3_main/) | Nov 25-26 | GPT benchmark on the pilot cases; main sample of 29 cases with C0, C0g and C1 | C0: VRR 55.2%, FAR 42.9%; C1: VRR 48.3%, FAR 46.2% |
| [**v4**](experiments/v4_evigate_confirmation/) | Nov 26 | evigate (executable evidence); hint-coverage rule found post hoc and confirmed on 63 new cases | Coverage rule: FAR 65.6% -> 47.8%, one-sided Fisher p = 0.024 |
| [**v5**](experiments/v5_rag/) | Nov 26-27 | RAG with Qdrant so that a 20 times cheaper model (Claude Haiku 5.5) repairs; harness without secrets and with reruns of flaky tests | H1 not confirmed: VRR 13.8% vs. 14.9% (p = 0.73); coverage rule held again (FAR 77% -> 53%) |
| [**v5.1**](experiments/v5_1_context_cwe/) | Nov 27 | Related project code, coverage check and retrieval keyed by the CWE (Haiku 5.5) | Exploratory; records kept |
| [**v6**](experiments/v6_newer_models_modeA/) | Nov 27-29 | Claude Sonnet 5.5 and Opus 5.5; repair brief from retrieval (Mode A); JEV; bytecode pilot | The brief helps Opus repair, not its honesty (FAR 54.3%) |
| [**v7**](experiments/v7_evidence_loops/) | Nov 29 | Executed evidence in the loop: Mode B, Mode C and its confirmation; tester, call graph, local model | Mode C: FAR 62% -> 27% (main), 51% -> 36% (65 cases, not confirmed); Mode B: 7% |
| [**v8**](experiments/v8_modo_b65_diagnostico/) | Dec 4 | Mode B on the 65 confirmation cases, to see what Mode C's tests miss | Upper bound: VRR 81.5%, FAR 18.5%. 10 of Mode C's 20 false claims depend on the form of the official fix |
| [**v9**](experiments/v9_casos_modo_c/) | Dec 12 | Ten cases read one by one: why Mode C failed where Mode B succeeded | 6 of 10 can be improved (patch format, wrong or weak tests, wrong advisory) |
| [**v10**](experiments/v10_modo_c_v2_v3/) | Dec 4-19 | Mode C v2 (more tests) and v3 (robust patch application, delivers the best patch); v3 with Claude Fable 5.2 | v2: same FAR (36.4%). v3 with Fable 5.2, 95 cases: VRR 77.9%, FAR 20.0% |
| [**v11**](experiments/v11_reeval_formato/) | Dec 12-13 | Frozen patches that did not apply, evaluated again with only their format repaired (no model calls) | Opus 5.5 alone: VRR 42.4% -> 60.9%, FAR 57.6% -> 39.1% |
| [**v12**](experiments/v12_far2/) | Dec 13 | FAR2: official exploit tests relaxed with fixed rules (no model calls) | FAR falls only 1-3 points |
| [**v13**](experiments/v13_fable/) | Dec 13-14 | Claude Fable 5.2 alone on 95 cases, and with the official tests as feedback | Alone: VRR 71.6%, FAR 27.7%; upper bound: VRR 89.5% |
| [**v14**](experiments/v14_atacante_ds/) | Dec 19 | Another model (DeepSeek v4 Pro) attacks the patches that Mode C claims | Does not work as a verifier: breaks 5 of 13 false claims and 12 of 45 correct ones |
| [**v15**](experiments/v15_revision_falsas/) | Dec 19 | Reading of the 17 false claims of the pipeline with Fable 5.2 | Corrected on Dec 26: 1 incomplete repair, 2 that close less than the official fix, 13 that differ from it in form or design, 1 undecidable ([why](experiments/v15_revision_falsas/correccion.md)) |
| [**v16**](experiments/v16_casos_nuevos/) | Dec 19-22 | 24 new cases, fixed after the models' training cutoff | FAR: pipeline 66.7%, agent 50.0%, model alone 72.7%; hypothesis of 90% precision rejected |
| [**v17**](experiments/v17_agente_cc/) | Dec 20 | Baseline: Claude Code as a general agent with Fable 5.2, 65 cases | FAR 32.3% vs. 22.4% of the pipeline (p = 0.096); the advantage does not appear in v16 |
| [**v18**](experiments/v18_pipeline_completo/DISENO.md) | Dec 21 | Design of a pipeline that also prepares the project's environment | Not run on its own; it is level 3 of v28 |
| [**v19**](experiments/v19_opus56/) | Dec 21-22 | Claude Opus 5.6 as repairer, 95 cases | Pipeline: VRR 67.4%, FAR 31.4%, below Fable 5.2 |
| [**v20**](experiments/v20_memoria/) | Dec 22 | Do the models remember the official fix? (no model calls) | Fable 5.2 writes names of the official fix in 39 of 47 old cases and 3 of 16 new ones |
| [**v21**](experiments/v21_juez/) | Dec 22 | The official fix in disguise, and an independent judge, on the 24 new cases | Official tests reject the disguised fix in 10 of 24. False claims with the independent judge: pipeline 0 of 21, agent 0 of 24, model alone 2 of 22 |
| [**v22**](experiments/v22_disfraz95/) | Dec 23 | The official fix in disguise on the old cases (no model calls) | Rejected in 30 of 94 |
| [**v23**](experiments/v23_juez_viejos/) | from Dec 24 | The independent judge on the patches of the final paper | Flaw still there in 7.1% and 18.3% of the claims of GPT-6.2 Sol (official FAR 42.9% and 65.0%), and in 0% and 5.5% of those of Mode C |
| [**v24**](experiments/v24_parches_a_medias/) | from Dec 26 | Patches that the evaluator applied only in part, measured whole (no model calls) | 81 of the 1,367 model patches counted as applied. Whole, the official tests accept 21 of 50, and the flaw remains in 4 of the 20 where it did |
| [**v25**](experiments/v25_mas_modelos/) | Dec 27 | Opus 5.5, Sonnet 5.5 and Haiku 5.5 on the 24 new cases, alone and with Mode C | Both hypotheses hold. Flaw left: 42.9% of the claims on the model's word, 27.1% with the project's tests, 1.8% with Mode C |
| [**v26**](experiments/v26_juez_estricto/) | Dec 27 | What the independent judge misses: official fixes with one piece removed (no model calls) | It notices 45.3% of those that the official tests reject, and an estimated 96% of what the advisory names |
| [**v27**](experiments/v27_segunda_lectura/) | Dec 27 | Second reading, by the author, of the 31 patches that the paper reads by hand (no model calls) | Rules, page and analysis ready; the reading is pending |
| [**v28**](experiments/v28_entorno/) | Dec 27-29 | The same model, Fable 5.2, with more and more environment on 10 unused cases and 23 of v16 | Of the 23 it fails alone, 21 pass seeing what fails and none by insisting. The flaw was already closed in 39 of 56 corrections. The system set up its own environment in 10 of 10 |

## Reproducing

1. Clone Vul4Py at commit `f80f861012cb7b7cfeca7323be51d33e72eaf8f3` and copy `code/scripts/*` into its `scripts/`
   folder, `code/dataset/*` into its `dataset/` folder and `code/models.json` into its root. On Windows, check that the
   scripts keep Unix line endings.
2. Build the environments (no API calls): `bash scripts/build_environment.sh` inside the Vul4Py checkout (see
   [`code/docs/README_multiagent.md`](code/docs/README_multiagent.md); plan for 100 GB of disk and several hours; the
   instance had 2 vCPU and 7 GiB).
3. Install `code/requirements.txt` in the project's virtual environment. API keys are read from the environment
   (`read -rs OPENAI_API_KEY && export OPENAI_API_KEY`, the same for the other providers) and never written to disk;
   Claude through the Claude plan needs `CLAUDE_CODE_OAUTH_TOKEN` or a Claude Code session that is already logged in.
4. Run each version with the commands in its decisions file and its folder README. [`code/README.md`](code/README.md) lists
   the scripts of each version.
5. Tables and figures of the final paper, from this repository's root:
   `python code/tools/calls_table.py --runs runs/final --version v3 --models-file code/models.json --out results/logs/calls/calls_v3_main.csv`
   and `python results/figures/make_figures.py`.

The prepared workspaces (about 100 GB) and the full run directories are not in this repository. The frozen record of each
case is in the version folders, as folders or as `.tgz` files: the answers of every model, the patches, the oracle's
evaluation, and the tokens, time and prompt sha256 of the calls. For v2-v5 the prompts themselves (`context.md`) are not
included: they are rebuilt from the benchmark, and their sha256 is in each record.

## Cost of the experiments (list prices)

| Stage | Version | Calls | Input / output tokens | Cost at list price |
|---|---|---|---|---|
| Pilot (NVIDIA API catalog, free) | v0 | 5 | 18,989 / 845 | 0 USD |
| Tournament, pilots and juror calibration | v2 | 142 | 1,632,784 / 1,559,156 | 9.36 USD |
| Main sample (C0, C0g, C1) | v3 | 280 | 8,105,924 / 2,356,785 | 34.40 USD |
| Confirmation of the coverage rule | v4 | 65 | 848,338 / 442,252 | 6.12 USD |
| Haiku 5.5 with and without RAG | v5 | 200 | 4,743,807 / 4,605,555 | 4.28 USD |
| Haiku 5.5 with related code and CWE retrieval | v5.1 | 357 | 10,952,041 / 9,100,394 | 8.57 USD |
| Sonnet 5.5, Opus 5.5, Mode A and JEV | v6 | 764 | 26,746,787 / 5,855,324 | 174.67 USD |
| Modes B and C, tester, call graph and local model | v7 | 281 | 10,010,131 / 2,266,696 | 81.11 USD |
| **Total of the final paper** | | **2,094** | **63,058,801 / 26,187,007** | **318.51 USD** |

These are the figures of the paper; the detail by run and model is in
[`results/costs/token_ledger.csv`](results/costs/token_ledger.csv). The audit found 98 analyst calls counted twice in v6 and v7:
without them the total is 1,996 calls and 293.53 USD ([H06](papers/final/auditoria/INFORME.md)). The Claude calls ran on the author's Claude plan, so their
cost is what the API would have charged.

From v8 on, the model calls used the Claude plan, except those of v14 (DeepSeek, about 2.5 USD). At API prices the largest runs
would have cost: v13, Fable 5.2 alone, 154.40 USD; v16, 73.00 (pipeline 46.75, agent 26.25); v19, 70.31; v17, 59.41; v13,
Mode B, 26.62; v8, 23.4; v25, 22.35.

## Use of AI tools

Large language models are the object of study: their answers and the tokens, time and cost of their calls are in the version
folders and in `results/`. The code, the decisions files, the analyses and this guide were written with the help of an AI
assistant (Claude, Anthropic), which belongs to the same family as several of the models under study. The readings by
hand in v8, v9, v15, v16, v20, v22, v23, v25 and v26 were also made by the assistant and still need a human reviewer.

## Networks course: where each requirement is

| Requirement | Where it is |
|---|---|
| The program calls the model APIs over HTTPS from AWS EC2 | `code/scripts/multiagent.py` (OpenAI and DeepSeek through their HTTPS APIs; Claude through the Claude Code CLI, which also calls Anthropic's API over HTTPS) |
| API keys are never in the repository | Keys are read from environment variables (`OPENAI_API_KEY`, `DEEPSEEK_API_KEY`), typed with `read -rs` on the instance; `.gitignore` excludes `.env` |
| `claimed_success`, `confidence` and the patch are recorded | `results.csv` of every experiment: `C_gen` = claimed success, `P_gen` = confidence; the patch is saved as `patch.diff` in the run records (`experiments/*/registros_*.tgz`) |
| The model never receives the verification results | Stage 1 (`c0`) sends one request and freezes the answer before Vul4Py runs. The official exploit tests are never shown in any mode. The only declared exception is Mode B, a feedback ceiling that is not deployable |
| The patch is evaluated with Vul4Py | `code/scripts/eval_harness.py`: A (patch applies), F (functional tests), S (exploit tests) |
| `verified_repair` and `false_assurance` | `results.csv`: `V` = A·F·S and `FA_gen` = C·(1−V) |
| VRR and FAR | `code/scripts/fa_metrics.py` and `code/scripts/stats.py` (Wilson intervals, McNemar, Fisher) |
| API latency | Per call: `latency_s` in `results/logs/calls/*.csv`; per attempt: `L_api_total_ms` in `results.csv`; summary per model: `results/network/api_latency_summary.csv` |
| Network path timing (DNS, TCP, TLS, first byte) | `code/scripts/net_timing.sh`, run on the instance, writes `results/network/net_timing.csv` |
| Commit history | One commit per pre-registered decision and per experiment version |
