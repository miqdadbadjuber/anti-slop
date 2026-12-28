"""Compare a reference screenshot with a rendered one, as numbers.

Usage:
  python scripts/diff.py ref.png out.png [--masks masks.json] [--grid 6x4] [--tol 12] [--target 1.0] [--scale 1.0] [--png diff.png] [--fail-exit]

masks.json (device px): [{"name": "logo", "x": 20, "y": 12, "w": 120, "h": 32}, ...]
A pixel is a mismatch when |dR|+|dG|+|dB| > --tol. Masked pixels are excluded.
Full-scale masked mismatch decides PASS/FAIL; --scale 0.5 is diagnostic only.
"""
import argparse
import json
import math
import pathlib
import re
import sys

import numpy as np
from PIL import Image


def main(argv=None, *, diagnostic=False):
    ap = argparse.ArgumentParser()
    ap.add_argument("ref")
    ap.add_argument("out")
    ap.add_argument("--masks")
    ap.add_argument("--grid", default="6x4", help="ROWSxCOLS")
    ap.add_argument("--tol", type=int, default=12)
    ap.add_argument("--target", type=float, default=1.0, help="pass when masked mismatch <= this %%")
    ap.add_argument("--scale", type=float, default=1.0, help="downsample factor; full scale (1.0) decides the gate")
    ap.add_argument("--png")
    ap.add_argument("--fail-exit", action="store_true", help="exit 1 when diff exceeds --target")
    a = ap.parse_args(argv)

    if not math.isfinite(a.scale) or a.scale <= 0:
        ap.error(f"--scale must be a positive finite number, got {a.scale!r}")
    grid_match = re.fullmatch(r"\s*(\d+)\s*x\s*(\d+)\s*", a.grid, re.I)
    if not grid_match:
        ap.error(f"--grid expects ROWSxCOLS (positive integers), got {a.grid!r}")
    rows, cols = int(grid_match.group(1)), int(grid_match.group(2))
    if rows <= 0 or cols <= 0:
        ap.error(f"--grid expects positive ROWSxCOLS, got {a.grid!r}")

    with Image.open(a.ref) as raw:
        ref_img = raw.convert("RGB")
    with Image.open(a.out) as raw:
        out_img = raw.convert("RGB")
    if ref_img.size != out_img.size:
        print(f"SIZE MISMATCH: reference {ref_img.width}x{ref_img.height} vs render {out_img.width}x{out_img.height}. Fix the canvas (Step 1) first.", file=sys.stderr)
        return 1

    masks = json.loads(pathlib.Path(a.masks).read_text(encoding="utf-8-sig")) if a.masks else []
    keep = _keep_mask(masks, *ref_img.size)
    args = (ref_img, out_img, keep, len(masks), rows, cols, a.tol, a.target)
    passed = _report(*args, a.scale, a.png)
    if diagnostic:
        _report(*args, 0.5, None)
    return int(a.fail_exit and not passed)


def _keep_mask(masks, W, H):
    keep = np.ones((H, W), dtype=bool)
    # Clamp endpoints to [0, W/H] so off-screen masks never wrap around NumPy negative indices.
    for m in masks:
        if m["w"] <= 0 or m["h"] <= 0:
            continue
        x0, y0 = max(0, int(m["x"])), max(0, int(m["y"]))
        x1, y1 = max(0, min(W, int(m["x"] + m["w"]))), max(0, min(H, int(m["y"] + m["h"])))
        if x1 > x0 and y1 > y0:
            keep[y0:y1, x0:x1] = False
    return keep


def _report(ref_img, out_img, keep, mask_count, rows, cols, tol, target, scale, png):
    W, H = ref_img.size
    if scale != 1.0:
        sw, sh = max(1, round(W * scale)), max(1, round(H * scale))
        ref_img = ref_img.resize((sw, sh), Image.BOX)
        out_img = out_img.resize((sw, sh), Image.BOX)
        masked = Image.fromarray(((~keep) * 255).astype(np.uint8)).resize((sw, sh), Image.BOX)
        keep = np.asarray(masked) == 0
        W, H = sw, sh

    ref = np.asarray(ref_img, dtype=np.int16)
    out = np.asarray(out_img, dtype=np.int16)
    bad = np.abs(ref - out).sum(axis=2) > tol

    raw = bad.mean() * 100
    masked_pct = (bad & keep).sum() / max(keep.sum(), 1) * 100
    # With every pixel masked there is nothing left to compare, so 0% mismatch would be a false PASS.
    compared = bool(keep.any())
    passed = compared and masked_pct <= target
    masked_text = f"{masked_pct:.2f}%" if compared else "N/A"
    print(f"canvas {W}x{H} at scale {scale} | raw {raw:.2f}% | masked {masked_text} | masks {mask_count} ({100 - keep.mean() * 100:.1f}% excluded)")
    if not compared:
        print("FAIL (the masks cover the whole canvas, so no pixel was compared)")
    else:
        print("PASS" if passed else f"FAIL (target {target}% at scale {scale})")

    cells = []
    for r in range(rows):
        for c in range(cols):
            y0, y1 = r * H // rows, (r + 1) * H // rows
            x0, x1 = c * W // cols, (c + 1) * W // cols
            k = keep[y0:y1, x0:x1].sum()
            if k:
                cells.append(((bad[y0:y1, x0:x1] & keep[y0:y1, x0:x1]).sum() / k * 100, x0, y0, x1 - x0, y1 - y0))
    print("worst cells (mismatch %, box x,y,w,h at scale):")
    for pct, x, y, w, h in sorted(cells, reverse=True)[:5]:
        print(f"  {pct:5.2f}%  x={x} y={y} w={w} h={h}")

    if png:
        pathlib.Path(png).parent.mkdir(parents=True, exist_ok=True)
        shown = (ref * 0.35 + 255 * 0.65).astype(np.uint8)
        shown[bad & keep] = (255, 0, 0)
        Image.fromarray(shown).save(png)
        print(f"diff image: {png}")
    return passed


if __name__ == "__main__":
    sys.exit(main())
