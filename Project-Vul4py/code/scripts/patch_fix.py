"""Robust patch application for Mode C v3 (prereg/decisiones_modo_c_v3.txt).

A model's unified diff often fails to apply for mechanical reasons: hunk line counts that do not match the body,
line numbers that are off, files with CRLF line endings, small differences in whitespace, or a context line that
the model misremembered. normalize() re-reads every hunk ignoring its counts and line numbers, finds where its old
lines are in the real file (exact match first, then ignoring trailing whitespace, then ignoring all whitespace, then
the most similar window if every removed line is present), replaces them, and writes a clean unified diff of the
result, keeping each file's line endings. The clean diff is what gets frozen and evaluated, so the official oracle
and the evaluation harness are unchanged; only the formatting of the model's own change is repaired. It never
invents code: if a hunk cannot be placed with confidence, the patch is reported as not applicable.

usage: python patch_fix.py <repo_dir> <in.diff> <out.diff>     (prints a JSON report)
"""
from __future__ import annotations

import difflib
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@")
SIM_MIN = 0.85


def _path(line: str) -> Optional[str]:
    p = line[4:].strip().split("\t")[0]
    if p == "/dev/null":
        return None
    for pre in ("a/", "b/"):
        if p.startswith(pre):
            p = p[len(pre):]
    return p


def parse(diff: str) -> List[Tuple[Optional[str], Optional[str], List[List[str]]]]:
    """[(old_path, new_path, [hunk_lines...])]; hunk lines keep their ' ', '-', '+' prefix; counts are ignored."""
    files, cur, hunk = [], None, None
    global hints
    hints = {}
    lines = diff.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("--- ") and i + 1 < len(lines) and lines[i + 1].startswith("+++ "):
            cur = [_path(ln), _path(lines[i + 1]), []]
            files.append(cur)
            hunk = None
            i += 2
            continue
        m = HUNK.match(ln)
        if m and cur is not None:
            hunk = []
            cur[2].append(hunk)
            hints.setdefault(id(cur), []).append(int(m.group(1)) - 1)
        elif hunk is not None and ln[:1] in (" ", "-", "+"):
            hunk.append(ln)
        elif hunk is not None and ln == "":
            hunk.append(" ")                      # an empty context line whose leading space was lost
        elif ln.startswith("\\"):
            pass                                  # "\ No newline at end of file"
        elif ln.startswith("diff --git") or ln.startswith("index "):
            hunk = None
        i += 1
    for f in files:                              # drop trailing blank context added above
        for h in f[2]:
            while h and h[-1] == " ":
                h.pop()
    return [(a, b, hs, hints.get(id(f), [0] * len(hs))) for f in files for a, b, hs in [f]]


def _norm(s: str, mode: int) -> str:
    return s.rstrip() if mode == 1 else re.sub(r"\s+", "", s)


def locate(src: List[str], old: List[str], removed: List[str], start_hint: int) -> Tuple[Optional[int], str]:
    n = len(old)
    if n == 0:
        return None, "empty"
    for mode, name in ((0, "exact"), (1, "trailing-whitespace"), (2, "whitespace")):
        key = old if mode == 0 else [_norm(x, mode) for x in old]
        cand = [i for i in range(len(src) - n + 1)
                if (src[i:i + n] if mode == 0 else [_norm(x, mode) for x in src[i:i + n]]) == key]
        if cand:
            return min(cand, key=lambda i: abs(i - start_hint)), name
    # similarity: every removed line must exist (whitespace-insensitive) in the window
    best, best_r = None, 0.0
    rem = [_norm(x, 2) for x in removed if x.strip()]
    for i in range(len(src) - n + 1):
        win = src[i:i + n]
        wn = [_norm(x, 2) for x in win]
        if any(r not in wn for r in rem):
            continue
        r = difflib.SequenceMatcher(None, "\n".join(wn), "\n".join(_norm(x, 2) for x in old)).ratio()
        if r > best_r:
            best, best_r = i, r
    if best is not None and best_r >= SIM_MIN:
        return best, f"similar({best_r:.2f})"
    return None, "not found"


def normalize(repo: Path, diff_text: str) -> Tuple[Optional[str], Dict]:
    report: Dict = {"files": [], "ok": True}
    out_parts: List[str] = []
    for old_p, new_p, hunks, hh in parse(diff_text):
        path = new_p or old_p
        fr = {"file": path, "hunks": []}
        report["files"].append(fr)
        if old_p is None:                                       # new file
            body = [h[1:] for hk in hunks for h in hk if h.startswith("+")]
            new_text = "\n".join(body) + "\n"
            out_parts.append("".join(difflib.unified_diff([], new_text.splitlines(True), "/dev/null", f"b/{path}")))
            fr["hunks"].append("new file")
            continue
        f = repo / old_p
        if not f.exists():
            fr["hunks"].append("file not found")
            report["ok"] = False
            continue
        raw = f.read_bytes().decode("utf-8", errors="surrogateescape")
        eol = "\r\n" if "\r\n" in raw else "\n"
        src = raw.replace("\r\n", "\n").split("\n")
        final_nl = raw.endswith(("\n",))
        if final_nl:
            src = src[:-1]
        cur = list(src)
        shift = 0
        for hi, h in enumerate(hunks):
            old = [x[1:] for x in h if x[:1] in (" ", "-")]
            new = [x[1:] for x in h if x[:1] in (" ", "+")]
            removed = [x[1:] for x in h if x[:1] == "-"]
            pos, how = locate(cur, old, removed, hh[hi] + shift if hi < len(hh) else 0)
            if pos is None:
                fr["hunks"].append(how)
                report["ok"] = False
                break
            # keep the file's own version of context lines (only + and - lines come from the model)
            merged, k = [], 0
            for x in h:
                if x[:1] == " ":
                    merged.append(cur[pos + k]); k += 1
                elif x[:1] == "-":
                    k += 1
                else:
                    merged.append(x[1:])
            cur[pos:pos + len(old)] = merged
            shift += len(merged) - len(old)
            fr["hunks"].append(how)
        if not report["ok"]:
            continue
        a = [l + eol for l in src]
        b = [l + eol for l in cur]
        if not final_nl and a:
            a[-1] = a[-1][:-len(eol)]
            b[-1] = b[-1][:-len(eol)] if b else ""
        out_parts.append("".join(difflib.unified_diff(a, b, f"a/{old_p}", f"b/{new_p or old_p}")))
    if not report["ok"] or not any(out_parts):
        return None, report
    return "".join(p if p.endswith("\n") else p + "\n" for p in out_parts), report


def main() -> int:
    repo, src, dst = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    out, rep = normalize(repo, src.read_text(encoding="utf-8", errors="surrogateescape"))
    if out is not None:
        dst.write_text(out, encoding="utf-8", errors="surrogateescape", newline="")
    print(json.dumps(rep))
    return 0 if out is not None else 1


if __name__ == "__main__":
    sys.exit(main())
