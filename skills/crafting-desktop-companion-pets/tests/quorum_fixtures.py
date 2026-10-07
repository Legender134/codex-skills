"""Synthetic record fixtures, never real reviews or playback evidence."""
import hashlib
import json
from pathlib import Path

from check_review_quorum import context_digest


def write_quorum_fixture(root: Path, name: str, subject: Path, *, contract=None,
                         gate="identity", delivery=None, actions=None, count=3, minimum=8.5, maximum=10,
                         motion_mode="direct-continuous-video-observation"):
    folder = root / "qa" / ("quorum-" + name)
    folder.mkdir(parents=True, exist_ok=True)
    def write(filename, data):
        path = folder / filename
        contents = json.dumps(data, sort_keys=True).encode("utf-8")
        path.write_bytes(contents)
        return {"path": path.relative_to(root).as_posix(), "sha256": hashlib.sha256(contents).hexdigest()}
    evidence = write("evidence.json", {"fixtureOnly": True, "observations": "Synthetic deterministic fixture, not genuine visual evidence"})
    subject_ref = {"path": subject.relative_to(root).as_posix(), "sha256": hashlib.sha256(subject.read_bytes()).hexdigest()}
    contract_ref = write("contract.json", contract or {"fixtureOnly": True})
    action_ids = actions or []
    requirements = [{"subjectId": "frame:000", "criterionId": "identity", "allowNA": False}]
    requirements.extend({"subjectId": "action:" + action, "criterionId": "whole-motion", "allowNA": False} for action in action_ids)
    record = {"schemaVersion": 2, "roundId": "fixture-" + name,
              "gateAndScope": "master" if gate == "identity" else "complete-action" if gate in {"action", "motion"} or delivery else "scoped-static",
              "policy": {"requiredIndependentReviewers": count, "strictMinimumScore": minimum, "scoreScaleMaximum": maximum,
                         "aggregation": "all-reviewers-all-applicable-criteria-strictly-greater",
                         "distinctModelRoutesRequired": False, "authoritySource": "fixture only"},
              "bindings": [dict(subject_ref, id="subject"), dict(evidence, id="comparison-packet"), dict(contract_ref, id="contract")],
              "rubricAndCoverageRequirements": requirements, "motionRequired": gate in {"action", "motion"} or bool(delivery),
              "deliverySha256": delivery, "coveredActionIds": action_ids, "findingsAndDispositions": [], "independentVerdicts": []}
    timeline = None
    playback = None
    if record["motionRequired"] and motion_mode == "complete-timed-sequence-review":
        timeline = write("frame-duration-map.json", {"fixtureOnly": True,
            "frames": [{"subjectId": "frame:000", "durationMs": 100}]})
        record["bindings"].append(dict(timeline, id="frame-duration-map"))
        playback = write("playback.json", {"fixtureOnly": True,
            "recordType": "actual-playback-observation", "timeBasis": "monotonic-ms",
            "frameAndDurationMapSha256": timeline["sha256"], "observations": [
                {"captureTimeMs": 0, "frameSubjectId": "frame:000", "evidence": [evidence]},
                {"captureTimeMs": 100, "frameSubjectId": "frame:000", "evidence": [evidence]}]})
    context = context_digest(record)
    for index in range(count + 1):
        agent = name + ("-builder" if index == 0 else f"-independent-{index}")
        verdict = {"agentId": agent, "reviewExecutionId": agent + "-execution",
                   "reviewerType": "builder" if index == 0 else "independent", "decision": "pass", "blockers": [],
                   "contextSha256": context, "contextIsolation": "isolated", "isolationEvidence": evidence,
                   "coverageAndScores": [dict(item, applicable=True, score=minimum + 0.1, evidence=[evidence]) for item in requirements]}
        if record["motionRequired"]:
            observation = {
                "observerId": agent, "contextSha256": context, "status": "reviewed", "trueCadenceReview": True,
                "mode": motion_mode, "observedIntervalAndTimeBasis": "fixture-only nominal interval",
                "missingOrUnreadableEvidence": [], "evidence": [evidence]}
            if timeline:
                observation.update(allSelectedFramesReviewed=True, reviewedFrameSubjectIds=["frame:000"],
                    frameOrderAndDurationsVerified=True, phaseTransitionsAndLoopSeamsReviewed=True,
                    wholeActionTimingReviewed=True, frameAndDurationMapPath=timeline["path"],
                    frameAndDurationMapSha256=timeline["sha256"], playbackEvidence=[playback],
                    missingCriticalPlaybackEvidence=[])
            verdict["motionObservation"] = write(agent + "-motion.json", observation)
        ref = write(agent + ".json", verdict)
        if index == 0:
            record.update(builderVerdictPath=ref["path"], builderVerdictSha256=ref["sha256"])
        else:
            record["independentVerdicts"].append({"verdictPath": ref["path"], "verdictSha256": ref["sha256"]})
    ref = write("round.json", record)
    files = {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
             for path in folder.rglob("*") if path.is_file()}
    return root / ref["path"], ref, files
