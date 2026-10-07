from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_review_quorum import Reader, check_round, context_digest


class ReviewQuorumTests(unittest.TestCase):
    def setUp(self):
        self.workspace = tempfile.TemporaryDirectory()
        self.addCleanup(self.workspace.cleanup)
        self.root = Path(self.workspace.name)
        self.common = self.write("observations.txt", "fixture observations; not real visual evidence")
        self.record = {
            "schemaVersion": 2, "roundId": "round-1", "gateAndScope": "master",
            "motionRequired": False,
            "policy": {"requiredIndependentReviewers": 3, "scoreScaleMaximum": 10,
                       "strictMinimumScore": 8.5,
                       "aggregation": "all-reviewers-all-applicable-criteria-strictly-greater",
                       "distinctModelRoutesRequired": False, "authoritySource": "fixture policy"},
            "bindings": [dict(self.common, id=key) for key in ("subject", "comparison-packet", "contract")],
            "rubricAndCoverageRequirements": [
                {"subjectId": "frame:000", "criterionId": "identity", "allowNA": False},
                {"subjectId": "frame:001", "criterionId": "structure", "allowNA": True}],
            "findingsAndDispositions": [], "independentVerdicts": [],
            "decision": "pass", "quorumStatus": "complete",
        }
        self.refresh_context()
        self.builder = self.opinion("builder", builder=True)
        self.votes = [self.opinion(f"agent-{i}") for i in range(3)]

    def write(self, name, value):
        data = value.encode("utf-8") if isinstance(value, str) else json.dumps(value).encode("utf-8")
        (self.root / name).write_bytes(data)
        return {"path": name, "sha256": hashlib.sha256(data).hexdigest()}

    def refresh_context(self):
        self.context = context_digest(self.record)

    def opinion(self, agent, builder=False):
        return {"agentId": agent, "reviewExecutionId": agent + "-execution",
                "reviewerType": "builder" if builder else "independent",
                "contextSha256": self.context, "decision": "pass", "blockers": [],
                "contextIsolation": "isolated", "isolationEvidence": self.common,
                "coverageAndScores": [dict(item, applicable=True, score=8.6, evidence=[self.common])
                                      for item in self.record["rubricAndCoverageRequirements"]]}

    def save(self):
        builder_ref = self.write("builder.json", self.builder)
        self.record.update(builderVerdictPath=builder_ref["path"], builderVerdictSha256=builder_ref["sha256"])
        self.record["independentVerdicts"] = []
        for i, vote in enumerate(self.votes):
            ref = self.write(f"vote-{i}.json", vote)
            self.record["independentVerdicts"].append({"verdictPath": ref["path"], "verdictSha256": ref["sha256"]})
        self.write("round.json", self.record)
        return self.root / "round.json"

    def check(self):
        return check_round(self.save(), self.root)

    def assertIncomplete(self):
        result = self.check()
        self.assertFalse(result["reviewRecordsEligible"], result)
        self.assertTrue(result["issues"], result)
        self.assertEqual(result["visualAcceptance"], "not-awarded")

    def test_complete_records_never_award_aesthetic_pass(self):
        result = self.check()
        self.assertTrue(result["reviewRecordsEligible"], result)
        self.assertEqual(len(result["checkedIndependentReviewers"]), 3)
        self.assertEqual(result["visualAcceptance"], "not-awarded")

    def test_missing_third_cannot_use_claimed_complete_flags(self):
        self.votes.pop()
        self.assertIncomplete()

    def test_aliases_cannot_duplicate_agent_execution_or_count_builder(self):
        for field, value in [("agentId", self.votes[0]["agentId"]),
                             ("reviewExecutionId", self.votes[0]["reviewExecutionId"]),
                             ("agentId", "builder")]:
            with self.subTest(field=field, value=value):
                original = self.votes[1][field]
                self.votes[1][field] = value
                self.assertIncomplete()
                self.votes[1][field] = original

    def test_boundary_nan_boolean_and_overrange_scores_fail(self):
        row = self.votes[0]["coverageAndScores"][0]
        for value in (8.5, 8.4, True, float("nan"), 10.1):
            with self.subTest(value=value):
                row["score"] = value
                self.assertIncomplete()

    def test_stale_subject_or_rubric_cannot_reuse_votes(self):
        (self.root / "observations.txt").write_text("changed")
        self.assertIncomplete()
        self.common = self.write("observations.txt", "fixture observations; not real visual evidence")
        self.record["rubricAndCoverageRequirements"][0]["criterionId"] = "changed-rubric"
        self.assertIncomplete()

    def test_missing_split_coverage_or_unresolved_defect_fail(self):
        self.votes[0]["coverageAndScores"].pop()
        self.assertIncomplete()
        self.votes[0] = self.opinion("agent-0")
        self.votes[1]["blockers"] = ["bad transition"]
        self.assertIncomplete()

    def test_na_requires_frozen_permission_reason_and_null_score(self):
        row = self.votes[0]["coverageAndScores"][1]
        row.update(applicable=False, score=None, reason="fixture hidden feature not claimed")
        self.assertTrue(self.check()["reviewRecordsEligible"])
        row["reason"] = ""
        self.assertIncomplete()
        row["reason"] = "has reason"
        row["criterionId"] = "identity"
        row["subjectId"] = "frame:000"
        self.assertIncomplete()

    def test_explicit_count_override_is_not_forced_to_three(self):
        self.record["policy"]["requiredIndependentReviewers"] = 2
        self.refresh_context()
        self.builder = self.opinion("builder", builder=True)
        self.votes = [self.opinion(f"agent-{i}") for i in range(2)]
        self.assertTrue(self.check()["reviewRecordsEligible"])

    def test_model_diversity_needs_distinct_host_backed_routes(self):
        self.record["policy"]["distinctModelRoutesRequired"] = True
        self.refresh_context()
        self.builder = self.opinion("builder", builder=True)
        self.votes = [self.opinion(f"agent-{i}") for i in range(3)]
        self.assertIncomplete()
        for i, vote in enumerate(self.votes):
            vote["modelRoute"] = {"model": f"model-{i}", "basis": "host-dispatch", "evidence": self.common}
        self.assertTrue(self.check()["reviewRecordsEligible"])
        self.votes[2]["modelRoute"]["model"] = "model-1"
        self.assertIncomplete()

    def test_motion_cannot_pass_from_static_or_point_captures(self):
        self.record.update(gateAndScope="complete-action", motionRequired=True)
        self.refresh_context()
        self.builder = self.opinion("builder", builder=True)
        self.votes = [self.opinion(f"agent-{i}") for i in range(3)]
        self.assertIncomplete()
        for vote in [self.builder, *self.votes]:
            motion = {"observerId": vote["agentId"], "contextSha256": self.context,
                      "trueCadenceReview": True, "status": "reviewed",
                      "mode": "actual-playback-point-captures", "missingOrUnreadableEvidence": [],
                      "observedIntervalAndTimeBasis": "fixture 0..1000ms", "evidence": [self.common]}
            vote["motionObservation"] = self.write(vote["agentId"] + "-motion.json", motion)
        self.assertIncomplete()
        for vote in [self.builder, *self.votes]:
            path = self.root / vote["motionObservation"]["path"]
            motion = json.loads(path.read_text())
            motion["mode"] = "direct-continuous-video-observation"
            vote["motionObservation"] = self.write(path.name, motion)
        self.assertTrue(self.check()["reviewRecordsEligible"])

    def prepare_timed_sequence(self):
        timeline = self.write("timeline.json", {"fixtureOnly": True,
            "frames": [{"subjectId": "frame:000", "durationMs": 100},
                       {"subjectId": "frame:001", "durationMs": 200}]})
        self.record.update(gateAndScope="complete-action", motionRequired=True)
        self.record["bindings"].append(dict(timeline, id="frame-duration-map"))
        self.refresh_context()
        self.builder = self.opinion("builder", builder=True)
        self.votes = [self.opinion(f"agent-{i}") for i in range(3)]
        self.motions = []
        self.playback = {"fixtureOnly": True, "recordType": "actual-playback-observation",
                         "timeBasis": "monotonic-ms", "frameAndDurationMapSha256": timeline["sha256"],
                         "observations": [
                             {"captureTimeMs": 0, "frameSubjectId": "frame:000", "evidence": [self.common]},
                             {"captureTimeMs": 100, "frameSubjectId": "frame:001", "evidence": [self.common]}]}
        self.playback_ref = self.write("playback.json", self.playback)
        for vote in [self.builder, *self.votes]:
            motion = {"observerId": vote["agentId"], "contextSha256": self.context,
                      "trueCadenceReview": True, "status": "reviewed",
                      "mode": "complete-timed-sequence-review", "missingOrUnreadableEvidence": [],
                      "observedIntervalAndTimeBasis": "fixture-only 0..300ms; not real playback",
                      "evidence": [self.common], "allSelectedFramesReviewed": True,
                      "reviewedFrameSubjectIds": ["frame:000", "frame:001"],
                      "frameOrderAndDurationsVerified": True,
                      "phaseTransitionsAndLoopSeamsReviewed": True, "wholeActionTimingReviewed": True,
                      "frameAndDurationMapPath": timeline["path"], "frameAndDurationMapSha256": timeline["sha256"],
                      "playbackEvidence": [self.playback_ref], "missingCriticalPlaybackEvidence": []}
            self.motions.append(motion)
            vote["motionObservation"] = self.write(vote["agentId"] + "-motion.json", motion)

    def update_timed_motion(self, index, **changes):
        vote = [self.builder, *self.votes][index]
        self.motions[index].update(changes)
        vote["motionObservation"] = self.write(vote["agentId"] + "-motion.json", self.motions[index])

    def test_complete_timed_sequence_is_eligible_without_continuous_video(self):
        self.prepare_timed_sequence()
        result = self.check()
        self.assertTrue(result["reviewRecordsEligible"], result)
        self.assertEqual(result["visualAcceptance"], "not-awarded")

    def test_timed_sequence_requires_each_reviewer_to_cover_all_frames(self):
        self.prepare_timed_sequence()
        for ids in (["frame:000"], ["frame:000", "frame:000"],
                    ["frame:000", "frame:001", "frame:extra"], None):
            with self.subTest(ids=ids):
                self.update_timed_motion(2, reviewedFrameSubjectIds=ids)
                self.assertIncomplete()

    def test_timed_sequence_missing_review_dimensions_cannot_pass(self):
        self.prepare_timed_sequence()
        for field in ("allSelectedFramesReviewed", "frameOrderAndDurationsVerified",
                      "phaseTransitionsAndLoopSeamsReviewed", "wholeActionTimingReviewed"):
            with self.subTest(field=field):
                self.update_timed_motion(1, **{field: False})
                self.assertIncomplete()
                self.update_timed_motion(1, **{field: True})

    def test_timed_sequence_nominal_timing_without_playback_or_missing_phase_cannot_pass(self):
        self.prepare_timed_sequence()
        self.update_timed_motion(3, playbackEvidence=[])
        self.assertIncomplete()
        self.update_timed_motion(3, playbackEvidence=[self.playback_ref],
                                 missingCriticalPlaybackEvidence=["blink transition unreadable"])
        self.assertIncomplete()

    def test_selected_map_cannot_lose_a_frame_from_all_review_scopes(self):
        self.prepare_timed_sequence()
        self.record["rubricAndCoverageRequirements"].pop()
        self.refresh_context()
        for vote, motion in zip([self.builder, *self.votes], self.motions):
            vote["contextSha256"] = self.context
            vote["coverageAndScores"].pop()
            motion.update(contextSha256=self.context, reviewedFrameSubjectIds=["frame:000"])
            vote["motionObservation"] = self.write(vote["agentId"] + "-motion.json", motion)
        self.assertIncomplete()

    def test_plain_static_evidence_cannot_supply_playback_observation(self):
        self.prepare_timed_sequence()
        for ref in (self.common, self.write("static.json", {"fixtureOnly": True})):
            self.update_timed_motion(1, playbackEvidence=[ref])
            self.assertIncomplete()

    def test_playback_record_requires_current_sequence_actual_clock_and_observations(self):
        self.prepare_timed_sequence()
        for changes in ({"recordType": "static"}, {"timeBasis": "scheduled-ms"},
                        {"frameAndDurationMapSha256": "a" * 64}, {"observations": []},
                        {"observations": self.playback["observations"][:1]}):
            with self.subTest(changes=changes):
                ref = self.write("bad-playback.json", dict(self.playback, **changes))
                self.update_timed_motion(1, playbackEvidence=[ref])
                self.assertIncomplete()

    def test_playback_captures_require_ordered_finite_clock_frame_and_evidence(self):
        self.prepare_timed_sequence()
        for changes in ({"captureTimeMs": -1}, {"captureTimeMs": True},
                        {"captureTimeMs": float("nan")}, {"captureTimeMs": 0},
                        {"frameSubjectId": "frame:extra"}, {"evidence": []}):
            with self.subTest(changes=changes):
                rows = [self.playback["observations"][0],
                        dict(self.playback["observations"][1], **changes)]
                ref = self.write("bad-playback.json", dict(self.playback, observations=rows))
                self.update_timed_motion(1, playbackEvidence=[ref])
                self.assertIncomplete()

    def test_existing_decoder_indices_can_supply_complete_selected_map(self):
        self.prepare_timed_sequence()
        timeline = self.write("timeline.json", {"fixtureOnly": True, "frames": [
            {"index": 0, "durationMs": 100}, {"index": 1, "durationMs": 200}]})
        self.record["bindings"][-1] = dict(timeline, id="frame-duration-map")
        self.refresh_context()
        self.playback["frameAndDurationMapSha256"] = timeline["sha256"]
        ref = self.write("playback.json", self.playback)
        for vote, motion in zip([self.builder, *self.votes], self.motions):
            vote["contextSha256"] = self.context
            motion.update(contextSha256=self.context, frameAndDurationMapSha256=timeline["sha256"],
                          playbackEvidence=[ref])
            vote["motionObservation"] = self.write(vote["agentId"] + "-motion.json", motion)
        result = self.check()
        self.assertTrue(result["reviewRecordsEligible"], result)

    def test_timed_sequence_requires_current_frozen_map(self):
        self.prepare_timed_sequence()
        other = self.write("unbound-map.json", {"fixtureOnly": True})
        self.update_timed_motion(1, frameAndDurationMapPath=other["path"],
                                 frameAndDurationMapSha256=other["sha256"])
        self.assertIncomplete()

    def test_relabeling_point_capture_mode_is_not_sufficient(self):
        self.prepare_timed_sequence()
        self.update_timed_motion(2, mode="actual-playback-point-captures")
        self.assertIncomplete()
        self.update_timed_motion(2, mode="complete-timed-sequence-review", trueCadenceReview=False)
        self.assertIncomplete()

    def test_evidence_path_escape_and_missing_isolation_fail(self):
        self.votes[0]["isolationEvidence"] = {"path": "../escape.txt", "sha256": "a" * 64}
        self.assertIncomplete()
        self.votes[0]["contextIsolation"] = "unverified"
        self.assertIncomplete()

    def test_binding_change_during_check_is_rejected(self):
        path = self.save()
        original = Reader.recheck
        def changed(reader):
            (self.root / "observations.txt").write_text("changed during check")
            return original(reader)
        with patch.object(Reader, "recheck", changed):
            self.assertFalse(check_round(path, self.root)["reviewRecordsEligible"])

    def test_malformed_missing_root_and_unfilled_template_are_fail_closed_cli(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "check_review_quorum.py"
        for content in ("[]", "{", '{"schemaVersion": 2}'):
            self.write("round.json", content)
            result = subprocess.run([sys.executable, "-B", "-X", "utf8", str(script), "--round", str(self.root / "round.json"),
                                     "--root", str(self.root)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertFalse(json.loads(result.stdout)["reviewRecordsEligible"])
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", str(script), "--round", "missing.json", "--root", str(self.root / "absent")], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 1)
        self.assertFalse(json.loads(result.stdout)["reviewRecordsEligible"])


if __name__ == "__main__":
    unittest.main()
