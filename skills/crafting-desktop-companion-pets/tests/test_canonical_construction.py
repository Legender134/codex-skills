from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from contracts import evaluate_identity_gate, sha256_file


class CanonicalConstructionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.image = Path(self.temp.name) / "canonical.png"
        Image.new("RGBA", (16, 24), "purple").save(self.image)
        self.references = [{"id": "approved-brief", "roles": ["identity", "proportion"],
                            "allowedUses": ["canonical-identity", "canonical-proportion"],
                            "evidenceClass": "approved-original-design"}]
        self.contract = {"identityRoute": "original-brand", "referenceIds": ["approved-brief"],
                         "morphology": "humanoid", "canonicalPath": str(self.image),
                         "technicalStatus": "pass", "authority": {"identityUncertaintyApproved": False},
                         "proportionDesign": {
                             "route": "modeled-source", "basisReferenceIds": ["approved-brief"],
                             "relationships": {
                                 "headNeckShoulders": "Retain the approved broad build and short supported neck.",
                                 "torsoPelvis": "Keep the approved stocky ribcage and connected pelvis.",
                                 "limbsHandsFeet": "Keep short useful limbs and separate hands and feet.",
                                 "hairGarmentMass": "Keep hair outside the skull measure and garment around the body.",
                             }, "uncertainties": ["Knees are occluded; exact ratio is unmeasured."],
                         }}

    def evaluate(self) -> dict[str, object]:
        digest = sha256_file(self.image)
        self.contract["canonicalSha256"] = digest
        verdicts = [{"verdictId": f"identity-{reviewer}", "gate": "identity", "decision": "pass",
                     "artifactSha256": digest, "reviewScale": "actual-runtime-size",
                     "reviewer": {"type": reviewer, "id": reviewer},
                     "observations": ["Synthetic record used to isolate canonical input validation."]}
                    for reviewer in ("builder", "independent")]
        return evaluate_identity_gate(self.contract, self.references, verdicts)

    def test_correct_hash_and_reviews_cannot_select_a_fake_png(self) -> None:
        self.image.write_bytes(b"not a decodable image")
        result = self.evaluate()
        self.assertEqual(result["status"], "blocked")
        self.assertIn("CANONICAL_IMAGE_INVALID", {item["code"] for item in result["blockingIssues"]})

    def test_empty_alpha_and_animated_images_cannot_be_canonical(self) -> None:
        Image.new("RGBA", (16, 24), (0, 0, 0, 0)).save(self.image)
        self.assertEqual(self.evaluate()["status"], "blocked")
        Image.new("RGBA", (16, 24), "purple").save(
            self.image, format="PNG", save_all=True,
            append_images=[Image.new("RGBA", (16, 24), "orange")], duration=100, loop=0,
        )
        self.assertEqual(self.evaluate()["status"], "blocked")

    def test_selected_humanoid_requires_route_and_all_drawing_relationships(self) -> None:
        for key in ("route", "headNeckShoulders", "torsoPelvis", "limbsHandsFeet", "hairGarmentMass"):
            with self.subTest(key=key):
                original = deepcopy(self.contract)
                if key == "route":
                    self.contract["proportionDesign"][key] = None
                else:
                    self.contract["proportionDesign"]["relationships"][key] = " "
                self.assertEqual(self.evaluate()["status"], "blocked")
                self.contract = original

    def test_qualitative_q_and_modeled_designs_need_no_numeric_band(self) -> None:
        for route in ("q-chibi", "modeled-source"):
            with self.subTest(route=route):
                self.contract["proportionDesign"]["route"] = route
                self.assertEqual(self.evaluate()["status"], "identity-selected")
        self.assertNotIn("measurements", self.contract)

    def test_identity_only_reference_cannot_supply_proportion_design_authority(self) -> None:
        self.references.append({"id": "identity-only", "roles": ["identity"],
                                "allowedUses": ["canonical-identity"],
                                "evidenceClass": "approved-original-design"})
        self.contract["referenceIds"].append("identity-only")
        self.contract["proportionDesign"]["basisReferenceIds"] = ["identity-only"]
        self.assertEqual(self.evaluate()["status"], "blocked")

    def test_flying_humanoid_uses_the_same_guard_but_animal_does_not(self) -> None:
        self.contract.update(morphology="flying", bodyPlan="humanoid", proportionDesign=None)
        self.assertEqual(self.evaluate()["status"], "blocked")
        self.contract["bodyPlan"] = "animal"
        self.assertEqual(self.evaluate()["status"], "identity-selected")

    def test_morphology_must_be_explicit_at_selection(self) -> None:
        self.contract.pop("morphology")
        self.assertEqual(self.evaluate()["status"], "blocked")

    def test_missing_decoder_blocks_selection_without_breaking_contract_imports(self) -> None:
        with patch.dict(sys.modules, {"PIL": None}):
            result = self.evaluate()
        self.assertEqual(result["status"], "blocked")
        self.assertIn("CANONICAL_IMAGE_DECODER_UNAVAILABLE",
                      {item["code"] for item in result["blockingIssues"]})


if __name__ == "__main__":
    unittest.main()
