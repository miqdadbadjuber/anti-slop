#!/usr/bin/env python3
"""Run the pixel diff CLI against generated fixtures with Python, NumPy and Pillow."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


DIFF = Path(__file__).resolve().parents[1] / "skills/antislop-pixel/scripts/diff.py"


def box(x, y, w, h):
    return {"x": x, "y": y, "w": w, "h": h}


class PixelDiffTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for color in ("white", "black"):
            Image.new("RGB", (40, 30), color).save(self.root / f"{color}.png")

    def diff(self, *options, masks=None, render="black.png", expected=1):
        cmd = [sys.executable, str(DIFF), "white.png", render, *options]
        if masks is not None:
            (self.root / "masks.json").write_text(json.dumps(masks), encoding="utf-8")
            cmd.extend(["--masks", "masks.json"])
        result = subprocess.run(cmd, cwd=self.root, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def test_full_mask_fails_even_at_maximum_target(self):
        out = self.diff(
            "--fail-exit", "--target", "100", "--png", "diff.png", masks=[box(0, 0, 40, 30)]
        )
        self.assertIn("masked N/A", out)
        self.assertIn("FAIL", out)
        self.assertTrue((self.root / "diff.png").is_file())

    def test_overlapping_masks_still_fail_in_diagnostic_mode(self):
        out = self.diff(masks=[box(0, 0, 25, 30), box(20, 0, 20, 30)], expected=0)
        self.assertIn("masked N/A", out)
        self.assertIn("FAIL", out)

    def test_last_pixel_disappears_only_after_downsampling(self):
        masks = [box(0, 0, 40, 29), box(0, 29, 39, 1)]
        self.assertIn("PASS", self.diff("--fail-exit", masks=masks, render="white.png", expected=0))
        self.assertIn("masked 100.00%", self.diff("--fail-exit", masks=masks))
        self.assertIn("FAIL", self.diff("--fail-exit", "--scale", "0.5", masks=masks, render="white.png"))

    def test_no_masks(self):
        self.assertIn("PASS", self.diff("--fail-exit", render="white.png", expected=0))
        self.assertIn("FAIL", self.diff("--fail-exit"))


if __name__ == "__main__":
    unittest.main()
