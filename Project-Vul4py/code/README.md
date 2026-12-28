# Code

Everything here runs inside a checkout of Vul4Py at commit `f80f861`: copy `scripts/*` into its `scripts/` folder,
`dataset/*` into its `dataset/` folder and `models.json` into its root. The pipeline, the environment repairs and the
commands are described in [`docs/README_multiagent.md`](docs/README_multiagent.md).

| Folder or file | Content |
|---|---|
| `scripts/` | Our scripts and the Vul4Py scripts we changed; Vul4Py's MIT license is in `scripts/LICENSE-Vul4Py`. See the list by version below |
| `dataset/meta_overrides/`, `dataset/test_overrides/` | Environment repairs: 91 `meta_overrides` and 14 `test_overrides`, each with its reason in `_note` |
| `dataset/exploit_relaxed/` | v12: the official exploit tests of 21 cases relaxed with fixed rules, each with its `CAMBIOS.md` |
| `dataset/nuevos_lote1.csv`, `dataset/nuevos_lote2.csv` | v16: the 92 new cases that were built |
| `sandbox_validation/` | v1: how the environment repairs were derived, and `case_status.csv`, the outcome of each case from the first scan with the public release (18 of 100 pass) to the last repair. Added on December 26 from the package of November 25 |
| `tools/` | `calls_table.py` builds `results/logs/calls/*.csv` from the frozen run records, with list prices; `rea_evidence.py` and `v5_codex_pilot/` belong to the bytecode pilot of v6 |
| `n8n/` | Mode C as an n8n workflow (`modo_c_workflow.json`) and how to install it; each node calls a step of `scripts/modo_c_servicio.py` |
| `docs/` | README of the multi-model pipeline: environment levels, pipeline, configuration, how to run |
| `models.json`, `models_local.json` | Models, context sizes, reasoning effort and list prices (USD per million tokens); the local model of the v7 pilot (Ollama) |
| `requirements.txt` | Python packages of the project's virtual environment |

Many scripts are fixed by hash in the decisions files (`../prereg/`), so they are kept exactly as they ran.

## Scripts by version

| Version | Scripts |
|---|---|
| Used in most versions: pipeline, oracle and metrics | `multiagent.py`, `protocols.py`, `eval_harness.py`, `fa_metrics.py`, `stats.py` |
| v0, proposal and planning | `run_agent.py`, `multiagent_nvidia.py`, `simulate_design.py`, `cost_estimate.py` |
| v1, environments | `build_environment.sh`, `prepare_robust.py`, `scan_wrapper.py`, `postinstall.py`, `preflight.py`, `auto_skip.py`, `oracle_repair.py`, `vuln_only.py` |
| v2-v3, jurors and GPT benchmark | `judge_calibration.py`, `eval_codex.py` |
| v4, evigate and coverage rule | `evigate_vul4py.py`, `evigate_0.1.3.tgz`, `confirm_v4.py` |
| v5, RAG | `rag_repair.py`, `v5_prep.py`, `confirm_v5.py` |
| v5.1 | `rag_cwe.py`, `v51_context.py`, `v51_devcheck.py`, `confirm_v51.py` |
| v6, newer models, Mode A and JEV | `run_v52.sh`, `v52_gate.py`, `modo_a_prompts.py`, `modo_a_labels.py`, `modo_a.py`, `run_modo_a.sh`, `confirm_v52_modoA.py`, `jev_judge.py`, `jev_metrics.py`, `run_jev.sh` |
| v7, Modes B and C | `modo_b.py`, `audit_modo_b.py`, `modo_c_pocs.py`, `modo_c_loop.py`, `modo_c_tester.py`, `modo_c_grafo.py`, `modo_c_servicio.py` (for n8n), `prueba_abc.sh`, `local_ollama.py`, `speed_local.py`, `run_local.sh` |
| v8, Mode B on the 65 cases | `run_modo_b65.sh` |
| v10, Mode C v2 and v3 | `modo_c_pocs_v2.py`, `run_modo_c2.sh`, `patch_fix.py`, `modo_c_loop_v3.py`, `run_modo_c3.sh`, `run_modo_c3_65.sh`, `run_modo_c3_fable.sh`, `run_modo_c3_fable30.sh` |
| v11, patch format | `reeval_normalizado.py`, `run_reeval.sh`, `run_reeval_bc.sh` |
| v12, FAR2 | `far2_extraer.py`, `far2_eval.py`, `run_far2.sh` |
| v13, Fable 5.2 | `multiagent_limite.py` (`multiagent.py` plus the plan-limit wait), `run_v53_fable.sh`, `run_v53_reanudar.sh`, `tokens_por_llamada.py`, `resumen_formato.py`, `modo_b_fable.py`, `run_modo_b_fable.sh`, `prep_modo_b_fable_orig.py`, `run_modo_b_fable_orig.sh` |
| v14, attacker | `atacante.py`, `run_atacante_ds.sh`; `run_atacante.sh` (planned with Opus 5.5) was not used |
| v16, new cases | `deps_prueba.py`, `preparar_nuevos.sh`, `run_nuevos_v2.sh`; `run_nuevos.sh` was replaced before running |
| v17, general agent | `agente_cc.py`, `run_agente_cc.sh` |
| v19, Opus 5.6 | `run_opus56.sh`, `run_opus56_95.sh` |
| v21, independent judge | `disfraz.py`, `juez.py`, `juez_util.py`, `run_juez.sh` |
| v22, disguise on the old cases | `disfraz_viejos.py`, `run_disfraz95.sh` |
| v23, judge on the final paper's patches | `juez_viejos.py`, `run_juez95.sh`; `revisar_juez95.py` checks the instance before launching (read only) |
| v24, patches applied only in part | `aplicar_entero.py` (checks that the whole patch went in), `run_medias.sh` |
| v25, three more models on the new cases | `mas_modelos.py`, `run_mas_modelos.sh` |
| v26, how strict the independent judge is | `juez_estricto.py`, `run_estricto.sh` |
| v28, the same model with more and more environment | `run_entorno.sh` (both phases), `niveles.py` (the levels and the measure they share), `entorno_sistema.py` (the system sets up its own environment), `entorno_adenda1.sh` (addendum 1: reinstalls on the desktop PC the cases that its first scan did not leave clean), `entorno_adenda3.sh` and `entorno_adenda3.py` (addendum 3: finish the cases where our script crashed while the system was building its environment) |
| Networks course | `net_timing.sh` |

The analysis scripts of v10-v28 are in their version folders in `../experiments/`.
