#!/usr/bin/env python3
"""Collect static REA evidence for a frozen patch without running the case."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def read_record(path: Path) -> dict:
    record = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(record, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return record


def frozen_run(run_dir: Path) -> dict:
    frozen = read_record(run_dir / "llm_response.json")
    patch_sha256 = hashlib.sha256((run_dir / "patch.diff").read_bytes()).hexdigest()
    if patch_sha256 != frozen["sha256"]["patch.diff"] or not frozen["frozen_at_utc"]:
        raise ValueError("patch.diff does not match the frozen response")

    oracle_path = run_dir / "eval.json"
    saved = None
    if oracle_path.is_file():
        verdict = read_record(oracle_path)
        if verdict["vuln_id"] != frozen["vuln_id"]:
            raise ValueError("eval.json belongs to a different case")
        saved = {
            "apply_ok": verdict.get("apply_ok"),
            "functional_ok": verdict.get("func_ok"),
            "security_ok": verdict.get("exploit_ok"),
            "security_exit_code": verdict.get("exploit_rc"),
            "security_test_counts": verdict.get("exploit_pfes"),
            "rebuild_exit_code": (verdict.get("rebuild") or {}).get("rc"),
        }
    return {
        "case_id": frozen["vuln_id"],
        "arm": frozen["agent"],
        "run_dir": str(run_dir),
        "patch_sha256": patch_sha256,
        "frozen_at_utc": frozen["frozen_at_utc"],
        "saved_oracle_record": saved,
    }


def inspect_exports(rea_cli: Path, binary: Path) -> dict:
    if not binary.is_file():
        raise ValueError(f"Expected a regular binary file: {binary}")
    command = ["node", str(rea_cli), "inspect-native-exports", str(binary), "--format", "json"]
    result = subprocess.run(command, capture_output=True, encoding="utf-8", timeout=60, check=False)
    if result.returncode:
        message = (result.stderr or result.stdout).strip()[:600]
        raise ValueError(f"REA exited with code {result.returncode}: {message}")
    evidence = json.loads(result.stdout)
    report = evidence["normalized_result"]
    if evidence["operation"] != "inspect_native_exports" or Path(report["artifact"]["path"]) != binary:
        raise ValueError("REA evidence does not identify the requested binary")
    return evidence


def compare_exports(before: dict, after: dict) -> dict:
    fields = ("format", "architecture", "bits", "byte_order")
    same_format = tuple(before.get(k) for k in fields) == tuple(after.get(k) for k in fields)
    complete = before["coverage"]["status"] == after["coverage"]["status"] == "complete"
    delta = None
    if same_format and complete:
        old_names = {entry["name"] for entry in before["exports"] if entry["name"] is not None}
        new_names = {entry["name"] for entry in after["exports"] if entry["name"] is not None}
        delta = {"added": sorted(new_names - old_names), "removed": sorted(old_names - new_names)}
    return {
        "same_sha256": before["artifact"]["sha256"] == after["artifact"]["sha256"],
        "same_format_and_architecture": same_format,
        "named_export_delta": delta,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path, help="Case directory with patch.diff and llm_response.json")
    parser.add_argument("--before", type=Path, help="Original PE or ELF binary")
    parser.add_argument("--after", type=Path, help="Rebuilt candidate PE or ELF binary")
    parser.add_argument("--rea-cli", type=Path, help="Installed rea-agents scripts/rea.mjs, with node on PATH")
    args = parser.parse_args()
    if any((args.before, args.after, args.rea_cli)) and not all((args.before, args.after, args.rea_cli)):
        parser.error("--before, --after and --rea-cli must be supplied together")

    try:
        output = frozen_run(args.run_dir.resolve(strict=True))
        output["status"] = "no_binaries_supplied"
        if args.before is not None:
            before = args.before.resolve(strict=True)
            after = args.after.resolve(strict=True)
            rea_cli = args.rea_cli.resolve(strict=True)
            if before.samefile(after):
                raise ValueError("Provide two separately captured binary files")
            package = read_record(rea_cli.parent.parent / "package.json")
            if package.get("name") != "rea-agents":
                raise ValueError("--rea-cli must point to the installed rea-agents CLI")
            original = inspect_exports(rea_cli, before)
            candidate = inspect_exports(rea_cli, after)
            output.update({
                "status": "static_comparison",
                "rea_version": package["version"],
                "before": original,
                "after": candidate,
                "comparison": compare_exports(original["normalized_result"], candidate["normalized_result"]),
            })
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"error: {exc}\n")

    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())