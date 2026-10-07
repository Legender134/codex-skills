from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from shared_resources import cache_root, register, verify, list_catalog
from prepare_animation_observation import export


class SharedResourceTests(unittest.TestCase):
    def setUp(self):
        self.workspace = tempfile.TemporaryDirectory()
        self.addCleanup(self.workspace.cleanup)
        self.root = Path(self.workspace.name)
        self.resource = self.root / "tool.bin"
        self.resource.write_bytes(b"fixture-resource")
        self.options = dict(kind="tool", version="1", platform="test", source="https://example.org/tool", role="decode")

    def test_default_resolves_user_home_without_changing_environment(self):
        with patch.dict(os.environ, {"CODEX_HOME": str(self.root)}):
            self.assertEqual(cache_root(), self.root / "cache" / "desktop-companion-pets")

    def test_reference_idempotent_and_source_not_copied(self):
        catalog = self.root / "cache"
        first = register(catalog, "tool-1", self.resource, **self.options)
        second = register(catalog, "tool-1", self.resource, **self.options)
        self.assertEqual(first, second)
        self.assertEqual(verify(first)["status"], "bytes-match")
        self.assertFalse((catalog / "objects").exists())

    def test_changed_resource_blocks_without_replacing_record(self):
        catalog = self.root / "cache"
        entry = register(catalog, "tool-1", self.resource, **self.options)
        record = catalog / "catalog" / "tool-1.json"
        previous = record.read_bytes()
        self.resource.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            verify(entry)
        with self.assertRaises(ValueError):
            register(catalog, "tool-1", self.resource, **self.options)
        self.assertEqual(record.read_bytes(), previous)

    def test_explicit_copy_shared_and_source_preserved(self):
        entry = register(self.root / "cache", "tool-1", self.resource, copy=True, **self.options)
        self.assertEqual(entry["storage"], "shared-object")
        self.assertEqual(Path(entry["path"]).read_bytes(), self.resource.read_bytes())
        self.assertTrue(self.resource.is_file())
        verify(entry)

    def test_unsafe_id_and_authenticated_locator_rejected(self):
        for resource_id in ("../escape", "con", "A", "a/b"):
            with self.assertRaises(ValueError):
                register(self.root / "cache", resource_id, self.resource, **self.options)
        for source in ("https://user:password@example.org/tool", "https://example.org/tool?token=secret"):
            with self.assertRaises(ValueError):
                register(self.root / "cache", "tool-1", self.resource, **{**self.options, "source": source})

    def test_one_broken_record_does_not_hide_healthy_entries(self):
        catalog = self.root / "cache"
        register(catalog, "tool-1", self.resource, **self.options)
        broken = catalog / "catalog" / "broken.json"
        broken.write_text("not json", encoding="utf-8")
        report = list_catalog(catalog)
        self.assertEqual(report["status"], "partial")
        self.assertEqual([item["id"] for item in report["entries"]], ["tool-1"])
        self.assertEqual(len(report["catalogErrors"]), 1)
        self.assertEqual(broken.read_text(), "not json")

    def test_malformed_existing_record_blocks_registration_without_overwrite(self):
        catalog = self.root / "cache"
        record = catalog / "catalog" / "tool-1.json"
        record.parent.mkdir(parents=True)
        record.write_text("[]", encoding="utf-8")
        with self.assertRaises(ValueError):
            register(catalog, "tool-1", self.resource, **self.options)
        self.assertEqual(record.read_text(), "[]")


class AnimationPreparationTests(unittest.TestCase):
    def test_help_works_without_site_packages(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "prepare_animation_observation.py"
        result = subprocess.run([sys.executable, "-B", "-S", str(script), "--help"], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_apng_cover_is_not_an_animation_phase(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "sequence.png"
            cover = Image.new("RGBA", (16, 20), "green")
            frames = [Image.new("RGBA", (16, 20), color) for color in ("red", "blue")]
            cover.save(source, save_all=True, default_image=True, append_images=frames, duration=[70, 130], loop=0)
            report = export(source, root / "observation")
            self.assertEqual(report["containerPositionCount"], 3)
            self.assertEqual(report["decodedCount"], 2)
            self.assertEqual(report["loopDurationMs"], 200)
            self.assertEqual([item["decoderIndex"] for item in report["frames"]], [1, 2])
            self.assertTrue((root / "observation" / report["nonAnimatedDefaultImage"]["path"]).is_file())

    def test_exact_stored_durations_alpha_order_and_loop_seam(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "sequence.webp"
            frames = [Image.new("RGBA", (16, 20), (r, 20, 30, 170)) for r in (40, 90, 160)]
            frames[0].save(source, save_all=True, append_images=frames[1:], duration=[70, 130, 260], loop=0, lossless=True)
            report = export(source, root / "observation", loops=2)
            self.assertEqual([f["durationMs"] for f in report["frames"]], [70, 130, 260])
            self.assertEqual(report["loopDurationMs"], 460)
            self.assertEqual([item["startMs"] for item in report["nominalTimeline"]], [0, 70, 200, 460, 530, 660])
            self.assertEqual(report["visualStatus"], "not-reviewed")
            self.assertEqual(report["runtimeStatus"], "unverified")
            for index, item in enumerate(report["frames"]):
                with Image.open(root / "observation" / item["path"]) as decoded:
                    self.assertEqual(decoded.convert("RGBA").tobytes(), frames[index].tobytes())
            self.assertEqual(json.loads((root / "observation" / "sequence.json").read_text())["decodedCount"], 3)
            with self.assertRaises(FileExistsError):
                export(source, root / "observation")

    def test_still_does_not_invent_duration_or_animation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "still.png"
            Image.new("RGBA", (16, 20), "red").save(source)
            with self.assertRaises(ValueError):
                export(source, root / "observation")
            self.assertFalse((root / "observation").exists())


if __name__ == "__main__":
    unittest.main()
