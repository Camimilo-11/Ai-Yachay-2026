"""Mode C with the repository's call graph (exploratory; prereg/decisiones_modo_c.txt, call-graph addendum).

In the confirmation and with the tester, the generated tests missed ways to reach the vulnerable code that the
advisory does not name. That information is not in other cases but in the repository itself. Here, before the
model writes its tests, a static analysis (no model) walks the call graph backwards from the functions that
contain the hinted lines to the project's public functions, and the model receives those call paths and the code
of the entry functions, with the instruction to write one test per entry point. Everything after the tests is
mode C unchanged (modo_c_pocs.py validate, modo_c_loop.py).

The graph is name-based (a call to `x.foo()` is linked to every function named `foo`), so it over-approximates;
very common names are cut. Test, doc and example files are ignored. Nothing from the official fix is used beyond
the hint, which every mode already receives.

usage:
  python scripts/modo_c_grafo.py gen --ids-file ids.txt --adv-dir runs/adv --out runs/modoCg_pocs \
         --model claudecode:claude-opus-5-5 --models-file models.json"""
from __future__ import annotations

import argparse
import ast
import asyncio
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modo_c_pocs as C  # noqa: E402

SCHEMA = "fa-modo-c-grafo/1"
MAX_DEPTH = 3
MAX_PATHS = 12
MAX_SINGLE = 6
MAX_CALLERS_PER_NAME = 15
MAX_SNIPPET_LINES = 30
MAX_BLOCK_CHARS = 12000
SKIP_DIRS = re.compile(r"(^|/)(tests?|testing|docs?|examples?|benchmarks?|\.git|build|dist|node_modules)(/|$)")
COMMON = {"__init__", "get", "set", "run", "call", "update", "append", "format", "join", "read", "write", "close",
          "open", "items", "keys", "values", "copy", "pop", "add", "remove", "split", "strip", "encode", "decode"}

GRAPH_SYSTEM = C.POC_SYSTEM.replace(
    "the lines where the vulnerability is located and the current (vulnerable) source code.",
    "the lines where the vulnerability is located, the call paths from the project's public functions to the "
    "vulnerable code (found by static analysis) and the current (vulnerable) source code.")

GRAPH_USER = """Public advisory:
<advisory>
{advisory}
</advisory>

{hint_block}Call paths from the project's public functions to the functions that contain the hinted lines
(static analysis by name, so some paths may be spurious; "A <- B" means B calls A):
{paths}

Code of the entry functions on those paths (when not already in the source files below):
{snippets}

Source files (current, vulnerable version):

{code}

First, list the distinct public entry points through which an attacker could reach the vulnerable code, using the
call paths above and the advisory, and say which ones the advisory names. Then write ONE pytest file with one test
per entry point that really reaches the vulnerable code, between 3 and 6 test functions, covering every entry point
the advisory names and the most direct other ones.
Rules:
- Each test must fail on the code above because the vulnerability is present, and pass on any correct fix.
- Test the observable behaviour (the attack succeeds or not). Use only modules, functions and classes that exist
  in the code above or in the standard library; do not import or expect names that a fix might add. When the
  correct behaviour is "reject the input", accept any exception (pytest.raises(Exception)) or any safe outcome,
  unless the code above already defines the exception to raise.
- For denial-of-service flaws, keep inputs moderate and assert a time bound (for example under 2 seconds), so a
  test never hangs or uses much memory.
- No network, no files outside a pytest tmp_path, each test under 10 seconds.
- The file will be placed at the repository root and run with pytest from there.

Answer with the list of entry points, then the complete file in one ```python code block.
"""


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class _Fn:
    __slots__ = ("rel", "qual", "name", "start", "end", "calls")

    def __init__(self, rel, qual, name, start, end, calls):
        self.rel, self.qual, self.name, self.start, self.end, self.calls = rel, qual, name, start, end, calls


def index(root: Path) -> List[_Fn]:
    fns: List[_Fn] = []
    for p in sorted(root.rglob("*.py")):
        rel = p.relative_to(root).as_posix()
        if SKIP_DIRS.search(rel) or rel.endswith(("setup.py", "conftest.py")) or "/test_" in "/" + rel:
            continue
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        except (SyntaxError, ValueError):
            continue

        def walk(node, prefix):
            for ch in ast.iter_child_nodes(node):
                if isinstance(ch, ast.ClassDef):
                    walk(ch, prefix + ch.name + ".")
                elif isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    calls = set()
                    for n in ast.walk(ch):
                        if isinstance(n, ast.Call):
                            f = n.func
                            if isinstance(f, ast.Name):
                                calls.add(f.id)
                            elif isinstance(f, ast.Attribute):
                                calls.add(f.attr)
                    fns.append(_Fn(rel, prefix + ch.name, ch.name, ch.lineno, getattr(ch, "end_lineno", ch.lineno), calls))
                    walk(ch, prefix + ch.name + ".")
        walk(tree, "")
    return fns


def public(fn: _Fn) -> bool:
    mod_private = any(seg.startswith("_") and seg not in ("__init__.py", "__main__.py") for seg in fn.rel.split("/"))
    parts = fn.qual.split(".")
    name_ok = all(not s.startswith("_") or (s.startswith("__") and s.endswith("__")) for s in parts)
    return not mod_private and name_ok


def call_paths(root: Path, ranges: Dict[str, List[Tuple[int, int]]]) -> Tuple[List[List[_Fn]], List[_Fn]]:
    fns = index(root)
    targets = [f for f in fns if f.rel in ranges and any(a <= f.end and b >= f.start for a, b in ranges[f.rel])
               and not any(g is not f and g.rel == f.rel and g.start >= f.start and g.end <= f.end and
                           any(a <= g.end and b >= g.start for a, b in ranges[f.rel]) for g in fns)]
    callers = defaultdict(list)
    for f in fns:
        for c in f.calls:
            callers[c].append(f)
    paths: List[List[_Fn]] = []
    seen_entries: Set[Tuple[str, str]] = set()
    frontier = [[t] for t in targets]
    for t in targets:
        if public(t):
            paths.append([t]); seen_entries.add((t.rel, t.qual))
    for _ in range(MAX_DEPTH):
        nxt = []
        for path in frontier:
            last = path[-1]
            if last.name in COMMON:
                continue
            cs = [c for c in callers.get(last.name, []) if c not in path]
            if len(cs) > MAX_CALLERS_PER_NAME:          # ambiguous name: keep the closest (same package) first
                pkg = last.rel.split("/")[0]
                cs = sorted(cs, key=lambda c: (c.rel.split("/")[0] != pkg, not public(c), c.rel, c.qual))[:MAX_CALLERS_PER_NAME]
            for c in cs:
                np = path + [c]
                if public(c) and (c.rel, c.qual) not in seen_entries:
                    seen_entries.add((c.rel, c.qual)); paths.append(np)
                nxt.append(np)
        frontier = nxt
    paths.sort(key=lambda p: (len(p), p[-1].rel, p[-1].qual))
    single = [p for p in paths if len(p) == 1][:MAX_SINGLE]       # leave room for callers when many targets are public
    multi = [p for p in paths if len(p) > 1]
    return (single + multi)[:MAX_PATHS], targets


def render_graph(root: Path, paths: List[List[_Fn]], shown: Set[str]) -> Tuple[str, str]:
    if not paths:
        return "(none found)", "(none)"
    lines = [f"{i}. " + " <- ".join(f"{f.rel}:{f.qual}" for f in p) for i, p in enumerate(paths, 1)]
    snips, total = [], 0
    for p in paths:
        e = p[-1]
        if e.rel in shown or len(p) == 1:
            continue
        src = (root / e.rel).read_text(encoding="utf-8", errors="replace").splitlines()
        body = src[e.start - 1:min(e.end, e.start - 1 + MAX_SNIPPET_LINES)]
        block = f"--- {e.rel}, {e.qual} (lines {e.start}-{e.end}) ---\n" + "\n".join(body)
        if total + len(block) > MAX_BLOCK_CHARS:
            break
        snips.append(block); total += len(block)
    return "\n".join(lines), ("\n\n".join(snips) if snips else "(all in the source files below)")


async def gen(a) -> int:
    import multiagent as M
    ids = [x.strip() for x in a.ids_file.read_text().splitlines() if x.strip()]
    margs = M.build_parser().parse_args(["--analyst", a.model, "--repairers", a.model, "--claudecode-concurrency",
                                         str(a.concurrency), "--per-model-concurrency", str(a.concurrency)]
                                        + (["--models-file", str(a.models_file)] if a.models_file else []))
    ov = json.loads(a.models_file.read_text()) if a.models_file else {}
    model = M.parse_model(a.model, ov, margs.max_tokens)
    M._CC_LIMIT = tuple(M._CC_LIMIT) + ("hit your", "-hour limit", "weekly limit")
    ctx = M.Ctx(margs, {"analyst": model, "repairers": [], "jurors": []})
    sem = asyncio.Semaphore(a.concurrency)

    async def one(vid: str) -> str:
        out = a.out / vid
        if (out / "poc.json").exists():
            return "kept"
        case = a.workspaces / vid
        meta = M.load_meta(case)
        rels = M.context_files(case, meta, True)
        hint = M.P.localization_hint(case, meta, rels)
        ranges = M.hint_ranges_of(hint)
        files, exc, _ = M.fit_context(case, rels, int(model.context * 0.4) - 4000, ranges)
        paths, targets = call_paths(case / "vulnerable", ranges)
        ptxt, stxt = render_graph(case / "vulnerable", paths, set(rels))
        msgs = [{"role": "system", "content": GRAPH_SYSTEM},
                {"role": "user", "content": GRAPH_USER.format(advisory=C.advisory_text(a.adv_dir / f"{vid}.json"),
                                                              hint_block=M.HINT_BLOCK.format(hint=hint) if hint else "",
                                                              paths=ptxt, snippets=stxt, code=M.render(files, exc))}]
        out.mkdir(parents=True, exist_ok=True)
        (out / "prompt.json").write_text(json.dumps(msgs, indent=1, ensure_ascii=False), encoding="utf-8")
        rec: Dict[str, Any] = {"stages": {}, "vuln_id": vid}
        async with sem:
            md = await M._ask(ctx, rec, "grafo", "analyst", model, msgs, out)
        if md is None:
            return "error"
        code = C.extract_python(md)
        (out / C.TEST_NAME).write_text(code, encoding="utf-8")
        st = rec["stages"].get("grafo", {})
        (out / "poc.json").write_text(json.dumps({
            "schema": C.SCHEMA, "grafo_schema": SCHEMA, "vuln_id": vid, "model": model.spec,
            "prompt_sha256": sha(json.dumps(msgs).encode()), "texts_sha256": sha((GRAPH_SYSTEM + GRAPH_USER).encode()),
            "test_sha256": sha(code.encode()), "n_test_functions": len(re.findall(r"^\s*def test_", code, flags=re.M)),
            "graph": {"targets": len(targets), "paths": len(paths),
                      "entries": [f"{p[-1].rel}:{p[-1].qual}" for p in paths]},
            "input_tokens": st.get("input_tokens"), "output_tokens": st.get("output_tokens"), "frozen_at_utc": C.utc()},
            indent=2))
        return "ok"

    res = await asyncio.gather(*[one(v) for v in ids])
    print("[grafo] gen:", {k: res.count(k) for k in set(res)})
    return 0 if "error" not in res else 2


def stats(a) -> int:
    """No model: the call graph of every case, to check it before any generation."""
    import multiagent as M
    for vid in [x.strip() for x in a.ids_file.read_text().splitlines() if x.strip()]:
        case = a.workspaces / vid
        meta = M.load_meta(case)
        rels = M.context_files(case, meta, True)
        ranges = M.hint_ranges_of(M.P.localization_hint(case, meta, rels))
        paths, targets = call_paths(case / "vulnerable", ranges)
        ptxt, stxt = render_graph(case / "vulnerable", paths, set(rels))
        print(f"{vid}: targets {len(targets)}, paths {len(paths)}, extra snippet chars {len(stxt)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    root = Path(__file__).resolve().parent.parent
    for name in ("gen", "stats"):
        g = sub.add_parser(name)
        g.add_argument("--ids-file", type=Path, required=True)
        g.add_argument("--workspaces", type=Path, default=root / "workspaces")
        if name == "gen":
            g.add_argument("--adv-dir", type=Path, required=True)
            g.add_argument("--out", type=Path, required=True)
            g.add_argument("--model", default="claudecode:claude-opus-5-5")
            g.add_argument("--models-file", type=Path)
            g.add_argument("--concurrency", type=int, default=5)
    a = ap.parse_args()
    a.workspaces = a.workspaces.resolve()
    if a.cmd == "stats":
        return stats(a)
    a.out = a.out.resolve()
    return asyncio.run(gen(a))


if __name__ == "__main__":
    sys.exit(main())
