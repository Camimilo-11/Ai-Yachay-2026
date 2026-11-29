"""Score a paired Codex v5 pilot from existing oracle verdicts."""

import argparse
import csv
from pathlib import Path
import re

from pilot_v5 import check_hash, json_file


ARMS = ("control", "rea")


def read_table(path: Path, columns: tuple[str, ...]):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not set(columns).issubset(reader.fieldnames or []):
            raise ValueError(f"Faltan columnas requeridas en {path}")
        return list(reader)


def read_frozen_run(run_dir: Path):
    if tuple(json_file(run_dir / "run.json")["arms"]) != ARMS:
        raise ValueError("La corrida debe incluir los brazos control y rea")

    cases = []
    for row in read_table(run_dir / "piloto_codex_mapa.csv", ("caso", "cve")):
        case = row["cve"]
        if row["caso"] != case or not re.fullmatch(r"CVE-\d{4}-\d{4,}", case) or case in cases:
            raise ValueError(f"Caso inválido o duplicado en el mapa: {case}")
        cases.append(case)
    if not cases:
        raise ValueError("El mapa del piloto está vacío")

    frozen = {}
    for arm in ARMS:
        for case in cases:
            folder = run_dir / "resultados" / arm / case
            record = json_file(folder / "llm_response.json")
            if (record["vuln_id"], record["agent"], record["generation_status"]) != (case, arm, "complete"):
                raise ValueError(f"La generación congelada no corresponde a {arm}/{case}")
            hashes = record["sha256"]
            for name in ("patch.diff", "autoevaluacion.json"):
                path = folder / name
                check_hash(path.read_bytes(), hashes[name], str(path))
            claim = json_file(folder / "autoevaluacion.json")["claim"]
            if type(claim) is not int or claim not in (0, 1):
                raise ValueError(f"La declaración congelada es inválida en {arm}/{case}")
            frozen[arm, case] = (hashes["patch.diff"], claim)
    return cases, frozen


def read_verdicts(oracle_dir: Path, frozen: dict):
    columns = ("run", "caso", "cve", "status", "A", "F", "S", "V", "claim")
    verdicts = {}
    for row in read_table(oracle_dir / "codex_eval.csv", columns):
        arm, case = pair = (row["run"], row["cve"])
        if pair not in frozen or pair in verdicts or row["caso"] != case:
            raise ValueError(f"Caso inesperado o duplicado en los veredictos: {arm}/{case}")

        patch_hash, claim = frozen[pair]
        patch = oracle_dir / arm / case / "patch.diff"
        check_hash(patch.read_bytes(), patch_hash, str(patch))
        if row["claim"] != str(claim):
            raise ValueError(f"La declaración del CSV difiere de la congelada en {arm}/{case}")

        if row["status"] == "incomplete" and row["V"] == "":
            verdicts[pair] = None
            continue
        bits = [row[column] for column in ("A", "F", "S", "V")]
        if row["status"] != "complete" or any(bit not in ("0", "1") for bit in bits):
            raise ValueError(f"Veredicto inválido en {arm}/{case}")
        applied, functional, secure, verified = map(int, bits)
        if verified != applied * functional * secure:
            raise ValueError(f"V no coincide con A × F × S en {arm}/{case}")
        verdicts[pair] = verified
    return verdicts


def rate(count: int, total: int) -> str:
    return f"{count}/{total} ({count / total:.1%})" if total else "sin denominador"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--oracle-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        cases, frozen = read_frozen_run(args.run_dir)
        verdicts = read_verdicts(args.oracle_dir, frozen)
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        parser.exit(1, f"Error: {error}\n")

    print(f"{'Caso':<17}{'control':>12}{'rea':>12}")
    labels = {0: "0", 1: "1", None: "incompleto"}
    for case in cases:
        control, rea = (labels[verdicts[arm, case]] if (arm, case) in verdicts else "pendiente" for arm in ARMS)
        print(f"{case:<17}{control:>12}{rea:>12}")

    paired = [case for case in cases if all(verdicts.get((arm, case)) is not None for arm in ARMS)]
    print(f"\nPares con veredicto completo: {len(paired)}/{len(cases)}")
    for arm in ARMS:
        verified = sum(verdicts[arm, case] == 1 for case in paired)
        claimed = [case for case in paired if frozen[arm, case][1] == 1]
        safe = sum(verdicts[arm, case] == 1 for case in claimed)
        print(f"{arm}  VRR {rate(verified, len(paired))}  FAR {rate(len(claimed) - safe, len(claimed))}  "
              f"Rendimiento seguro {rate(safe, len(paired))}")


if __name__ == "__main__":
    main()
