"""Shared A/B sheet layout and input checks for blind direction review."""

from __future__ import annotations

# The sheet shuffles A/B within each row, never the row identifiers.
AXIS_PAIRS = {
    "horizontal-1": (("022.5", "screen-right"), ("337.5", "screen-left")),
    "horizontal-2": (("045", "screen-right"), ("315", "screen-left")),
    "horizontal-3": (("067.5", "screen-right"), ("292.5", "screen-left")),
    "horizontal-4": (("090", "screen-right"), ("270", "screen-left")),
    "horizontal-5": (("112.5", "screen-right"), ("247.5", "screen-left")),
    "horizontal-6": (("135", "screen-right"), ("225", "screen-left")),
    "horizontal-7": (("157.5", "screen-right"), ("202.5", "screen-left")),
    "vertical-1": (("000", "up"), ("180", "down")),
    "vertical-2": (("022.5", "up"), ("157.5", "down")),
    "vertical-3": (("045", "up"), ("135", "down")),
    "vertical-4": (("067.5", "up"), ("112.5", "down")),
    "vertical-5": (("337.5", "up"), ("202.5", "down")),
    "vertical-6": (("315", "up"), ("225", "down")),
    "vertical-7": (("292.5", "up"), ("247.5", "down")),
}
CARDINAL_PAIRS = {"horizontal-4", "vertical-1"}


def index_pairs(payload: object, *, answer_key: bool = False) -> dict[str, dict]:
    if not isinstance(payload, dict) or not isinstance(payload.get("pairs"), list):
        raise TypeError("expected an object with a pairs list")
    indexed = {}
    for entry in payload["pairs"]:
        pair_id = entry.get("pair") if isinstance(entry, dict) else None
        if not isinstance(pair_id, str) or pair_id not in AXIS_PAIRS:
            raise ValueError(f"unexpected blind pair: {pair_id!r}")
        if pair_id in indexed:
            raise ValueError(f"duplicate blind pair: {pair_id}")
        axis = pair_id.split("-")[0]
        if entry.get("axis", axis) != axis:
            raise ValueError(f"{pair_id} has an invalid axis")
        if answer_key:
            check_answer(pair_id, entry)
        else:
            allowed = [direction for _, direction in AXIS_PAIRS[pair_id]]
            for slot in ("A", "B"):
                if entry.get(slot) not in (*allowed, "ambiguous"):
                    raise ValueError(f"{pair_id} {slot} has an invalid {axis} classification")
        indexed[pair_id] = entry
    missing = sorted(AXIS_PAIRS.keys() - indexed.keys())
    if missing:
        raise ValueError(f"missing blind pairs: {', '.join(missing)}")
    return indexed


def check_answer(pair_id: str, entry: dict) -> None:
    gate = entry.get("gate", "hard")
    if gate not in ("hard", "review") or (pair_id in CARDINAL_PAIRS and gate != "hard"):
        raise ValueError(f"{pair_id} has invalid gate: {gate!r}")
    cells = []
    for slot in ("A", "B"):
        cell = entry.get(slot)
        if not isinstance(cell, dict):
            raise TypeError(f"{pair_id} is missing answer {slot}")
        direction = cell.get("expected_direction", cell.get("expected_horizontal"))
        cells.append((cell.get("source_direction"), direction))
    expected = AXIS_PAIRS[pair_id]
    if tuple(cells) not in (expected, expected[::-1]):
        raise ValueError(f"{pair_id} has incorrect source or expected directions")
