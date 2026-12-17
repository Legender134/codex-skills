#!/usr/bin/env python3
"""Combine independent blind direction verdicts by strict per-cell majority."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from direction_blind_pairs import index_pairs


def load_reviews(paths: list[str]) -> list[dict[str, dict]]:
    files = set()
    digests = set()
    identities = set()
    reviews = []
    for name in paths:
        path = Path(name).expanduser().resolve(strict=True)
        if path in files:
            raise ValueError(f"duplicate verdict file: {path}")
        files.add(path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        pairs = index_pairs(payload)
        # Ignore formatting, key order and row order when detecting copies.
        canonical = json.dumps({**payload, "pairs": pairs}, sort_keys=True)
        digest = hashlib.sha256(canonical.encode()).digest()
        if digest in digests:
            raise ValueError(f"duplicate verdict content: {path}")
        digests.add(digest)
        for kind in ("reviewer", "run", "source"):
            for key in (kind, f"{kind}_id", f"{kind}Id"):
                if key not in payload:
                    continue
                value = payload[key]
                if type(value) not in (str, int) or not str(value).strip():
                    raise ValueError(f"invalid {key} in {path}")
                identity = (kind, str(value).strip())
                if identity in identities:
                    raise ValueError(f"duplicate {kind} identity: {path}")
                identities.add(identity)
        reviews.append(pairs)
    return reviews


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verdicts", action="append", required=True)
    parser.add_argument("--json-out", required=True)
    args = parser.parse_args()

    if len(args.verdicts) < 3 or len(args.verdicts) % 2 == 0:
        raise SystemExit("provide an odd number of at least three verdict files")

    try:
        reviews = load_reviews(args.verdicts)
    except (OSError, TypeError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc

    threshold = len(reviews) // 2 + 1
    combined = []
    for pair_id in reviews[0]:
        result: dict[str, object] = {"pair": pair_id}
        vote_summary: dict[str, object] = {}
        for slot in ("A", "B"):
            votes = [review[pair_id][slot] for review in reviews]
            counts = Counter(votes)
            direction, count = counts.most_common(1)[0]
            result[slot] = direction if count >= threshold else "ambiguous"
            vote_summary[slot] = dict(counts)
        result["reason"] = "strict majority of independent blind reviews"
        result["votes"] = vote_summary
        combined.append(result)

    output = Path(args.json_out).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"pairs": combined}, indent=2) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
