"""Render an HTML file to a PNG at an exact canvas, and check zoom reflow / overflow.

Usage:
  python scripts/render.py page.html out.png --width 1521 --height 864 --dsf 1.25 [--ref ref.png] [--full] [--scroll-y 500] [--no-zoom-check] [--strict]

Supports URL query strings and #fragments on local files (e.g. index.html?state=2#modal). An http(s) or file:// URL is loaded as given.
With --strict, exits 1 if the canvas, reference-size, or zoom check reports any warning.
"""
import argparse
from contextlib import contextmanager, nullcontext
import pathlib
import re
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

NO_MOTION = "*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important;content-visibility:visible!important}"
PROBE = """() => {
  const d = document.documentElement, b = document.body;
  const hid = e => ["overflow", "overflowX", "overflowY"].some(k => getComputedStyle(e)[k] === "hidden");
  let offender = "";
  if (d.scrollWidth > window.innerWidth + 1) {
    let worst = 0;
    for (const el of document.querySelectorAll("*")) {
      const r = el.getBoundingClientRect();
      if (r.right > window.innerWidth + 1 && r.right > worst && el !== d && el !== b) {
        worst = r.right;
        offender = `${el.tagName.toLowerCase()}${el.id ? "#" + el.id : ""}${el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\\s+/)[0] : ""} (right=${Math.round(r.right)})`;
      }
    }
  }
  return {sw: d.scrollWidth, iw: window.innerWidth, dw: d.getBoundingClientRect().width, hidden: hid(d) || hid(b), offender};
}"""


def warnings(m, label):
    out = []
    if m["sw"] > m["iw"] + 1:
        extra = f" [offender: {m['offender']}]" if m.get("offender") else ""
        out.append(f"horizontal overflow (content {m['sw']}px wide in a {m['iw']}px window){extra}. The page must fit the window.")
    if m["dw"] < m["iw"] - 2:
        out.append(f"<html> is {m['dw']:.0f}px wide in a {m['iw']}px window. Remove any fixed width on html/body.")
    if m["hidden"]:
        out.append("overflow hidden on html or body. Remove it; the page must scroll.")
    return [f"WARNING ({label}): {w}" for w in out]


def resolve_html_uri(raw):
    if re.match(r"^(https?|file)://", raw, re.I):
        return raw
    base_part, hash_sep, frag_part = raw.partition("#")
    path_part, query_sep, query_part = base_part.partition("?")
    return (
        pathlib.Path(path_part).resolve().as_uri()
        + (f"?{query_part}" if query_sep else "")
        + (f"#{frag_part}" if hash_sep else "")
    )


@contextmanager
def browser_session():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            yield browser
        finally:
            if browser.is_connected():
                browser.close()


def _zoom_warnings(page, a):
    page.evaluate("window.scrollTo(0, 0)")
    found = []
    for zoom in (110, 90):
        page.set_viewport_size({"width": round(a.width * 100 / zoom), "height": round(a.height * 100 / zoom)})
        page.wait_for_timeout(50)
        found += warnings(page.evaluate(PROBE), f"zoom {zoom}%")
    return found


def main(argv=None, *, browser=None, zoom_cache=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("out")
    ap.add_argument("--width", type=float, required=True)
    ap.add_argument("--height", type=float, required=True)
    ap.add_argument("--dsf", type=float, default=1.0)
    ap.add_argument("--ref", help="reference PNG; match its pixel size exactly")
    ap.add_argument("--full", action="store_true", help="capture the full scroll height")
    ap.add_argument("--scroll-y", type=float, default=0.0, help="scroll to CSS px Y before screenshot (for scrolled recording keyframes)")
    ap.add_argument("--no-zoom-check", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit 1 if canvas, reference-size, or zoom checks produce any warnings")
    a = ap.parse_args(argv)
    with browser_session() if browser is None else nullcontext(browser) as active:
        return _render(a, active, zoom_cache)


def _render(a, browser, zoom_cache):
    uri = resolve_html_uri(a.html)
    out_path = pathlib.Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    found = []
    zoom_cache = {} if zoom_cache is None else zoom_cache
    ctx = browser.new_context(
        viewport={"width": round(a.width), "height": round(a.height)},
        device_scale_factor=a.dsf,
    )
    try:
        page = ctx.new_page()
        page.goto(uri, wait_until="load")
        page.add_style_tag(content=NO_MOTION)
        page.evaluate("() => document.fonts.ready")
        page.wait_for_timeout(80)
        if a.scroll_y:
            page.evaluate("(y) => window.scrollTo(0, y)", a.scroll_y)
            page.wait_for_timeout(120)
        found += warnings(page.evaluate(PROBE), "canvas")
        page.screenshot(path=str(out_path), full_page=a.full)
        if not a.no_zoom_check:
            key = (uri, a.width, a.height, a.dsf)
            if key not in zoom_cache:
                zoom_cache[key] = _zoom_warnings(page, a)
            found += zoom_cache[key]
    finally:
        ctx.close()

    with Image.open(out_path) as raw_img:
        img = raw_img.convert("RGB")
    if a.ref:
        with Image.open(a.ref) as ref_img:
            tw, th = ref_img.size
        if img.size != (tw, th):
            if abs(img.size[0] - tw) > 2 or abs(img.size[1] - th) > 2:
                found.append(f"WARNING: rendered {img.size} vs reference {(tw, th)}; the canvas is wrong, recheck Step 1.")
            fixed = Image.new("RGB", (tw, th), (255, 255, 255))
            fixed.paste(img.crop((0, 0, min(tw, img.size[0]), min(th, img.size[1]))), (0, 0))
            img = fixed
            img.save(out_path)

    for line in found:
        print(line)

    print(f"rendered {a.out}: {img.size[0]}x{img.size[1]} device px" + ("; zoom check: clean" if not found and not a.no_zoom_check else ""))
    if a.strict and found:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
