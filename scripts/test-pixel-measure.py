"""Exercise measure.py offline extra-text detection, crop handling, canvas checks, and block color gates."""
import asyncio
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest import mock

import numpy as np
from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "antislop-pixel" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import measure  # noqa: E402


def make_line(text, x, y, w=120, h=18, fg="#111827", bg="#ffffff"):
    return {"text": text, "x": x, "y": y, "w": w, "h": h, "fg": fg, "bg": bg}


def save_canvas(path, width, height, bg, rects=()):
    arr = np.full((height, width, 3), bg, dtype=np.uint8)
    for x, y, w, h, color in rects:
        arr[y:y + h, x:x + w] = color
    Image.fromarray(arr).save(path)


def run_cli(argv, text_by_size=None, default_text=([], "tesseract")):
    buf = io.StringIO()

    def fake_find_text(im):
        if text_by_size and im.size in text_by_size:
            return text_by_size[im.size]
        return default_text

    with mock.patch.object(sys, "argv", ["measure.py", *argv]), \
         mock.patch.object(measure, "find_text", side_effect=fake_find_text), \
         contextlib.redirect_stdout(buf):
        rc = measure.main()
    return rc, buf.getvalue()


class MeasurementReuseTests(unittest.TestCase):
    def test_mode_color_matches_sorted_rgb_including_ties(self):
        rng = np.random.default_rng(11)
        for sub in (np.array([[[255, 255, 255], [0, 0, 0]]], dtype=np.int16),
                    rng.integers(0, 256, (100, 200, 3), dtype=np.int16)[:, ::2]):
            colors, counts = np.unique((sub // 8).reshape(-1, 3), axis=0, return_counts=True)
            np.testing.assert_array_equal(measure._background(sub), colors[counts.argmax()] * 8 + 4)

    def test_ocr_overlaps_but_normal_text_wins(self):
        barrier = threading.Barrier(2, timeout=5)
        image = Image.new("RGB", (40, 20), "white")
        image.paste("black", (10, 5, 14, 14))

        def read(im):
            barrier.wait()
            return [("normal" if im is image else "inverted", (10, 5, 4, 9))]

        with mock.patch.object(measure, "_ocr_backend", return_value="tesseract"), \
             mock.patch.object(measure, "_ocr_tesseract", side_effect=read):
            lines, backend = measure.find_text(image)
        self.assertEqual(backend, "tesseract")
        self.assertEqual([line["text"] for line in lines], ["normal"])

    def test_windows_ocr_still_runs_inside_browser_event_loop(self):
        async def in_loop():
            with mock.patch.object(sys, "platform", "win32"), \
                 mock.patch.object(measure, "_ocr_winrt_async", return_value=[]):
                self.assertEqual(measure._ocr_winrt(Image.new("RGB", (2, 2))), [])

        asyncio.run(in_loop())

    def test_spec_limit_does_not_truncate_gate_cache(self):
        with tempfile.TemporaryDirectory() as td, \
             mock.patch.object(measure, "_ocr_backend", return_value="none"), \
             mock.patch.object(measure, "find_blocks", wraps=measure.find_blocks) as blocks:
            path = Path(td) / "ref.png"
            image = Image.new("RGB", (600, 600), "white")
            for x in range(0, 600, 60):
                for y in range(0, 600, 60):
                    image.paste("black", (x, y, x + 40, y + 40))
            image.save(path)
            spec, _, _ = measure.reference_measurements(path, image, td, max_blocks=60)
            gate, lines, backend = measure.reference_measurements(path, image, td)
            self.assertEqual(len(spec), 60)
            self.assertGreater(len(gate), 60)
            self.assertEqual((lines, backend), (None, "none"))
            blocks.assert_called_once()

    def test_spec_warms_compare_and_only_reference_is_reused(self):
        import spec

        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()), \
             mock.patch.object(measure, "_ocr_backend", return_value="tesseract"), \
             mock.patch.object(measure, "find_text", return_value=([], "tesseract")) as ocr:
            work = Path(td)
            ref, out = work / "ref.png", work / "out.png"
            Image.new("RGB", (80, 60), "white").save(ref)
            Image.new("RGB", (80, 60), "white").save(out)
            args = [str(ref), "--compare", str(out), "--strict"]
            spec.extract_from_images(work)
            self.assertEqual(measure.main(args), 0)
            Image.new("RGB", (80, 60), "black").save(out)
            self.assertEqual(measure.main(args), 1)
            self.assertEqual(ocr.call_count, 3)
            Image.new("RGB", (80, 60), "black").save(ref)
            self.assertEqual(measure.main(args), 0)
            self.assertEqual(ocr.call_count, 5)
            self.assertEqual(measure.main(args + ["--min-area", "20"]), 0)
            self.assertEqual(measure.main(args + ["--crop", "1,1,70,50"]), 0)
            self.assertEqual(ocr.call_count, 9)
            for entry in (work / ".measure-cache").glob("*.json"):
                entry.write_text("{", encoding="utf-8")
            self.assertEqual(measure.main(args), 0)
            self.assertEqual(ocr.call_count, 11)
            with mock.patch.object(measure, "_ocr_backend", return_value="none"):
                self.assertEqual(measure.main(args), 0)
            self.assertEqual(ocr.call_count, 13)


class MeasureOfflineExtraTextTests(unittest.TestCase):
    def test_offline_flags_unprompted_extra_text_lines(self):
        ref_text = [
            make_line("Features", 40, 24, w=72),
            make_line("Pricing", 140, 24, w=64),
            make_line("Start Free Trial", 80, 180, w=148),
        ]
        out_text = [
            *ref_text,
            make_line("Limited Time Offer", 80, 236, w=164),
        ]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            bo, to = measure.compare([], [], ref_text, out_text, "tesseract", [], 10, offline=True)
        self.assertEqual(bo, 0)
        self.assertEqual(to, 1)

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            ref_png = td_path / "ref.png"
            out_png = td_path / "out.png"
            save_canvas(ref_png, 400, 300, (255, 255, 255))
            save_canvas(out_png, 400, 300, (255, 255, 255))
            calls = iter([(ref_text, "tesseract"), (out_text, "tesseract")])
            with mock.patch.object(sys, "argv", ["measure.py", str(ref_png), "--compare", str(out_png), "--strict", "--offline"]), \
                 mock.patch.object(measure, "find_text", side_effect=lambda _im: next(calls)), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(measure.main(), 1)

    def test_offline_ignores_token_split_and_short_noise_extras(self):
        # Fallback-font spacing can split a trailing token off an aligned line while the prefix still matches >= 0.85.
        ref_text = [make_line("Continue with Google Account Login", 80, 60, w=260)]
        out_text = [
            make_line("Continue with Google Account", 80, 60, w=252),
            make_line("Login", 336, 62, w=44),
            make_line("v1", 12, 260, w=16),
        ]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            _, struct_to = measure.compare([], [], ref_text, out_text, "tesseract", [], 10, offline=True)
            _, strict_to = measure.compare([], [], ref_text, out_text, "tesseract", [], 10, offline=False)
        self.assertEqual(struct_to, 0)
        self.assertGreaterEqual(strict_to, 2)

    def test_offline_flags_extra_text_when_reference_has_zero_lines(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            ref_png = td_path / "ref.png"
            out_png = td_path / "out.png"
            save_canvas(ref_png, 320, 200, (248, 250, 252))
            save_canvas(out_png, 320, 200, (248, 250, 252))
            calls = iter([([], "tesseract"), ([make_line("Hallucinated Badge", 60, 50, w=150)], "tesseract")])
            with mock.patch.object(sys, "argv", ["measure.py", str(ref_png), "--compare", str(out_png), "--strict", "--offline"]), \
                 mock.patch.object(measure, "find_text", side_effect=lambda _im: next(calls)), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(measure.main(), 1)

    def test_offline_masks_exclude_logo_placeholder_but_keep_unmasked_extra(self):
        masks = [{"name": "logo", "x": 20, "y": 16, "w": 100, "h": 36}]
        ref_text = [make_line("Pricing", 200, 24, w=64)]
        out_masked_only = [
            make_line("LOGO", 40, 22, w=48),
            make_line("Pricing", 200, 24, w=64),
        ]
        with contextlib.redirect_stdout(io.StringIO()):
            _, to_masked = measure.compare([], [], ref_text, out_masked_only, "tesseract", masks, 10, offline=True)
            _, to_extra = measure.compare(
                [], [], ref_text, [*out_masked_only, make_line("Extra CTA", 320, 24, w=88)],
                "tesseract", masks, 10, offline=True,
            )
        self.assertEqual(to_masked, 0)
        self.assertEqual(to_extra, 1)

    def test_offline_ignores_merged_aligned_ref_lines_and_unrecognized_ref_ink(self):
        # Fallback fonts can merge two aligned reference labels into one OCR span in out.png.
        ref_split = [
            make_line("Learn more", 80, 40, w=84),
            make_line("Get started", 180, 41, w=92),
        ]
        out_merged = [make_line("Learn more Get started", 80, 40, w=192)]
        with contextlib.redirect_stdout(io.StringIO()):
            _, merged_to = measure.compare([], [], ref_split, out_merged, "tesseract", [], 10, offline=True)
        self.assertEqual(merged_to, 0)

        # Compressed video frames with muted glyph ink missed by ref OCR do not hard-fail offline, while empty-background text still fails.
        ref_arr = np.full((220, 360, 3), (248, 250, 252), dtype=np.int16)
        ref_arr[54:66, 64:180] = (176, 184, 196)
        out_arr = ref_arr.copy()
        missed_ref_label = [make_line("Muted Caption", 60, 50, w=128, h=18)]
        added_over_empty = [make_line("Hallucinated CTA", 60, 140, w=148, h=18)]
        with contextlib.redirect_stdout(io.StringIO()):
            _, missed_to = measure.compare([], [], [], missed_ref_label, "tesseract", [], 10, ref_arr=ref_arr, out_arr=out_arr, offline=True)
            _, added_to = measure.compare([], [], [], added_over_empty, "tesseract", [], 10, ref_arr=ref_arr, out_arr=out_arr, offline=True)
        self.assertEqual(missed_to, 0)
        self.assertEqual(added_to, 1)


class MeasureCropAndCanvasTests(unittest.TestCase):
    def test_compare_crops_render_when_same_uncropped_size_as_reference(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            ref_png = td_path / "ref.png"
            out_png = td_path / "out.png"
            # Top 80px differs (browser chrome), while cropped region (0, 80, 500, 320) matches 1:1.
            save_canvas(ref_png, 500, 400, (241, 245, 249), [
                (0, 0, 500, 80, (30, 41, 59)),
                (50, 120, 400, 200, (255, 255, 255)),
            ])
            save_canvas(out_png, 500, 400, (241, 245, 249), [
                (0, 0, 500, 80, (180, 40, 40)),
                (50, 120, 400, 200, (255, 255, 255)),
            ])
            rc, out = run_cli([str(ref_png), "--compare", str(out_png), "--crop", "0,80,500,320", "--strict"])
            self.assertEqual(rc, 0, msg=out)
            self.assertNotIn("Fix the canvas first", out)

    def test_compare_keeps_render_uncropped_when_already_at_cropped_viewport(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            ref_png = td_path / "ref.png"
            out_png = td_path / "out.png"
            save_canvas(ref_png, 500, 400, (241, 245, 249), [
                (0, 0, 500, 80, (30, 41, 59)),
                (50, 120, 400, 200, (255, 255, 255)),
            ])
            # Render is already sized to the cropped 500x320 viewport, so card sits at y = 120 - 80 = 40.
            save_canvas(out_png, 500, 320, (241, 245, 249), [
                (50, 40, 400, 200, (255, 255, 255)),
            ])
            rc, out = run_cli([str(ref_png), "--compare", str(out_png), "--crop", "0,80,500,320", "--strict"])
            self.assertEqual(rc, 0, msg=out)
            self.assertNotIn("Fix the canvas first", out)

    def test_strict_fails_canvas_mismatch_even_when_reference_blocks_match(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            ref_png = td_path / "ref.png"
            out_tall = td_path / "out_tall.png"
            out_1px = td_path / "out_1px.png"
            # Two stacked sections fill ref completely; out_tall appends an extra 180px section below them.
            save_canvas(ref_png, 500, 300, (15, 23, 42), [
                (0, 150, 500, 150, (248, 250, 252)),
            ])
            save_canvas(out_tall, 500, 480, (15, 23, 42), [
                (0, 150, 500, 150, (248, 250, 252)),
                (0, 300, 500, 180, (226, 232, 240)),
            ])
            save_canvas(out_1px, 500, 301, (15, 23, 42), [
                (0, 150, 500, 151, (248, 250, 252)),
            ])

            rc_strict, out_s = run_cli([str(ref_png), "--compare", str(out_tall), "--strict"])
            self.assertEqual(rc_strict, 1, msg=out_s)
            self.assertIn("Fix the canvas first", out_s)

            rc_offline, out_o = run_cli([str(ref_png), "--compare", str(out_tall), "--strict", "--offline"])
            self.assertEqual(rc_offline, 1, msg=out_o)

            rc_non_strict, _ = run_cli([str(ref_png), "--compare", str(out_tall)])
            self.assertEqual(rc_non_strict, 0)

            # Sub-pixel DSF rounding of 1px stays within tolerance when blocks match within 1px.
            rc_1px, out_1 = run_cli([str(ref_png), "--compare", str(out_1px), "--strict"])
            self.assertEqual(rc_1px, 0, msg=out_1)


class MeasureBlockColorTests(unittest.TestCase):
    def test_large_block_color_mismatch_fails_strict_and_offline(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            ref_png = td_path / "ref.png"
            out_red = td_path / "out_red.png"
            save_canvas(ref_png, 500, 360, (241, 245, 249), [
                (60, 60, 380, 240, (255, 255, 255)),
            ])
            save_canvas(out_red, 500, 360, (241, 245, 249), [
                (60, 60, 380, 240, (255, 0, 0)),
            ])

            rc_strict, out_s = run_cli([str(ref_png), "--compare", str(out_red), "--strict"])
            self.assertEqual(rc_strict, 1, msg=out_s)
            self.assertIn("block_outliers=1 ", out_s)
            self.assertIn("structural_block=1 ", out_s)

            rc_offline, out_o = run_cli([str(ref_png), "--compare", str(out_red), "--strict", "--offline"])
            self.assertEqual(rc_offline, 1, msg=out_o)

            # Shifting and recoloring the same card counts once rather than double-counting that block.
            out_shift_red = td_path / "out_shift_red.png"
            save_canvas(out_shift_red, 500, 360, (241, 245, 249), [
                (70, 68, 380, 240, (255, 0, 0)),
            ])
            rc_both, out_b = run_cli([str(ref_png), "--compare", str(out_shift_red), "--strict"])
            self.assertEqual(rc_both, 1, msg=out_b)
            self.assertIn("block_outliers=1 ", out_b)
            self.assertIn("structural_block=1 ", out_b)

    def test_moderate_color_shift_fails_link_strict_but_passes_offline_structural(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            ref_png = td_path / "ref.png"
            out_tint = td_path / "out_tint.png"
            # L1 RGB delta on card is |255-220| + |255-228| + |255-255| = 62 (> 45 link tol, <= 75 offline tol).
            save_canvas(ref_png, 500, 360, (241, 245, 249), [
                (60, 60, 380, 240, (255, 255, 255)),
            ])
            save_canvas(out_tint, 500, 360, (241, 245, 249), [
                (60, 60, 380, 240, (220, 228, 255)),
            ])

            rc_link, out_l = run_cli([str(ref_png), "--compare", str(out_tint), "--strict"])
            self.assertEqual(rc_link, 1, msg=out_l)

            rc_offline, out_o = run_cli([str(ref_png), "--compare", str(out_tint), "--strict", "--offline"])
            self.assertEqual(rc_offline, 0, msg=out_o)

    def test_glyph_antialiasing_and_minor_compression_shift_stay_zero(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            ref_png = td_path / "ref.png"
            out_png = td_path / "out.png"
            ref_arr = np.full((360, 500, 3), (241, 245, 249), dtype=np.uint8)
            out_arr = np.full((360, 500, 3), (241, 245, 249), dtype=np.uint8)
            ref_arr[60:300, 60:440] = (255, 255, 255)
            out_arr[60:300, 60:440] = (252, 253, 255)
            # Draw dense synthetic glyph bars and soft AA fringes inside the card at different x strides.
            for row in range(90, 260, 28):
                for col in range(90, 400, 14):
                    ref_arr[row:row + 12, col:col + 7] = (17, 24, 39)
                    ref_arr[row - 1:row, col:col + 7] = (250, 250, 252)
                for col in range(90, 390, 16):
                    out_arr[row:row + 12, col:col + 8] = (17, 24, 39)
                    out_arr[row - 1:row, col:col + 8] = (247, 248, 251)
            Image.fromarray(ref_arr).save(ref_png)
            Image.fromarray(out_arr).save(out_png)

            rc_strict, out_s = run_cli([str(ref_png), "--compare", str(out_png), "--strict"])
            self.assertEqual(rc_strict, 0, msg=out_s)


class MeasureCropValidationTests(unittest.TestCase):
    def test_parse_crop_accepts_valid_and_rejects_invalid_values(self):
        self.assertEqual(measure.parse_crop("0,0,500,360", (500, 360)), (0, 0, 500, 360))
        self.assertEqual(measure.parse_crop("10, 20, 100, 50", (500, 360)), (10, 20, 100, 50))
        for bad in ("", "10,20", "10,20,a,50", "-10,-10,50,50", "10,20,0,50", "10,20,50,-5"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    measure.parse_crop(bad, (500, 360))
        with self.assertRaises(ValueError):
            measure.parse_crop("5000,5000,100,100", (500, 360))

    def test_cli_rejects_invalid_and_oob_crop_before_saving(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            ref_png = td_path / "ref.png"
            out_crop = td_path / "cropped.png"
            save_canvas(ref_png, 500, 360, (255, 255, 255))
            for bad in ("", "10,20", "10,20,0,50", "-10,-10,50,50", "5000,5000,100,100"):
                with self.subTest(bad=bad):
                    err = io.StringIO()
                    with mock.patch.object(sys, "argv", ["measure.py", str(ref_png), "--crop", bad, "--save-crop", str(out_crop)]), \
                         contextlib.redirect_stderr(err):
                        with self.assertRaises(SystemExit) as ctx:
                            measure.main()
                    self.assertEqual(ctx.exception.code, 2)
                    self.assertIn("--crop", err.getvalue())
                    self.assertFalse(out_crop.exists())


if __name__ == "__main__":
    unittest.main()
