import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
COMBINE = SKILL_DIR / "scripts" / "combine_direction_blind_verdicts.py"


def review(index: int) -> dict:
    return {
        "reviewer_id": f"worker-{index}",
        "run_id": f"run-{index}",
        "pairs": [
            {"pair": f"{axis}-{number}", "A": a, "B": b}
            for axis, a, b in (
                ("horizontal", "screen-left", "screen-right"),
                ("vertical", "up", "down"),
            )
            for number in range(1, 8)
        ],
    }


class DirectionBlindConsensusTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.paths = [root / f"review-{i}.json" for i in range(3)]
        self.output = root / "combined.json"
        for index, path in enumerate(self.paths):
            path.write_text(json.dumps(review(index)))

    def combine(self) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                sys.executable,
                str(COMBINE),
                *[argument for path in self.paths for argument in ("--verdicts", str(path))],
                "--json-out",
                str(self.output),
            ],
            check=False,
            capture_output=True,
            text=True,
        )

    def assert_rejected(self, message: str) -> None:
        result = self.combine()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(message, result.stderr)
        self.assertFalse(self.output.exists())

    def test_strict_majority_wins_and_tie_becomes_ambiguous(self) -> None:
        for index, path in enumerate(self.paths):
            pairs = review(index)["pairs"]
            pairs[0]["A"] = ("screen-left", "screen-left", "screen-right")[index]
            pairs[0]["B"] = ("screen-right", "screen-left", "ambiguous")[index]
            path.write_text(json.dumps({"pairs": pairs}))
        result = self.combine()
        self.assertEqual(result.returncode, 0, result.stderr)
        pairs = json.loads(self.output.read_text())["pairs"]
        self.assertEqual(len(pairs), 14)
        self.assertEqual(pairs[0]["A"], "screen-left")
        self.assertEqual(pairs[0]["B"], "ambiguous")

    def test_independent_reviewers_can_agree_on_every_cell(self) -> None:
        result = self.combine()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(self.output.read_text())["pairs"][0]["votes"]["A"], {"screen-left": 3}
        )

    def test_same_file_cannot_vote_twice(self) -> None:
        self.paths[1] = self.paths[0]
        self.assert_rejected("duplicate verdict file")

    def test_symlink_alias_cannot_vote_twice(self) -> None:
        alias = self.paths[0].with_name("alias.json")
        try:
            alias.symlink_to(self.paths[0])
        except OSError as exc:
            self.skipTest(f"symlink unavailable: {exc}")
        self.paths[1] = alias
        self.assert_rejected("duplicate verdict file")

    def test_copies_cannot_vote_twice_even_when_reformatted(self) -> None:
        payload = {"pairs": review(0)["pairs"]}
        self.paths[0].write_text(json.dumps(payload))
        self.paths[1].write_bytes(self.paths[0].read_bytes())
        self.assert_rejected("duplicate verdict content")
        payload["pairs"].reverse()
        self.paths[1].write_text(json.dumps(payload, indent=2, sort_keys=True))
        self.assert_rejected("duplicate verdict content")

    def test_duplicate_reviewer_run_or_source_is_rejected(self) -> None:
        for kind in ("reviewer", "run", "source"):
            with self.subTest(kind=kind):
                first, second = review(0), review(1)
                first[kind + "_id"] = "shared"
                second.pop(kind + "_id", None)
                second[kind + "Id"] = "shared"
                self.paths[0].write_text(json.dumps(first))
                self.paths[1].write_text(json.dumps(second))
                self.assert_rejected("duplicate " + kind)

    def test_empty_incomplete_duplicate_and_invalid_votes_are_rejected(self) -> None:
        pairs = review(0)["pairs"]
        for payload, message in (
            ({}, "pairs list"),
            ({"pairs": []}, "missing blind pairs"),
            ({"pairs": pairs[:-1]}, "missing blind pairs"),
            ({"pairs": pairs + pairs[:1]}, "duplicate blind pair"),
            ({"pairs": [*pairs[1:], pairs[1]]}, "duplicate blind pair"),
            ({"pairs": [{**pairs[0], "B": "up"}, *pairs[1:]]}, "invalid horizontal"),
            ({"pairs": [{"pair": "horizontal-1"}, *pairs[1:]]}, "invalid horizontal"),
        ):
            with self.subTest(message=message):
                self.paths[0].write_text(json.dumps(payload))
                self.assert_rejected(message)


if __name__ == "__main__":
    unittest.main()
