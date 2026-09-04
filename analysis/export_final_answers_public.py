"""Export final answers for public scoring audit without private metadata."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    records = [json.loads(line) for line in args.input.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(records) != 72:
        raise ValueError(f"expected 72 observations, found {len(records)}")

    keys: set[tuple[str, str, int]] = set()
    exported = []
    for row in records:
        key = (row["task_id"], row["condition"], row["repetition"])
        if key in keys:
            raise ValueError(f"duplicate observation: {key}")
        keys.add(key)
        answer = row.get("answer")
        if not isinstance(answer, str) or not answer:
            raise ValueError(f"missing final answer: {key}")
        exported.append({
            "task_id": key[0],
            "condition": key[1],
            "repetition": key[2],
            "original_success": bool(row["success"]),
            "answer_sha256": hashlib.sha256(answer.encode("utf-8")).hexdigest().upper(),
            "answer": answer,
        })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in exported), encoding="utf-8")


if __name__ == "__main__":
    main()
