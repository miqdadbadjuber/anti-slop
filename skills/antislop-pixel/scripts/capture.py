"""Capture a live page for link mode or design.md extraction.

Usage:
  python scripts/capture.py <url> <workdir> [--width 1520] [--height 848] [--dsf 1.25]
                            [--viewport] [--headed] [--pause] [--states states.json]

Writes into <workdir> (recommended: .antislop-pixel):
  before.png       full-page screenshot (or the viewport with --viewport)
  dom.html         DOM with data-px id on every element
  dump.json        page size, viewport, computed styles, fonts, and design tokens
  stylesheets.json local CSS cache captured by the browser for offline freeze.py

states.json (optional): [{"name": "state2", "selector": "...", "action": "click"}]
Supported actions: click, hover, focus. Each state writes <name>.png, <name>.html, and <name>.json.

If the page answers with a CAPTCHA, slider, or bot wall, the script exits 2 and
prints the three manual routes. Never solves or bypasses challenges.
"""
import argparse
import json
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

ALLOWED_ACTIONS = {"click", "hover", "focus"}
STATE_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")

STYLE_PROPS = [
    "display", "position", "top", "right", "bottom", "left",
    "width", "height", "minWidth", "maxWidth", "minHeight", "maxHeight",
    "marginTop", "marginRight", "marginBottom", "marginLeft",
    "paddingTop", "paddingRight", "paddingBottom", "paddingLeft",
    "borderTopWidth", "borderRightWidth", "borderBottomWidth", "borderLeftWidth",
    "borderTopColor", "borderRightColor", "borderBottomColor", "borderLeftColor",
    "borderTopStyle", "borderRightStyle", "borderBottomStyle", "borderLeftStyle",
    "borderRadius", "boxSizing",
    "backgroundColor", "backgroundImage", "backgroundSize", "backgroundPosition",
    "color", "fontFamily", "fontSize", "fontWeight", "fontStyle", "lineHeight",
    "letterSpacing", "fontVariationSettings", "fontFeatureSettings",
    "textAlign", "textTransform", "textDecoration", "whiteSpace",
    "boxShadow", "opacity", "visibility", "transform", "translate", "rotate", "scale",
    "overflow", "overflowX", "overflowY", "zIndex",
    "flexDirection", "flexWrap", "justifyContent", "alignItems", "gap",
    "gridTemplateColumns", "gridTemplateRows",
]

COLLECT = """(props) => {
  const els = [...document.querySelectorAll('*')];
  window.scrollTo(0, 0);
  return els.map((el, i) => {
    el.setAttribute('data-px', String(i));
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    const style = {};
    for (const p of props) style[p] = cs[p];
    const bg = cs.backgroundImage && cs.backgroundImage.includes('url(');
    const isMedia = el.tagName === 'IMG' || el.tagName === 'VIDEO' || bg;
    const cls = (el.getAttribute('class') || '').toLowerCase();
    const aria = (el.getAttribute('aria-label') || '').toLowerCase();
    const alt = (el.getAttribute('alt') || '').toLowerCase();
    const idAttr = (el.getAttribute('id') || '').toLowerCase();
    const inChrome = !!el.closest('header, nav, footer');
    const inHomeLink = !!(el.closest('a[href="/"], a[href="./"]'));
    const hasLogoWord = cls.includes('logo') || cls.includes('brand') || aria.includes('logo') || alt.includes('logo') || idAttr.includes('logo');
    const isLogoSvg = el.tagName === 'svg' && r.width > 0 && r.height > 0 && (
      hasLogoWord || (inChrome && inHomeLink && (r.width >= 56 || r.height >= 24))
    );
    const isLogoImg = el.tagName === 'IMG' && (hasLogoWord || (inChrome && inHomeLink));
    const box = {x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height)};
    const attrs = {
      href: el.getAttribute('href') || undefined,
      src: el.getAttribute('src') || undefined,
      alt: el.getAttribute('alt') || undefined,
      class: el.getAttribute('class') || undefined,
      role: el.getAttribute('role') || undefined,
      type: el.getAttribute('type') || undefined,
      placeholder: el.getAttribute('placeholder') || undefined,
    };
    return {
      id: i,
      tag: el.tagName.toLowerCase(),
      text: el.children.length === 0 ? (el.textContent || '').trim().slice(0, 200) : '',
      box,
      isImage: isMedia || isLogoSvg,
      isVideo: el.tagName === 'VIDEO',
      isLogo: isLogoSvg || isLogoImg,
      isIcon: el.tagName === 'svg' && !(isLogoSvg),
      attrs,
      style,
    };
  });
}"""

META_COLLECT = """() => {
  const fonts = [];
  if (document.fonts) {
    for (const f of document.fonts) {
      if (f.status === 'loaded') fonts.push({family: f.family, weight: f.weight, style: f.style});
    }
  }
  const sheets = [...document.querySelectorAll('link[rel~="stylesheet"]')].map(l => l.href).filter(Boolean);
  return {title: document.title, baseURI: document.baseURI, fonts, sheets};
}"""

NO_MOTION = "*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important;content-visibility:visible!important}"

FLATTEN = """() => {
  const walk = (root) => {
    for (const host of root.querySelectorAll('*')) {
      if (!host.shadowRoot) continue;
      const sr = host.shadowRoot;
      for (const slot of sr.querySelectorAll('slot')) {
        const frag = document.createDocumentFragment();
        for (const node of slot.assignedNodes({flatten: true})) frag.appendChild(node.cloneNode(true));
        slot.replaceWith(frag);
      }
      const frag = document.createDocumentFragment();
      for (const child of sr.children) frag.appendChild(child.cloneNode(true));
      host.replaceChildren(frag);
      walk(host);
    }
  };
  walk(document);
}"""

BLOCKED = [
    "captcha", "verify to ensure normal access", "drag the slider",
    "are you a human", "unusual traffic", "checking your browser",
]


def detect_machine_dsf(default=1.25):
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop\WindowMetrics") as k:
                dpi, _ = winreg.QueryValueEx(k, "AppliedDPI")
                return round(float(dpi) / 96.0, 3)
        except Exception:
            pass
    return default


def body_text(page):
    try:
        return page.evaluate("() => (document.body && document.body.innerText || '').toLowerCase()")
    except Exception:
        return ""


def save(outdir, name, data):
    (outdir / name).write_text(json.dumps(data, indent=1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("outdir")
    ap.add_argument("--width", type=int, default=1520)
    ap.add_argument("--height", type=int, default=848)
    ap.add_argument("--dsf", type=float, default=None)
    ap.add_argument("--viewport", action="store_true", help="capture the viewport instead of the full page")
    ap.add_argument("--headed", action="store_true", help="visible browser, for a check the user passes")
    ap.add_argument("--pause", action="store_true", help="wait for Enter after the page loads")
    ap.add_argument("--states", help="states.json with selector/action pairs")
    a = ap.parse_args()

    dsf = a.dsf if a.dsf is not None else detect_machine_dsf()
    outdir = pathlib.Path(a.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not a.headed)
        page = browser.new_page(viewport={"width": a.width, "height": a.height}, device_scale_factor=dsf)
        captured_css = {}

        def on_response(resp):
            try:
                if resp.status == 200 and (
                    resp.request.resource_type == "stylesheet"
                    or "text/css" in (resp.headers.get("content-type") or "").lower()
                ):
                    body = resp.text()
                    if len(body) <= 5_000_000:
                        captured_css[resp.url] = body
                        if resp.request.url != resp.url:
                            captured_css[resp.request.url] = body
            except Exception:
                pass

        page.on("response", on_response)
        page.goto(a.url, wait_until="domcontentloaded", timeout=60000)
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        page.evaluate("() => document.fonts && document.fonts.ready")

        if a.pause:
            input("Pass the check in the browser, then press Enter here: ")

        page.add_style_tag(content=NO_MOTION)
        page.evaluate(FLATTEN)
        height = page.evaluate("() => document.documentElement.scrollHeight")
        for y in range(0, min(height, 30000), 600):
            page.evaluate("(y) => window.scrollTo(0, y)", y)
            page.wait_for_timeout(60)
        page.evaluate("() => window.scrollTo(0, 0)")
        page.evaluate("() => Promise.race([Promise.all([...document.images].filter(i => !i.complete).map(i => new Promise(r => { i.onload = i.onerror = r }))), new Promise(r => setTimeout(r, 5000))])")
        page.wait_for_timeout(300)

        text = body_text(page)
        if any(s in text for s in BLOCKED):
            print("BLOCKED: the page shows a CAPTCHA, slider, or bot wall.")
            print("Do not solve or bypass it. Use a visible browser (--headed --pause), a recording, or another reference.")
            browser.close()
            sys.exit(2)

        page.evaluate("() => window.scrollTo(0, 0)")
        page.mouse.move(1, 1)
        page.wait_for_timeout(400)

        shot = outdir / "before.png"
        page.screenshot(path=str(shot), full_page=not a.viewport)
        size = page.evaluate("() => ({w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight, vw: innerWidth, vh: innerHeight})")
        meta = page.evaluate(META_COLLECT)
        records = page.evaluate(COLLECT, STYLE_PROPS)
        html = page.content()

        dom_sheets = page.evaluate("""() => {
          const out = {};
          for (const s of document.styleSheets) {
            if (!s.href) continue;
            try {
              out[s.href] = [...s.cssRules].map(r => r.cssText).join('\\n');
            } catch {}
          }
          return out;
        }""")
        for href, txt in dom_sheets.items():
            if href not in captured_css and txt:
                captured_css[href] = txt

        (outdir / "dom.html").write_text(html, encoding="utf-8")
        save(outdir, "stylesheets.json", captured_css)
        save(outdir, "dump.json", {
            "url": a.url,
            "viewport": {"width": a.width, "height": a.height, "dsf": dsf},
            "page": size,
            "meta": meta,
            "fullPage": not a.viewport,
            "screenshot": shot.name,
            "elements": records,
        })
        print(f"captured {len(records)} elements | {len(captured_css)} stylesheets | page {size['w']}x{size['h']} CSS px | dsf {dsf} | screenshot {shot.name}")

        if a.states:
            states = json.loads(pathlib.Path(a.states).read_text(encoding="utf-8-sig"))
            for st in states[:5]:
                name = str(st.get("name") or "state").strip()
                if not STATE_NAME_RE.fullmatch(name):
                    raise ValueError(f"Invalid state name {name!r}; only letters, digits, '_' and '-' are allowed.")
                selector, action = st["selector"], st.get("action", "click")
                if action not in ALLOWED_ACTIONS:
                    raise ValueError(f"Unsupported action {action!r}; allowed: click, hover, focus")
                loc = page.locator(selector).first
                if action == "hover":
                    loc.hover()
                elif action == "focus":
                    loc.focus()
                else:
                    loc.click()
                page.wait_for_timeout(400)
                page.evaluate(FLATTEN)
                page.screenshot(path=str(outdir / f"{name}.png"), full_page=not a.viewport)
                # COLLECT must run BEFORE writing <name>.html so newly added nodes keep data-px!
                st_records = page.evaluate(COLLECT, STYLE_PROPS)
                (outdir / f"{name}.html").write_text(page.content(), encoding="utf-8")
                save(outdir, f"{name}.json", {
                    "state": name,
                    "action": action,
                    "selector": selector,
                    "screenshot": f"{name}.png",
                    "elements": st_records,
                })
                print(f"state {name}: {action} on {selector} ({len(st_records)} elements)")

        browser.close()


if __name__ == "__main__":
    main()
