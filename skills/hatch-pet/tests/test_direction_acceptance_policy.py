import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

SKILL_DIR = Path(__file__).resolve().parents[1]
VALIDATE_BLIND = SKILL_DIR / "scripts" / "validate_direction_blind_verdicts.py"
MEASURE_CONTINUITY = SKILL_DIR / "scripts" / "measure_direction_continuity.py"
MAKE_BLIND_SHEET = SKILL_DIR / "scripts" / "make_direction_blind_qa_sheet.py"


class DirectionAcceptancePolicyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            atlas = root / "atlas.png"
            key = root / "key.json"
            Image.new("RGBA", (1536, 2288)).save(atlas)
            subprocess.run(
                [
                    sys.executable,
                    str(MAKE_BLIND_SHEET),
                    str(atlas),
                    "--output",
                    str(root / "blind.png"),
                    "--answer-key",
                    str(key),
                ],
                check=True,
                capture_output=True,
            )
            with Image.open(root / "blind.png") as sheet:
                cls.sheet_width = sheet.width
            cls.key = json.loads(key.read_text())
        cls.votes = {
            "pairs": [
                {
                    "pair": row["pair"],
                    "A": row["A"]["expected_direction"],
                    "B": row["B"]["expected_direction"],
                }
                for row in cls.key["pairs"]
            ]
        }

    def run_blind_validation(
        self,
        temporary_directory: str,
        *,
        gate: str | None,
        verdict_a: str,
        verdict_b: str,
    ) -> tuple[subprocess.CompletedProcess[str], dict[str, object]]:
        key, votes = copy.deepcopy((self.key, self.votes))
        pair = key["pairs"][0]
        if pair["A"]["expected_direction"] != "screen-right":
            pair["A"], pair["B"] = pair["B"], pair["A"]
        if gate is None:
            del pair["gate"]
        else:
            pair["gate"] = gate
        votes["pairs"][0].update(A=verdict_a, B=verdict_b)
        return self.validate(Path(temporary_directory), key, votes)

    def validate(self, root: Path, key: dict, votes: dict):
        answer_key = root / "answer-key.json"
        verdicts = root / "verdicts.json"
        output = root / "validation.json"
        answer_key.write_text(json.dumps(key))
        verdicts.write_text(json.dumps(votes))
        completed = subprocess.run(
            [
                sys.executable,
                str(VALIDATE_BLIND),
                "--answer-key",
                str(answer_key),
                "--verdicts",
                str(verdicts),
                "--json-out",
                str(output),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        return completed, json.loads(output.read_text())

    def assert_rejected(self, key: dict, votes: dict, message: str) -> None:
        with tempfile.TemporaryDirectory() as raw:
            completed, result = self.validate(Path(raw), key, votes)
        self.assertEqual(completed.returncode, 1)
        self.assertFalse(result["ok"])
        self.assertIn(message, " ".join(result["errors"]))

    def test_generated_answer_key_accepts_complete_verdicts_in_any_order(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            completed, result = self.validate(
                Path(raw), self.key, {"pairs": self.votes["pairs"][::-1]}
            )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertTrue(result["ok"])
        self.assertEqual(len(result["pairs"]), 14)
        self.assertFalse(result["reviewRequired"])

    def test_empty_missing_duplicate_and_unknown_pairs_fail_on_either_side(self) -> None:
        self.assert_rejected({}, {}, "pairs list")
        self.assert_rejected({"pairs": []}, {"pairs": []}, "missing blind pairs")
        for side in ("answer key", "verdicts"):
            pairs = (self.key if side == "answer key" else self.votes)["pairs"]
            for bad, message in (
                ({}, "pairs list"),
                ({"pairs": []}, "missing blind pairs"),
                ({"pairs": pairs[:-1]}, "missing blind pairs"),
                ({"pairs": pairs + pairs[:1]}, "duplicate blind pair"),
                ({"pairs": [pairs[1], *pairs[1:]]}, "duplicate blind pair"),
                (
                    {"pairs": [*pairs[:-1], {**pairs[-1], "pair": "horizontal-8"}]},
                    "unexpected blind pair",
                ),
                ({"pairs": [{**pairs[0], "axis": "vertical"}, *pairs[1:]]}, "invalid axis"),
            ):
                with self.subTest(side=side, message=message):
                    if side == "answer key":
                        self.assert_rejected(bad, self.votes, message)
                    else:
                        self.assert_rejected(self.key, bad, message)

    def test_each_cardinal_pair_is_required_and_cannot_be_downgraded(self) -> None:
        for index in (3, 7):
            with self.subTest(pair=self.key["pairs"][index]["pair"]):
                key, votes = copy.deepcopy((self.key, self.votes))
                del key["pairs"][index], votes["pairs"][index]
                self.assert_rejected(key, votes, "missing blind pairs")
                key = copy.deepcopy(self.key)
                row = key["pairs"][index]
                row["gate"] = "review"
                self.assert_rejected(key, self.votes, "invalid gate")
                row["gate"] = "hard"
                neighbor = key["pairs"][index + 1]
                row.update(A=neighbor["A"], B=neighbor["B"])
                self.assert_rejected(key, self.votes, "incorrect source")

    def test_ambiguous_or_reversed_cardinals_block_validation(self) -> None:
        for index in (3, 7):
            with self.subTest(pair=self.key["pairs"][index]["pair"]):
                votes = copy.deepcopy(self.votes)
                row = votes["pairs"][index]
                row["A"], row["B"] = row["B"], row["A"]
                self.assert_rejected(self.key, votes, "classified")
                votes = copy.deepcopy(self.votes)
                votes["pairs"][index]["B"] = "ambiguous"
                with tempfile.TemporaryDirectory() as raw:
                    completed, result = self.validate(Path(raw), self.key, votes)
                self.assertEqual(completed.returncode, 1)
                self.assertFalse(result["ok"])
                self.assertTrue(result["unconfirmed"])

    def test_review_pair_ambiguity_requests_review_without_failing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            completed, result = self.run_blind_validation(
                temporary_directory,
                gate="review",
                verdict_a="ambiguous",
                verdict_b="ambiguous",
            )

        self.assertEqual(completed.returncode, 0)
        self.assertTrue(result["ok"])
        self.assertTrue(result["reviewRequired"])
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["unconfirmed"], [])
        self.assertGreater(len(result["warnings"]), 0)

    def test_clear_horizontal_ambiguity_is_also_unconfirmed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            completed, result = self.run_blind_validation(
                temporary_directory,
                gate="hard",
                verdict_a="ambiguous",
                verdict_b="ambiguous",
            )

        self.assertEqual(completed.returncode, 1)
        self.assertFalse(result["ok"])
        self.assertEqual(result["errors"], [])
        self.assertGreater(len(result["unconfirmed"]), 0)
        self.assertGreater(len(result["warnings"]), 0)

    def test_explicit_wrong_direction_remains_a_hard_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            completed, result = self.run_blind_validation(
                temporary_directory,
                gate="hard",
                verdict_a="screen-left",
                verdict_b="screen-left",
            )

        self.assertEqual(completed.returncode, 1)
        self.assertFalse(result["ok"])
        self.assertGreater(len(result["errors"]), 0)

    def test_review_pair_wrong_direction_requests_review_without_failing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            completed, result = self.run_blind_validation(
                temporary_directory,
                gate="review",
                verdict_a="screen-left",
                verdict_b="screen-left",
            )

        self.assertEqual(completed.returncode, 0)
        self.assertTrue(result["ok"])
        self.assertEqual(result["errors"], [])
        self.assertGreater(len(result["warnings"]), 0)

    def test_missing_gate_preserves_strict_compatibility(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            completed, result = self.run_blind_validation(
                temporary_directory,
                gate=None,
                verdict_a="ambiguous",
                verdict_b="ambiguous",
            )

        self.assertEqual(completed.returncode, 1)
        self.assertFalse(result["ok"])
        self.assertTrue(result["reviewRequired"])

    def test_continuity_outlier_requests_review_without_failing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            atlas_path = root / "atlas.png"
            output = root / "continuity.json"
            atlas = Image.new("RGBA", (1536, 2288), (0, 0, 0, 0))
            draw = ImageDraw.Draw(atlas)
            for index in range(16):
                row = 9 + index // 8
                column = index % 8
                size = 120 if index == 4 else 50
                left = column * 192 + 20
                top = row * 208 + 20
                draw.rectangle((left, top, left + size, top + size), fill=(0, 0, 0, 255))
            atlas.save(atlas_path)

            completed = subprocess.run(
                [
                    sys.executable,
                    str(MEASURE_CONTINUITY),
                    str(atlas_path),
                    "--json-out",
                    str(output),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            result = json.loads(output.read_text())

        self.assertEqual(completed.returncode, 0)
        self.assertTrue(result["ok"])
        self.assertTrue(result["reviewRequired"])
        self.assertGreater(len(result["warnings"]), 0)

    def test_blind_sheet_uses_two_normal_size_cells_without_zoom_crops(self) -> None:
        self.assertEqual(self.sheet_width, 2 * 192)
        pairs = self.key["pairs"]
        self.assertEqual(
            {
                row["pair"]: {row["A"]["source_direction"], row["B"]["source_direction"]}
                for row in pairs
                if row["gate"] == "hard"
            },
            {"horizontal-4": {"090", "270"}, "vertical-1": {"000", "180"}},
        )
        self.assertEqual(len(pairs), 14)
        self.assertEqual([pair["axis"] for pair in pairs].count("horizontal"), 7)
        self.assertEqual([pair["axis"] for pair in pairs].count("vertical"), 7)
        self.assertEqual([pair["gate"] for pair in pairs].count("hard"), 2)
        self.assertEqual([pair["gate"] for pair in pairs].count("review"), 12)


if __name__ == "__main__":
    unittest.main()
