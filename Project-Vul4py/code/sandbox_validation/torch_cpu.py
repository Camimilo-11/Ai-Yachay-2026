#!/usr/bin/env python3
"""torch_cpu.py -- make the picklescan overrides install torch from PyTorch's CPU index on EC2.

The doctor installed torch (a test-only dependency of picklescan) from PyPI, whose Linux wheels are
CUDA builds: 6+ GB per venv with the nvidia-* libraries. The benchmark's own picklescan overrides
already use the CPU index with an exact version; this does the same for the others, pinning the version
the sandbox validated (read from the case's pip freeze or install logs). In the sandbox the CPU index
is blocked and driver.py drops `--index-url ...` again, so the validated environment is unchanged.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

OVR = Path("/home/claude/src/vul4py/dataset/meta_overrides")
FULL = Path("/home/claude/src/full")
CPU = "python -m pip install --index-url https://download.pytorch.org/whl/cpu"


def torch_version(vid: str) -> str | None:
    fz = FULL / "oracle_runs" / "_baseline" / vid / "pip_freeze.txt"
    if fz.exists():
        m = re.search(r"^torch==([\w.]+)", fz.read_text(), re.M)
        if m:
            return m.group(1).split("+")[0]
    found = None
    for log in sorted((FULL / "ws" / vid / "logs").glob("setup_vulnerable_*.log")):
        t = log.read_text(errors="replace")
        for m in re.finditer(r"(?: \+ torch==|Successfully installed .*?\btorch-)(\d+\.\d+\.\d+)", t):
            found = m.group(1)
    return found


def main(ids: list) -> None:
    for vid in ids:
        p = OVR / f"{vid}.json"
        ov = json.loads(p.read_text())
        cmds = ov.get("set", {}).get("install_cmds", [])
        ver = torch_version(vid)
        if not ver:
            print(f"[skip] {vid}: torch version unknown")
            continue
        new, changed = [], 0
        for c in cmds:
            if "download.pytorch.org" in c or not re.search(r"(?<![\w-])torch(?![\w-])", c):
                new.append(c)
                continue
            new.append(f"{CPU} 'torch=={ver}'")
            changed += 1
        if not changed:
            print(f"[noop] {vid}")
            continue
        ov["set"]["install_cmds"] = new
        tag = (f"[torch_cpu] torch {ver} (the version validated here) from PyTorch's CPU index, as the "
               "benchmark does for GHSA-3gf5/GHSA-4r9r: the PyPI wheels are CUDA builds of 6+ GB per venv.")
        if "[torch_cpu]" not in ov.get("_note", ""):
            ov["_note"] = (ov.get("_note", "") + " " + tag).strip()
        p.write_text(json.dumps(ov, indent=2) + "\n")
        print(f"[ok ] {vid}: {changed} torch install(s) -> CPU index, torch=={ver}")


if __name__ == "__main__":
    main(sys.argv[1].split(","))
