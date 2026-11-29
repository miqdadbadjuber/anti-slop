"""Extract measured design tokens (colors, typography, radii, shadows, spacing, states, motion) into design.md.

Usage:
  python scripts/spec.py <workdir> --out design.md [--source-label "..."]

Supports inputs already extracted in <workdir>:
  - Link mode: dump.json (+ state*.json)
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


def normalize_color(val):
    if not val or val in ("rgba(0, 0, 0, 0)", "transparent"):
        return None
    m = re.match(r"rgb\(\s*(\d+),\s*(\d+),\s*(\d+)\s*\)", val)
    if m:
        return "#%02x%02x%02x" % (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return val


def extract_from_link(work):
    dump = json.loads((work / "dump.json").read_text(encoding="utf-8-sig"))
    els = dump["elements"]
    bg_cnt = collections.Counter()
    fg_cnt = collections.Counter()
    bd_cnt = collections.Counter()
    fonts_cnt = collections.Counter()
    type_scale = collections.Counter()
    radii = collections.Counter()
    shadows = collections.Counter()
    gaps = collections.Counter()

    for e in els:
        b = e["box"]
        if b["w"] == 0 and b["h"] == 0:
            continue
        st = e["style"]
        bg = normalize_color(st.get("backgroundColor"))
        fg = normalize_color(st.get("color"))
        bd = normalize_color(st.get("borderTopColor")) if st.get("borderTopStyle") not in (None, "none") else None
        if bg:
            bg_cnt[bg] += 1
        if fg and e.get("text"):
            fg_cnt[fg] += 1
        if bd:
            bd_cnt[bd] += 1
        if st.get("fontFamily"):
            fonts_cnt[st["fontFamily"]] += 1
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

    states_summary = []
    for sp in sorted(work.glob("state*.json")):
        if sp.stem.endswith("-masks"):
            continue
        sd = json.loads(sp.read_text(encoding="utf-8-sig"))
        if not isinstance(sd, dict):
            continue
        states_summary.append(f"- **{sd.get('state', sp.stem)}**: `{sd.get('action')}` on `{sd.get('selector')}` ({len(sd.get('elements', []))} total DOM elements captured)")

    return {
        "mode": "Link capture",
        "source": dump.get("url", ""),
        "viewport": f"{dump['viewport']['width']}x{dump['viewport']['height']} CSS px @ dsf {dump['viewport']['dsf']} (full {dump['page']['w']}x{dump['page']['h']} CSS px)",
        "fonts": [f"{f['family']} ({f['weight']} {f['style']})" for f in dump.get("meta", {}).get("fonts", [])] or [k for k, _ in fonts_cnt.most_common(5)],
        "font_stacks": fonts_cnt.most_common(6),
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


def extract_from_images(work):
    rec = json.loads((work / "recording.json").read_text(encoding="utf-8-sig")) if (work / "recording.json").exists() else None
    shots_meta = json.loads((work / "shots.json").read_text(encoding="utf-8-sig")) if (work / "shots.json").exists() else None
    refs = sorted(
        work.glob("ref*.png"),
        key=lambda p: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p.stem.lower()) if t],
    )
    all_blocks, all_text, gradients = [], [], []
    color_areas = collections.Counter()
    text_colors = collections.Counter()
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
            line_heights[t["h"]] += 1

    motion = []
    if rec:
        for ev in rec.get("motion_events", []):
            motion.append(f"- `{ev['start_s']:.2f}s -> {ev['end_s']:.2f}s` ({ev['duration_ms']}ms): **{ev['kind']}** (peak frame diff `{ev['peak_diff_pct']}%`)")

    mode_name = "Screen Recording" if rec else ("Multi-Screenshot" if len(refs) > 1 else "Screenshot")
    if rec:
        src_desc = rec.get("video", str(refs[0]))
        vp_desc = f"{rec['css_viewport']['width']}x{rec['css_viewport']['height']} CSS px @ dsf {rec['dsf']}"
        states_desc = [f"- **kf{k['index']}** (`t={k['time_s']}s`): scroll_y ~ `{k['est_scroll_y_css']} CSS px` (`{k['ref']}`)" for k in rec.get("keyframes", [])]
    elif shots_meta:
        src_desc = ", ".join(pathlib.Path(s["source"]).name for s in shots_meta.get("shots", []))
        vp_desc = f"{shots_meta['css_viewport']['width']}x{shots_meta['css_viewport']['height']} CSS px @ dsf {shots_meta['dsf']}"
        states_desc = [
            f"- **#{s['index']} (`{s['ref']}`)**: `{s['kind']}` scroll_y=`{s['est_scroll_y_css']}` ({s['note']})"
            for s in shots_meta.get("shots", [])
        ]
    else:
        src_desc = ", ".join(r.name for r in refs)
        vp_desc = f"image(s) {[r.name for r in refs]}"
        states_desc = []

    return {
        "mode": mode_name,
        "source": src_desc,
        "viewport": vp_desc,
        "fonts": ["Measured visually / pixel OCR height (see type scale below; verify font family on render)"],
        "font_stacks": [],
        "bg_colors": [(c, a) for c, a in color_areas.most_common(12)],
        "fg_colors": [(f"{fg} on {bg}", cnt) for (fg, bg), cnt in text_colors.most_common(8)],
        "border_colors": [],
        "gradients": sorted(set(gradients))[:8],
        "type_heights_px": line_heights.most_common(12),
        "states": states_desc,
        "motion": motion,
    }


def render_md(data):
    lines = [
        "# Design System Specification (`design.md`)",
        "",
        "> Generated directly from measured visual/DOM evidence (`antislop-pixel`). Unmeasured values are omitted rather than guessed.",
        "",
        "## 1. Source & Canvas",
        f"- **Mode:** {data['mode']}",
        f"- **Source:** `{data['source']}`",
        f"- **Viewport:** {data['viewport']}",
        "",
        "## 2. Color Palette (Measured)",
        "| Token / Hex | Role / Occurrence | Value |",
        "|---|---|---|",
    ]
    for c, n in data["bg_colors"]:
        lines.append(f"| Surface / Fill | observed ({n}) | `{c}` |")
    for c, n in data["fg_colors"]:
        lines.append(f"| Ink / Text | observed ({n}) | `{c}` |")
    for c, n in data.get("border_colors", []):
        lines.append(f"| Border | observed ({n}) | `{c}` |")
    for c, g in data.get("gradients", []):
        lines.append(f"| Gradient | base `{c}` | `{g}` |")

    lines.extend(["", "## 3. Typography", "**Loaded / Detected Fonts:** " + (", ".join(f"`{f}`" for f in data["fonts"][:8]) or "none"), ""])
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
        lines.extend(["", "## 4. Layout, Radii, Elevation & Rhythm"])
        if data.get("radii"):
            lines.append("- **Border Radii:** " + ", ".join(f"`{r}` ({c}x)" for r, c in data["radii"]))
        if data.get("gaps"):
            lines.append("- **Flex/Grid Gaps:** " + ", ".join(f"`{g}` ({c}x)" for g, c in data["gaps"]))
        if data.get("shadows"):
            lines.append("- **Box Shadows:**")
            for sh, c in data["shadows"]:
                lines.append(f"  - ({c}x) `{sh}`")

    if data["states"] or data["motion"]:
        lines.extend(["", "## 5. States, Interactions & Motion"])
        lines.extend(data["states"] or ["- Base static state only"])
        if data["motion"]:
            lines.extend(["", "### Observed Transitions / Animations"])
            lines.extend(data["motion"])

    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir", help="folder with dump.json, recording.json, or ref*.png")
    ap.add_argument("--out", required=True, help="output path for design.md")
    a = ap.parse_args()

    work = pathlib.Path(a.workdir)
    data = extract_from_link(work) if (work / "dump.json").exists() else extract_from_images(work)
    (work / "spec_data.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    out_path = pathlib.Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_md(data), encoding="utf-8")
    print(f"wrote {out_path} ({len(data['bg_colors'])} surface colors, {len(data['fg_colors'])} ink tones, {len(data.get('type_scale') or data.get('type_heights_px', []))} type entries)")


if __name__ == "__main__":
    main()
