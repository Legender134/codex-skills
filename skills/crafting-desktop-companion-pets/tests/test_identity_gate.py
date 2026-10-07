from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from contracts import evaluate_identity_gate, sha256_file, validate_visual_verdict
from prepare_generation_jobs import SelectionError, build_generation_jobs
from quorum_fixtures import write_quorum_fixture


class IdentityGateTest(unittest.TestCase):
    def test_comparison_passes_cannot_select_identity_or_unlock_action_jobs(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            canonical = Path(raw) / "canonical.png"
            Image.new("RGBA", (16, 24), (90, 60, 120, 255)).save(canonical)
            digest = sha256_file(canonical)
            contract = {
                "identityRoute": "original-brand",
                "referenceIds": ["approved-brief"],
                "morphology": "object/mechanical",
                "canonicalPath": str(canonical),
                "canonicalSha256": digest,
                "technicalStatus": "pass",
                "identityGateStatus": "identity-selected",
                "selection": "selected",
                "visualVerdictIds": ["builder-review", "independent-review"],
                "authority": {"identityUncertaintyApproved": False},
            }
            references = [{
                "id": "approved-brief", "roles": ["identity", "proportion"],
                "allowedUses": ["canonical-identity"],
                "evidenceClass": "approved-original-design",
            }]
            for gates in (("visual", "visual"), ("visual", "identity"),
                          ("identity", "visual"), ("identity", "identity")):
                with self.subTest(gates=gates):
                    verdicts = [{
                        "verdictId": f"{reviewer}-review", "gate": gate,
                        "decision": "pass", "reviewScale": "actual-runtime-size",
                        "artifactSha256": digest,
                        "reviewer": {"type": reviewer, "id": reviewer},
                        "observations": [
                            "Proportion comparison only; identity remains unverified."
                            if gate == "visual" else "Complete identity review recorded."
                        ],
                    } for reviewer, gate in zip(("builder", "independent"), gates)]
                    for verdict in verdicts:
                        self.assertEqual(validate_visual_verdict(verdict), [])
                    result = evaluate_identity_gate(contract, references, verdicts)
                    if gates == ("identity", "identity"):
                        self.assertEqual(result["status"], "identity-selected")
                        self.assertEqual(result["acceptedVerdictIds"], contract["visualVerdictIds"])
                        with self.assertRaisesRegex(SelectionError, "quorum required"):
                            build_generation_jobs(contract, [], references, verdicts)
                        round_path, _, _ = write_quorum_fixture(Path(raw), "identity", canonical, contract=contract)
                        jobs = build_generation_jobs(contract, [], references, verdicts,
                            review_round=round_path, evidence_root=Path(raw))
                        self.assertEqual(jobs["jobs"][0]["kind"], "identity")
                        strict_round, _, _ = write_quorum_fixture(Path(raw), "strict-identity", canonical,
                            contract=contract, minimum=9.0)
                        strict_jobs = build_generation_jobs(contract, [], references, verdicts,
                            review_round=strict_round, evidence_root=Path(raw), strict_minimum=9.0,
                            policy_authority_source="explicit fixture >9 user policy")
                        self.assertEqual(strict_jobs["jobs"][0]["status"], "selected")
                        self.assertEqual(strict_jobs["selectedReviewPolicy"]["strictMinimumScore"], 9.0)
                        with self.assertRaisesRegex(SelectionError, "recorded user authority"):
                            build_generation_jobs(contract, [], references, verdicts,
                                review_round=strict_round, evidence_root=Path(raw), strict_minimum=9.0)
                        # Earlier general visual evidence stays valid in its own scope.
                        comparison = deepcopy(verdicts[0])
                        comparison.update(verdictId="comparison", gate="visual")
                        mixed = evaluate_identity_gate(contract, references, [comparison, *verdicts])
                        self.assertEqual(mixed["acceptedVerdictIds"], contract["visualVerdictIds"])
                    else:
                        with self.assertRaisesRegex(SelectionError, "evaluated identity gate"):
                            build_generation_jobs(contract, [], references, verdicts)
                        self.assertEqual(result["status"], "visual-candidate")
                        self.assertEqual(result["acceptedVerdictIds"], [])

    def test_source_faithful_contract_without_proportion_evidence_is_blocked(
        self,
    ) -> None:
        contract = {
            "identityRoute": "source-faithful",
            "referenceIds": ["identity-1"],
            "morphology": "object/mechanical",
            "canonicalPath": None,
            "canonicalSha256": None,
            "technicalStatus": "not-run",
            "authority": {"identityUncertaintyApproved": False},
        }
        references = [
            {
                "id": "identity-1",
                "roles": ["identity"],
                "allowedUses": ["canonical-identity"],
                "evidenceClass": "current-official",
            }
        ]

        result = evaluate_identity_gate(contract, references, [])

        self.assertEqual(result["status"], "blocked")

    def test_actual_size_independent_visual_pass_selects_identity(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            canonical = Path(raw) / "canonical.png"
            Image.new("RGBA", (16, 24), (90, 60, 120, 255)).save(canonical)
            canonical_sha256 = sha256_file(canonical)
            contract = {
                "identityRoute": "source-faithful",
                "referenceIds": ["identity-1", "proportion-1"],
                "morphology": "object/mechanical",
                "canonicalPath": str(canonical),
                "canonicalSha256": canonical_sha256,
                "technicalStatus": "pass",
                "authority": {"identityUncertaintyApproved": False},
            }
            references = [
                {
                    "id": "identity-1",
                    "roles": ["identity"],
                    "allowedUses": ["canonical-identity"],
                    "evidenceClass": "current-official",
                },
                {
                    "id": "proportion-1",
                    "roles": ["proportion"],
                    "allowedUses": ["canonical-identity"],
                    "evidenceClass": "same-character-current",
                },
            ]
            technical_verdict = {
                "verdictId": "technical-1",
                "gate": "technical",
                "decision": "pass",
                "reviewScale": "actual-runtime-size",
                "artifactSha256": canonical_sha256,
                "reviewer": {"type": "independent", "id": "reviewer-1"},
            }

            technical_result = evaluate_identity_gate(
                contract, references, [technical_verdict]
            )

            self.assertEqual(technical_result["status"], "visual-candidate")
            self.assertEqual(technical_result["acceptedVerdictIds"], [])
            self.assertIn(
                "TECHNICAL_CANNOT_GRANT_VISUAL_PASS",
                {issue["code"] for issue in technical_result["blockingIssues"]},
            )

            visual_verdict = {
                "verdictId": "visual-1",
                "gate": "identity",
                "decision": "pass",
                "reviewScale": "actual-runtime-size",
                "artifactSha256": canonical_sha256,
                "reviewer": {"type": "independent", "id": "reviewer-1"},
                "observations": ["Actual-size identity review is recorded."],
            }
            independent_only = evaluate_identity_gate(
                contract, references, [technical_verdict, visual_verdict]
            )

            self.assertEqual(independent_only["status"], "visual-candidate")
            self.assertIn(
                "BUILDER_SELF_REVIEW_PASS_REQUIRED",
                {issue["code"] for issue in independent_only["blockingIssues"]},
            )

            builder_verdict = {
                "verdictId": "builder-visual-1",
                "gate": "identity",
                "decision": "pass",
                "reviewScale": "actual-runtime-size",
                "artifactSha256": canonical_sha256,
                "reviewer": {"type": "builder", "id": "builder-1"},
                "observations": ["Builder actual-size self-review is recorded."],
            }
            selected_result = evaluate_identity_gate(
                contract,
                references,
                [technical_verdict, builder_verdict, visual_verdict],
            )

            self.assertEqual(selected_result["status"], "identity-selected")
            self.assertEqual(selected_result["canonicalSha256"], canonical_sha256)
            self.assertEqual(
                selected_result["acceptedVerdictIds"],
                ["builder-visual-1", "visual-1"],
            )

    def test_user_visual_pass_cannot_replace_independent_internal_review(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as raw:
            canonical = Path(raw) / "canonical.png"
            Image.new("RGBA", (16, 24), (90, 60, 120, 255)).save(canonical)
            canonical_sha256 = sha256_file(canonical)
            contract = {
                "identityRoute": "source-faithful",
                "referenceIds": ["identity-1", "proportion-1"],
                "morphology": "object/mechanical",
                "canonicalPath": str(canonical),
                "canonicalSha256": canonical_sha256,
                "technicalStatus": "pass",
                "authority": {"identityUncertaintyApproved": False},
            }
            references = [
                {
                    "id": "identity-1",
                    "roles": ["identity"],
                    "allowedUses": ["canonical-identity"],
                    "evidenceClass": "current-official",
                },
                {
                    "id": "proportion-1",
                    "roles": ["proportion"],
                    "allowedUses": ["canonical-identity"],
                    "evidenceClass": "same-character-current",
                },
            ]
            user_verdict = {
                "verdictId": "user-visual-1",
                "gate": "identity",
                "decision": "pass",
                "reviewScale": "actual-runtime-size",
                "artifactSha256": canonical_sha256,
                "reviewer": {"type": "user", "id": "user-1"},
                "observations": ["The user accepted the candidate."],
            }

            result = evaluate_identity_gate(contract, references, [user_verdict])

            self.assertEqual(result["status"], "visual-candidate")
            self.assertEqual(result["acceptedVerdictIds"], [])
            self.assertIn(
                "INDEPENDENT_VISUAL_PASS_REQUIRED_BEFORE_USER_HANDOFF",
                {issue["code"] for issue in result["blockingIssues"]},
            )

            builder_verdict = {
                "verdictId": "builder-visual-1",
                "gate": "identity",
                "decision": "pass",
                "reviewScale": "actual-runtime-size",
                "artifactSha256": canonical_sha256,
                "reviewer": {"type": "builder", "id": "builder-1"},
                "observations": ["Builder actual-size self-review is recorded."],
            }
            independent_verdict = {
                "verdictId": "independent-visual-1",
                "gate": "identity",
                "decision": "pass",
                "reviewScale": "actual-runtime-size",
                "artifactSha256": canonical_sha256,
                "reviewer": {"type": "independent", "id": "reviewer-1"},
                "observations": ["Independent actual-size review is recorded."],
            }
            early_user_result = evaluate_identity_gate(
                contract,
                references,
                [builder_verdict, user_verdict, independent_verdict],
            )

            self.assertEqual(early_user_result["status"], "visual-candidate")
            self.assertIn(
                "USER_HANDOFF_PRECEDED_INTERNAL_VISUAL_PASS",
                {issue["code"] for issue in early_user_result["blockingIssues"]},
            )

            correctly_ordered = evaluate_identity_gate(
                contract,
                references,
                [builder_verdict, independent_verdict, user_verdict],
            )
            self.assertEqual(correctly_ordered["status"], "identity-selected")
            self.assertEqual(
                correctly_ordered["acceptedVerdictIds"],
                ["builder-visual-1", "independent-visual-1"],
            )

    def test_prohibited_reference_cannot_select_source_faithful_identity(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            canonical = Path(raw) / "canonical.png"
            Image.new("RGBA", (16, 24), (90, 60, 120, 255)).save(canonical)
            canonical_sha256 = sha256_file(canonical)
            contract = {
                "identityRoute": "source-faithful",
                "referenceIds": ["do-not-derive"],
                "morphology": "object/mechanical",
                "canonicalPath": str(canonical),
                "canonicalSha256": canonical_sha256,
                "technicalStatus": "pass",
                "authority": {"identityUncertaintyApproved": False},
            }
            references = [
                {
                    "id": "do-not-derive",
                    "roles": ["identity", "proportion", "prohibited"],
                    "allowedUses": [],
                    "evidenceClass": "current-official",
                }
            ]
            verdict = {
                "verdictId": "visual-1",
                "gate": "identity",
                "decision": "pass",
                "reviewScale": "actual-runtime-size",
                "artifactSha256": canonical_sha256,
                "reviewer": {"type": "independent", "id": "reviewer-1"},
                "observations": ["Actual-size identity review is recorded."],
            }

            result = evaluate_identity_gate(contract, references, [verdict])

            self.assertEqual(result["status"], "blocked")

    def test_original_brand_style_only_design_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            canonical = Path(raw) / "canonical.png"
            Image.new("RGBA", (16, 24), (90, 60, 120, 255)).save(canonical)
            canonical_sha256 = sha256_file(canonical)
            contract = {
                "identityRoute": "original-brand",
                "referenceIds": ["style-brief"],
                "morphology": "object/mechanical",
                "canonicalPath": str(canonical),
                "canonicalSha256": canonical_sha256,
                "technicalStatus": "pass",
                "authority": {"identityUncertaintyApproved": False},
            }
            references = [
                {
                    "id": "style-brief",
                    "roles": ["style"],
                    "allowedUses": ["rendering"],
                    "evidenceClass": "approved-original-design",
                }
            ]
            verdict = {
                "verdictId": "visual-1",
                "gate": "identity",
                "decision": "pass",
                "reviewScale": "actual-runtime-size",
                "artifactSha256": canonical_sha256,
                "reviewer": {"type": "independent", "id": "reviewer-1"},
                "observations": ["Actual-size identity review is recorded."],
            }

            result = evaluate_identity_gate(contract, references, [verdict])

            self.assertEqual(result["status"], "blocked")

    def test_uncertainty_approval_requires_a_recorded_uncertainty(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            canonical = Path(raw) / "canonical.png"
            Image.new("RGBA", (16, 24), (90, 60, 120, 255)).save(canonical)
            canonical_sha256 = sha256_file(canonical)
            contract = {
                "identityRoute": "source-faithful",
                "referenceIds": [],
                "morphology": "object/mechanical",
                "canonicalPath": str(canonical),
                "canonicalSha256": canonical_sha256,
                "technicalStatus": "pass",
                "uncertainties": [],
                "authority": {"identityUncertaintyApproved": True},
            }
            verdict = {
                "verdictId": "visual-1",
                "gate": "identity",
                "decision": "pass",
                "reviewScale": "actual-runtime-size",
                "artifactSha256": canonical_sha256,
                "reviewer": {"type": "independent", "id": "reviewer-1"},
                "observations": ["Actual-size identity review is recorded."],
            }
            builder_verdict = {
                **verdict,
                "verdictId": "builder-visual-1",
                "reviewer": {"type": "builder", "id": "builder-1"},
                "observations": ["Builder actual-size self-review is recorded."],
            }

            without_record = evaluate_identity_gate(
                contract, [], [builder_verdict, verdict]
            )

            self.assertEqual(without_record["status"], "blocked")

            contract["uncertainties"] = [{"subject": "proportion evidence"}]
            with_record = evaluate_identity_gate(contract, [], [builder_verdict, verdict])

            self.assertEqual(with_record["status"], "identity-selected")

    def test_null_verdict_id_is_allowed_only_for_draft(self) -> None:
        draft_verdict = {
            "verdictId": None,
            "gate": "visual",
            "decision": "not-reviewed",
            "reviewScale": "not-reviewed",
            "artifactSha256": None,
            "reviewer": {"type": "unassigned", "id": None},
        }
        self.assertEqual(validate_visual_verdict(draft_verdict), [])

        with tempfile.TemporaryDirectory() as raw:
            canonical = Path(raw) / "canonical.png"
            Image.new("RGBA", (16, 24), (90, 60, 120, 255)).save(canonical)
            canonical_sha256 = sha256_file(canonical)
            contract = {
                "identityRoute": "source-faithful",
                "referenceIds": ["identity-1", "proportion-1"],
                "morphology": "object/mechanical",
                "canonicalPath": str(canonical),
                "canonicalSha256": canonical_sha256,
                "technicalStatus": "pass",
                "authority": {"identityUncertaintyApproved": False},
            }
            references = [
                {
                    "id": "identity-1",
                    "roles": ["identity"],
                    "allowedUses": ["canonical-identity"],
                    "evidenceClass": "current-official",
                },
                {
                    "id": "proportion-1",
                    "roles": ["proportion"],
                    "allowedUses": ["canonical-identity"],
                    "evidenceClass": "same-character-current",
                },
            ]
            pass_verdict = {
                "verdictId": None,
                "gate": "visual",
                "decision": "pass",
                "reviewScale": "actual-runtime-size",
                "artifactSha256": canonical_sha256,
                "reviewer": {"type": "independent", "id": "reviewer-1"},
                "observations": ["Actual-size identity review is recorded."],
            }

            result = evaluate_identity_gate(contract, references, [pass_verdict])

            self.assertEqual(result["status"], "blocked")
            self.assertEqual(result["acceptedVerdictIds"], [])

    def test_non_object_contract_is_blocked(self) -> None:
        result = evaluate_identity_gate([], [], [])

        self.assertEqual(result["status"], "blocked")
        self.assertIn(
            "IDENTITY_CONTRACT_INVALID",
            {issue["code"] for issue in result["blockingIssues"]},
        )

    def test_cli_parse_errors_exit_one(self) -> None:
        command = [
            sys.executable,
            "-B",
            str(SKILL_ROOT / "scripts" / "validate_identity_gate.py"),
        ]
        missing_output = subprocess.run(
            command + ["--identity", "identity.json", "--references", "sources.json"],
            capture_output=True,
            text=True,
        )
        unknown_argument = subprocess.run(
            command
            + [
                "--identity",
                "identity.json",
                "--references",
                "sources.json",
                "--output",
                "identity-gate.json",
                "--unknown",
            ],
            capture_output=True,
            text=True,
        )

        self.assertEqual(missing_output.returncode, 1)
        self.assertEqual(unknown_argument.returncode, 1)


if __name__ == "__main__":
    unittest.main()
