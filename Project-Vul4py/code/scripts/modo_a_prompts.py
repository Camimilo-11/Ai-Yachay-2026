"""RAG mode A (prereg/decisiones_modo_a.txt): the texts of the analyst who writes the repair brief and of the
block that carries the brief to the repairer. Kept in one file so that their sha256 identifies them.

The analyst sees what the repairer would see (the source files and the localization hint) plus the
retrieval section frozen in v5.1 (the case's weakness type from its public advisory, MITRE's mitigations
for it and fixes of the same weakness type in OTHER projects). It never sees the case's own fix, its tests,
the oracle or any result. The repairer then receives the brief and not the retrieval section."""
from __future__ import annotations

import hashlib

from multiagent import EVIDENCE_RULES

ANALYST_SYSTEM_A = (
    "You are a senior application-security engineer, the analyst of a repair team. You will receive the "
    "source files of a Python project that contains a known security vulnerability, the lines that the "
    "upstream maintainers changed to fix it, and reference material retrieved automatically for this "
    "weakness type. Write a repair brief for the engineer who will write the patch: what is wrong in THESE "
    "files, every place that must change, and what a complete fix must achieve. You do not write the patch "
    "or any diff. You have no internet access and cannot run code or tools.\n\n" + EVIDENCE_RULES)

ANALYST_USER_A = """{hint_block}{reference_block}Source files:

{code}

Write a Markdown document with exactly these sections:

## Weakness
The weakness type and how it shows in these files: where untrusted input enters and the dangerous operation it reaches. 3-6 sentences.

## Every place to change
One item per hinted line range (all of them: the maintainers changed each one for a reason). For each: the file and lines, what is wrong or missing there, and what must change. If a range only needs a supporting change (an import, a new helper, a constant, a new exception class), say so.

## What a complete fix must achieve
Concrete conditions the patched code must meet: which inputs must be rejected, neutralized or handled safely, on every entry point that reaches the dangerous operation, not only the most visible one.

## Behaviour to preserve
The public API, return values, exception types and messages, defaults and legitimate inputs that callers and existing tests are likely to depend on. Prefer the project's own helpers and exception classes.

## Ways fixes of this kind fail
The pitfalls that apply to this case, from this list and from the reference material: fixing one location and leaving others; checking the input after it has been used; a denylist where an allowlist is needed; normalizing or decoding after the check; raising a different exception type than the code already uses; rejecting legitimate inputs; changing a public name or signature that callers use.

## Evidence
One ```json block: a list of objects {{"claim": "...", "file": "...", "line": N, "quote": "..."}}, one per factual claim above about these files (8-25 claims).
"""

NO_REFERENCE = ("Reference material: none for this case (its public advisory gives no weakness type). "
                "Work from the code and the hint.\n\n")
REFERENCE_WRAP = "Reference material (retrieved automatically; about the weakness type, not about these files):\n\n{rag}\n"

ANALYSIS_BLOCK_A = ("Repair brief (written by the team's analyst from these files, the hint and reference material "
                    "about this weakness type; only the facts under 'Verified facts' were checked against the "
                    "code):\n\n<brief>\n{analysis}\n</brief>\n\n")
WITH_ANALYSIS_A = ", together with a repair brief written by the team's analyst"


def texts_sha256() -> str:
    blob = "\n\x00\n".join([ANALYST_SYSTEM_A, ANALYST_USER_A, NO_REFERENCE, REFERENCE_WRAP, ANALYSIS_BLOCK_A,
                            WITH_ANALYSIS_A])
    return hashlib.sha256(blob.encode()).hexdigest()
