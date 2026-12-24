"""Exercise the Live Link freeze CLI with small, offline captures."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

FREEZE = Path(__file__).resolve().parents[1] / "skills/antislop-pixel/scripts/freeze.py"


def image(idx, y, *, logo=False):
    return {
        "id": idx, "tag": "img", "style": {}, "isImage": True, "isLogo": logo,
        "box": {"x": 8, "y": y, "w": 80, "h": 16 if logo else 60},
    }


class FreezeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.dump = {"url": "https://example.org/start", "viewport": {"dsf": 1.25}, "elements": []}

    def freeze(self, html, *args):
        (self.work / "dom.html").write_text(html, encoding="utf-8")
        (self.work / "dump.json").write_text(json.dumps(self.dump), encoding="utf-8")
        subprocess.run([sys.executable, str(FREEZE), str(self.work), *args],
                       cwd=self.work, check=True, stdout=subprocess.DEVNULL)

    def test_relative_sheet_uses_document_base(self):
        self.dump["meta"] = {"baseURI": "https://cdn.example.org/assets/"}
        cache = {"https://cdn.example.org/assets/theme.css": "p{background:url(tile.png)}"}
        (self.work / "stylesheets.json").write_text(json.dumps(cache), encoding="utf-8")
        self.freeze('<head><base href="https://cdn.example.org/assets/">'
                    '<link rel="stylesheet" href="theme.css"></head><body></body>')
        css = (self.work / "styles.css").read_text(encoding="utf-8")
        self.assertIn("url(https://cdn.example.org/assets/tile.png)", css)
        self.assertNotIn("theme.css", (self.work / "index.html").read_text(encoding="utf-8"))

    def test_legacy_capture_uses_requested_url(self):
        self.freeze('<head><link rel="stylesheet" href="theme.css"></head><body></body>')
        html = (self.work / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="https://example.org/theme.css"', html)

    def test_body_urls_use_document_base(self):
        self.dump["url"] = "https://example.org/docs/start"
        self.dump["elements"] = [{**image(1, 20), "box": {"x": 8, "y": 20, "w": 24, "h": 24}}]
        kept = ['href="#top"', 'href="mailto:a@example.org"', 'src="data:image/png;base64,AA=="',
                'src="https://other.example/a.png"', 'href="//[broken"', '&lt;img src="sample.png"&gt;']
        cases = {
            'src="img/icon.png"': 'src="https://example.org/docs/img/icon.png"',
            'src="../icon.png"': 'src="https://example.org/icon.png"',
            'src="/icon.png?a=1&amp;b=2"': 'src="https://example.org/icon.png?a=1&amp;b=2"',
            'src="//cdn.example.org/icon.png"': 'src="https://cdn.example.org/icon.png"',
            'srcset="a.png 1x, /b.png 2x"': 'srcset="https://example.org/docs/a.png 1x, https://example.org/b.png 2x"',
            'srcset="a.png 80w 40h"': 'srcset="https://example.org/docs/a.png 80w 40h"',
        }
        for before, after in [*cases.items(), *((k, k) for k in kept)]:
            with self.subTest(before):
                tag = before if before.startswith("&lt;") else f'<img data-px="1" {before}>'
                self.freeze(f"<head></head><body>{tag}</body>")
                html = (self.work / "index.html").read_text(encoding="utf-8")
                self.assertIn(tag.replace(before, after), html)

    def test_masks_follow_each_state(self):
        self.dump["elements"] = [image(1, 20)]
        for name, elements in [("menu", [image(1, 4, logo=True), image(2, 120)]), ("empty", [])]:
            state = {"state": name, "selector": "#show", "elements": elements}
            (self.work / f"{name}.json").write_text(json.dumps(state), encoding="utf-8")
        self.freeze('<head></head><body><img data-px="1"></body>', "--states", "menu.json", "empty.json")

        def masks(name):
            return json.loads((self.work / name).read_text(encoding="utf-8"))

        self.assertEqual(masks("masks.json"), [
            {"name": "placeholder-1", "x": 10, "y": 25, "w": 100, "h": 75},
        ])
        self.assertEqual(masks("menu-masks.json"), [
            {"name": "logo-1", "x": 10, "y": 5, "w": 100, "h": 20},
            {"name": "placeholder-2", "x": 10, "y": 150, "w": 100, "h": 75},
        ])
        self.assertEqual(masks("empty-masks.json"), [])

        targets = json.loads((self.work / "targets.json").read_text(encoding="utf-8"))
        self.assertEqual([(t["name"], Path(t["masks"])) for t in targets], [
            ("base", self.work.resolve() / "masks.json"),
            ("menu", self.work.resolve() / "menu-masks.json"),
            ("empty", self.work.resolve() / "empty-masks.json"),
        ])

    def test_offscreen_elements_omitted_from_masks(self):
        self.dump["elements"] = [
            {"id": 1, "tag": "img", "style": {}, "isImage": True, "isLogo": False,
             "box": {"x": 8, "y": -100, "w": 80, "h": 60}},
            {"id": 2, "tag": "img", "style": {}, "isImage": True, "isLogo": False,
             "box": {"x": -100, "y": 10, "w": 80, "h": 60}},
            {"id": 3, "tag": "img", "style": {}, "isImage": True, "isLogo": False,
             "box": {"x": 8, "y": -20, "w": 80, "h": 60}},
            {"id": 4, "tag": "img", "style": {}, "isImage": True, "isLogo": True,
             "box": {"x": 8, "y": 20, "w": 80, "h": 16}},
        ]
        self.freeze('<head></head><body></body>')
        masks = json.loads((self.work / "masks.json").read_text(encoding="utf-8"))
        self.assertEqual(masks, [
            {"name": "placeholder-3", "x": 10, "y": -25, "w": 100, "h": 75},
            {"name": "logo-4", "x": 10, "y": 25, "w": 100, "h": 20},
        ])


if __name__ == "__main__":
    unittest.main()
