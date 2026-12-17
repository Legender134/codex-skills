#!/usr/bin/env python3
"""Compare blind A/B direction classifications with the hidden answer key."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from direction_blind_pairs import index_pairs


def load_pairs(path: str, errors: list[str], *, answer_key: bool = False) -> dict[str, dict]:
    try:
        payload = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
        return index_pairs(payload, answer_key=answer_key)
    except (OSError, TypeError, ValueError) as exc:
        errors.append(f"{'answer key' if answer_key else 'verdicts'}: {exc}")
        return {}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--answer-key", required=True)
    parser.add_argument("--verdicts", required=True)
    parser.add_argument("--json-out", required=True)
    args = parser.parse_args()

    errors: list[str] = []
    expected_by_pair = load_pairs(args.answer_key, errors, answer_key=True)
    verdict_by_pair = load_pairs(args.verdicts, errors)
    warnings: list[str] = []
    unconfirmed: list[str] = []
    results: list[dict[str, object]] = []

    for pair_id, expected in expected_by_pair.items():
        if not verdict_by_pair:
            break
        verdict = verdict_by_pair[pair_id]
        axis = pair_id.split("-")[0]
        gate = expected.get("gate", "hard")
        result: dict[str, object] = {"pair": pair_id, "axis": axis, "gate": gate}
        for slot in ("A", "B"):
            observed = verdict[slot]
            expected_direction = expected[slot].get(
                "expected_direction",
                expected[slot].get("expected_horizontal"),
            )
            if observed == "ambiguous":
                message = f"{pair_id} {slot} {axis} axis is ambiguous"
                warnings.append(message)
                if gate == "hard":
                    unconfirmed.append(message)
            elif observed != expected_direction:
                message = f"{pair_id} {slot} classified {observed}; expected {expected_direction}"
                if gate == "hard":
                    errors.append(message)
                else:
                    warnings.append(message)
            result[slot] = {
                "observed": observed,
                "expected": expected_direction,
                "source_direction": expected[slot]["source_direction"],
                "pass": observed == expected_direction,
            }
        if verdict.get("A") == verdict.get("B") and verdict.get("A") != "ambiguous":
            message = f"{pair_id} A and B were classified as the same {axis} direction"
            if gate == "hard":
                errors.append(message)
            else:
                warnings.append(message)
        results.append(result)

    output = {
        "ok": not errors and not unconfirmed,
        "errors": errors,
        "warnings": warnings,
        "unconfirmed": unconfirmed,
        "reviewRequired": bool(warnings),
        "pairs": results,
    }
    output_path = Path(args.json_out).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, indent=2))
    if errors or unconfirmed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
