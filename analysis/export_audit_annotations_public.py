"""Export the sanitized, per-observation scoring-validity annotations."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


PUBLIC_COLUMNS = [
    "observation",
    "task_id",
    "condition",
    "repetition",
    "original_success",
    "audit_class",
    "audit_note",
    "final_answer_sha256",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    with args.input.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = set(PUBLIC_COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"missing required columns: {sorted(missing)}")
        rows = [{column: row[column] for column in PUBLIC_COLUMNS} for row in reader]

    if len(rows) != 72:
        raise ValueError(f"expected 72 annotations, got {len(rows)}")
    keys = [(row["task_id"], row["condition"], row["repetition"]) for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate task/condition/repetition annotation")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=PUBLIC_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
