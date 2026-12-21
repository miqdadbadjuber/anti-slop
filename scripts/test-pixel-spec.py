"""Exercise spec.py CSS rgba color normalization, --source-label override, and workdir guards."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "antislop-pixel" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import spec  # noqa: E402


def make_element(idx, tag="div", text="", w=120, h=40, **style_overrides):
    style = {
        "backgroundColor": "rgba(0, 0, 0, 0)",
        "color": "rgb(15, 23, 42)",
        "borderTopStyle": "none",
        "borderTopWidth": "0px",
        "borderTopColor": "rgba(0, 0, 0, 0)",
        "borderRightStyle": "none",
        "borderRightWidth": "0px",
        "borderRightColor": "rgba(0, 0, 0, 0)",
        "borderBottomStyle": "none",
        "borderBottomWidth": "0px",
        "borderBottomColor": "rgba(0, 0, 0, 0)",
        "borderLeftStyle": "none",
        "borderLeftWidth": "0px",
        "borderLeftColor": "rgba(0, 0, 0, 0)",
        "fontFamily": "Inter, sans-serif",
        "fontSize": "16px",
        "fontWeight": "400",
        "lineHeight": "24px",
        "letterSpacing": "normal",
        "borderRadius": "0px",
        "boxShadow": "none",
        "gap": "normal",
    }
    style.update(style_overrides)
    return {
        "id": idx,
        "tag": tag,
        "text": text,
        "box": {"x": 0, "y": idx * 40, "w": w, "h": h},
        "style": style,
    }


def make_dump(elements, url="https://example.com/pricing"):
    return {
        "url": url,
        "viewport": {"width": 1440, "height": 900, "dsf": 1.0},
        "page": {"w": 1440, "h": 1800},
        "meta": {"fonts": [{"family": "Inter", "weight": "400", "style": "normal"}]},
        "elements": elements,
    }


class SpecColorTests(unittest.TestCase):
    def test_normalize_color_drops_zero_alpha_and_normalizes_opaque_rgba(self):
        for empty in (
            None,
            "",
            "   ",
            "transparent",
            "TRANSPARENT",
            "rgba(0, 0, 0, 0)",
            "rgba(255, 255, 255, 0)",
            "rgba(15, 23, 42, 0.0)",
            "rgb(255 255 255 / 0)",
            "rgb(15 23 42 / 0%)",
            "#0000",
            "#ffffff00",
        ):
            self.assertIsNone(spec.normalize_color(empty), msg=f"expected None for {empty!r}")
            if isinstance(empty, str):
                self.assertIsNone(spec.parse_hex_rgb(empty), msg=f"expected None RGB for {empty!r}")

        for blue in (
            "rgb(59, 130, 246)",
            "rgba(59, 130, 246, 1)",
            "rgba(59, 130, 246, 1.0)",
            "rgb(59 130 246)",
            "rgb(59 130 246 / 1)",
            "rgb(59 130 246 / 100%)",
            "#3B82F6",
            "#3b82f6ff",
        ):
            self.assertEqual(spec.normalize_color(blue), "#3b82f6", msg=f"failed for {blue!r}")
        self.assertEqual(spec.normalize_color("#FFF"), "#ffffff")

        for semi in ("rgba(59, 130, 246, 0.80)", "rgb(59 130 246 / 80%)", "#3b82f6cc"):
            self.assertEqual(spec.normalize_color(semi), "rgba(59, 130, 246, 0.8)")
            self.assertEqual(spec.parse_hex_rgb(semi), (59, 130, 246))

        self.assertEqual(spec.color_chroma("rgba(59, 130, 246, 0.8)"), 187)
        self.assertTrue(spec.is_chromatic("rgba(59, 130, 246, 0.8)"))
        self.assertEqual(spec.normalize_color("oklch(0.62 0.19 260)"), "oklch(0.62 0.19 260)")
        self.assertIsNone(spec.parse_hex_rgb("oklch(0.62 0.19 260)"))

    def test_link_extraction_filters_transparent_rgba_and_keeps_rgba_accents_and_borders(self):
        elements = [
            make_element(0, tag="html", backgroundColor="rgba(255, 255, 255, 0)"),
            make_element(1, tag="body", text="Body", backgroundColor="rgba(255, 255, 255, 1)"),
            make_element(
                2,
                tag="div",
                backgroundColor="rgba(255, 255, 255, 0)",
                borderTopStyle="solid",
                borderTopWidth="1px",
                borderTopColor="rgba(15, 23, 42, 0.0)",
            ),
            make_element(3, tag="section", backgroundColor="rgba(241, 245, 249, 1)"),
            make_element(4, tag="section", backgroundColor="rgb(241, 245, 249)"),
            make_element(
                5,
                tag="div",
                borderTopStyle="solid",
                borderTopWidth="1px",
                borderTopColor="rgba(255, 255, 255, 0.4)",
            ),
            make_element(
                6,
                tag="div",
                borderTopStyle="solid",
                borderTopWidth="1px",
                borderTopColor="rgba(15, 23, 42, 0.12)",
            ),
            make_element(
                7,
                tag="button",
                text="Start trial",
                backgroundColor="rgba(59, 130, 246, 0.85)",
                color="rgb(255, 255, 255)",
            ),
        ]
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            (work / "dump.json").write_text(json.dumps(make_dump(elements)), encoding="utf-8")
            data = spec.extract_from_link(work)

        self.assertEqual(data["page_bg"], "#ffffff")
        bg_map = dict(data["bg_colors"])
        self.assertNotIn("rgba(255, 255, 255, 0)", bg_map)
        self.assertEqual(bg_map.get("#f1f5f9"), 2)
        self.assertEqual(bg_map.get("rgba(59, 130, 246, 0.85)"), 1)

        bd_map = dict(data["border_colors"])
        self.assertNotIn("rgba(15, 23, 42, 0.0)", bd_map)
        self.assertIn("rgba(15, 23, 42, 0.12)", bd_map)

        tokens = dict(data["css_tokens"])
        self.assertEqual(tokens.get("--color-bg"), "#ffffff")
        self.assertEqual(tokens.get("--color-border"), "rgba(15, 23, 42, 0.12)")
        self.assertNotIn("--color-border-2", tokens)
        self.assertEqual(tokens.get("--color-accent"), "rgba(59, 130, 246, 0.85)")


class SpecCliAndWorkdirTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "spec.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_source_label_cli_overrides_spec_data_and_design_md(self):
        dump = make_dump([make_element(0, tag="body", text="Hello", backgroundColor="rgb(255, 255, 255)")])
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "work"
            work.mkdir()
            (work / "dump.json").write_text(json.dumps(dump), encoding="utf-8")
            out_md = Path(td) / "out" / "design.md"

            res = self.run_cli(str(work), "--out", str(out_md), "--source-label", "  Marketing\nHero `v2`  ")
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            saved = json.loads((work / "spec_data.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["source"], "Marketing Hero `v2`")
            self.assertIn("- **Source:** `` Marketing Hero `v2` ``", out_md.read_text(encoding="utf-8"))

            res_blank = self.run_cli(str(work), "--out", str(out_md), "--source-label", "   ")
            self.assertEqual(res_blank.returncode, 0, msg=res_blank.stderr)
            saved_blank = json.loads((work / "spec_data.json").read_text(encoding="utf-8"))
            self.assertEqual(saved_blank["source"], "https://example.com/pricing")

    def test_recording_and_shots_without_refs_do_not_crash(self):
        with tempfile.TemporaryDirectory() as td:
            rec_work = Path(td) / "rec"
            rec_work.mkdir()
            (rec_work / "recording.json").write_text(
                json.dumps({
                    "css_viewport": {"width": 1280, "height": 720},
                    "dsf": 1.0,
                    "keyframes": [{"index": 1, "time_s": 0.1, "est_scroll_y_css": 0.0, "ref": "ref.png"}],
                    "motion_events": [],
                }),
                encoding="utf-8",
            )
            rec_data = spec.extract_from_images(rec_work)
            self.assertEqual(rec_data["mode"], "Screen Recording")
            self.assertTrue(rec_data["source"])

            shots_work = Path(td) / "shots"
            shots_work.mkdir()
            (shots_work / "shots.json").write_text(
                json.dumps({
                    "css_viewport": {"width": 1440, "height": 900},
                    "dsf": 2.0,
                    "shots": [
                        {"index": 1, "source": "hero.png", "ref": "ref.png", "kind": "base", "est_scroll_y_css": 0, "note": "top"},
                        {"index": 2, "source": "pricing.png", "ref": "ref2.png", "kind": "scroll", "est_scroll_y_css": 640, "note": "mid"},
                    ],
                }),
                encoding="utf-8",
            )
            shots_data = spec.extract_from_images(shots_work)
            self.assertEqual(shots_data["mode"], "Multi-Screenshot")
            self.assertEqual(shots_data["source"], "hero.png, pricing.png")

    def test_missing_or_empty_workdir_fails_cleanly(self):
        with tempfile.TemporaryDirectory() as td:
            missing = Path(td) / "missing"
            out_missing = Path(td) / "missing.md"
            res_missing = self.run_cli(str(missing), "--out", str(out_missing))
            self.assertNotEqual(res_missing.returncode, 0)
            self.assertNotIn("Traceback", res_missing.stderr)
            self.assertFalse(out_missing.exists())

            empty = Path(td) / "empty"
            empty.mkdir()
            out_empty = Path(td) / "empty.md"
            res_empty = self.run_cli(str(empty), "--out", str(out_empty))
            self.assertNotEqual(res_empty.returncode, 0)
            self.assertNotIn("Traceback", res_empty.stderr)
            self.assertFalse(out_empty.exists())
            self.assertFalse((empty / "spec_data.json").exists())


if __name__ == "__main__":
    unittest.main()
