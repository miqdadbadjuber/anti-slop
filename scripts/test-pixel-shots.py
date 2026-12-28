"""Exercise shots.py small-slice overlap verification, --crop validation, and multi-shot preflight bounds."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = REPO_ROOT / "skills" / "antislop-pixel" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import shots  # noqa: E402


def make_textured_page(height_px, width_px=480, seed=11):
    rng = np.random.default_rng(seed)
    page = np.full((height_px, width_px, 3), 244, dtype=np.uint8)
    for y in range(0, height_px - 8, 14):
        band_h = min(9, height_px - y)
        color = rng.integers(25, 220, size=3, dtype=np.uint8)
        page[y:y + band_h, 8:width_px - 8] = color
        for x in range(12, max(13, width_px - 18), 22):
            cell_w = min(11, width_px - x)
            accent = rng.integers(10, 240, size=3, dtype=np.uint8)
            page[y + 1:y + max(2, band_h - 1), x:x + cell_w] = accent
    return page


def run_shots_cli(args):
    cmd = [sys.executable, str(SCRIPTS / "shots.py"), *args]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")


class ShotsSmallSliceTests(unittest.TestCase):
    def test_classify_pair_small_height_scroll_overlap_does_not_crash(self):
        # H=100 (< 160) sets sh=40; unscaled *4 coordinates previously exceeded H and raised ValueError.
        page = make_textured_page(260, width_px=360, seed=19)
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            p1 = tmp / "shot1.png"
            p2 = tmp / "shot2.png"
            Image.fromarray(page[0:100]).save(p1)
            Image.fromarray(page[42:142]).save(p2)

            kind, next_scroll, step_dev, _, _ = shots.classify_pair(p1, p2, p1, 0)
            self.assertEqual(kind, "scroll_overlap")
            self.assertEqual(step_dev, 42)
            self.assertEqual(next_scroll, 42)

            # End-to-end CLI run with --crop producing H=100 (< 160) completes without crashing and reports FAIL (exit 3).
            work_small = tmp / "work_small"
            res_small = run_shots_cli([str(p1), str(p2), "--work", str(work_small), "--crop", "0,0,360,100", "--dsf", "1.0"])
            self.assertEqual(res_small.returncode, 3, msg=res_small.stderr)
            meta_small = json.loads((work_small / "shots.json").read_text(encoding="utf-8"))
            self.assertEqual(meta_small["shots"][1]["kind"], "scroll_overlap")
            self.assertEqual(meta_small["shots"][1]["delta_scroll_css"], 42.0)
            self.assertEqual(meta_small["preflight"]["status"], "FAIL")

        # Full-size (>= 480x360) overlapping screenshots continue to pass preflight end-to-end.
        full_page = make_textured_page(900, width_px=640, seed=29)
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            f1 = tmp / "full1.png"
            f2 = tmp / "full2.png"
            work_full = tmp / "work_full"
            Image.fromarray(full_page[0:480]).save(f1)
            Image.fromarray(full_page[200:680]).save(f2)
            res_full = run_shots_cli([str(f1), str(f2), "--work", str(work_full), "--no-crop", "--dsf", "1.0"])
            self.assertEqual(res_full.returncode, 0, msg=res_full.stderr)
            meta_full = json.loads((work_full / "shots.json").read_text(encoding="utf-8"))
            self.assertEqual(meta_full["shots"][1]["kind"], "scroll_overlap")
            self.assertEqual(meta_full["shots"][1]["est_scroll_y_css"], 200.0)
            self.assertEqual(meta_full["preflight"]["status"], "PASS")

    def test_classify_pair_small_height_same_scroll_state_and_odd_heights(self):
        page = make_textured_page(320, width_px=360, seed=23)
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            # Same-scroll UI state toggle on H=96 must classify as state, not self-match at 0px scroll.
            s1 = tmp / "state1.png"
            s2 = tmp / "state2.png"
            base_arr = page[0:96].copy()
            toggle_arr = base_arr.copy()
            toggle_arr[6:22, 20:140] = (25, 55, 145)
            Image.fromarray(base_arr).save(s1)
            Image.fromarray(toggle_arr).save(s2)
            kind_s, scroll_s, step_s, _, _ = shots.classify_pair(s1, s2, s1, 0)
            self.assertEqual(kind_s, "state")
            self.assertEqual(scroll_s, 0)
            self.assertEqual(step_s, 0)

            # Non-multiple-of-4 heights around 160px (H=159 and H=163) with overlap at the bottom edge of prev.
            for h_odd, step in ((159, 80), (163, 82)):
                o1 = tmp / f"odd_{h_odd}_1.png"
                o2 = tmp / f"odd_{h_odd}_2.png"
                Image.fromarray(page[0:h_odd]).save(o1)
                Image.fromarray(page[step:step + h_odd]).save(o2)
                kind_o, _, step_o, _, _ = shots.classify_pair(o1, o2, o1, 0)
                self.assertEqual(kind_o, "scroll_overlap")
                self.assertEqual(step_o, step)

            # Tiny dimensions below overlap window thresholds return cleanly without broadcast errors.
            t1 = tmp / "tiny1.png"
            t2 = tmp / "tiny2.png"
            Image.fromarray(page[0:14, 0:12]).save(t1)
            Image.fromarray(page[4:18, 0:12]).save(t2)
            kind_t, _, _, _, _ = shots.classify_pair(t1, t2, t1, 0)
            self.assertIn(kind_t, ("state", "scroll_disjoint"))

    def test_verify_overlap_fullres_guards_out_of_bounds_and_tiny_inputs(self):
        page = make_textured_page(180, width_px=200, seed=31)
        a_full = page[0:100].astype(np.int16)
        b_full = page[40:140].astype(np.int16)

        # Out-of-bounds ay_c (empty ay range previously left best_ay=104 -> shape (0,180,3) crash).
        self.assertIsNone(shots._verify_overlap_fullres(a_full, b_full, 20, 104, 48, 100, 200))
        # Out-of-bounds by_c (previously truncated bs height vs 48px as_ height -> broadcast crash).
        self.assertIsNone(shots._verify_overlap_fullres(a_full, b_full, 64, 48, 48, 100, 200))
        # H < win and W < 16 skip cleanly.
        self.assertIsNone(shots._verify_overlap_fullres(a_full[:30], b_full[:30], 0, 4, 48, 30, 200))
        self.assertIsNone(shots._verify_overlap_fullres(a_full[:, :12], b_full[:, :12], 0, 4, 20, 100, 12))


class ShotsCropValidationTests(unittest.TestCase):
    def test_out_of_bounds_and_malformed_crops_fail_without_black_padding(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "input.png"
            Image.fromarray(np.full((380, 500, 3), 240, dtype=np.uint8)).save(src)

            bad_crops = [
                "0,0,600,380",
                "0,0,500,420",
                "100,40,450,300",
                "-10,0,480,360",
                "0,-5,480,360",
                "0,0,0,360",
                "0,0,480,-20",
                "10,20,30",
                "10,20,30,40,50",
                "0,0,wide,360",
                "",
            ]
            for idx, bad in enumerate(bad_crops):
                work = tmp / f"work_{idx}"
                stderr = io.StringIO()
                with self.subTest(crop=bad):
                    with mock.patch.object(
                        sys, "argv", ["shots.py", str(src), "--work", str(work), "--crop", bad, "--dsf", "1.0"]
                    ), mock.patch("sys.stderr", stderr):
                        with self.assertRaises(SystemExit) as ctx:
                            shots.main()
                        self.assertNotEqual(ctx.exception.code, 0)
                    self.assertIn("--crop", stderr.getvalue())
                    self.assertFalse((work / "ref.png").exists())

    def test_valid_boundary_crop_writes_exact_subregion(self):
        page = make_textured_page(400, width_px=520, seed=41)
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "shot1.png"
            work = tmp / "work"
            Image.fromarray(page).save(src)

            res = run_shots_cli([str(src), "--work", str(work), "--crop", "40,40,480,360", "--dsf", "1.0"])
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            with Image.open(work / "ref.png") as im:
                cropped = np.asarray(im.convert("RGB"))
            self.assertEqual(cropped.shape, (360, 480, 3))
            np.testing.assert_array_equal(cropped, page[40:400, 40:520])
            meta = json.loads((work / "shots.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["crop"], {"x": 40, "y": 40, "w": 480, "h": 360})
            self.assertEqual(meta["preflight"]["status"], "PASS")


class ShotsPreflightResolutionTests(unittest.TestCase):
    def test_tiny_subsequent_shot_fails_preflight_and_exits_3(self):
        page = make_textured_page(500, width_px=640, seed=53)
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            s1 = tmp / "shot1.png"
            s2 = tmp / "shot2.png"
            work = tmp / "work"
            Image.fromarray(page[0:480, 0:640]).save(s1)
            Image.fromarray(page[0:80, 0:120]).save(s2)

            res = run_shots_cli([str(s1), str(s2), "--work", str(work), "--no-crop", "--dsf", "1.0"])
            self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)
            meta = json.loads((work / "shots.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["preflight"]["status"], "FAIL")
            self.assertTrue(any("shot2.png" in r and "120x80" in r for r in meta["preflight"]["reasons"]))

    def test_undersized_subsequent_shot_warns_even_when_first_shot_is_large(self):
        shots_list = [
            {"source": "shot1.png", "size": [640, 480], "kind": "base"},
            {"source": "shot2.png", "size": [400, 300], "kind": "state"},
        ]
        pf_warn = shots.assess_preflight(shots_list, 640, 480)
        self.assertEqual(pf_warn["status"], "WARN")
        self.assertTrue(any("shot2.png" in r and "400x300" in r for r in pf_warn["reasons"]))

        shots_fail = [
            {"source": "shot1.png", "size": [640, 480], "kind": "base"},
            {"source": "shot2.png", "size": [640, 200], "kind": "state"},
        ]
        pf_fail = shots.assess_preflight(shots_fail, 640, 480)
        self.assertEqual(pf_fail["status"], "FAIL")
        self.assertTrue(any("shot2.png" in r and "640x200" in r for r in pf_fail["reasons"]))


class ShotsArgValidationTests(unittest.TestCase):
    def test_invalid_dsf_rejected_before_creating_workdir(self):
        page = make_textured_page(400, width_px=520, seed=61)
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "shot1.png"
            Image.fromarray(page).save(src)
            for idx, bad in enumerate(("0", "-1.25", "nan", "inf", "-inf")):
                work = tmp / f"work_{idx}"
                stderr = io.StringIO()
                with self.subTest(dsf=bad):
                    with mock.patch.object(
                        sys, "argv", ["shots.py", str(src), "--work", str(work), "--no-crop", "--dsf", bad]
                    ), contextlib.redirect_stderr(stderr):
                        with self.assertRaises(SystemExit) as ctx:
                            shots.main()
                    self.assertEqual(ctx.exception.code, 2)
                    self.assertIn("--dsf", stderr.getvalue())
                    self.assertFalse(work.exists())


if __name__ == "__main__":
    unittest.main()
