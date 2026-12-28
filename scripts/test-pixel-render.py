"""Exercise render.py local fragment URI resolution, font readiness wait, and --ref strict checks."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest import mock

from PIL import Image

if "playwright.sync_api" not in sys.modules:
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        pw_pkg = types.ModuleType("playwright")
        pw_sync = types.ModuleType("playwright.sync_api")
        pw_sync.sync_playwright = None
        pw_pkg.sync_api = pw_sync
        sys.modules.setdefault("playwright", pw_pkg)
        sys.modules["playwright.sync_api"] = pw_sync

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "antislop-pixel" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import render  # noqa: E402


class FakePage:
    def __init__(self, shot_size, probe_by_call=None):
        self.shot_size = shot_size
        self.probe_by_call = list(probe_by_call or [])
        self.probe_calls = 0
        self.goto_calls = []
        self.evaluated = []
        self.viewports = []

    def goto(self, uri, wait_until=None):
        self.goto_calls.append((uri, wait_until))

    def add_style_tag(self, content=None):
        pass

    def evaluate(self, script, arg=None):
        self.evaluated.append((script, arg))
        if script == render.PROBE:
            idx = self.probe_calls
            self.probe_calls += 1
            if idx < len(self.probe_by_call):
                return self.probe_by_call[idx]
            return {"sw": 800, "iw": 800, "dw": 800, "hidden": False, "offender": ""}
        return None

    def wait_for_timeout(self, ms):
        pass

    def screenshot(self, path, full_page=False):
        Image.new("RGB", self.shot_size, (240, 240, 240)).save(path)

    def set_viewport_size(self, size):
        self.viewports.append(size)


def make_fake_playwright(page):
    ctx = mock.MagicMock()
    ctx.new_page.return_value = page
    browser = mock.MagicMock()
    browser.new_context.return_value = ctx
    pw = mock.MagicMock()
    pw.chromium.launch.return_value = browser
    cm = mock.MagicMock()
    cm.__enter__.return_value = pw
    cm.__exit__.return_value = False
    return mock.MagicMock(return_value=cm)


def run_render(args, shot_size=(800, 600), probe_by_call=None):
    page = FakePage(shot_size=shot_size, probe_by_call=probe_by_call)
    fake_pw = make_fake_playwright(page)
    buf = io.StringIO()
    with mock.patch.object(render, "sync_playwright", fake_pw), mock.patch.object(
        sys, "argv", ["render.py", *args]
    ), contextlib.redirect_stdout(buf):
        rc = render.main()
    return rc, buf.getvalue(), page


class RenderTests(unittest.TestCase):
    def test_local_html_preserves_fragment_and_query_without_percent_encoding_hash(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            html = root / "index.html"
            html.write_text("<!doctype html><title>t</title>", encoding="utf-8")
            out = root / "out.png"
            expected_base = html.resolve().as_uri()

            cases = [
                (f"{html}#pricing", f"{expected_base}#pricing"),
                (f"{html}?state=2#modal", f"{expected_base}?state=2#modal"),
                (f"{html}#/route?tab=2", f"{expected_base}#/route?tab=2"),
                (f"{html}?state=2", f"{expected_base}?state=2"),
                ("https://example.com/app?state=2#pricing", "https://example.com/app?state=2#pricing"),
                ("file:///tmp/demo.html#hero", "file:///tmp/demo.html#hero"),
            ]
            for raw_arg, want_uri in cases:
                with self.subTest(raw_arg=raw_arg):
                    rc, _, page = run_render([raw_arg, str(out), "--width", "800", "--height", "600"])
                    self.assertEqual(rc, 0)
                    self.assertEqual(page.goto_calls, [(want_uri, "load")])
                    self.assertNotIn("%23", page.goto_calls[0][0])

    def test_evaluates_fonts_ready_as_arrow_function(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            html = root / "index.html"
            html.write_text("<!doctype html>", encoding="utf-8")
            out = root / "out.png"

            rc, _, page = run_render([str(html), str(out), "--width", "800", "--height", "600"])
            self.assertEqual(rc, 0)
            scripts = [s for s, _ in page.evaluated]
            self.assertIn("() => document.fonts.ready", scripts)
            self.assertNotIn("document.fonts.ready", scripts)

    def test_ref_mismatch_over_2px_fails_strict_and_omits_clean_banner(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            html = root / "index.html"
            html.write_text("<!doctype html>", encoding="utf-8")
            ref = root / "ref.png"
            out = root / "out.png"
            Image.new("RGB", (1000, 750), (255, 255, 255)).save(ref)

            rc_strict, stdout_strict, _ = run_render(
                [str(html), str(out), "--width", "800", "--height", "600", "--ref", str(ref), "--strict"],
                shot_size=(800, 600),
            )
            self.assertEqual(rc_strict, 1)
            self.assertIn("WARNING: rendered (800, 600) vs reference (1000, 750)", stdout_strict)
            self.assertNotIn("zoom check: clean", stdout_strict)
            with Image.open(out) as saved:
                self.assertEqual(saved.size, (1000, 750))

            # Without --strict, exit stays 0 for informational runs, still without a false clean banner.
            rc_info, stdout_info, _ = run_render(
                [str(html), str(out), "--width", "800", "--height", "600", "--ref", str(ref)],
                shot_size=(800, 600),
            )
            self.assertEqual(rc_info, 0)
            self.assertIn("WARNING: rendered (800, 600) vs reference (1000, 750)", stdout_info)
            self.assertNotIn("zoom check: clean", stdout_info)

    def test_ref_mismatch_at_3px_boundary_fails_strict_even_with_no_zoom_check(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            html = root / "index.html"
            html.write_text("<!doctype html>", encoding="utf-8")
            ref = root / "ref.png"
            out = root / "out.png"
            Image.new("RGB", (803, 600), (255, 255, 255)).save(ref)

            rc, stdout, _ = run_render(
                [
                    str(html), str(out), "--width", "800", "--height", "600",
                    "--ref", str(ref), "--no-zoom-check", "--strict",
                ],
                shot_size=(800, 600),
            )
            self.assertEqual(rc, 1)
            self.assertIn("WARNING: rendered (800, 600) vs reference (803, 600)", stdout)

    def test_ref_rounding_within_2px_passes_strict_cleanly(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            html = root / "index.html"
            html.write_text("<!doctype html>", encoding="utf-8")
            ref = root / "ref.png"
            out = root / "out.png"
            Image.new("RGB", (1901, 1080), (255, 255, 255)).save(ref)

            rc, stdout, _ = run_render(
                [str(html), str(out), "--width", "1521", "--height", "864", "--dsf", "1.25", "--ref", str(ref), "--strict"],
                shot_size=(1902, 1078),
            )
            self.assertEqual(rc, 0)
            self.assertNotIn("WARNING", stdout)
            self.assertIn("rendered ", stdout)
            self.assertIn("1901x1080 device px; zoom check: clean", stdout)
            with Image.open(out) as saved:
                self.assertEqual(saved.size, (1901, 1080))

    def test_batch_launch_failure_removes_stale_output_and_reports_failure(self):
        import gate

        with tempfile.TemporaryDirectory() as td:
            batch = Path(td) / "targets.json"
            target = {"html": "page.html", "ref": "ref.png", "width": 80, "height": 60}
            batch.write_text(json.dumps([target]), encoding="utf-8")
            stale = Path(td) / "base-out.png"
            stale.write_bytes(b"old")
            buf = io.StringIO()
            with mock.patch.object(render, "sync_playwright", side_effect=RuntimeError("no browser")), \
                 contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf), self.assertRaises(SystemExit) as result:
                gate.main(["--batch", str(batch), "--work", td])
            self.assertEqual(result.exception.code, 1)
            self.assertFalse(stale.exists())
            self.assertIn("no browser", buf.getvalue())
            self.assertIn("RESULT [base]: FAIL", buf.getvalue())
            self.assertIn("OVERALL GATE: FAIL", buf.getvalue())

    def test_batch_shares_browser_but_not_contexts_or_other_states(self):
        import gate
        import measure

        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            ref = work / "ref.png"
            Image.new("RGB", (80, 60), (240, 240, 240)).save(ref)
            target = {"html": "page.html", "ref": str(ref), "width": 80, "height": 60, "dsf": 1}
            targets = [target, {**target, "scroll_y": 30}, {**target, "html": "page.html#other"}]
            batch = work / "targets.json"
            batch.write_text(json.dumps(targets), encoding="utf-8")
            clean = {"sw": 80, "iw": 80, "dw": 80, "hidden": False}
            page = FakePage((80, 60), [clean, {**clean, "sw": 90}])
            fake = make_fake_playwright(page)
            launch = fake.return_value.__enter__.return_value.chromium.launch
            buf = io.StringIO()
            with mock.patch.object(render, "sync_playwright", fake), \
                 mock.patch.object(measure, "find_text", return_value=(None, "none")), \
                 contextlib.redirect_stdout(buf), self.assertRaises(SystemExit) as result:
                gate.main(["--batch", str(batch), "--work", td])
            self.assertEqual(result.exception.code, 1)
            launch.assert_called_once()
            browser = launch.return_value
            self.assertEqual(browser.new_context.call_count, 3)
            self.assertEqual(browser.new_context.return_value.close.call_count, 3)
            browser.close.assert_called_once()
            self.assertEqual(page.probe_calls, 7)
            self.assertEqual(buf.getvalue().count("WARNING (zoom 110%)"), 2)
            self.assertIn("RESULT [base-2]: FAIL (render=1, diff=0, compare=0)", buf.getvalue())
            self.assertIn("RESULT [base-3]: PASS", buf.getvalue())

    def test_zoom_overflow_still_fails_strict(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            html = root / "index.html"
            html.write_text("<!doctype html>", encoding="utf-8")
            out = root / "out.png"
            probes = [
                {"sw": 800, "iw": 800, "dw": 800, "hidden": False, "offender": ""},
                {"sw": 920, "iw": 727, "dw": 727, "hidden": False, "offender": "div.hero (right=920)"},
                {"sw": 889, "iw": 889, "dw": 889, "hidden": False, "offender": ""},
            ]
            rc, stdout, _ = run_render(
                [str(html), str(out), "--width", "800", "--height", "600", "--strict"],
                probe_by_call=probes,
            )
            self.assertEqual(rc, 1)
            self.assertIn("WARNING (zoom 110%): horizontal overflow", stdout)
            self.assertNotIn("zoom check: clean", stdout)


if __name__ == "__main__":
    unittest.main()
