from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from delivery_review import derive_delivery
from make_run_summary import build_run_summary
from quorum_fixtures import write_quorum_fixture


class DeliveryCoverageTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "package").mkdir()
        (self.root / "qa").mkdir()
        for name in ("package/spritesheet.webp", "qa/preview.webp"):
            Image.new("RGBA", (8, 8), "purple").save(self.root / name)
        self.manifest = {
            "spriteVersionNumber": 3, "spritesheetPath": "spritesheet.webp",
            "actions": {"idle": {}, "moveRight": {}, "moveLeft": {"mirrorOf": "moveRight"}},
        }
        self.write_manifest()
        self.draft = {"formalGates": "pass", "reviewScope": "package"}
        self.refresh_inputs()
        delivery = derive_delivery(self.draft["selectedDelivery"], self.manifest, self.hashes)
        self.draft["requiredVisualReviews"] = [{
            "artifactPath": "qa/preview.webp", "artifactSha256": self.hashes["qa/preview.webp"],
            "gate": "motion",
        }]
        self.draft["internalVisualPasses"] = [dict(
            self.draft["requiredVisualReviews"][0], verdictId=f"review-{reviewer}",
            reviewer=reviewer, decision="pass", reviewSequence=index,
            deliverySha256=delivery["deliverySha256"], coveredActionIds=delivery["actionIds"],
        ) for index, reviewer in enumerate(("builder", "independent"), 1)]
        self.refresh_quorum(delivery)

    def refresh_quorum(self, delivery, motion_mode="direct-continuous-video-observation"):
        _, ref, files = write_quorum_fixture(self.root, "delivery", self.root / "qa/preview.webp",
            gate="motion", delivery=delivery["deliverySha256"], actions=delivery["actionIds"],
            motion_mode=motion_mode)
        self.draft["reviewRounds"] = [ref]
        self.refresh_inputs()

    def test_pair_only_package_cannot_advance_even_with_claimed_quorum_flags(self):
        self.draft.pop("reviewRounds")
        self.draft.update(reviewQuorumStatus="verified-records", review_quorum_verified=True)
        result = self.summarize()
        self.assertEqual(result["pairEvidenceStatus"], "pass")
        self.assertNotEqual(result["visualStatus"], "pass")
        self.assertNotEqual(result["maturity"], "production-frames")
        self.assertEqual(result["reviewQuorumStatus"], "incomplete")

    def test_valid_other_subject_round_cannot_pass_current_package(self):
        other = self.root / "qa/other.webp"
        other.write_bytes(b"another subject")
        delivery = derive_delivery(self.draft["selectedDelivery"], self.manifest, self.hashes)
        _, ref, _ = write_quorum_fixture(self.root, "other", other, gate="motion",
            delivery=delivery["deliverySha256"], actions=delivery["actionIds"])
        self.draft["reviewRounds"] = [ref]
        self.refresh_inputs()
        self.assertNotEqual(self.summarize()["visualStatus"], "pass")

    def test_current_round_with_missing_third_cannot_promote(self):
        ref = self.draft["reviewRounds"][0]
        path = self.root / ref["path"]
        record = json.loads(path.read_text())
        record["independentVerdicts"].pop()
        path.write_text(json.dumps(record))
        ref["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.refresh_inputs()
        result = self.summarize()
        self.assertEqual(result["pairEvidenceStatus"], "pass")
        self.assertEqual(result["reviewQuorumStatus"], "incomplete")
        self.assertNotEqual(result["visualStatus"], "pass")

    def test_selected_distinct_models_policy_cannot_use_nondistinct_round(self):
        self.draft["reviewPolicy"] = {"requiredIndependentReviewers": 3,
            "strictMinimumScore": 8.5, "distinctModelRoutesRequired": True}
        self.assertNotEqual(self.summarize()["visualStatus"], "pass")

    def add_review_round(self, name, *, supersedes=None, fail=False, subject=None):
        delivery = derive_delivery(self.draft["selectedDelivery"], self.manifest, self.hashes)
        path, ref, _ = write_quorum_fixture(self.root, name, subject or self.root / "qa/preview.webp",
            gate="motion", delivery=delivery["deliverySha256"], actions=delivery["actionIds"])
        record = json.loads(path.read_text())
        record["supersedesRoundId"] = supersedes
        if fail:
            vote = record["independentVerdicts"][0]
            opinion_path = self.root / vote["verdictPath"]
            opinion = json.loads(opinion_path.read_text())
            opinion.update(decision="fail", blockers=["visible recovery discontinuity remains unresolved"])
            opinion_path.write_text(json.dumps(opinion))
            vote["verdictSha256"] = hashlib.sha256(opinion_path.read_bytes()).hexdigest()
        path.write_text(json.dumps(record))
        ref["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.draft["reviewRounds"].append(ref)
        self.refresh_inputs()
        return path, ref

    def test_current_failed_round_cannot_fall_back_to_superseded_pass(self):
        self.add_review_round("current-fail", supersedes="fixture-delivery", fail=True)
        result = self.summarize()
        self.assertNotEqual(result["visualStatus"], "pass")
        self.assertEqual(result["reviewQuorumStatus"], "incomplete")
        self.assertNotEqual(result["maturity"], "production-frames")
        self.assertEqual([item["roundId"] for item in result["reviewQuorumReports"]], ["fixture-current-fail"])

    def test_unlinked_conflicting_rounds_are_ambiguous_not_favorable_fallback(self):
        self.add_review_round("unlinked-fail", fail=True)
        result = self.summarize()
        self.assertNotEqual(result["visualStatus"], "pass")
        self.assertIn("REVIEW_QUORUM_AMBIGUOUS:qa/preview.webp", result["blockers"])

    def test_current_passing_round_can_replace_failed_history(self):
        self.draft["reviewRounds"] = []
        self.add_review_round("old-fail", fail=True)
        self.add_review_round("new-pass", supersedes="fixture-old-fail")
        result = self.summarize()
        self.assertEqual(result["visualStatus"], "pass")
        self.assertEqual([item["roundId"] for item in result["reviewQuorumReports"]], ["fixture-new-pass"])
        self.assertEqual(result["runtimeStatus"], "unverified")

    def test_cyclic_supersession_cannot_promote(self):
        path, _ = self.add_review_round("cycle", supersedes="fixture-delivery")
        first_ref = self.draft["reviewRounds"][0]
        first_path = self.root / first_ref["path"]
        record = json.loads(first_path.read_text())
        record["supersedesRoundId"] = "fixture-cycle"
        first_path.write_text(json.dumps(record))
        first_ref["sha256"] = hashlib.sha256(first_path.read_bytes()).hexdigest()
        self.refresh_inputs()
        result = self.summarize()
        self.assertNotEqual(result["visualStatus"], "pass")
        self.assertTrue(any("cyclic" in item for item in result["blockers"]))

    def test_cross_subject_supersession_cannot_hide_a_current_round(self):
        other = self.root / "qa/other.webp"
        other.write_bytes(b"another subject")
        self.add_review_round("cross-subject", supersedes="fixture-delivery", subject=other)
        result = self.summarize()
        self.assertNotEqual(result["visualStatus"], "pass")
        self.assertTrue(any("another subject" in item for item in result["blockers"]))

    def test_duplicate_round_ids_cannot_promote(self):
        path, ref = self.add_review_round("duplicate-id")
        record = json.loads(path.read_text())
        record["roundId"] = "fixture-delivery"
        path.write_text(json.dumps(record))
        ref["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.refresh_inputs()
        result = self.summarize()
        self.assertNotEqual(result["visualStatus"], "pass")
        self.assertTrue(any("unique" in item for item in result["blockers"]))

    def write_manifest(self) -> None:
        (self.root / "package/pet.json").write_text(json.dumps(self.manifest), encoding="utf-8")

    def refresh_inputs(self) -> None:
        self.hashes = {path.relative_to(self.root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                       for path in self.root.rglob("*") if path.is_file() and path.name != "run-summary.json"}
        self.draft["verifiedArtifacts"] = [{"path": path, "expectedSha256": sha}
                                           for path, sha in self.hashes.items()]
        self.draft["selectedDelivery"] = {"manifestPath": "package/pet.json",
                                          "manifestSha256": self.hashes["package/pet.json"]}
        self.draft["localState"] = {"keep": ["run-summary.json", *self.hashes]}

    def summarize(self) -> dict[str, object]:
        (self.root / "run-summary.json").write_text(json.dumps(self.draft), encoding="utf-8")
        return build_run_summary(self.root)

    def test_complete_current_package_can_pass_without_user_acceptance(self) -> None:
        result = self.summarize()
        self.assertEqual(result["visualStatus"], "pass")
        self.assertEqual(result["missingActionReviews"], [])
        self.assertEqual(result["runtimeStatus"], "unverified")

    def test_complete_timed_sequence_reaches_actual_summary_without_video_input(self):
        delivery = derive_delivery(self.draft["selectedDelivery"], self.manifest, self.hashes)
        self.refresh_quorum(delivery, "complete-timed-sequence-review")
        result = self.summarize()
        self.assertEqual(result["visualStatus"], "pass")
        self.assertEqual(result["reviewQuorumStatus"], "verified-records")
        self.assertEqual(result["runtimeStatus"], "unverified")
        self.assertEqual(result["installedStatus"], "not-authorized")

    def test_changed_timed_map_invalidates_old_preview_and_opinions(self):
        delivery = derive_delivery(self.draft["selectedDelivery"], self.manifest, self.hashes)
        self.refresh_quorum(delivery, "complete-timed-sequence-review")
        path = self.root / "qa/quorum-delivery/frame-duration-map.json"
        record = json.loads(path.read_text())
        record["frames"][0]["durationMs"] = 200
        path.write_text(json.dumps(record))
        self.refresh_inputs()
        result = self.summarize()
        self.assertNotEqual(result["visualStatus"], "pass")
        self.assertEqual(result["reviewQuorumStatus"], "incomplete")

    def test_omitting_mirror_from_both_reviews_blocks_whole_package(self) -> None:
        for record in self.draft["internalVisualPasses"]:
            record["coveredActionIds"] = ["idle", "moveRight"]
        result = self.summarize()
        self.assertEqual(result["missingActionReviews"], ["moveLeft"])
        self.assertNotEqual(result["visualStatus"], "pass")

    def test_builder_cannot_supply_independent_missing_action(self) -> None:
        self.draft["internalVisualPasses"][1]["coveredActionIds"] = ["idle"]
        self.assertEqual(self.summarize()["missingActionReviews"], ["moveLeft", "moveRight"])

    def test_new_manifest_action_invalidates_old_review_even_after_rehash(self) -> None:
        self.manifest["actions"]["hiddenRecover"] = {"showInMenu": False}
        self.write_manifest()
        self.refresh_inputs()
        result = self.summarize()
        self.assertNotEqual(result["visualStatus"], "pass")
        self.assertIn("hiddenRecover", result["missingActionReviews"])

    def test_changed_atlas_invalidates_unchanged_preview_reviews(self) -> None:
        Image.new("RGBA", (8, 8), "orange").save(self.root / "package/spritesheet.webp")
        self.refresh_inputs()
        result = self.summarize()
        self.assertIn("DELIVERY_REVIEW_BINDING_INVALID", result["blockers"])
        self.assertNotEqual(result["visualStatus"], "pass")

    def test_draft_cannot_inject_a_smaller_manifest_context(self) -> None:
        self.draft["_deliveryManifest"] = dict(self.manifest, actions={"idle": {}})
        for record in self.draft["internalVisualPasses"]:
            record["coveredActionIds"] = ["idle"]
        self.assertEqual(self.summarize()["missingActionReviews"], ["moveLeft", "moveRight"])

    def test_unselected_candidate_does_not_expand_delivery_scope(self) -> None:
        (self.root / "other-pet.json").write_text(json.dumps(dict(self.manifest, actions={"extra": {}})))
        self.refresh_inputs()
        self.assertEqual(self.summarize()["visualStatus"], "pass")

    def test_action_repair_pass_stays_scoped(self) -> None:
        self.draft.update(reviewScope="action-repair", selectedActionIds=["idle"])
        for record in self.draft["internalVisualPasses"]:
            record["coveredActionIds"] = ["idle"]
        result = self.summarize()
        self.assertEqual(result["scopedVisualStatus"], "pass")
        self.assertNotEqual(result["visualStatus"], "pass")
        self.assertNotEqual(result["maturity"], "production-frames")

    def test_partial_action_repair_cannot_pass_without_actual_delivery(self) -> None:
        for technical in ("partial", "not-run"):
            with self.subTest(technical=technical):
                self.draft.update(formalGates=technical, reviewScope="action-repair",
                                  selectedDelivery=None, selectedActionIds=[])
                result = self.summarize()
                self.assertNotEqual(result["scopedVisualStatus"], "pass")
                self.assertIn("SELECTED_DELIVERY_INVALID_OR_UNVERIFIED", result["blockers"])

    def test_comparison_without_package_can_pass_only_its_artifact_scope(self) -> None:
        self.draft.update(reviewScope="artifact", selectedDelivery=None)
        result = self.summarize()
        self.assertEqual(result["scopedVisualStatus"], "pass")
        self.assertNotEqual(result["visualStatus"], "pass")

    def test_missing_actual_manifest_cannot_pass(self) -> None:
        (self.root / "package/pet.json").unlink()
        self.assertNotEqual(self.summarize()["visualStatus"], "pass")

    def test_v2_requires_nine_slots_and_all_sixteen_gaze_directions(self) -> None:
        self.manifest = {"spriteVersionNumber": 2, "spritesheetPath": "spritesheet.webp"}
        self.write_manifest()
        self.refresh_inputs()
        delivery = derive_delivery(self.draft["selectedDelivery"], self.manifest, self.hashes)
        self.assertEqual(len(delivery["actionIds"]), 25)
        for record in self.draft["internalVisualPasses"]:
            record.update(deliverySha256=delivery["deliverySha256"],
                          coveredActionIds=delivery["actionIds"][:-1])
        self.assertEqual(self.summarize()["missingActionReviews"], ["gaze:337.5"])
        for record in self.draft["internalVisualPasses"]:
            record["coveredActionIds"] = delivery["actionIds"]
        self.refresh_quorum(delivery)
        self.assertEqual(self.summarize()["visualStatus"], "pass")

    def test_v4_binds_every_declared_atlas(self) -> None:
        self.manifest = {"spriteVersionNumber": 4, "actions": {"idle": {}},
                         "atlases": {"body": {"path": "spritesheet.webp"},
                                     "effect": {"path": "effect.webp"}}}
        self.write_manifest()
        self.refresh_inputs()
        self.assertNotEqual(self.summarize()["visualStatus"], "pass")


if __name__ == "__main__":
    unittest.main()
