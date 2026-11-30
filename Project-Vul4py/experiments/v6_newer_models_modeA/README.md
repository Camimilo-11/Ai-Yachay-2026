# v6: newer models and the repair brief (Mode A), plus two side judges

November 27-29, 2026. Decisions: `../../prereg/decisiones_v5_2.txt`, `../../prereg/decisiones_modo_a.txt`,
`../../prereg/decisiones_jev.txt`. Paper: RQ3b and "Other judges and pilots".

| What | Main result | Evidence |
|---|---|---|
| Claude Sonnet 5.5 and Opus 5.5 alone (C0) on the 95 cases | Opus VRR 42.4%, FAR 57.6%; Sonnet VRR 29.8%, FAR 67.1% | `registros_v52_modoA.tgz` (`runs/v52/`) |
| Mode A: an analyst (Opus) writes one frozen repair brief per case from the retrieval; Sonnet and Opus repair with it | Opus VRR 45.7%, FAR 54.3%; +12.1 points on the initial patch (CI +2.0 to +21.8); claims in 94 of 94 cases | `registros_v52_modoA.tgz` (`runs/modoA/`), `analisis.md`, `analisis.json` |
| Memorization audit of the briefs | 41 of 95 briefs repeat lines of the official fix; the gain holds without them (+15.4 points) | `analisis.md` |
| JEV (TypeSafe AI) as a second judge of 388 frozen patches | AUROC 0.66 (CI 0.55-0.76), below the repairer's own confidence (0.76); no probability reached 0.80 | `jev/registros_jev.tgz` |
| Bytecode evidence pilot with GPT-6.2 Sol in Codex (5 cases, control vs. bytecode summary) | No verdict changed: 3 of 5 verified and 2 false claims in both arms | `bytecode_pilot/` (cases, runs, `manifest.json`, `codex_rea_eval.csv`) |

`analisis.md` is the one-time analysis fixed before it ran; `registros_*.tgz` hold the per-case records (answers,
patches, oracle evaluations, tokens).
