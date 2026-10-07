"""Export decoded positions and true stored durations, never a visual verdict."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from shared_resources import digest as sha256_file


def export(preview: Path, output: Path, loops: int = 2) -> dict:
    if not preview.is_absolute() or not preview.is_file():
        raise ValueError("Preview must be an existing absolute local file")
    if not isinstance(loops, int) or isinstance(loops, bool) or not 1 <= loops <= 20:
        raise ValueError("Review loops must be between 1 and 20")
    try:
        from PIL import Image
        from contracts import _validate_untrusted_image_canvas
    except ModuleNotFoundError as error:
        raise ValueError(f"Missing dependency {error.name}; choose an existing Pillow-enabled interpreter; no automatic install") from error
    source_hash = sha256_file(preview)
    with Image.open(preview) as image:
        _validate_untrusted_image_canvas(*image.size)
        count = getattr(image, "n_frames", 1)
        if not getattr(image, "is_animated", False) or not 2 <= count <= 10000:
            raise ValueError("Expected an animated image with 2..10000 decoded positions")
        if image.width * image.height * count > 250_000_000:
            raise ValueError("Decoded sequence exceeds 250M pixels; use a bounded/downscaled evidence preview")
        # New directory only. Never replace another run's frames or reports.
        output.mkdir(parents=True, exist_ok=False)
        frames = []
        elapsed = 0
        default_image = None
        first_animated = 1 if image.format == "PNG" and image.info.get("default_image") else 0
        if first_animated:
            image.seek(0)
            image.convert("RGBA").save(output / "default-image.png")
            default_image = {"path": "default-image.png", "sha256": sha256_file(output / "default-image.png"),
                             "role": "non-animated APNG cover; excluded from timeline"}
        for index, decoder_index in enumerate(range(first_animated, count)):
            image.seek(decoder_index)
            frame = image.convert("RGBA")  # resolves disposal/composition via decoder
            duration = image.info.get("duration")
            if not isinstance(duration, (int, float)) or isinstance(duration, bool) or not math.isfinite(duration) or duration <= 0:
                raise ValueError(f"Position {index} has no positive stored duration; do not guess FPS")
            name = f"frame-{index:05d}.png"
            frame.save(output / name)
            frames.append({"index": index, "decoderIndex": decoder_index, "path": name, "sha256": sha256_file(output / name),
                           "durationMs": duration, "nominalStartMs": elapsed})
            elapsed += duration
        if sha256_file(preview) != source_hash:
            raise ValueError("Preview changed during export; retained output is not valid evidence")
        report = {"recordType": "decoded-animation-preparation", "previewPath": str(preview),
                  "previewSha256": source_hash, "format": image.format, "canvas": list(image.size),
                  "decoder": f"Pillow {Image.__version__}", "decodedCount": len(frames),
                  "containerPositionCount": count, "nonAnimatedDefaultImage": default_image,
                  "loopDurationMs": elapsed, "reviewLoops": loops, "frames": frames,
                  "nominalTimeline": [{"loop": loop, "frameIndex": item["index"],
                                       "startMs": loop * elapsed + item["nominalStartMs"],
                                       "durationMs": item["durationMs"]}
                                      for loop in range(loops) for item in frames],
                  "limits": ["Nominal/stored timing, not actual wall-clock presentation",
                             "Decoded positions may differ from encoder input frames; reconcile source manifest",
                             "No frame has been visually reviewed by this script"],
                  "visualStatus": "not-reviewed", "runtimeStatus": "unverified"}
    (output / "sequence.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--loops", type=int, default=2)
    args = parser.parse_args()
    try:
        report = export(args.preview, args.output, args.loops)
        print(json.dumps({"sequencePath": str(args.output / "sequence.json"),
                          "sequenceSha256": sha256_file(args.output / "sequence.json"),
                          "decodedCount": report["decodedCount"], "loopDurationMs": report["loopDurationMs"],
                          "visualStatus": report["visualStatus"]}))
        return 0
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "blocked", "error": str(error), "partialOutput": str(args.output)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
