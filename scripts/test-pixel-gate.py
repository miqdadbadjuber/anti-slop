"""Exercise gate.py render failure handling and batch target validation."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "antislop-pixel" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import gate  # noqa: E402


def write_stub_scripts(scripts_dir, render_mode="ok"):
    log_code = (
        "import json, pathlib, sys\n"
        "log = pathlib.Path(__file__).parent / 'calls.jsonl'\n"
        "with log.open('a', encoding='utf-8') as fh:\n"
        "    fh.write(json.dumps([pathlib.Path(__file__).name] + sys.argv[1:]) + '\\n')\n"
    )
    if render_mode == "crash":
        render_body = "sys.stderr.write('render failed: browser launch error\\n')\nsys.exit(1)\n"
    elif render_mode == "crash2":
        render_body = "sys.stderr.write('render failed: invalid url\\n')\nsys.exit(2)\n"
    elif render_mode == "empty_exit0":
        render_body = (
            "out = pathlib.Path(sys.argv[2])\n"
            "out.write_bytes(b'')\n"
            "sys.exit(0)\n"
        )
    elif render_mode == "zoom_warn":
        render_body = (
            "out = pathlib.Path(sys.argv[2])\n"
            "out.write_bytes(b'FRESH:' + sys.argv[1].encode('utf-8'))\n"
            "print('WARNING (zoom 110%): horizontal overflow')\n"
            "sys.exit(1)\n"
        )
    else:
        render_body = (
            "out = pathlib.Path(sys.argv[2])\n"
            "out.write_bytes(b'FRESH:' + sys.argv[1].encode('utf-8'))\n"
            "print('rendered ok; zoom check: clean')\n"
        )

    diff_body = textwrap.dedent("""\
        out = pathlib.Path(sys.argv[2])
        data = out.read_bytes()
        if '--png' in sys.argv:
            png = pathlib.Path(sys.argv[sys.argv.index('--png') + 1])
            png.write_bytes(b'DIFF:' + data)
        print('PASS')
    """)
    measure_body = textwrap.dedent("""\
        idx = sys.argv.index('--compare')
        out = pathlib.Path(sys.argv[idx + 1])
        out.read_bytes()
        print('COMPARE_SUMMARY: block_outliers=0 text_outliers=0')
    """)

    (scripts_dir / "render.py").write_text(log_code + render_body, encoding="utf-8")
    (scripts_dir / "diff.py").write_text(log_code + diff_body, encoding="utf-8")
    (scripts_dir / "measure.py").write_text(log_code + measure_body, encoding="utf-8")


def read_calls(scripts_dir):
    log = scripts_dir / "calls.jsonl"
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]


class PixelGateTests(unittest.TestCase):
    def make_target(self, tmp, html="index.html", name=None):
        ref = tmp / "ref.png"
        ref.write_bytes(b"REF")
        target = {"html": html, "ref": str(ref), "width": 1280, "height": 720, "dsf": 1.0}
        if name is not None:
            target["name"] = name
        return target

    def test_render_crash_removes_stale_outputs_and_skips_diff_and_measure(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            stubs = tmp / "stubs"
            stubs.mkdir()
            write_stub_scripts(stubs, render_mode="crash")

            work = tmp / "work"
            work.mkdir()
            stale_out = work / "base-out.png"
            stale_diff = work / "base-diff.png"
            stale_out.write_bytes(b"STALE_OUT")
            stale_diff.write_bytes(b"STALE_DIFF")

            out_buf, err_buf = io.StringIO(), io.StringIO()
            with mock.patch.object(gate, "SCRIPTS", stubs), contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                ok = gate.check_target(self.make_target(tmp, name="base"), work, False, False, None, None)

            self.assertFalse(ok)
            self.assertFalse(stale_out.exists())
            self.assertFalse(stale_diff.exists())
            calls = read_calls(stubs)
            self.assertEqual([c[0] for c in calls], ["render.py"])
            self.assertIn("RESULT [base]: FAIL (render=1, diff=1, compare=1)", out_buf.getvalue())
            self.assertNotIn("Traceback", err_buf.getvalue())

    def test_render_crash_without_prior_output_emits_no_tracebacks(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            stubs = tmp / "stubs"
            stubs.mkdir()
            write_stub_scripts(stubs, render_mode="crash2")
            work = tmp / "work"
            work.mkdir()

            out_buf, err_buf = io.StringIO(), io.StringIO()
            with mock.patch.object(gate, "SCRIPTS", stubs), contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                ok = gate.check_target(self.make_target(tmp, name="hero"), work, False, False, None, None)

            self.assertFalse(ok)
            calls = read_calls(stubs)
            self.assertEqual([c[0] for c in calls], ["render.py"])
            self.assertNotIn("FileNotFoundError", err_buf.getvalue())
            self.assertNotIn("Traceback", err_buf.getvalue())
            self.assertIn("RESULT [hero]: FAIL (render=2, diff=1, compare=1)", out_buf.getvalue())

    def test_strict_zoom_warning_still_runs_diagnostics_on_fresh_render(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            stubs = tmp / "stubs"
            stubs.mkdir()
            write_stub_scripts(stubs, render_mode="zoom_warn")
            work = tmp / "work"
            work.mkdir()
            (work / "base-out.png").write_bytes(b"STALE_OUT")

            out_buf, err_buf = io.StringIO(), io.StringIO()
            with mock.patch.object(gate, "SCRIPTS", stubs), contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                ok = gate.check_target(self.make_target(tmp, html="fresh.html", name="base"), work, False, False, None, None)

            self.assertFalse(ok)
            calls = read_calls(stubs)
            self.assertEqual([c[0] for c in calls], ["render.py", "diff.py", "diff.py", "measure.py"])
            self.assertEqual((work / "base-out.png").read_bytes(), b"FRESH:fresh.html")
            self.assertEqual((work / "base-diff.png").read_bytes(), b"DIFF:FRESH:fresh.html")
            self.assertIn("RESULT [base]: FAIL (render=1, diff=0, compare=0)", out_buf.getvalue())

    def test_zero_byte_render_with_zero_exit_still_fails_cleanly(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            stubs = tmp / "stubs"
            stubs.mkdir()
            write_stub_scripts(stubs, render_mode="empty_exit0")
            work = tmp / "work"
            work.mkdir()

            out_buf, err_buf = io.StringIO(), io.StringIO()
            with mock.patch.object(gate, "SCRIPTS", stubs), contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                ok = gate.check_target(self.make_target(tmp, name="base"), work, False, False, None, None)

            self.assertFalse(ok)
            self.assertFalse((work / "base-out.png").exists())
            self.assertEqual([c[0] for c in read_calls(stubs)], ["render.py"])
            self.assertIn("RESULT [base]: FAIL (render=1, diff=1, compare=1)", out_buf.getvalue())

    def test_empty_and_invalid_batch_payloads_fail_nonzero(self):
        bad_payloads = [
            "[]",
            "{}",
            "null",
            "{not valid json",
            '["not-an-object"]',
            '[{"name": "missing-fields"}]',
            '[{"html": "a.html", "ref": "r.png", "width": 0, "height": 720}]',
            '[{"html": "a.html", "ref": "r.png", "width": 1280, "height": 720, "name": true}]',
        ]
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            for idx, raw in enumerate(bad_payloads):
                batch = tmp / f"bad_{idx}.json"
                batch.write_text(raw, encoding="utf-8")
                res = subprocess.run(
                    [sys.executable, str(SCRIPTS / "gate.py"), "--batch", str(batch), "--work", str(tmp / "work")],
                    capture_output=True, text=True, encoding="utf-8",
                )
                self.assertNotEqual(res.returncode, 0, msg=f"payload {raw} unexpectedly exited 0")
                self.assertNotIn("OVERALL GATE: PASS", res.stdout + res.stderr)
            empty_arg = subprocess.run(
                [sys.executable, str(SCRIPTS / "gate.py"), "--batch", "", "--work", str(tmp / "work")],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertNotEqual(empty_arg.returncode, 0)
            self.assertNotIn("OVERALL GATE: PASS", empty_arg.stdout + empty_arg.stderr)

    def test_batch_disambiguates_unnamed_and_duplicate_targets(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            stubs = tmp / "stubs"
            stubs.mkdir()
            write_stub_scripts(stubs, render_mode="ok")
            work = tmp / "work"
            batch = tmp / "targets.json"
            targets = [
                self.make_target(tmp, html="one.html"),
                self.make_target(tmp, html="two.html", name="base-2"),
                self.make_target(tmp, html="three.html"),
                self.make_target(tmp, html="four.html", name="BASE"),
            ]
            batch.write_text(json.dumps(targets), encoding="utf-8")

            out_buf, err_buf = io.StringIO(), io.StringIO()
            argv = ["gate.py", "--batch", str(batch), "--work", str(work)]
            with mock.patch.object(gate, "SCRIPTS", stubs), mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                with self.assertRaises(SystemExit) as ctx:
                    gate.main()

            self.assertEqual(ctx.exception.code, 0)
            outs = sorted(work.glob("*-out.png"))
            diffs = sorted(work.glob("*-diff.png"))
            self.assertEqual(len(outs), 4)
            self.assertEqual(len(diffs), 4)
            payloads = {p.read_bytes() for p in outs}
            self.assertEqual(payloads, {b"FRESH:one.html", b"FRESH:two.html", b"FRESH:three.html", b"FRESH:four.html"})

    def test_batch_sanitizes_path_separators_and_traversal_names(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            stubs = tmp / "stubs"
            stubs.mkdir()
            write_stub_scripts(stubs, render_mode="ok")
            work = tmp / "work"
            sentinel = tmp / "escape-out.png"
            sentinel.write_bytes(b"OUTSIDE_SENTINEL")

            batch = tmp / "targets.json"
            targets = [
                self.make_target(tmp, html="a.html", name="../escape"),
                self.make_target(tmp, html="b.html", name="views/hero"),
                self.make_target(tmp, html="c.html", name=r"views\hero"),
                self.make_target(tmp, html="d.html", name=".."),
            ]
            batch.write_text(json.dumps(targets), encoding="utf-8")

            out_buf, err_buf = io.StringIO(), io.StringIO()
            argv = ["gate.py", "--batch", str(batch), "--work", str(work)]
            with mock.patch.object(gate, "SCRIPTS", stubs), mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                with self.assertRaises(SystemExit) as ctx:
                    gate.main()

            self.assertEqual(ctx.exception.code, 0)
            self.assertEqual(sentinel.read_bytes(), b"OUTSIDE_SENTINEL")
            outs = sorted(p.name for p in work.glob("*-out.png"))
            self.assertEqual(outs, ["base-out.png", "escape-out.png", "views-hero-2-out.png", "views-hero-out.png"])
            self.assertEqual([p for p in work.iterdir() if p.is_dir()], [])


if __name__ == "__main__":
    unittest.main()
