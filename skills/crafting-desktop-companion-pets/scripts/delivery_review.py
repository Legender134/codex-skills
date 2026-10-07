"""Derive review coverage from the selected, inventory-bound package bytes.

This checks scope and freshness, not anatomy, playback, or package validity.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import PurePosixPath


def _relative_path(value: object) -> str:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise ValueError("delivery paths must be run-relative POSIX paths")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in value.split("/")):
        raise ValueError("delivery paths must stay inside the selected package")
    return path.as_posix()


def derive_delivery(
    selection: object,
    manifest: object,
    verified_artifacts: dict[str, str] | None,
) -> dict[str, object]:
    """Manifest is a trusted caller snapshot; never take it from the draft file."""
    if not isinstance(selection, dict) or not isinstance(manifest, dict):
        raise ValueError("select an inventory-bound pet.json for whole-package review")
    manifest_path = _relative_path(selection.get("manifestPath"))
    if PurePosixPath(manifest_path).name != "pet.json":
        raise ValueError("the selected delivery manifest must be pet.json")
    sha = selection.get("manifestSha256")
    if not isinstance(sha, str) or len(sha) != 64 or verified_artifacts is None:
        raise ValueError("selected delivery needs a verified manifest SHA-256")
    if verified_artifacts.get(manifest_path) != sha.lower():
        raise ValueError("the selected manifest hash is stale or unverified")
    version = manifest.get("spriteVersionNumber")
    if type(version) is not int or version not in {2, 3, 4}:
        raise ValueError("selected delivery must use v2, v3 or v4")
    if version == 2:
        from format_adapters.v2 import _ACTION_ROWS
        action_ids = [key for key, _, _ in _ACTION_ROWS]
        # Rows 9/10 are 16 separate look directions, not two extra actions.
        action_ids += [f"gaze:{index * 22.5:g}" for index in range(16)]
    else:
        actions = manifest.get("actions")
        if not isinstance(actions, dict) or not actions or not all(
            isinstance(key, str) and key.strip() and isinstance(value, dict)
            for key, value in actions.items()
        ):
            raise ValueError("selected delivery actions must be a nonempty mapping")
        action_ids = sorted(actions)  # Includes mirror and non-menu actions.
    if version == 4:
        atlases = manifest.get("atlases")
        if not isinstance(atlases, dict) or not atlases or not all(
            isinstance(entry, dict) for entry in atlases.values()
        ):
            raise ValueError("selected v4 delivery needs its declared atlases")
        asset_paths = [entry.get("path") for entry in atlases.values()]
    else:
        asset_paths = [manifest.get("spritesheetPath")]
    inputs = {manifest_path: sha.lower()}
    for asset in asset_paths:
        relative = _relative_path(asset)
        path = (PurePosixPath(manifest_path).parent / relative).as_posix()
        digest = verified_artifacts.get(path)
        if not isinstance(digest, str) or len(digest) != 64:
            raise ValueError(f"delivery asset is not verified: {path}")
        inputs[path] = digest
    fingerprint = hashlib.sha256(
        json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        "manifestPath": manifest_path,
        "manifestSha256": sha.lower(),
        "deliverySha256": fingerprint,
        "actionIds": action_ids,
        "inputs": inputs,
    }


def delivery_coverage(
    delivery: dict[str, object],
    scope: list[dict[str, object]],
    passes: list[dict[str, object]],
) -> tuple[list[str], list[str]]:
    """Only ordered pairs for declared, verified artifacts contribute coverage."""
    covered: set[str] = set()
    issues: list[str] = []
    expected = set(delivery["actionIds"])
    for item in scope:
        if item["gate"] not in {"visual", "motion", "action"}:
            continue
        pair = [record for record in passes if all(
            record[key] == item[key] for key in ("artifactPath", "artifactSha256", "gate")
        )]
        if {record["reviewer"] for record in pair} != {"builder", "independent"}:
            continue
        by_reviewer = {record["reviewer"]: record for record in pair}
        if by_reviewer["builder"]["reviewSequence"] >= by_reviewer["independent"]["reviewSequence"]:
            continue
        for record in pair:
            ids = record.get("coveredActionIds")
            if (record.get("deliverySha256") != delivery["deliverySha256"]
                    or not isinstance(ids, list) or not ids
                    or not all(isinstance(key, str) and key in expected for key in ids)
                    or len(ids) != len(set(ids))):
                issues.append("DELIVERY_REVIEW_BINDING_INVALID")
                break
        else:
            covered.update(set(pair[0]["coveredActionIds"]) & set(pair[1]["coveredActionIds"]))
    missing = sorted(expected - covered)
    if missing:
        issues.append("DELIVERY_ACTION_REVIEW_MISSING")
    return missing, sorted(set(issues))
