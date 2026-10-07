"""Check recorded review quorum and current byte bindings, not aesthetic truth.

No legacy gate is upgraded by this helper. See references/independent-review-loop.md.
Only reads input files and emits a report on stdout; never promotes or edits a run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys


class InvalidEvidence(ValueError):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def context_digest(round_record: dict) -> str:
    """Bind opinions to the policy, scope, inputs and rubric, not mutable results."""
    context = {key: round_record.get(key) for key in (
        "roundId", "gateAndScope", "policy", "bindings",
        "rubricAndCoverageRequirements", "motionRequired", "deliverySha256", "coveredActionIds",
    )}
    return sha256(json.dumps(context, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":"), allow_nan=False).encode("utf-8"))


def nonempty(value, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InvalidEvidence(f"{label}: nonempty string required")
    return value


def number(value, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InvalidEvidence(f"{label}: finite number required")
    return value


class Reader:
    def __init__(self, root: Path):
        self.root = root.resolve(strict=True)
        self.seen: dict[Path, str] = {}

    def read(self, ref: dict, label: str, *, json_object: bool = False):
        if not isinstance(ref, dict):
            raise InvalidEvidence(f"{label}: path/hash object required")
        path = (self.root / nonempty(ref.get("path"), label + ".path")).resolve(strict=True)
        if not path.is_relative_to(self.root):
            raise InvalidEvidence(f"{label}: path escapes evidence root")
        expected = nonempty(ref.get("sha256"), label + ".sha256")
        if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
            raise InvalidEvidence(f"{label}: lowercase SHA-256 required")
        if json_object and path.stat().st_size > 2_000_000:
            raise InvalidEvidence(f"{label}: JSON exceeds 2 MB")
        # Hash large media in streaming chunks, without loading videos into memory.
        hasher = hashlib.sha256()
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                hasher.update(chunk)
        actual = hasher.hexdigest()
        if actual != expected:
            raise InvalidEvidence(f"{label}: hash mismatch")
        if path in self.seen and self.seen[path] != actual:
            raise InvalidEvidence(f"{label}: bytes changed during check")
        self.seen[path] = actual
        if json_object:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise InvalidEvidence(f"{label}: JSON object required")
            return data
        return actual

    def recheck(self):
        for path, digest in list(self.seen.items()):
            self.read({"path": str(path), "sha256": digest}, "final binding")


def check_round(round_path: Path, root: Path) -> dict:
    issues: list[str] = []
    checked = []
    report = {"evidenceStatus": "incomplete", "reviewRecordsEligible": False,
              "visualAcceptance": "not-awarded", "issues": issues,
              "checkedIndependentReviewers": checked,
              "limits": ["Recorded IDs, isolation, observations and scores still require primary verification.",
                         "Does not inspect pictures, certify reviews happened, or validate runtime/authority."]}
    reader = Reader(root)
    try:
        round_path = round_path.resolve(strict=True)
        record = reader.read({"path": str(round_path), "sha256": sha256(round_path.read_bytes())},
                             "round", json_object=True)
        if record.get("schemaVersion") != 2:
            raise InvalidEvidence("schemaVersion: expected 2; legacy round needs explicit evidence supplement")
        nonempty(record.get("roundId"), "roundId")
        gate = record.get("gateAndScope")
        if gate not in {"master", "complete-action", "scoped-static"}:
            raise InvalidEvidence("gateAndScope: master, complete-action or scoped-static required")
        if type(record.get("motionRequired")) is not bool or (gate == "complete-action" and not record["motionRequired"]):
            raise InvalidEvidence("motionRequired: explicit bool required; complete action needs motion")
        policy = record.get("policy")
        if not isinstance(policy, dict):
            raise InvalidEvidence("policy: object required")
        count = policy.get("requiredIndependentReviewers")
        if type(count) is not int or count < 1:
            raise InvalidEvidence("requiredIndependentReviewers: positive integer required")
        threshold = number(policy.get("strictMinimumScore"), "strictMinimumScore")
        maximum = number(policy.get("scoreScaleMaximum"), "scoreScaleMaximum")
        if not 0 <= threshold < maximum:
            raise InvalidEvidence("score range: 0 <= threshold < maximum required")
        if policy.get("aggregation") != "all-reviewers-all-applicable-criteria-strictly-greater":
            raise InvalidEvidence("aggregation: strict all-reviewer policy required")
        diversity = policy.get("distinctModelRoutesRequired")
        if type(diversity) is not bool:
            raise InvalidEvidence("distinctModelRoutesRequired: bool required")
        nonempty(policy.get("authoritySource"), "policy.authoritySource")
        bindings = record.get("bindings")
        if not isinstance(bindings, list) or not bindings:
            raise InvalidEvidence("bindings: frozen subject/context files required")
        binding_ids = set()
        for binding in bindings:
            key = nonempty(binding.get("id"), "binding.id")
            if key in binding_ids:
                raise InvalidEvidence("duplicate binding id")
            binding_ids.add(key)
            reader.read(binding, f"binding {key}")
        if not {"subject", "comparison-packet", "contract"}.issubset(binding_ids):
            raise InvalidEvidence("bindings: subject, comparison-packet and contract required")
        requirements = record.get("rubricAndCoverageRequirements")
        if not isinstance(requirements, list) or not requirements:
            raise InvalidEvidence("rubricAndCoverageRequirements: frozen nonempty scope required")
        keys = {}
        for item in requirements:
            key = (nonempty(item.get("subjectId"), "requirement.subjectId"),
                   nonempty(item.get("criterionId"), "requirement.criterionId"))
            if key in keys or type(item.get("allowNA")) is not bool:
                raise InvalidEvidence("requirements: duplicate key or missing allowNA")
            keys[key] = item["allowNA"]
        expected_context = context_digest(record)
        report["contextSha256"] = expected_context
        agents, executions, models = set(), set(), set()

        def verdict(ref, *, builder=False):
            value = reader.read(ref, "builder" if builder else "independent verdict", json_object=True)
            if value.get("contextSha256") != expected_context or value.get("decision") != "pass":
                raise InvalidEvidence("verdict: stale context or not pass")
            agent = nonempty(value.get("agentId"), "agentId")
            execution = nonempty(value.get("reviewExecutionId"), "reviewExecutionId")
            if agent in agents or execution in executions:
                raise InvalidEvidence("verdict: duplicate/builder agent or execution")
            agents.add(agent)
            executions.add(execution)
            if value.get("reviewerType") != ("builder" if builder else "independent"):
                raise InvalidEvidence("verdict: reviewerType mismatch")
            if not builder:
                if value.get("contextIsolation") != "isolated":
                    raise InvalidEvidence("verdict: isolated context evidence required")
                reader.read(value.get("isolationEvidence"), "isolation evidence")
                if diversity:
                    route = value.get("modelRoute")
                    if not isinstance(route, dict) or route.get("basis") not in {"host-dispatch", "host-observed"}:
                        raise InvalidEvidence("modelRoute: host-backed route required, not inferred from role")
                    model = nonempty(route.get("model"), "modelRoute.model")
                    reader.read(route.get("evidence"), "model route evidence")
                    if model in models:
                        raise InvalidEvidence("modelRoute: distinct routes required")
                    models.add(model)
            if value.get("blockers") != []:
                raise InvalidEvidence("verdict: unresolved/missing blockers list")
            rows = value.get("coverageAndScores")
            if not isinstance(rows, list):
                raise InvalidEvidence("coverageAndScores: list required")
            covered = set()
            for row in rows:
                key = (row.get("subjectId"), row.get("criterionId"))
                if key not in keys or key in covered:
                    raise InvalidEvidence("coverage: unknown or duplicate criterion")
                covered.add(key)
                applicable = row.get("applicable")
                if type(applicable) is not bool:
                    raise InvalidEvidence("coverage: explicit applicable required")
                if not applicable:
                    if not keys[key] or row.get("score") is not None:
                        raise InvalidEvidence("coverage: N/A forbidden or scored")
                    nonempty(row.get("reason"), "N/A reason")
                elif not threshold < number(row.get("score"), "criterion score") <= maximum:
                    raise InvalidEvidence("score: every applicable criterion must strictly exceed minimum")
                evidence = row.get("evidence")
                if not isinstance(evidence, list) or not evidence:
                    raise InvalidEvidence("coverage: hash-bound observation evidence required")
                for ref_item in evidence:
                    reader.read(ref_item, "criterion evidence")
            if covered != set(keys):
                raise InvalidEvidence("coverage: missing required subjects/criteria")
            if record["motionRequired"]:
                motion = reader.read(value.get("motionObservation"), "motion observation", json_object=True)
                if motion.get("observerId") != agent or motion.get("contextSha256") != expected_context:
                    raise InvalidEvidence("motion: wrong observer or stale context")
                if motion.get("status") != "reviewed" or motion.get("trueCadenceReview") is not True:
                    raise InvalidEvidence("motion: true-cadence review evidence missing")
                mode = motion.get("mode")
                if mode not in {"direct-continuous-video-observation", "complete-timed-sequence-review"}:
                    raise InvalidEvidence("motion: isolated static, decoded or point captures are not a complete action review")
                if motion.get("missingOrUnreadableEvidence") != []:
                    raise InvalidEvidence("motion: missing evidence")
                nonempty(motion.get("observedIntervalAndTimeBasis"), "motion interval")
                evidence = motion.get("evidence")
                if not isinstance(evidence, list) or not evidence:
                    raise InvalidEvidence("motion: hash-bound playback evidence required")
                for ref_item in evidence:
                    reader.read(ref_item, "playback evidence")
                if mode == "complete-timed-sequence-review":
                    for field in ("allSelectedFramesReviewed", "frameOrderAndDurationsVerified",
                                  "phaseTransitionsAndLoopSeamsReviewed", "wholeActionTimingReviewed"):
                        if motion.get(field) is not True:
                            raise InvalidEvidence(f"motion: timed sequence needs {field}")
                    frame_subjects = {subject for subject, _ in keys if subject.startswith("frame:")}
                    reviewed = motion.get("reviewedFrameSubjectIds")
                    if (not frame_subjects or not isinstance(reviewed, list)
                            or any(not isinstance(item, str) for item in reviewed)
                            or len(reviewed) != len(set(reviewed)) or set(reviewed) != frame_subjects):
                        raise InvalidEvidence("motion: timed sequence needs every frozen frame subject")
                    map_ref = {"path": motion.get("frameAndDurationMapPath"),
                               "sha256": motion.get("frameAndDurationMapSha256")}
                    timeline = reader.read(map_ref, "frame and duration map", json_object=True)
                    if not any((reader.root / item["path"]).resolve() == (reader.root / map_ref["path"]).resolve()
                               and item["sha256"] == map_ref["sha256"] for item in bindings):
                        raise InvalidEvidence("motion: frame and duration map must bind the frozen round")
                    frames = timeline.get("frames")
                    if not isinstance(frames, list) or not frames:
                        raise InvalidEvidence("motion: selected frame and duration rows required")
                    mapped_subjects = set()
                    for index, frame in enumerate(frames):
                        if not isinstance(frame, dict):
                            raise InvalidEvidence("motion: invalid selected frame row")
                        # The existing decoder exporter uses integer indices;
                        # other selected maps may provide their explicit IDs.
                        subject = frame.get("subjectId")
                        if subject is None and type(frame.get("index")) is int and frame["index"] == index:
                            subject = f"frame:{index:03d}"
                        if (not isinstance(subject, str) or not subject.startswith("frame:")
                                or subject in mapped_subjects or number(frame.get("durationMs"), "frame duration") <= 0):
                            raise InvalidEvidence("motion: unique frame IDs and positive durations required")
                        mapped_subjects.add(subject)
                    if mapped_subjects != frame_subjects:
                        raise InvalidEvidence("motion: selected map frames differ from the frozen review scope")
                    playback = motion.get("playbackEvidence")
                    if not isinstance(playback, list) or not playback:
                        raise InvalidEvidence("motion: actual playback evidence required, not stored timing alone")
                    for ref_item in playback:
                        observation = reader.read(ref_item, "actual playback observation", json_object=True)
                        if (observation.get("recordType") != "actual-playback-observation"
                                or observation.get("timeBasis") != "monotonic-ms"
                                or observation.get("frameAndDurationMapSha256") != map_ref["sha256"]):
                            raise InvalidEvidence("motion: actual capture clock and current sequence binding required")
                        captures = observation.get("observations")
                        if not isinstance(captures, list) or len(captures) < 2:
                            raise InvalidEvidence("motion: time-bound playback observations required")
                        previous = -1
                        for capture in captures:
                            if not isinstance(capture, dict):
                                raise InvalidEvidence("motion: invalid playback observation")
                            timestamp = number(capture.get("captureTimeMs"), "actual capture time")
                            if timestamp < 0 or timestamp <= previous or capture.get("frameSubjectId") not in mapped_subjects:
                                raise InvalidEvidence("motion: ordered actual captures of current frame subjects required")
                            previous = timestamp
                            refs = capture.get("evidence")
                            if not isinstance(refs, list) or not refs:
                                raise InvalidEvidence("motion: capture/event evidence references required")
                            for capture_ref in refs:
                                reader.read(capture_ref, "capture/event evidence")
                    if motion.get("missingCriticalPlaybackEvidence") != []:
                        raise InvalidEvidence("motion: unresolved critical playback evidence")
            return agent

        builder_agent = verdict({"path": record.get("builderVerdictPath"),
                                 "sha256": record.get("builderVerdictSha256")}, builder=True)
        report["builderAgentId"] = builder_agent
        votes = record.get("independentVerdicts")
        if not isinstance(votes, list) or len(votes) != count:
            raise InvalidEvidence("quorum: exact selected reviewer count required")
        for index, vote in enumerate(votes):
            try:
                checked.append(verdict({"path": vote.get("verdictPath"), "sha256": vote.get("verdictSha256")}))
            except (ValueError, OSError, TypeError, AttributeError) as error:
                issues.append(f"review {index + 1}: {error}")
        # Claimed summary flags never override a detailed failing verdict.
        dispositions = record.get("findingsAndDispositions")
        if not isinstance(dispositions, list):
            raise InvalidEvidence("findingsAndDispositions: list required")
        for item in dispositions:
            if not isinstance(item, dict) or item.get("status") not in {"resolved", "unsupported-with-evidence"}:
                raise InvalidEvidence("finding: unresolved or missing disposition")
            reader.read(item.get("evidence"), "finding resolution")
        reader.recheck()
        report["bindingsCheckedBeforeAndAfter"] = True
        report["verifiedFiles"] = {str(path.relative_to(reader.root)).replace("\\", "/"): digest
                                   for path, digest in reader.seen.items()}
        if not issues and len(checked) == count:
            report.update(evidenceStatus="complete-records", reviewRecordsEligible=True)
    except (ValueError, OSError, TypeError, AttributeError) as error:
        issues.append(str(error))
    return report


def check_bound_round(round_path: Path, root: Path, *, subject_path: Path,
                      subject_sha256: str, gate: str, required_reviewers: int = 3,
                      strict_minimum: float = 8.5, expected_contract: dict | None = None,
                      distinct_model_routes_required: bool = False,
                      score_scale_maximum: float = 10,
                      delivery_sha256: str | None = None,
                      action_ids: list[str] | None = None) -> dict:
    """Admission check for a consumer's current subject, not a free-standing pass."""
    result = check_round(round_path, root)
    if not result["reviewRecordsEligible"]:
        return result
    try:
        record = json.loads(round_path.read_text(encoding="utf-8"))
        bindings = {item["id"]: item for item in record["bindings"]}
        subject = bindings["subject"]
        if (root / subject["path"]).resolve() != subject_path.resolve() or subject["sha256"] != subject_sha256:
            raise InvalidEvidence("admission: round does not bind the consumer's current subject")
        expected_scope = "master" if gate == "identity" else "complete-action" if gate in {"action", "motion"} or delivery_sha256 else "scoped-static"
        if record["gateAndScope"] != expected_scope:
            raise InvalidEvidence("admission: round scope does not cover the consumer gate")
        policy = record["policy"]
        if (policy["requiredIndependentReviewers"] != required_reviewers or policy["strictMinimumScore"] != strict_minimum
                or policy["scoreScaleMaximum"] != score_scale_maximum
                or (distinct_model_routes_required and not policy["distinctModelRoutesRequired"])):
            raise InvalidEvidence("admission: selected consumer policy mismatch")
        if expected_contract is not None:
            actual = json.loads((root / bindings["contract"]["path"]).read_text(encoding="utf-8"))
            if actual != expected_contract:
                raise InvalidEvidence("admission: identity contract differs from reviewed contract")
        if delivery_sha256 is not None:
            if record.get("deliverySha256") != delivery_sha256:
                raise InvalidEvidence("admission: current delivery fingerprint required")
            reviewed = record.get("coveredActionIds")
            if not isinstance(reviewed, list) or not set(action_ids or []).issubset(set(reviewed)):
                raise InvalidEvidence("admission: missing delivered action coverage")
            subjects = {item["subjectId"] for item in record["rubricAndCoverageRequirements"]}
            if any("action:" + action not in subjects for action in (action_ids or [])):
                raise InvalidEvidence("admission: each delivered action needs criteria in every review")
        # Reject any change after the first check, including the round itself.
        reader = Reader(root)
        for path, digest in result["verifiedFiles"].items():
            reader.read({"path": path, "sha256": digest}, "consumer binding")
        reader.recheck()
    except (ValueError, OSError, TypeError, AttributeError, KeyError) as error:
        result["issues"].append(str(error))
        result.update(reviewRecordsEligible=False, evidenceStatus="incomplete")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--round", required=True, type=Path)
    parser.add_argument("--root", required=True, type=Path, help="Allowed local evidence root")
    options = parser.parse_args()
    try:
        report = check_round(options.round, options.root)
    except (ValueError, OSError) as error:
        report = {"evidenceStatus": "incomplete", "reviewRecordsEligible": False,
                  "visualAcceptance": "not-awarded", "issues": [str(error)]}
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if report["reviewRecordsEligible"] else 1


if __name__ == "__main__":
    sys.exit(main())
