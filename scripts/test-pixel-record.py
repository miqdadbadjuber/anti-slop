"""Exercise record.py adaptive keyframe capping and preflight scroll coverage."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "antislop-pixel" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import record  # noqa: E402


def make_page(height_px, width_px=480, seed=7):
    rng = np.random.default_rng(seed)
    page = np.full((height_px, width_px, 3), 245, dtype=np.uint8)
    for y in range(0, height_px - 24, 40):
        color = rng.integers(30, 220, size=3, dtype=np.uint8)
        page[y:y + 24, 24:width_px - 24] = color
        for x in range(30, width_px - 40, 50):
            page[y + 4:y + 20, x:x + 25] = color // 2
    return page


def build_frames(page, thumb_h, stops, step=30, hold=4, state_at_end=False):
    frames = []
    for idx, stop in enumerate(stops):
        if idx > 0:
            prev = stops[idx - 1]
            stride = step if stop >= prev else -step
            for py in range(prev + stride, stop, stride):
                frames.append(page[py:py + thumb_h].copy())
        for _ in range(hold):
            frames.append(page[stop:stop + thumb_h].copy())
    if state_at_end:
        # Simulate a modal or dropdown opening at the final scroll stop without moving the page.
        overlay = page[stops[-1]:stops[-1] + thumb_h].copy()
        overlay[20:110, 60:340] = (20, 40, 120)
        for _ in range(hold):
            frames.append(overlay.copy())
    return frames


def run_timeline(frames, max_kf, crop=(0, 0, 1280, 720), dsf=1.0):
    def fake_ffmpeg(cmd, **kwargs):
        td = Path(cmd[-1]).parent
        for idx, arr in enumerate(frames, start=1):
            Image.fromarray(arr).save(td / f"f_{idx:04d}.png")

    duration = round(len(frames) / 6.0, 2)
    with mock.patch.object(record.subprocess, "run", side_effect=fake_ffmpeg):
        return record.analyze_timeline("demo.mp4", duration, max_kf, crop, dsf)


class RecordKeyframeTests(unittest.TestCase):
    def test_max_kf_spans_full_scroll_and_passes_when_within_viewport(self):
        # 1280x800 @ dsf 1.0 -> thumb is 480x300 (800 / 300 = 2.667 CSS px per thumb row).
        page = make_page(2600)
        stops = [0, 225, 450, 675, 785]
        frames = build_frames(page, 300, stops)

        _, s_full, _, _, meta_full = run_timeline(frames, 0, crop=(0, 0, 1280, 800))
        self.assertEqual(len(s_full), 5)
        self.assertGreater(meta_full["max_scroll_css"], 1800.0)

        t4, s4, k4, _, meta4 = run_timeline(frames, 4, crop=(0, 0, 1280, 800))
        self.assertEqual(len(s4), 4)
        self.assertEqual(s4[0], 0.0)
        self.assertAlmostEqual(max(s4), meta4["max_scroll_css"], delta=45.0)
        pf = record.assess_preflight({"duration": 10.0}, (0, 0, 1280, 800), 1280, 800, t4, s4, k4, meta4)
        self.assertEqual(pf["status"], "PASS")

    def test_tight_max_kf_reaches_bottom_and_fails_preflight(self):
        page = make_page(3600)
        stops = [0, 270, 540, 810, 1080]
        frames = build_frames(page, 270, stops)

        t3, s3, k3, _, meta3 = run_timeline(frames, 3, crop=(0, 0, 1280, 720))
        self.assertEqual(len(s3), 3)
        self.assertEqual(s3[0], 0.0)
        self.assertAlmostEqual(max(s3), meta3["max_scroll_css"], delta=45.0)

        pf = record.assess_preflight({"duration": 10.0}, (0, 0, 1280, 720), 1280, 720, t3, s3, k3, meta3)
        self.assertEqual(pf["status"], "FAIL")
        self.assertGreater(pf["max_scroll_gap_css"], 720 * 0.98)

    def test_max_kf_keeps_clean_scroll_stops_before_state_overlays(self):
        page = make_page(2400)
        stops = [0, 210, 420, 630]
        frames = build_frames(page, 300, stops, state_at_end=True)

        _, s_all, k_all, _, meta_all = run_timeline(frames, 0, crop=(0, 0, 1280, 800))
        self.assertIn("state", k_all)

        # Thinning below the scroll-stop count must keep the clean bottom frame, not the trailing modal overlay.
        scroll_count = sum(1 for k in k_all if k in ("base", "scroll"))
        t_cap, s_cap, k_cap, _, _ = run_timeline(frames, scroll_count - 1, crop=(0, 0, 1280, 800))
        self.assertEqual(len(k_cap), scroll_count - 1)
        self.assertNotIn("state", k_cap)
        self.assertAlmostEqual(max(s_cap), meta_all["max_scroll_css"], delta=45.0)
        # The trailing modal sits after the final clean scroll stop, so its timestamp must not replace that stop.
        state_times = {t for t, k in zip(run_timeline(frames, 0, crop=(0, 0, 1280, 800))[0], k_all) if k == "state"}
        self.assertTrue(state_times.isdisjoint(t_cap))

    def test_preflight_rejects_uncovered_trailing_and_leading_scroll(self):
        info = {"duration": 8.0}
        crop = (0, 0, 1280, 720)
        meta = {"max_diff_pct": 25.0, "max_scroll_css": 2400.0, "lost_segments": []}

        # A single top-of-page frame on a scrolling recording leaves the whole scroll uncovered.
        pf_top_only = record.assess_preflight(info, crop, 1280, 720, [0.05], [0.0], ["base"], meta)
        self.assertEqual(pf_top_only["status"], "FAIL")
        self.assertGreaterEqual(pf_top_only["max_scroll_gap_css"], 2400.0)

        # Starting --times partway down the page leaves the top of the recording uncovered.
        pf_bottom_only = record.assess_preflight(info, crop, 1280, 720, [5.0], [1800.0], ["base"], {"max_diff_pct": 25.0, "max_scroll_css": 1800.0, "lost_segments": []})
        self.assertEqual(pf_bottom_only["status"], "FAIL")
        self.assertGreaterEqual(pf_bottom_only["max_scroll_gap_css"], 1800.0)

        # Small steady-frame snap slack at the bottom stays PASS.
        pf_ok = record.assess_preflight(
            info, crop, 1280, 720,
            [0.05, 2.0, 4.0, 6.0], [0.0, 600.0, 1200.0, 1765.0],
            ["base", "scroll", "scroll", "scroll"],
            {"max_diff_pct": 25.0, "max_scroll_css": 1800.0, "lost_segments": []},
        )
        self.assertEqual(pf_ok["status"], "PASS")

    def test_long_scroll_exceeding_default_cap_requires_higher_max_kf(self):
        # 23 scroll stops (> MAX_ADAPTIVE_KF = 20): default cap leaves a trailing gap, --max-kf 25 covers all of it.
        page = make_page(6500)
        stops = list(range(0, 225 * 23, 225))
        frames = build_frames(page, 300, stops, step=45, hold=2)

        t_def, s_def, k_def, _, meta_def = run_timeline(frames, 0, crop=(0, 0, 1280, 800))
        self.assertEqual(len(s_def), record.MAX_ADAPTIVE_KF)
        pf_def = record.assess_preflight({"duration": 30.0}, (0, 0, 1280, 800), 1280, 800, t_def, s_def, k_def, meta_def)
        self.assertEqual(pf_def["status"], "FAIL")

        t_hi, s_hi, k_hi, _, meta_hi = run_timeline(frames, 25, crop=(0, 0, 1280, 800))
        self.assertGreater(len(s_hi), record.MAX_ADAPTIVE_KF)
        pf_hi = record.assess_preflight({"duration": 30.0}, (0, 0, 1280, 800), 1280, 800, t_hi, s_hi, k_hi, meta_hi)
        self.assertEqual(pf_hi["status"], "PASS")


class RecordCropValidationTests(unittest.TestCase):
    def test_parse_crop_accepts_valid_and_rejects_invalid_values(self):
        self.assertEqual(record.parse_crop("0,0,1280,720", (1280, 720)), (0, 0, 1280, 720))
        self.assertEqual(record.parse_crop("10, 20, 640, 480", (1280, 720)), (10, 20, 640, 480))
        for bad in ("", "10,20", "10,20,a,50", "-10,-10,50,50", "10,20,0,50", "10,20,50,-5"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    record.parse_crop(bad, (1280, 720))
        with self.assertRaises(ValueError):
            record.parse_crop("1000,600,400,200", (1280, 720))

    def test_cli_rejects_malformed_and_oob_crop_before_creating_workdir(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            video = td_path / "demo.mp4"
            work = td_path / "work"
            fake_info = {"w": 1280, "h": 720, "fps": 30.0, "duration": 2.0}
            for bad in ("", "10,20", "10,20,0,50", "-10,-10,50,50", "1000,600,400,200"):
                with self.subTest(bad=bad):
                    err = io.StringIO()
                    with mock.patch.object(sys, "argv", ["record.py", str(video), str(work), "--crop", bad]), \
                         mock.patch.object(record, "probe_video", return_value=fake_info) as mock_probe, \
                         contextlib.redirect_stderr(err):
                        with self.assertRaises(SystemExit) as ctx:
                            record.main()
                    self.assertEqual(ctx.exception.code, 2)
                    self.assertIn("--crop", err.getvalue())
                    self.assertFalse(work.exists())
                    if bad in ("", "10,20", "10,20,0,50", "-10,-10,50,50"):
                        mock_probe.assert_not_called()


if __name__ == "__main__":
    unittest.main()
