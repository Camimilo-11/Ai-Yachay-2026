"""Mode C v2, step 1 (prereg/decisiones_modo_c_v2.txt). EXPLORATORY: designed from the category counts of the Mode B
diagnosis on the 65 confirmation cases (experiments/v8_modo_b65_diagnostico), which are the same cases it runs on.

Identical to modo_c_pocs.py (imported, not copied, so gen and validate are the same code) except for the two texts
the test writer receives. The changes come only from categories 1 and 3 of the diagnosis:
  - use the advisory's own concrete examples exactly, and never avoid them (category 3);
  - cover every affected item the advisory lists (category 3);
  - add two tests for generic variants of the same weakness (category 1);
so the file has exactly 5 test functions instead of 3. Everything else (validation, loop, judge) is unchanged.

usage (same as modo_c_pocs.py):
  python modo_c_pocs_v2.py gen --ids-file ids.txt --adv-dir adv --out runs/modoC2_pocs65 --models-file models.json
  python modo_c_pocs_v2.py validate --out runs/modoC2_pocs65"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modo_c_pocs as C  # noqa: E402

C.SCHEMA = "fa-modo-c-pocs/2"

C.POC_SYSTEM = (
    "You are a security engineer writing a regression test for a known, publicly disclosed vulnerability in a "
    "Python project, before anyone fixes it. You will receive the public advisory, the lines where the "
    "vulnerability is located and the current (vulnerable) source code. You have not seen any fix. Write tests "
    "that FAIL on the current code because the vulnerability is present, and that will PASS on any correct fix. "
    "Your tests are the only evidence used to decide whether a later patch fixes the vulnerability, so they must "
    "cover everything the advisory describes, not only its main example. You cannot run code.")

C.POC_USER = """Public advisory:
<advisory>
{advisory}
</advisory>

{hint_block}Source files (current, vulnerable version):

{code}

Write ONE pytest file with exactly 5 test functions.
Coverage rules:
- If the advisory gives concrete examples (payloads, inputs, module, class or function names, a proof of concept),
  at least one test must use them exactly as given. Never replace them with other examples or avoid them.
- If the advisory lists several affected items (functions, parameters, fields, properties, endpoints, entry
  points), the tests together must exercise every listed item.
- At least 3 tests must check different ways to trigger the vulnerability described in the advisory.
- 2 tests must check generic variants of the same kind of weakness that any correct fix must also block, even if
  the advisory does not mention them (for example the same attack encoded, nested, with different case or
  whitespace, through another public entry point, or with a closely related dangerous value).
Other rules:
- Each test must fail on the code above because the vulnerability is present, and pass on any correct fix.
- Test the observable behaviour (the attack succeeds or not). Use only modules, functions and classes that exist
  in the code above or in the standard library; do not import or expect names that a fix might add. When the
  correct behaviour is "reject the input", accept any exception (pytest.raises(Exception)) or any safe outcome,
  unless the code above already defines the exception to raise. Never assert an exact error message.
- For denial-of-service flaws, keep inputs moderate and assert a time bound (for example under 2 seconds), so a
  test never hangs or uses much memory.
- No network, no files outside a pytest tmp_path, each test under 10 seconds.
- The file will be placed at the repository root and run with pytest from there.

Answer with a short explanation of each test, then the complete file in one ```python code block.
"""

if __name__ == "__main__":
    sys.exit(C.main())
