from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from contracts import (
    evaluate_identity_gate,
    validate_action_contract,
    validate_job_manifest,
    validate_json_structure,
)


_SHA256_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")


class InputError(Exception):
    pass


class SelectionError(InputError):
    pass


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: error: {message}\n")


def _reject_nonstandard_json_constant(value: str) -> object:
    raise ValueError(f"non-standard JSON constant: {value}")


def _is_utf8_text(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _load_json_object(path: Path, label: str) -> dict[str, object]:
    try:
        payload = json.loads(
            path.read_text(encoding="utf-8"),
            parse_constant=_reject_nonstandard_json_constant,
        )
    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        raise InputError(f"Cannot read {label} JSON from {path}: {error}") from error
    structural_issues = validate_json_structure(payload, label)
    if structural_issues:
        codes = ", ".join(sorted({issue.code for issue in structural_issues}))
        raise InputError(f"{label} has invalid JSON structure {path}: {codes}")
    if not isinstance(payload, dict):
        raise InputError(f"{label} must contain a JSON object: {path}")
    return payload


def _is_sha256(value: object) -> bool:
    return isinstance(value, str) and _SHA256_PATTERN.fullmatch(value) is not None


def _selected_identity_root(
    identity: dict[str, object],
    references: list[dict[str, object]],
    verdicts: list[dict[str, object]],
) -> tuple[dict[str, object], str]:
    canonical_sha256 = identity.get("canonicalSha256")
    visual_verdict_ids = identity.get("visualVerdictIds")
    gate_result = evaluate_identity_gate(identity, references, verdicts)
    if gate_result["status"] != "identity-selected":
        issue_codes = sorted(
            {
                issue.get("code", "IDENTITY_GATE_BLOCKED")
                for issue in gate_result.get("blockingIssues", [])
                if isinstance(issue, dict)
            }
        )
        detail = f" ({', '.join(issue_codes)})" if issue_codes else ""
        raise SelectionError(
            f"evaluated identity gate must be identity-selected{detail}"
        )
    if identity.get("identityGateStatus") != "identity-selected":
        raise SelectionError("identityGateStatus must be identity-selected")
    if identity.get("selection") != "selected":
        raise SelectionError("identity selection must be selected")
    if identity.get("technicalStatus") != "pass":
        raise SelectionError("identity technicalStatus must be pass")
    if not _is_sha256(canonical_sha256):
        raise SelectionError("identity canonicalSha256 must be a SHA-256 string")
    if not isinstance(visual_verdict_ids, list) or not all(
        _is_utf8_text(verdict_id) and bool(verdict_id.strip())
        for verdict_id in visual_verdict_ids
    ):
        raise SelectionError("identity visualVerdictIds must contain non-empty text ids")
    if not visual_verdict_ids:
        raise SelectionError("identity requires at least one visual verdict id")
    accepted_verdict_ids = gate_result["acceptedVerdictIds"]
    if visual_verdict_ids != accepted_verdict_ids:
        raise SelectionError(
            "identity visualVerdictIds must exactly match evaluated internal passes"
        )
    accepted_ids = set(accepted_verdict_ids)
    visual_verdict_id = next(
        verdict["verdictId"]
        for verdict in verdicts
        if verdict.get("verdictId") in accepted_ids
        and isinstance(verdict.get("reviewer"), dict)
        and verdict["reviewer"].get("type") == "independent"
    )
    return (
        {
            "id": "identity",
            "kind": "identity",
            "status": "selected",
            "dependsOn": [],
            "inputHashes": {},
            "artifactSha256": canonical_sha256,
            "canonicalIdentitySha256": canonical_sha256,
            # The Task 3 identity contract has technicalStatus, but no auditable
            # technical verdict id. This explicit imported root preserves that fact.
            "importedIdentityRoot": True,
            "technicalVerdictId": None,
            "visualVerdictId": visual_verdict_id,
            "retryCount": 0,
        },
        canonical_sha256,
    )


def _read_actions(
    actions_path: Path, canonical_sha256: str
) -> tuple[list[dict[str, object]], list[Path]]:
    if not actions_path.is_dir():
        raise InputError(f"actions must be a directory: {actions_path}")
    actions: list[dict[str, object]] = []
    action_paths: list[Path] = []
    for path in sorted(actions_path.glob("*.json"), key=lambda item: item.name):
        action = _load_json_object(path, "action contract")
        issues = validate_action_contract(action)
        if issues:
            codes = ", ".join(sorted({issue.code for issue in issues}))
            raise InputError(f"invalid action contract {path}: {codes}")
        if action["identitySha256"].lower() != canonical_sha256.lower():
            raise InputError(
                f"action contract {path} does not use the selected canonical identity hash"
            )
        actions.append(action)
        action_paths.append(path.resolve(strict=False))
    action_ids = [action["actionId"] for action in actions]
    if len(set(action_ids)) != len(action_ids):
        raise InputError("action contracts must have unique actionId values")
    return sorted(actions, key=lambda action: action["actionId"]), action_paths


def _resolve_cli_paths(
    identity_path: Path, actions_path: Path, output_path: Path
) -> tuple[Path, Path, Path]:
    identity = identity_path.resolve(strict=False)
    actions = actions_path.resolve(strict=False)
    output = output_path.resolve(strict=False)
    if output == identity:
        raise InputError("output must not replace the identity contract")
    try:
        output.relative_to(actions)
    except ValueError:
        pass
    else:
        raise InputError("output must not be inside the actions directory")
    return identity, actions, output


def build_generation_jobs(
    identity: dict[str, object],
    actions: list[dict[str, object]],
    references: list[dict[str, object]],
    verdicts: list[dict[str, object]],
    *, review_round: Path | None = None, evidence_root: Path | None = None,
    required_reviewers: int = 3,
    strict_minimum: float = 8.5, score_scale_maximum: float = 10,
    distinct_model_routes_required: bool = False, policy_authority_source: str | None = None,
) -> dict[str, object]:
    """Build a deterministic identity-rooted generation graph without side effects."""
    root_job, canonical_sha256 = _selected_identity_root(
        identity, references, verdicts
    )
    if review_round is None or evidence_root is None:
        raise SelectionError("current identity review quorum required; pair evidence is not production selection")
    if (type(required_reviewers) is not int or required_reviewers < 1
            or type(distinct_model_routes_required) is not bool):
        raise SelectionError("invalid selected review policy")
    if (required_reviewers != 3 or strict_minimum != 8.5 or score_scale_maximum != 10):
        if not isinstance(policy_authority_source, str) or not policy_authority_source.strip():
            raise SelectionError("nondefault review policy requires recorded user authority")
    from check_review_quorum import check_bound_round
    try:
        quorum = check_bound_round(review_round, evidence_root,
            subject_path=Path(identity["canonicalPath"]), subject_sha256=canonical_sha256.lower(),
            gate="identity", required_reviewers=required_reviewers, expected_contract=identity,
            strict_minimum=strict_minimum, score_scale_maximum=score_scale_maximum,
            distinct_model_routes_required=distinct_model_routes_required)
    except (ValueError, OSError, TypeError, KeyError) as error:
        raise SelectionError(f"cannot verify identity quorum: {error}") from error
    if not quorum["reviewRecordsEligible"]:
        raise SelectionError("current identity review quorum incomplete: " + "; ".join(quorum["issues"]))
    root_job["reviewQuorumStatus"] = "verified-records"
    jobs: list[dict[str, object]] = [root_job]
    for action in sorted(actions, key=lambda item: item["actionId"]):
        action_id = action["actionId"]
        key_pose_id = f"{action_id}-key-poses"
        jobs.extend(
            [
                {
                    "id": key_pose_id,
                    "kind": "semantic-key-poses",
                    "status": "pending",
                    "dependsOn": ["identity"],
                    "inputHashes": {"identity": canonical_sha256},
                    "artifactSha256": None,
                    "canonicalIdentitySha256": canonical_sha256,
                    "importedIdentityRoot": False,
                    "technicalVerdictId": None,
                    "visualVerdictId": None,
                    "retryCount": 0,
                },
                {
                    "id": f"{action_id}-atlas",
                    "kind": "atlas",
                    "status": "pending",
                    "dependsOn": [key_pose_id],
                    "inputHashes": {},
                    "artifactSha256": None,
                    "canonicalIdentitySha256": canonical_sha256,
                    "importedIdentityRoot": False,
                    "technicalVerdictId": None,
                    "visualVerdictId": None,
                    "retryCount": 0,
                },
            ]
        )
    manifest = {
        "schemaVersion": 1,
        "projectId": identity.get("projectId", "draft-pet"),
        "identityRoute": identity.get("identityRoute", "source-faithful"),
        "formatRoute": identity.get("formatRoute", "undecided"),
        "status": "draft",
        "selection": "candidate",
        "jobs": jobs,
        "reviewQuorumEvidence": quorum,
        "selectedReviewPolicy": {"requiredIndependentReviewers": required_reviewers,
            "strictMinimumScore": strict_minimum, "scoreScaleMaximum": score_scale_maximum,
            "distinctModelRoutesRequired": distinct_model_routes_required,
            "authoritySource": policy_authority_source},
    }
    issues = validate_job_manifest(manifest)
    if issues:
        codes = ", ".join(sorted({issue.code for issue in issues}))
        raise InputError(f"generated job manifest is invalid: {codes}")
    return manifest


def _write_json_atomically(path: Path, payload: dict[str, object]) -> None:
    if not path.parent.is_dir():
        raise InputError(f"output directory does not exist: {path.parent}")
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            json.dump(payload, temporary, indent=2, ensure_ascii=False)
            temporary.write("\n")
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_path, path)
        temporary_path = None
    except (OSError, UnicodeError) as error:
        raise InputError(f"Cannot write output JSON to {path}: {error}") from error
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except OSError:
                pass


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = _ArgumentParser(
        description="Create deterministic DesktopCompanion generation jobs."
    )
    parser.add_argument("--identity", required=True, type=Path)
    parser.add_argument("--references", required=True, type=Path)
    parser.add_argument("--verdict", action="append", default=[], type=Path)
    parser.add_argument("--actions", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--review-round", type=Path)
    parser.add_argument("--evidence-root", type=Path)
    parser.add_argument("--required-independent-reviewers", type=int, default=3)
    parser.add_argument("--strict-minimum-score", type=float, default=8.5)
    parser.add_argument("--score-scale-maximum", type=float, default=10)
    parser.add_argument("--distinct-model-routes-required", action="store_true")
    parser.add_argument("--review-policy-authority-source")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        identity_path, actions_path, output_path = _resolve_cli_paths(
            args.identity, args.actions, args.output
        )
        references_path = args.references.resolve(strict=False)
        verdict_paths = [path.resolve(strict=False) for path in args.verdict]
        if output_path in {identity_path, references_path, *verdict_paths}:
            raise InputError("output must not replace identity-gate evidence")
        identity = _load_json_object(identity_path, "identity contract")
        reference_payload = _load_json_object(references_path, "references")
        references = reference_payload.get("sources")
        if not isinstance(references, list) or not all(
            isinstance(reference, dict) for reference in references
        ):
            raise InputError("references.sources must be a list of objects")
        verdicts = [
            _load_json_object(path, "visual verdict") for path in verdict_paths
        ]
        _, canonical_sha256 = _selected_identity_root(
            identity, references, verdicts
        )
        actions, action_paths = _read_actions(actions_path, canonical_sha256)
        if output_path in action_paths:
            raise InputError("output must not replace an action contract")
        manifest = build_generation_jobs(identity, actions, references, verdicts,
            review_round=args.review_round, evidence_root=args.evidence_root,
            required_reviewers=args.required_independent_reviewers,
            strict_minimum=args.strict_minimum_score, score_scale_maximum=args.score_scale_maximum,
            distinct_model_routes_required=args.distinct_model_routes_required,
            policy_authority_source=args.review_policy_authority_source)
        for relative in manifest["reviewQuorumEvidence"]["verifiedFiles"]:
            if output_path == (args.evidence_root / relative).resolve():
                raise InputError("output must not replace review quorum evidence")
        _write_json_atomically(output_path, manifest)
    except SelectionError as error:
        print(error, file=sys.stderr)
        return 2
    except InputError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
