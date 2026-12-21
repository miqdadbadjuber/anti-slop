"""Extract measured design tokens (colors, typography, radii, shadows, spacing, states, motion) into design.md.

Usage:
  python scripts/spec.py <workdir> --out design.md [--source-label "..."]

Supports inputs already extracted in <workdir>:
  - Link mode: dump.json (+ captured state JSONs)
  - Recording mode: recording.json + ref*.png (runs measure.py blocks + OCR metrics)
  - Screenshot mode: ref.png (+ ref2.png...) (runs measure.py blocks + OCR metrics)
"""
import argparse
import collections
import json
import pathlib
import re
import subprocess
import sys

SCRIPTS = pathlib.Path(__file__).resolve().parent


_HEX_COLOR_RE = re.compile(r"^#([0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
_RGB_FUNC_RE = re.compile(r"^rgba?\(\s*(.+?)\s*\)$", re.IGNORECASE)
_NUM_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d+)?|\.\d+)%?$")


def _parse_channel(token, is_alpha=False):
    low = token.strip().lower()
    if low == "none":
        return 0.0 if is_alpha else 0
    if not _NUM_RE.match(low):
        return None
    if is_alpha:
        val = float(low[:-1]) / 100.0 if low.endswith("%") else float(low)
        return min(1.0, max(0.0, val))
    val = float(low[:-1]) * 255.0 / 100.0 if low.endswith("%") else float(low)
    return min(255, int(max(0.0, val) + 0.5))


def _parse_rgba(val):
    if not isinstance(val, str):
        return None
    s = val.strip()
    hm = _HEX_COLOR_RE.match(s)
    if hm:
        h = hm.group(1)
        if len(h) in (3, 4):
            r, g, b = int(h[0] * 2, 16), int(h[1] * 2, 16), int(h[2] * 2, 16)
            a = int(h[3] * 2, 16) / 255.0 if len(h) == 4 else 1.0
        else:
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            a = int(h[6:8], 16) / 255.0 if len(h) == 8 else 1.0
        return r, g, b, a
    fm = _RGB_FUNC_RE.match(s)
    if not fm:
        return None
    body = fm.group(1)
    if "," in body:
        if "/" in body:
            return None
        parts = [p.strip() for p in body.split(",")]
        if len(parts) not in (3, 4):
            return None
        rgb_parts, alpha_part = parts[:3], (parts[3] if len(parts) == 4 else None)
    else:
        slash = body.split("/")
        if len(slash) > 2:
            return None
        rgb_parts = slash[0].split()
        if len(rgb_parts) != 3:
            return None
        alpha_part = slash[1].strip() if len(slash) == 2 else None
        if alpha_part == "" or (alpha_part and len(alpha_part.split()) != 1):
            return None
    channels = [_parse_channel(p) for p in rgb_parts]
    if any(c is None for c in channels):
        return None
    alpha = 1.0 if alpha_part is None else _parse_channel(alpha_part, is_alpha=True)
    if alpha is None:
        return None
    return channels[0], channels[1], channels[2], alpha


def normalize_color(val):
    if not isinstance(val, str):
        return None
    s = val.strip()
    if not s or s.lower() == "transparent":
        return None
    parsed = _parse_rgba(s)
    if parsed is None:
        return s
    r, g, b, a = parsed
    a_round = round(a, 4)
    if a_round <= 0:
        return None
    if a_round >= 1:
        return "#%02x%02x%02x" % (r, g, b)
    a_str = f"{a_round:.4f}".rstrip("0").rstrip(".")
    return f"rgba({r}, {g}, {b}, {a_str})"


def sanitize_css_value(val):
    if not val:
        return ""
    cleaned = re.split(r"[\r\n;{}]", str(val), maxsplit=1)[0].strip()
    return re.sub(r"\s{2,}", " ", cleaned)


def parse_hex_rgb(val):
    # Return (r, g, b) for visible hex and rgb/rgba tokens so chroma and border distance work with alpha.
    parsed = _parse_rgba(val)
    if not parsed or round(parsed[3], 4) <= 0:
        return None
    return parsed[0], parsed[1], parsed[2]


def color_chroma(val):
    rgb = parse_hex_rgb(val)
    if not rgb:
        return 0
    return max(rgb) - min(rgb)


def is_chromatic(val):
    return color_chroma(val) >= 40


def color_distance(c1, c2):
    rgb1, rgb2 = parse_hex_rgb(c1), parse_hex_rgb(c2)
    if not rgb1 or not rgb2:
        return 255
    return max(abs(a - b) for a, b in zip(rgb1, rgb2))


def parse_px(val):
    m = re.match(r"^\s*(\d+(?:\.\d+)?)px\s*$", str(val))
    return float(m.group(1)) if m else None


def build_css_tokens(data):
    """Build measured :root CSS custom properties without inventing unmeasured values."""
    tokens = []
    seen_names = set()

    def add(name, val):
        cval = sanitize_css_value(val)
        if not cval or name in seen_names:
            return
        seen_names.add(name)
        tokens.append((name, cval))

    # Colors: canvas background and surfaces
    bg_values = []
    if data.get("page_bg"):
        bg_values.append(data["page_bg"])
    for c, _ in data.get("bg_colors", []):
        if c and c not in bg_values:
            bg_values.append(c)

    if bg_values:
        add("--color-bg", bg_values[0])
        for idx, c in enumerate(bg_values[1:6], start=1):
            add(f"--color-surface-{idx}", c)

    # Colors: text / ink
    fg_values = []
    if data.get("page_fg"):
        fg_values.append(data["page_fg"])
    raw_fg = data.get("fg_hexes") or data.get("fg_colors", [])
    for c, _ in raw_fg:
        if not c:
            continue
        hex_only = c.split(" on ", 1)[0].strip() if " on " in c else c
        if hex_only not in fg_values:
            fg_values.append(hex_only)

    if fg_values:
        add("--color-text", fg_values[0])
        for idx, c in enumerate(fg_values[1:4], start=2):
            add(f"--color-text-{idx}", c)

    # Colors: borders (skip colors nearly indistinguishable from canvas background)
    canvas_bg = bg_values[0] if bg_values else None
    bd_values = []
    for c, _ in data.get("border_colors", []):
        if not c or c in bd_values:
            continue
        if canvas_bg and color_distance(c, canvas_bg) < 8:
            continue
        bd_values.append(c)
    if bd_values:
        add("--color-border", bd_values[0])
        for idx, c in enumerate(bd_values[1:3], start=2):
            add(f"--color-border-{idx}", c)

    # Measured chromatic accent: interactive links/buttons first, then foreground, then surfaces/borders
    base_colors = {v for v in (bg_values[:1] + fg_values[:1])}
    interactive_pool = [c for c, _ in data.get("interactive_accents", [])]
    surface_chromatic = sorted(
        [c for c in bg_values[1:] if c not in base_colors and is_chromatic(c)],
        key=color_chroma,
        reverse=True,
    )
    for pool in (interactive_pool, fg_values, surface_chromatic, bd_values):
        accent = next((c for c in pool if c not in base_colors and is_chromatic(c)), None)
        if accent:
            add("--color-accent", accent)
            break

    # Typography stacks (DOM link mode only)
    role_fonts = data.get("role_fonts") or {}
    body_font = role_fonts.get("body") or (data["font_stacks"][0][0] if data.get("font_stacks") else None)
    if body_font:
        add("--font-body", body_font)
    display_font = role_fonts.get("display")
    if display_font and display_font != body_font:
        add("--font-display", display_font)
    mono_font = role_fonts.get("mono")
    if not mono_font:
        mono_font = next((fs for fs, _ in data.get("font_stacks", []) if "mono" in fs.lower()), None)
    if mono_font and mono_font != body_font:
        add("--font-mono", mono_font)

    # Type scale (DOM link mode only)
    role_type = data.get("role_type") or {}
    for role in ("h1", "h2", "h3", "body"):
        info = role_type.get(role)
        if info and info.get("fontSize"):
            add(f"--text-{role}", info["fontSize"])
    body_lh = (role_type.get("body") or {}).get("lineHeight")
    if body_lh and body_lh != "normal":
        add("--leading-body", body_lh)

    # Border radii (sorted ascending; pill kept separate)
    px_radii = []
    pill_radius = None
    for r, _ in data.get("radii", []):
        r_clean = r.strip()
        if r_clean in ("9999px", "999px", "50%"):
            if not pill_radius:
                pill_radius = r_clean
            continue
        px = parse_px(r_clean)
        if px is not None and px > 0:
            if px not in [p for p, _ in px_radii]:
                px_radii.append((px, r_clean))
    px_radii.sort(key=lambda item: item[0])
    radius_names = ("--radius-sm", "--radius-md", "--radius-lg", "--radius-xl")
    if len(px_radii) == 1:
        add("--radius-base", px_radii[0][1])
    else:
        for name, (_, r_val) in zip(radius_names, px_radii[:4]):
            add(name, r_val)
    if pill_radius:
        add("--radius-pill", pill_radius)

    # Spacing gaps (sorted ascending by px when numeric)
    gap_items = []
    for g, _ in data.get("gaps", []):
        px = parse_px(g)
        if px is not None and px > 0 and px not in [p for p, _ in gap_items]:
            gap_items.append((px, g.strip()))
    gap_items.sort(key=lambda item: item[0])
    for idx, (_, g_val) in enumerate(gap_items[:5], start=1):
        add(f"--space-gap-{idx}", g_val)

    # Shadows
    for idx, (sh, _) in enumerate(data.get("shadows", [])[:3], start=1):
        add(f"--shadow-{idx}", sh)

    return tokens


def extract_from_link(work):
    dump = json.loads((work / "dump.json").read_text(encoding="utf-8-sig"))
    els = dump["elements"]
    bg_cnt = collections.Counter()
    fg_cnt = collections.Counter()
    bd_cnt = collections.Counter()
    accent_cnt = collections.Counter()
    fonts_cnt = collections.Counter()
    type_scale = collections.Counter()
    radii = collections.Counter()
    shadows = collections.Counter()
    gaps = collections.Counter()
    page_bg = None
    page_fg = None
    role_font_cnt = {r: collections.Counter() for r in ("body", "display", "mono")}
    role_type_cnt = {r: collections.Counter() for r in ("h1", "h2", "h3", "body")}

    for e in els:
        b = e["box"]
        if b["w"] <= 0 or b["h"] <= 0:
            continue
        tag = (e.get("tag") or "").lower()
        st = e["style"]
        bg = normalize_color(st.get("backgroundColor"))
        fg = normalize_color(st.get("color"))
        if tag in ("body", "html"):
            if bg and (tag == "body" or not page_bg):
                page_bg = bg
            if fg and (tag == "body" or not page_fg):
                page_fg = fg
        if bg:
            bg_cnt[bg] += 1
        if fg and e.get("text"):
            fg_cnt[fg] += 1
        if tag == "a" and fg and is_chromatic(fg):
            accent_cnt[fg] += 1
        elif tag == "button" and bg and is_chromatic(bg):
            accent_cnt[bg] += 1
        seen_bd = set()
        for side in ("Top", "Right", "Bottom", "Left"):
            bstyle = st.get(f"border{side}Style")
            bwidth = parse_px(st.get(f"border{side}Width"))
            if bstyle not in (None, "none", "hidden") and bwidth and bwidth > 0:
                bc = normalize_color(st.get(f"border{side}Color"))
                if bc:
                    seen_bd.add(bc)
        for bc in seen_bd:
            bd_cnt[bc] += 1
        ff = st.get("fontFamily")
        if ff:
            fonts_cnt[ff] += 1
            if tag in ("body", "p", "li"):
                role_font_cnt["body"][ff] += 1
            elif tag in ("h1", "h2"):
                role_font_cnt["display"][ff] += 1
            elif tag in ("code", "pre", "kbd"):
                role_font_cnt["mono"][ff] += 1
        t_role = tag if tag in ("h1", "h2", "h3") else ("body" if tag in ("p", "body", "li") else None)
        if t_role and st.get("fontSize") and (t_role in ("h1", "h2", "h3") or e.get("text") or tag == "body"):
            role_type_cnt[t_role][(st.get("fontSize", ""), st.get("lineHeight", ""))] += 1
        if e.get("text") and len(e["text"]) > 1:
            key = (e["tag"], st.get("fontSize", ""), st.get("fontWeight", ""), st.get("lineHeight", ""), st.get("letterSpacing", ""))
            type_scale[key] += 1
        r = st.get("borderRadius", "0px")
        if r not in ("", "0px"):
            radii[r] += 1
        sh = st.get("boxShadow", "none")
        if sh not in ("", "none"):
            shadows[sh] += 1
        g = st.get("gap", "normal")
        if g not in ("", "normal", "0px"):
            gaps[g] += 1

    role_fonts = {r: cnt.most_common(1)[0][0] for r, cnt in role_font_cnt.items() if cnt}
    role_type = {}
    for r, cnt in role_type_cnt.items():
        if cnt:
            fs, lh = cnt.most_common(1)[0][0]
            role_type[r] = {"fontSize": fs, "lineHeight": lh}

    non_state = {
        "dump.json", "stylesheets.json", "masks.json", "targets.json",
        "spec_data.json", "shots.json", "recording.json", "states.json",
    }
    states_summary = []
    for sp in sorted(work.glob("*.json")):
        if sp.name in non_state or sp.stem.endswith("-masks"):
            continue
        try:
            sd = json.loads(sp.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(sd, dict) or not isinstance(sd.get("state"), str) or not isinstance(sd.get("elements"), list):
            continue
        states_summary.append(f"- **{sd['state']}**: `{sd.get('action')}` on `{sd.get('selector')}` ({len(sd['elements'])} total DOM elements captured)")

    data = {
        "mode": "Link capture",
        "source": dump.get("url", ""),
        "viewport": f"{dump['viewport']['width']}x{dump['viewport']['height']} CSS px @ dsf {dump['viewport']['dsf']} (full {dump['page']['w']}x{dump['page']['h']} CSS px)",
        "page_bg": page_bg,
        "page_fg": page_fg,
        "interactive_accents": accent_cnt.most_common(6),
        "fonts": [f"{f['family']} ({f['weight']} {f['style']})" for f in dump.get("meta", {}).get("fonts", [])] or [k for k, _ in fonts_cnt.most_common(5)],
        "font_stacks": fonts_cnt.most_common(6),
        "role_fonts": role_fonts,
        "role_type": role_type,
        "bg_colors": bg_cnt.most_common(12),
        "fg_colors": fg_cnt.most_common(8),
        "border_colors": bd_cnt.most_common(6),
        "type_scale": type_scale.most_common(14),
        "radii": radii.most_common(8),
        "shadows": shadows.most_common(6),
        "gaps": gaps.most_common(8),
        "states": states_summary,
        "motion": [],
    }
    data["css_tokens"] = build_css_tokens(data)
    return data


def extract_from_images(work):
    if not work.is_dir():
        raise FileNotFoundError(f"workdir not found: {work}")
    rec = json.loads((work / "recording.json").read_text(encoding="utf-8-sig")) if (work / "recording.json").exists() else None
    shots_meta = json.loads((work / "shots.json").read_text(encoding="utf-8-sig")) if (work / "shots.json").exists() else None
    refs = sorted(
        work.glob("ref*.png"),
        key=lambda p: [(1, int(t)) if t.isdigit() else (0, t) for t in re.split(r"(\d+)", p.stem.lower()) if t],
    )
    if not rec and not shots_meta and not refs:
        raise FileNotFoundError(f"no dump.json, recording.json, shots.json, or ref*.png found in {work}")
    all_blocks, all_text, gradients = [], [], []
    color_areas = collections.Counter()
    text_colors = collections.Counter()
    fg_hex_cnt = collections.Counter()
    line_heights = collections.Counter()

    for i, rp in enumerate(refs):
        tmp_json = work / f"_spec_m{i}.json"
        subprocess.run([sys.executable, str(SCRIPTS / "measure.py"), str(rp), "--max-blocks", "60", "--json", str(tmp_json)], capture_output=True)
        if not tmp_json.exists():
            continue
        m = json.loads(tmp_json.read_text(encoding="utf-8"))
        tmp_json.unlink()
        for b in m.get("blocks", []):
            all_blocks.append(b)
            color_areas[b["color"]] += b["area"]
            if b.get("grad"):
                gradients.append((b["color"], b["grad"]))
        for t in m.get("text", []):
            all_text.append(t)
            text_colors[(t["fg"], t["bg"])] += 1
            fg_hex_cnt[t["fg"]] += 1
            line_heights[t["h"]] += 1

    motion = []
    if rec:
        for ev in rec.get("motion_events", []):
            motion.append(f"- `{ev['start_s']:.2f}s -> {ev['end_s']:.2f}s` ({ev['duration_ms']}ms): **{ev['kind']}** (peak frame diff `{ev['peak_diff_pct']}%`)")

    shot_count = max(len(refs), len(shots_meta.get("shots", [])) if shots_meta else 0)
    mode_name = "Screen Recording" if rec else ("Multi-Screenshot" if shot_count > 1 else "Screenshot")
    if rec:
        src_desc = rec.get("video") or (str(refs[0]) if refs else str(work))
        vp_desc = f"{rec['css_viewport']['width']}x{rec['css_viewport']['height']} CSS px @ dsf {rec['dsf']}"
        states_desc = [f"- **kf{k['index']}** (`t={k['time_s']}s`): scroll_y ~ `{k['est_scroll_y_css']} CSS px` (`{k['ref']}`)" for k in rec.get("keyframes", [])]
    elif shots_meta:
        shot_sources = [pathlib.Path(s["source"]).name for s in shots_meta.get("shots", []) if s.get("source")]
        src_desc = ", ".join(shot_sources) or (", ".join(r.name for r in refs) if refs else str(work))
        vp_desc = f"{shots_meta['css_viewport']['width']}x{shots_meta['css_viewport']['height']} CSS px @ dsf {shots_meta['dsf']}"
        states_desc = [
            f"- **#{s['index']} (`{s['ref']}`)**: `{s['kind']}` scroll_y=`{s['est_scroll_y_css']}` ({s['note']})"
            for s in shots_meta.get("shots", [])
        ]
    else:
        src_desc = ", ".join(r.name for r in refs)
        vp_desc = f"image(s) {[r.name for r in refs]}"
        states_desc = []

    data = {
        "mode": mode_name,
        "source": src_desc,
        "viewport": vp_desc,
        "fonts": ["Measured visually / pixel OCR height (see type scale below; verify font family on render)"],
        "font_stacks": [],
        "bg_colors": [(c, a) for c, a in color_areas.most_common(12)],
        "fg_colors": [(f"{fg} on {bg}", cnt) for (fg, bg), cnt in text_colors.most_common(8)],
        "fg_hexes": fg_hex_cnt.most_common(8),
        "border_colors": [],
        "gradients": sorted(set(gradients))[:8],
        "type_heights_px": line_heights.most_common(12),
        "states": states_desc,
        "motion": motion,
    }
    data["css_tokens"] = build_css_tokens(data)
    return data


def render_md(data):
    sec = 1
    src = " ".join(str(data.get("source") or "").split())
    ticks = "`" * (max((len(m) for m in re.findall(r"`+", src)), default=0) + 1)
    src_code = f"{ticks} {src} {ticks}" if len(ticks) > 1 else f"`{src}`"
    lines = [
        "# Design System Specification (`design.md`)",
        "",
        "> Generated directly from measured visual/DOM evidence (`antislop-pixel`). Unmeasured values are omitted rather than guessed.",
        "",
        f"## {sec}. Source & Canvas",
        f"- **Mode:** {data['mode']}",
        f"- **Source:** {src_code}",
        f"- **Viewport:** {data['viewport']}",
    ]

    css_tokens = data.get("css_tokens") or []
    if css_tokens:
        sec += 1
        lines.extend([
            "",
            f"## {sec}. CSS Tokens (`:root`)",
            "Ready-to-use custom properties derived strictly from the measured evidence below (unmeasured categories are omitted):",
            "",
            "```css",
            ":root {",
        ])
        for name, val in css_tokens:
            lines.append(f"  {name}: {val};")
        lines.extend(["}", "```"])

    sec += 1
    lines.extend([
        "",
        f"## {sec}. Color Palette (Measured)",
        "| Token / Hex | Role / Occurrence | Value |",
        "|---|---|---|",
    ])
    for c, n in data["bg_colors"]:
        lines.append(f"| Surface / Fill | observed ({n}) | `{c}` |")
    for c, n in data["fg_colors"]:
        lines.append(f"| Ink / Text | observed ({n}) | `{c}` |")
    for c, n in data.get("border_colors", []):
        lines.append(f"| Border | observed ({n}) | `{c}` |")
    for c, g in data.get("gradients", []):
        lines.append(f"| Gradient | base `{c}` | `{g}` |")

    sec += 1
    lines.extend(["", f"## {sec}. Typography", "**Loaded / Detected Fonts:** " + (", ".join(f"`{f}`" for f in data["fonts"][:8]) or "none"), ""])
    if data.get("type_scale"):
        lines.extend([
            "| Element | Font Size | Weight | Line Height | Letter Spacing | Count |",
            "|---|---|---|---|---|---|",
        ])
        for (tag, fs, fw, lh, ls), cnt in data["type_scale"]:
            lines.append(f"| `<{tag}>` | `{fs}` | `{fw}` | `{lh}` | `{ls}` | {cnt} |")
    elif data.get("type_heights_px"):
        lines.extend(["| Measured Cap/Ink Height (device px) | Count |", "|---|---|"])
        for h, cnt in data["type_heights_px"]:
            lines.append(f"| `{h}px` | {cnt} |")

    if data.get("radii") or data.get("shadows") or data.get("gaps"):
        sec += 1
        lines.extend(["", f"## {sec}. Layout, Radii, Elevation & Rhythm"])
        if data.get("radii"):
            lines.append("- **Border Radii:** " + ", ".join(f"`{r}` ({c}x)" for r, c in data["radii"]))
        if data.get("gaps"):
            lines.append("- **Flex/Grid Gaps:** " + ", ".join(f"`{g}` ({c}x)" for g, c in data["gaps"]))
        if data.get("shadows"):
            lines.append("- **Box Shadows:**")
            for sh, c in data["shadows"]:
                lines.append(f"  - ({c}x) `{sh}`")

    if data["states"] or data["motion"]:
        sec += 1
        lines.extend(["", f"## {sec}. States, Interactions & Motion"])
        lines.extend(data["states"] or ["- Base static state only"])
        if data["motion"]:
            lines.extend(["", "### Observed Transitions / Animations"])
            lines.extend(data["motion"])

    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir", help="folder with dump.json, recording.json, or ref*.png")
    ap.add_argument("--out", required=True, help="output path for design.md")
    ap.add_argument("--source-label", help="override the source label written into design.md")
    a = ap.parse_args()

    work = pathlib.Path(a.workdir)
    try:
        data = extract_from_link(work) if (work / "dump.json").exists() else extract_from_images(work)
    except FileNotFoundError as exc:
        sys.exit(f"error: {exc}")
    if a.source_label and a.source_label.strip():
        data["source"] = " ".join(a.source_label.split())
    (work / "spec_data.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    out_path = pathlib.Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_md(data), encoding="utf-8")
    print(
        f"wrote {out_path} ({len(data.get('css_tokens', []))} :root tokens, "
        f"{len(data['bg_colors'])} surface colors, {len(data['fg_colors'])} ink tones, "
        f"{len(data.get('type_scale') or data.get('type_heights_px', []))} type entries)"
    )


if __name__ == "__main__":
    main()
