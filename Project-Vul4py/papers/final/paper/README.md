# Final paper (English, MDPI) — where each result comes from

The paper itself names no files or scripts; this README maps every table and figure to the repository.

| In the paper | Source in the repository |
|---|---|
| All results (Figure 1) | `papers/final/paper/figures/make_fig_all_results.py` (values from the rows below) |
| Environments (18 → 100 cases), Figure 2 | `experiments/v1_environment/`, `prereg/oracle_valid.txt`, `prereg/decisiones_v1.txt` |
| Stages and case split (Table 3) | `prereg/split.json`, `prereg/main_ids.txt`, `prereg/confirm65_ids.txt`, `prereg/pilot_ids.txt` |
| RQ1, RQ2 (C0, C0g, C1; jury cost) | `experiments/v3_main/`, `experiments/v4_evigate_confirmation/`, `prereg/decisiones_v3.txt`, `prereg/decisiones_v4.txt` |
| RQ3a (Haiku with and without retrieval) | `experiments/v5_rag/`, `experiments/v5_1_context_cwe/`, `prereg/decisiones_v5.txt`, `prereg/decisiones_v5_1.txt` |
| RQ3b (Mode A, Sonnet and Opus) | `experiments/v6_newer_models_modeA/analisis.md`, `prereg/decisiones_v5_2.txt`, `prereg/decisiones_modo_a.txt` |
| RQ4a (coverage rule, Figure 3) | `experiments/v4_evigate_confirmation/`, `prereg/decisiones_v4.txt` |
| RQ4b (Mode B and loop audit) | `experiments/v7_evidence_loops/auditoria_loop_modoB.md`, `registros_modoB.tgz`, `prereg/decisiones_modo_a.txt` |
| RQ4c (Mode C, main sample and 65-case confirmation) | `experiments/v7_evidence_loops/modoC_copus_summary.json`, `modoC65_copus_summary.json`, `modoC_confirmacion65.txt`, `registros_modoC*.tgz`, `prereg/decisiones_modo_c.txt` |
| RQ4c, controls for claiming less and for the extra rounds (exploratory) | `experiments/v7_evidence_loops/controles_paper.py` and its output `controles_paper.txt` |
| Independent tester (exploratory) | `experiments/v7_evidence_loops/modoCt_resultado.txt`, `modoCt_copus_summary.json`, `registros_modoCt.tgz` |
| Call graph (exploratory) | `experiments/v7_evidence_loops/modoCg_resultado.txt`, `modoCg_copus_summary.json`, `registros_modoCg_local.tgz` |
| Local model pilot | `experiments/v7_evidence_loops/local_resultado.txt`, `prereg/decisiones_local.txt` |
| JEV judge and bytecode pilot | `experiments/v6_newer_models_modeA/jev/`, `experiments/v6_newer_models_modeA/bytecode_pilot/`, `prereg/decisiones_jev.txt` |
| Prices (Table 4) | official pages read on 2 December 2026; the same prices are in `results/costs/token_ledger.py` |
| Tokens and cost by stage (Table 5) | `results/costs/token_ledger.csv`, built by `python3 results/costs/token_ledger.py` from the call logs and run records |
| Scripts | `code/scripts/` (`multiagent.py`, `modo_a.py`, `modo_b.py`, `modo_c_pocs.py`, `modo_c_loop.py`, `modo_c_tester.py`, `modo_c_grafo.py`, `local_ollama.py`) |
| Figure 2 (environments) | `figures/source/make_fig_environment.py` (data: `experiments/v1_environment/scan_report_round*.tsv`) |
| Figure 4 (n8n workflow) | editable draw.io diagram `figures/source/fig_n8n_workflow.drawio` (also `.drawio.svg`, which draw.io re-opens as editable); `make_n8n_drawio.py` generates it and `render_drawio.js` exports the vector PDF. Edit it at app.diagrams.net, or import the SVG into Figma |

Build: upload this folder to Overleaf (pdfLaTeX + BibTeX), main file `main.tex`.
