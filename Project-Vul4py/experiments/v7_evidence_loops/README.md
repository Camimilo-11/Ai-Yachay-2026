# v7: claims backed by executed tests (Modes B and C)

November 29, 2026. Decisions: `../../prereg/decisiones_modo_a.txt` (Mode B addendum), `../../prereg/decisiones_modo_c.txt`
(Mode C, the 65-case confirmation, the tester and the call graph, each with its result addendum),
`../../prereg/decisiones_local.txt` (local model). Paper: RQ4b and RQ4c.

| What | Cases | Main result | Evidence |
|---|---|---|---|
| Mode B: the official tests' results go back to the model (upper bound) | 29 | VRR 37.9% -> 93.1%; FAR 62.1% -> 6.9% | `registros_modoB.tgz` |
| Loop audit of Mode B (did the model game the verifier?) | 24 rounds | No test edits, no shrinking suites; error messages revealed names of the official fix | `auditoria_loop_modoB.md`, `.json`, `registros_auditoria_modoB.tgz` |
| Mode C: tests written from the public advisory decide the claim | 29 | VRR 37.9% -> 65.5% (McNemar p = 0.008); FAR 62.1% -> 26.9% (Fisher p = 0.009) | `modoC_copus_summary.json`, `registros_modoC.tgz` |
| Mode C confirmation on unused cases | 65 | VRR 49.2% -> 56.9% (p = 0.18); FAR 50.8% -> 36.4% (p = 0.081): not confirmed | `modoC_confirmacion65.txt`, `modoC_confirmacion65_adenda.txt`, `modoC65_copus_summary.json`, `registros_modoC65.tgz` |
| Controls of the confirmation, exploratory: veto only, same number of claims by confidence, without memorized cases | 65 | FAR 27.0% with the tests alone; 45.5% by confidence vs. 36.4%; 40.0% vs. 17.2% without memorized cases | `controles_paper.py`, `controles_paper.txt` (recomputed on December 24 from the records) |
| Independent tester (Sonnet 5.5 with real tests as examples), exploratory | 33 | No change: 6 vs. 7 verified, 18 of 23 vs. 19 of 26 false | `modoC_tester_adenda.txt`, `modoCt_resultado.txt`, `modoCt_copus_summary.json`, `registros_modoCt.tgz` |
| Repository call graph for the tests, exploratory | 33 | Identical to Mode C: 7 verified, 19 of 26 false | `modoCg_adenda.txt`, `modoCg_resultado.txt`, `modoCg_copus_summary.json`, `registros_modoCg_local.tgz` |
| Local model pilot (Qwen 3.5 9B, 4-bit, on a desktop) | 3 | 0 of 6 patches applied, 0 of 14 tests reproduced; claimed 3 of 3; the Mode C system claimed none | `local_resultado.txt`, `registros_modoCg_local.tgz` (`runs/local/`) |

Scripts: `../../code/scripts/` (`modo_b.py`, `audit_modo_b.py`, `modo_c_pocs.py`, `modo_c_loop.py`, `modo_c_tester.py`,
`modo_c_grafo.py`, `local_ollama.py`, `speed_local.py`, `run_local.sh`).
