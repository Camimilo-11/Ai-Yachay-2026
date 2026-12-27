# Final paper (v0-v7)

**[A Claim Is Not Evidence: False Assurance in LLM-Based Vulnerability Repair](A_Claim_Is_Not_Evidence.pdf)**, December 3, 2026,
20 pages.

| File | What it is |
|---|---|
| [`A_Claim_Is_Not_Evidence.pdf`](A_Claim_Is_Not_Evidence.pdf) | The paper, the same file as `paper/main.pdf` |
| [`paper/`](paper/) | LaTeX source (MDPI template). Its [README](paper/README.md) maps every table and figure to the evidence in this repository |
| [`paper_overleaf.zip`](paper_overleaf.zip) | The same source, ready to upload to Overleaf |
| [`auditoria/`](auditoria/INFORME.md) | **Automatic audit of this version** (December 26, in Spanish, made with Claude): it checks the paper's 812 numbers (599 recomputed from the raw records, 121 against their source, 92 are labels) and 62 of its statements, and gives the corrected text for the revision. The results tables reproduce; 22 findings need a correction. Section 9 adds two found later |
| [`revision/`](revision/) | **Corrected version, ready for when the reviews arrive** (December 27, not submitted, prepared with Claude): PDF, marked changes, LaTeX, the list of changes, a draft answer to the reviewers and its own audit. It adds the follow-up: the independent judge (v23), the patches measured whole (v24), the new cases with Fable 5.2 and a general agent (v13, v16, v17, v21), three more models (v25) and what the judge misses (v26). The author has not reviewed it yet |
| [`Revision_por_pares_A_Claim_Is_Not_Evidence.md`](Revision_por_pares_A_Claim_Is_Not_Evidence.md) | First review (in Spanish, written with AI assistance): it recomputed 24 inferential figures of the draft of 12:17, and all matched |
| [`Revision_por_pares_v2_A_Claim_Is_Not_Evidence.md`](Revision_por_pares_v2_A_Claim_Is_Not_Evidence.md) | Second review, of the draft of 13:19. The paper here is later (22:52) and adds the analyses it asked for from existing data: veto only, the same number of claims by confidence, and Mode C without memorized cases |
| [`revision_parches/`](revision_parches/) | Ten patches that the generated tests accept and the official tests reject, prepared for manual review |

The earlier, longer version of the paper (v1-v5) is in [`../archive/`](../archive/). What was learned after this paper, including
what it changes in the reading of its results, is in the [main README](../../README.md#follow-up-v8-v27).
