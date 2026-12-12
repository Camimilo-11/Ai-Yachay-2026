"""Re-evaluate frozen patches that did not apply, after repairing only their format (prereg/decisiones_reeval_formato.txt).

No model is called. For every <src>/<agent>/<case>/patch.diff whose eval.json says apply_ok = false, the patch is passed
through patch_fix.normalize() (hunk counts and line numbers ignored, line endings of the file kept, never invents code)
and, if it can be placed, the normalized patch is evaluated with the same harness and oracle as in the study. The
original eval.json is never touched: results go to runs/reeval/<label>/<case>/ and runs/reeval/reeval_<label>.csv.

usage (from ~/vul4py, VUL4PY_CLEAN_ENV=1 VUL4PY_FLAKE_RERUN=2, nothing else running):
    python scripts/reeval_normalizado.py --src runs/modoA --agents aopus,asonnet
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import multiagent as M  # noqa: E402
import patch_fix  # noqa: E402
from modo_b import verdict  # noqa: E402


def utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True, help="runs folder that holds <agent>/<case>/patch.diff")
    ap.add_argument("--agents", required=True, help="comma-separated agent folders inside --src")
    ap.add_argument("--out", type=Path, default=M.ROOT / "runs" / "reeval")
    ap.add_argument("--session", default="v5")
    ap.add_argument("--baseline", type=Path, default=M.ROOT / "runs" / "v5" / "_baseline")
    ap.add_argument("--workspaces", type=Path, default=M.ROOT / "workspaces")
    a = ap.parse_args()
    src, out, ws = a.src.resolve(), a.out.resolve(), a.workspaces.resolve()
    import postinstall
    (out / "_baseline").mkdir(parents=True, exist_ok=True)
    for agent in [x.strip() for x in a.agents.split(",") if x.strip()]:
        label = f"{src.name}_{agent}"
        rows = []
        for case_dir in sorted((src / agent).iterdir()):
            vid = case_dir.name
            ev_p, patch = case_dir / "eval.json", case_dir / "patch.diff"
            if not (ev_p.exists() and patch.exists()):
                continue
            ev = json.loads(ev_p.read_text())
            if ev.get("apply_ok") or not patch.read_text(errors="replace").strip():
                continue
            if not (out / "_baseline" / vid).exists() and (a.baseline / vid).exists():
                shutil.copytree(a.baseline / vid, out / "_baseline" / vid)
            vuln = ws / vid / "vulnerable"
            postinstall.restore(vuln)
            try:
                fixed, rep = patch_fix.normalize(vuln, patch.read_text(encoding="utf-8", errors="surrogateescape"))
            except Exception as e:
                fixed, rep = None, {"ok": False, "error": repr(e)}
            d = out / label / vid
            d.mkdir(parents=True, exist_ok=True)
            (d / "normalize.json").write_text(json.dumps(rep, indent=2))
            row = {"agent": agent, "vuln_id": vid, "normalized": int(fixed is not None),
                   "how": ";".join(h for f in rep.get("files", []) for h in f.get("hunks", [])),
                   "A": "", "F": "", "S": "", "V": "", "status": "not placed"}
            if fixed is not None:
                np_ = d / "patch_normalized.diff"
                np_.write_text(fixed, encoding="utf-8", errors="surrogateescape", newline="")
                e = M.eval_worker(str(ws / vid), str(out), label, str(ws / ".vul4py_tools"), a.session, str(np_))
                v = verdict(e)
                row.update({k: v.get(k) for k in ("A", "F", "S", "V", "status")})
            rows.append(row)
            M.log(f"[reeval] {label}/{vid}: normalized {row['normalized']} -> A={row['A']} F={row['F']} S={row['S']} V={row['V']}")
        with open(out / f"reeval_{label}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["agent", "vuln_id", "normalized", "how", "A", "F", "S", "V", "status"])
            w.writeheader()
            w.writerows(rows)
        n = len(rows)
        M.log(f"[done] {label}: {n} patches that did not apply; normalized {sum(r['normalized'] for r in rows)}; "
              f"now apply {sum(1 for r in rows if r['A'] == 1)}; verified {sum(1 for r in rows if r['V'] == 1)}  ({utc()})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
