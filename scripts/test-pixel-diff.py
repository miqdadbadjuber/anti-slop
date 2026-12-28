#!/usr/bin/env python3
"""Run the pixel diff CLI against generated fixtures with Python, NumPy and Pillow."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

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

    def test_gate_decodes_once_and_only_full_scale_decides(self):
        sys.path.insert(0, str(DIFF.parent))
        self.addCleanup(sys.path.pop, 0)
        import diff

        masks = [box(0, 0, 40, 29), box(0, 29, 39, 1)]
        full = self.diff("--fail-exit", masks=masks, render="white.png", expected=0)
        half = self.diff("--scale", "0.5", masks=masks, render="white.png", expected=0)
        args = [str(self.root / "white.png")] * 2 + ["--fail-exit", "--masks", str(self.root / "masks.json")]
        buf = io.StringIO()
        with mock.patch.object(Image, "open", wraps=Image.open) as opened, \
             mock.patch.object(json, "loads", wraps=json.loads) as parsed, contextlib.redirect_stdout(buf):
            self.assertEqual(diff.main(args, diagnostic=True), 0)
        self.assertEqual(opened.call_count, 2)
        self.assertEqual(parsed.call_count, 1)
        self.assertEqual(buf.getvalue(), full + half)

    def test_no_masks(self):
        self.assertIn("PASS", self.diff("--fail-exit", render="white.png", expected=0))
        self.assertIn("FAIL", self.diff("--fail-exit"))

    def test_offscreen_negative_masks_do_not_wrap(self):
        half = Image.new("RGB", (40, 30), "white")
        half.paste((0, 0, 0), (0, 0, 40, 15))
        half.save(self.root / "half.png")

        out = self.diff("--fail-exit", masks=[box(0, -25, 40, 10)], render="half.png", expected=1)
        self.assertIn("0.0% excluded", out)
        self.assertIn("masked 50.00%", out)
        self.assertIn("FAIL", out)

        out = self.diff(
            "--fail-exit",
            masks=[box(-25, 0, 10, 30), box(10, 10, -20, 10), box(0, 0, 0, 30)],
            render="black.png",
            expected=1,
        )
        self.assertIn("0.0% excluded", out)
        self.assertIn("masked 100.00%", out)

    def test_partial_negative_origin_mask_clips_visible_overlap(self):
        half = Image.new("RGB", (40, 30), "white")
        half.paste((0, 0, 0), (0, 0, 40, 15))
        half.save(self.root / "half.png")

        out = self.diff("--fail-exit", masks=[box(0, -10, 40, 25)], render="half.png", expected=0)
        self.assertIn("50.0% excluded", out)
        self.assertIn("masked 0.00%", out)
        self.assertIn("PASS", out)

    def test_invalid_scale_and_grid_rejected(self):
        cases = [
            (["--scale", "0"], "--scale"),
            (["--scale", "-0.5"], "--scale"),
            (["--scale", "nan"], "--scale"),
            (["--grid", "0x4"], "--grid"),
            (["--grid", "4x0"], "--grid"),
            (["--grid", "bad"], "--grid"),
        ]
        for args, flag in cases:
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, str(DIFF), "white.png", "black.png", *args],
                    cwd=self.root,
                    capture_output=True,
                    text=True,
                    timeout=20,
                )
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(flag, result.stderr)


if __name__ == "__main__":
    unittest.main()
