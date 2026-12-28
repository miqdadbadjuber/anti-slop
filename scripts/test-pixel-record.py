"""Exercise record.py adaptive keyframe capping and preflight scroll coverage."""
import contextlib
import io
import json
import os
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


class RecordInputValidationTests(unittest.TestCase):
    def test_probe_video_rejects_empty_streams_and_invalid_dimensions(self):
        cases = [
            json.dumps({"streams": [], "format": {"duration": "1.0"}}),
            json.dumps({"streams": [{"width": 0, "height": 720, "r_frame_rate": "30/1", "duration": "1.0"}]}),
        ]
        for stdout in cases:
            with self.subTest(stdout=stdout):
                fake_res = mock.Mock(stdout=stdout)
                with mock.patch.object(record.subprocess, "run", return_value=fake_res):
                    with self.assertRaises(ValueError):
                        record.probe_video("audio.mp4")

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            work = td_path / "work"
            err = io.StringIO()
            fake_res = mock.Mock(stdout=json.dumps({"streams": [], "format": {"duration": "1.0"}}))
            with mock.patch.object(sys, "argv", ["record.py", str(td_path / "audio.mp4"), str(work)]), \
                 mock.patch.object(record.subprocess, "run", return_value=fake_res), \
                 contextlib.redirect_stderr(err):
                rc = record.main()
            self.assertEqual(rc, 1)
            self.assertIn("video stream", err.getvalue().lower())
            self.assertFalse(work.exists())

    def test_parse_times_accepts_valid_and_rejects_invalid_values(self):
        self.assertEqual(record.parse_times("0"), [0.0])
        self.assertEqual(record.parse_times("0.05, 1.75", duration=2.0), [0.05, 1.75])
        self.assertEqual(record.parse_times("0.05, 1.75", duration=0.0), [0.05, 1.75])
        self.assertEqual(record.parse_times("0.5,3.0", duration=2.0, max_count=1), [0.5])
        with self.assertRaises(ValueError):
            record.parse_times("0.5,abc", max_count=1)
        for bad in ("", ",", "0.5,,1.0", "0.5,", "abc", "-1", "nan", "inf"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    record.parse_times(bad)
        for bad in ("2.0", "2.5"):
            with self.subTest(eof=bad):
                with self.assertRaises(ValueError):
                    record.parse_times(bad, duration=2.0)

    def test_cli_rejects_invalid_times_dsf_and_max_kf_before_creating_workdir(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            video = td_path / "demo.mp4"
            work = td_path / "work"
            fake_info = {"w": 1280, "h": 720, "fps": 30.0, "duration": 2.0}

            for bad in ("", ",", "abc", "-0.5", "nan", "inf"):
                with self.subTest(times=bad):
                    err = io.StringIO()
                    with mock.patch.object(sys, "argv", ["record.py", str(video), str(work), "--times", bad]), \
                         mock.patch.object(record, "probe_video", return_value=fake_info) as mock_probe, \
                         contextlib.redirect_stderr(err):
                        with self.assertRaises(SystemExit) as ctx:
                            record.main()
                    self.assertEqual(ctx.exception.code, 2)
                    self.assertIn("--times", err.getvalue())
                    self.assertFalse(work.exists())
                    mock_probe.assert_not_called()

            for bad in ("2.0", "0.5,3.0"):
                with self.subTest(eof_times=bad):
                    err = io.StringIO()
                    with mock.patch.object(sys, "argv", ["record.py", str(video), str(work), "--times", bad]), \
                         mock.patch.object(record, "probe_video", return_value=fake_info), \
                         contextlib.redirect_stderr(err):
                        with self.assertRaises(SystemExit) as ctx:
                            record.main()
                    self.assertEqual(ctx.exception.code, 2)
                    self.assertIn("--times", err.getvalue())
                    self.assertFalse(work.exists())

            for bad in ("0", "-1.25", "nan", "inf", "-inf"):
                with self.subTest(dsf=bad):
                    err = io.StringIO()
                    with mock.patch.object(sys, "argv", ["record.py", str(video), str(work), "--dsf", bad]), \
                         mock.patch.object(record, "probe_video", return_value=fake_info) as mock_probe, \
                         contextlib.redirect_stderr(err):
                        with self.assertRaises(SystemExit) as ctx:
                            record.main()
                    self.assertEqual(ctx.exception.code, 2)
                    self.assertIn("--dsf", err.getvalue())
                    self.assertFalse(work.exists())
                    mock_probe.assert_not_called()

            err = io.StringIO()
            with mock.patch.object(sys, "argv", ["record.py", str(video), str(work), "--max-kf", "-1"]), \
                 mock.patch.object(record, "probe_video", return_value=fake_info) as mock_probe, \
                 contextlib.redirect_stderr(err):
                with self.assertRaises(SystemExit) as ctx:
                    record.main()
            self.assertEqual(ctx.exception.code, 2)
            self.assertIn("--max-kf", err.getvalue())
            self.assertFalse(work.exists())
            mock_probe.assert_not_called()

    def test_missing_ffmpeg_frame_removes_stale_kf_and_returns_1(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            video = td_path / "demo.mp4"
            work = td_path / "work"
            work.mkdir()
            stale_kf = work / "kf1.png"
            Image.fromarray(np.full((720, 1280, 3), 200, dtype=np.uint8)).save(stale_kf)
            fake_info = {"w": 1280, "h": 720, "fps": 30.0, "duration": 1.0}
            fake_meta = {"lost_segments": [], "max_diff_pct": 1.0, "max_scroll_css": 0.0, "sticky_header_css": 0.0, "timeline_scroll_css": [0.0]}

            err = io.StringIO()
            with mock.patch.object(sys, "argv", ["record.py", str(video), str(work), "--crop", "0,0,1280,720", "--times", "0.99", "--dsf", "1.0"]), \
                 mock.patch.object(record, "probe_video", return_value=fake_info), \
                 mock.patch.object(record, "analyze_timeline", return_value=([0.05], [0.0], ["base"], [], fake_meta)), \
                 mock.patch.object(record.subprocess, "run", return_value=mock.Mock(returncode=0)), \
                 contextlib.redirect_stderr(err):
                rc = record.main()
            self.assertEqual(rc, 1)
            self.assertIn("no frame", err.getvalue().lower())
            self.assertFalse(stale_kf.exists())
            self.assertFalse((work / "ref.png").exists())
            self.assertFalse((work / "targets.json").exists())

    def test_short_video_uses_zero_timestamp_for_initial_frame_and_probe(self):
        page = make_page(400)
        frames = [page[:300].copy()]

        def fake_ffmpeg(cmd, **kwargs):
            td = Path(cmd[-1]).parent
            for idx, arr in enumerate(frames, start=1):
                Image.fromarray(arr).save(td / f"f_{idx:04d}.png")

        with mock.patch.object(record.subprocess, "run", side_effect=fake_ffmpeg):
            t, _, _, _, _ = record.analyze_timeline("short.mp4", 0.033, 0, (0, 0, 1280, 800), 1.0)
        self.assertEqual(t[0], 0.0)

        with mock.patch.object(record.subprocess, "run", return_value=mock.Mock(returncode=0)):
            t_empty, s_empty, k_empty, _, _ = record.analyze_timeline("short.mp4", 0.033, 0, (0, 0, 1280, 800), 1.0)
        self.assertEqual(t_empty, [0.0])
        self.assertEqual(s_empty, [0.0])
        self.assertEqual(k_empty, ["base"])

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            video = td_path / "short.mp4"
            work = td_path / "work"
            fake_info = {"w": 1280, "h": 720, "fps": 30.0, "duration": 0.033}
            seen_ss = []

            def fake_run(cmd, **kwargs):
                if "-ss" in cmd:
                    ss_val = cmd[cmd.index("-ss") + 1]
                    seen_ss.append(ss_val)
                    Image.fromarray(np.full((720, 1280, 3), 240, dtype=np.uint8)).save(cmd[-1])
                return mock.Mock(returncode=0)

            with mock.patch.object(sys, "argv", ["record.py", str(video), str(work), "--dsf", "1.0"]), \
                 mock.patch.object(record, "probe_video", return_value=fake_info), \
                 mock.patch.object(record, "analyze_timeline", return_value=([0.0], [0.0], ["base"], [], {"lost_segments": [], "max_diff_pct": 0.0, "max_scroll_css": 0.0, "sticky_header_css": 0.0, "timeline_scroll_css": [0.0]})), \
                 mock.patch.object(record.subprocess, "run", side_effect=fake_run), \
                 contextlib.redirect_stdout(io.StringIO()):
                rc = record.main()
            self.assertEqual(rc, 3)
            self.assertEqual(seen_ss[0], "0.0")

    def test_auto_first_keyframe_falls_back_to_zero_when_0_05_misses(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            video = td_path / "two_frame.mp4"
            work = td_path / "work"
            fake_info = {"w": 1280, "h": 720, "fps": 30.0, "duration": 0.067}
            fake_meta = {"lost_segments": [], "max_diff_pct": 0.0, "max_scroll_css": 0.0, "sticky_header_css": 0.0, "timeline_scroll_css": [0.0]}

            def fake_run(cmd, **kwargs):
                if "-ss" in cmd:
                    ss_val = cmd[cmd.index("-ss") + 1]
                    if ss_val == "0.0":
                        Image.fromarray(np.full((720, 1280, 3), 240, dtype=np.uint8)).save(cmd[-1])
                return mock.Mock(returncode=0)

            with mock.patch.object(sys, "argv", ["record.py", str(video), str(work), "--dsf", "1.0"]), \
                 mock.patch.object(record, "probe_video", return_value=fake_info), \
                 mock.patch.object(record, "analyze_timeline", return_value=([0.05], [0.0], ["base"], [], fake_meta)), \
                 mock.patch.object(record.subprocess, "run", side_effect=fake_run), \
                 contextlib.redirect_stdout(io.StringIO()):
                rc = record.main()
            self.assertEqual(rc, 3)
            self.assertTrue((work / "ref.png").exists())
            meta = json.loads((work / "recording.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["keyframes"][0]["time_s"], 0.0)

    def test_extract_frame_refuses_to_overwrite_input_file(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "work"
            work.mkdir()
            probe_in = work / "_probe0.png"
            sentinel = b"apng-source-sentinel"
            probe_in.write_bytes(sentinel)

            with self.assertRaises(ValueError):
                record._extract_frame(probe_in, 0.0, probe_in)
            self.assertEqual(probe_in.read_bytes(), sentinel)

            alias = work / "_probe0_alias.png"
            os.link(probe_in, alias)
            with self.assertRaises(ValueError):
                record._extract_frame(alias, 0.0, probe_in)
            self.assertEqual(probe_in.read_bytes(), sentinel)
            self.assertEqual(alias.read_bytes(), sentinel)

            for uri in (f"file:{probe_in}", probe_in.resolve().as_uri()):
                with self.subTest(uri=uri):
                    with self.assertRaises(ValueError):
                        record._extract_frame(uri, 0.0, probe_in)
                    self.assertEqual(probe_in.read_bytes(), sentinel)

            err = io.StringIO()
            fake_info = {"w": 1280, "h": 720, "fps": 30.0, "duration": 1.0}
            with mock.patch.object(sys, "argv", ["record.py", str(probe_in), str(work), "--dsf", "1.0"]), \
                 mock.patch.object(record, "probe_video", return_value=fake_info), \
                 contextlib.redirect_stderr(err):
                rc = record.main()
            self.assertEqual(rc, 1)
            self.assertIn("overwrite input", err.getvalue().lower())
            self.assertEqual(probe_in.read_bytes(), sentinel)

    def test_probe_video_computes_seek_duration_for_delayed_video_stream(self):
        stdout = json.dumps({
            "streams": [{
                "width": 1280, "height": 720, "r_frame_rate": "30/1",
                "start_time": "1.0", "duration": "2.0",
            }],
            "format": {"start_time": "0.0", "duration": "3.0"},
        })
        fake_res = mock.Mock(stdout=stdout)
        with mock.patch.object(record.subprocess, "run", return_value=fake_res):
            info = record.probe_video("delayed.mp4")
        self.assertEqual(info["duration"], 2.0)
        self.assertEqual(info["seek_duration"], 3.0)
        self.assertEqual(record.parse_times("2.5", info["seek_duration"]), [2.5])
        with self.assertRaises(ValueError):
            record.parse_times("3.0", info["seek_duration"])

        rounded_stdout = json.dumps({
            "streams": [{
                "width": 1280, "height": 720, "r_frame_rate": "30/1",
                "start_time": "0.1", "duration": "0.2",
            }],
            "format": {"start_time": "0.0", "duration": "0.3"},
        })
        with mock.patch.object(record.subprocess, "run", return_value=mock.Mock(stdout=rounded_stdout)):
            rounded = record.probe_video("rounded.mp4")
        self.assertEqual(rounded["seek_duration"], 0.3)
        with self.assertRaises(ValueError):
            record.parse_times("0.3", rounded["seek_duration"])


if __name__ == "__main__":
    unittest.main()
