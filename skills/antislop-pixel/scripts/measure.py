"""Measure a screenshot as numbers: flat-color blocks, text lines, and design tokens.

Usage:
  python scripts/measure.py ref.png [--crop x,y,w,h --save-crop page.png [--crop-only]] [--json out.json]
  python scripts/measure.py ref.png --compare out.png [--masks masks.json]

One image: prints BLOCKS (flat-color regions: box, color) and TEXT (OCR lines: box, text, colors).
--compare: matches the reference's blocks and text lines against the render's and prints offsets.
dx/dy/dw/dh are render minus reference. Text "ratio" is reference width / render width.
With --masks, masked logo/photo/scrollbar regions are excluded from block/text comparison.

OCR uses pytesseract + Tesseract when installed, or built-in Windows OCR
(Windows.Media.Ocr) via Python WinRT bindings on Windows.
"""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
import difflib
import hashlib
import json
import os
import pathlib
import re
import stat
import statistics
import sys
import tempfile

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

EDGE_TOL = 9
INK_DIST = 90
MAX_CACHE_BYTES = 8 * 1024 * 1024
BLOCK_COLOR_TOL = 45
STRUCT_BLOCK_COLOR_TOL = 75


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


def load(path, crop=None):
    with Image.open(path) as raw:
        im = raw.convert("RGB")
    if crop:
        x, y, w, h = crop
        im = im.crop((x, y, x + w, y + h))
    return im


def parse_crop(raw, image_size=None):
    """Parse and validate an x,y,w,h crop string against optional (width, height) bounds."""
    parts = [p.strip() for p in str(raw).split(",")]
    if len(parts) != 4 or not all(re.fullmatch(r"[+-]?\d+", p) for p in parts):
        raise ValueError(f"--crop expects x,y,w,h (4 comma-separated integers), got {raw!r}")
    cx, cy, cw, ch = (int(p) for p in parts)
    if cx < 0 or cy < 0:
        raise ValueError(f"--crop origin x,y must be >= 0, got {cx},{cy}")
    if cw <= 0 or ch <= 0:
        raise ValueError(f"--crop size w,h must be > 0, got {cw}x{ch}")
    if image_size is not None:
        iw, ih = image_size
        if cx + cw > iw or cy + ch > ih:
            raise ValueError(f"--crop {cx},{cy},{cw},{ch} exceeds image bounds {iw}x{ih}")
    return (cx, cy, cw, ch)


def hexc(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v)))) for v in c)


def load_masks(path):
    if not path:
        return []
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8-sig"))


def in_masks(box, masks, pad=2):
    if not masks:
        return False
    cx = box["x"] + box["w"] / 2.0
    cy = box["y"] + box["h"] / 2.0
    for m in masks:
        if (m["x"] - pad) <= cx <= (m["x"] + m["w"] + pad) and (m["y"] - pad) <= cy <= (m["y"] + m["h"] + pad):
            return True
    return False


def find_blocks(im, min_area, max_blocks):
    a = np.asarray(im, dtype=np.int16)
    H, W = a.shape[:2]
    dx = np.abs(a[:, 1:] - a[:, :-1]).sum(axis=2) > EDGE_TOL
    dy = np.abs(a[1:, :] - a[:-1, :]).sum(axis=2) > EDGE_TOL
    edge = np.zeros((H, W), dtype=bool)
    edge[:, 1:] |= dx
    edge[:, :-1] |= dx
    edge[1:, :] |= dy
    edge[:-1, :] |= dy
    labels, _ = ndimage.label(~edge)
    sizes = np.bincount(labels.ravel())
    blocks = []
    for i, sl in enumerate(ndimage.find_objects(labels), start=1):
        if sl is None or sizes[i] < min_area:
            continue
        ys, xs = sl
        mask = labels[sl] == i
        sub = a[sl]
        mean = sub[mask].mean(axis=0)
        h, w = mask.shape
        horizontal = w >= h
        n = max(1, int((w if horizontal else h) * 0.04))
        first = sub[:, :n][mask[:, :n]] if horizontal else sub[:n][mask[:n]]
        last = sub[:, -n:][mask[:, -n:]] if horizontal else sub[-n:][mask[-n:]]
        grad = ""
        if len(first) and len(last):
            f, l = first.mean(axis=0), last.mean(axis=0)
            if np.abs(f - l).max() >= 10:
                grad = f"{hexc(f)} -> {hexc(l)} ({'left-right' if horizontal else 'top-bottom'})"
        x0, y0 = max(0, xs.start - 1), max(0, ys.start - 1)
        x1, y1 = min(W, xs.stop + 1), min(H, ys.stop + 1)
        blocks.append(dict(
            x=x0, y=y0, w=x1 - x0, h=y1 - y0, area=int(sizes[i]),
            fill=sizes[i] / max((x1 - x0) * (y1 - y0), 1),
            mean=mean, color=hexc(mean), grad=grad,
        ))
    blocks.sort(key=lambda b: -b["area"])
    if max_blocks is None:
        return blocks, 0
    dropped = max(0, len(blocks) - max_blocks)
    blocks = sorted(blocks[:max_blocks], key=lambda b: (b["y"], b["x"]))
    return blocks, dropped


def _background(sub):
    # Putting red first preserves np.unique's lexicographic tie break.
    r, g, b = (sub.astype(np.int16, copy=False) // 8).reshape(-1, 3).T
    mode = int(np.bincount((r << 10) | (g << 5) | b).argmax())
    return np.array([mode >> 10, (mode >> 5) & 31, mode & 31], dtype=np.int16) * 8 + 4


def _ink(pixels, box):
    x, y, w, h = box
    pad = 2
    x0, y0 = max(0, x - pad), max(0, y - pad)
    sub = pixels[y0:max(0, y + h + pad), x0:max(0, x + w + pad)]
    if sub.size == 0:
        return None
    bg = _background(sub)
    dist = np.abs(sub - bg).sum(axis=2)
    ys, xs = np.where(dist > INK_DIST)
    if len(xs) == 0:
        return None
    strong = dist >= 0.7 * dist.max()
    fg = sub[strong].mean(axis=0)
    return dict(
        x=x0 + int(xs.min()), y=y0 + int(ys.min()),
        w=int(xs.max() - xs.min() + 1), h=int(ys.max() - ys.min() + 1),
        fg=hexc(fg), bg=hexc(bg),
    )


def _group_words_to_lines(words):
    words.sort(key=lambda w: w[2] + w[4] / 2)
    rows = []
    for w in words:
        cy = w[2] + w[4] / 2
        for r in rows:
            if abs(cy - r["cy"]) < 0.5 * min(w[4], r["h"]):
                r["words"].append(w)
                r["cy"] = sum(x[2] + x[4] / 2 for x in r["words"]) / len(r["words"])
                r["h"] = statistics.median(x[4] for x in r["words"])
                break
        else:
            rows.append({"cy": cy, "h": w[4], "words": [w]})
    lines = []
    for r in rows:
        cur = []
        for w in sorted(r["words"], key=lambda x: x[1]):
            if cur and w[1] - (cur[-1][1] + cur[-1][3]) > 0.9 * max(r["h"], 1):
                lines.append(cur)
                cur = []
            cur.append(w)
        if cur:
            lines.append(cur)
    out = []
    for ln in lines:
        while len(ln) > 1 and len(ln[0][0]) <= 2 and len(ln[1][0]) >= 3 and not ln[0][0].isalpha():
            ln = ln[1:]
        text = " ".join(w[0] for w in ln)
        if len(re.findall(r"[A-Za-z0-9]", text)) < 3:
            continue
        x0 = min(w[1] for w in ln)
        y0 = min(w[2] for w in ln)
        x1 = max(w[1] + w[3] for w in ln)
        y1 = max(w[2] + w[4] for w in ln)
        out.append((text, (int(round(x0)), int(round(y0)), max(1, int(round(x1 - x0))), max(1, int(round(y1 - y0))))))
    return out


def _ocr_tesseract(im, scale=2):
    import pytesseract
    from pytesseract import Output
    big = im.resize((im.width * scale, im.height * scale), Image.LANCZOS)
    d = pytesseract.image_to_data(big, config="--psm 11", output_type=Output.DICT)
    words = []
    for i, t in enumerate(d["text"]):
        t = t.strip()
        conf = float(d["conf"][i])
        short = len(re.findall(r"[A-Za-z0-9]", t)) <= 2
        if t and conf >= (75 if short else 30):
            words.append([t, d["left"][i] / scale, d["top"][i] / scale, d["width"][i] / scale, d["height"][i] / scale])
    return _group_words_to_lines(words)


async def _ocr_winrt_async(im, scale=2):
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.graphics.imaging import SoftwareBitmap, BitmapPixelFormat
    from winrt.windows.storage.streams import DataWriter

    eng = OcrEngine.try_create_from_user_profile_languages()
    if eng is None:
        return None
    bw, bh = im.width * scale, im.height * scale
    max_dim = getattr(OcrEngine, "max_image_dimension", 0) or 0
    if max_dim and max(bw, bh) > max_dim:
        shrink = max(1.0, (max_dim - 2) / max(im.width, im.height))
        bw = max(1, int(round(im.width * shrink)))
        bh = max(1, int(round(im.height * shrink)))
    big = im.resize((bw, bh), Image.LANCZOS).convert("RGBA")
    writer = DataWriter()
    writer.write_bytes(big.tobytes())
    buf = writer.detach_buffer()
    bmp = SoftwareBitmap.create_copy_from_buffer(buf, BitmapPixelFormat.RGBA8, big.width, big.height)
    res = await eng.recognize_async(bmp)
    sx, sy = bw / im.width, bh / im.height
    words = []
    for ln in res.lines:
        for w in ln.words:
            t = (w.text or "").strip()
            if not t:
                continue
            r = w.bounding_rect
            words.append([t, r.x / sx, r.y / sy, r.width / sx, r.height / sy])
    return _group_words_to_lines(words)


def _ocr_winrt(im, scale=2):
    if sys.platform != "win32":
        return None
    try:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(_ocr_winrt_async(im, scale=scale))
        # Playwright owns the batch thread's event loop.
        with ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, _ocr_winrt_async(im, scale=scale)).result()
    except Exception:
        return None


def _ocr_backend():
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        return "tesseract"
    except Exception:
        return "winrt" if sys.platform == "win32" else "none"


def find_text(im):
    backend = _ocr_backend()
    if backend == "none":
        return None, backend
    pixels = np.asarray(im, dtype=np.int16)
    found, covered = [], []

    def add(lines, source):
        if not lines:
            return
        for text, box in lines:
            cx, cy = box[0] + box[2] / 2, box[1] + box[3] / 2
            if source == "inv" and any(b[0] <= cx <= b[0] + b[2] and b[1] <= cy <= b[1] + b[3] for b in covered):
                continue
            ink = _ink(pixels, box)
            if ink and 5 <= ink["h"] <= 120:
                ink["text"] = text
                found.append(ink)
                covered.append((ink["x"], ink["y"], ink["w"], ink["h"]))

    if backend == "tesseract":
        with ThreadPoolExecutor(max_workers=2) as pool:
            normal, inverted = pool.map(_ocr_tesseract, (im, ImageOps.invert(im)))
        add(normal, "normal")
        add(inverted, "inv")
    else:
        normal = _ocr_winrt(im)
        if normal is None:
            return None, "none"
        add(normal, "normal")
        add(_ocr_winrt(ImageOps.invert(im)), "inv")

    found.sort(key=lambda t: (t["y"], t["x"]))
    return found, backend


def norm(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())


def iou(a, b):
    x0, y0 = max(a["x"], b["x"]), max(a["y"], b["y"])
    x1, y1 = min(a["x"] + a["w"], b["x"] + b["w"]), min(a["y"] + a["h"], b["y"] + b["h"])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    return inter / max(a["w"] * a["h"] + b["w"] * b["h"] - inter, 1)


def show_blocks(blocks, dropped):
    print(f"BLOCKS ({len(blocks)} flat-color regions, x y w h | fill | color):")
    for b in blocks:
        extra = f"  gradient {b['grad']}" if b["grad"] else ""
        print(f"  {b['x']:5d} {b['y']:5d} {b['w']:5d} {b['h']:5d} | {b['fill']:.2f} | {b['color']}{extra}")
    if dropped:
        print(f"  ({dropped} smaller blocks not shown; raise --max-blocks to see them)")


def show_text(lines, backend):
    if lines is None:
        print("TEXT: skipped (no OCR backend available). Read the text from the image instead.")
        return
    tag = " [Windows OCR]" if backend == "winrt" else ""
    print(f"TEXT ({len(lines)} lines{tag}, x y w h | text | ink on background):")
    for t in lines:
        print(f"  {t['x']:5d} {t['y']:5d} {t['w']:5d} {t['h']:4d} | {t['text']} | {t['fg']} on {t['bg']}")


def _box_lacks_ref_ink(ref_arr, box):
    # Return True only when ref_arr has flat empty background at box (no muted/compressed glyph ink).
    if ref_arr is None:
        return True
    H, W = ref_arr.shape[:2]
    x0, y0 = max(0, box["x"] - 2), max(0, box["y"] - 2)
    x1, y1 = min(W, box["x"] + box["w"] + 2), min(H, box["y"] + box["h"] + 2)
    if x1 <= x0 or y1 <= y0:
        return True
    sub = ref_arr[y0:y1, x0:x1]
    bg = _background(sub)
    ink_px = int((np.abs(sub - bg).sum(axis=2) > 36).sum())
    return ink_px < max(12, int(sub.shape[0] * sub.shape[1] * 0.02))


def _patch_pixel_close(ref_arr, out_arr, r, o):
    if ref_arr is None or out_arr is None or ref_arr.shape != out_arr.shape:
        return False
    H, W = ref_arr.shape[:2]
    x0 = max(0, min(r["x"], o["x"]) - 2)
    y0 = max(0, min(r["y"], o["y"]) - 2)
    x1 = min(W, max(r["x"] + r["w"], o["x"] + o["w"]) + 2)
    y1 = min(H, max(r["y"] + r["h"], o["y"] + o["h"]) + 2)
    if x1 <= x0 or y1 <= y0:
        return False
    d = np.abs(ref_arr[y0:y1, x0:x1] - out_arr[y0:y1, x0:x1]).max(axis=2)
    return float((d <= 12).mean()) >= 0.99


def compare(ref_blocks, out_blocks, ref_text, out_text, backend, masks, top, ref_arr=None, out_arr=None, offline=False):
    if masks:
        ref_blocks = [b for b in ref_blocks if not in_masks(b, masks)]
        out_blocks = [b for b in out_blocks if not in_masks(b, masks)]
        if ref_text is not None:
            ref_text = [t for t in ref_text if not in_masks(t, masks)]
        if out_text is not None:
            out_text = [t for t in out_text if not in_masks(t, masks)]

    text_outliers = 0
    struct_text_outliers = 0
    med_ratio = 1.0
    if ref_text is not None and out_text is not None:
        rows, used, missing = [], set(), []
        for r in ref_text:
            key = norm(r["text"])
            if len(key) < 2:
                continue
            cands = [
                (j, o) for j, o in enumerate(out_text)
                if j not in used and abs(o["x"] - r["x"]) <= 250 and abs(o["y"] - r["y"]) <= 80
                and (norm(o["text"]) == key or difflib.SequenceMatcher(None, norm(o["text"]), key).ratio() >= 0.85)
            ]
            if not cands:
                missing.append(r)
                continue
            j, o = min(cands, key=lambda c: abs(c[1]["x"] - r["x"]) + abs(c[1]["y"] - r["y"]))
            used.add(j)
            rows.append((r, o))
        extra_idxs = [j for j in range(len(out_text)) if j not in used and len(norm(out_text[j]["text"])) >= 2]
        # Reconcile faint/scrim OCR artifacts sitting at the exact same pixel-identical box
        still_missing = []
        used_extra = set()
        for r in missing:
            nr = norm(r["text"])
            matched_e = None
            for ej in extra_idxs:
                if ej in used_extra:
                    continue
                o = out_text[ej]
                no = norm(o["text"])
                if abs(r["x"] - o["x"]) <= 2 and abs(r["y"] - o["y"]) <= 2 and nr[:3] == no[:3] and _patch_pixel_close(ref_arr, out_arr, r, o):
                    matched_e = ej
                    break
            if matched_e is not None:
                used_extra.add(matched_e)
                rows.append((r, out_text[matched_e]))
            else:
                still_missing.append(r)
        missing = still_missing
        extra = [out_text[j] for j in extra_idxs if j not in used_extra]
        exact_ratios = [r["w"] / o["w"] for r, o in rows if r["w"] >= 40 and o["w"] > 0 and norm(r["text"]) == norm(o["text"])]
        ratios = exact_ratios or [r["w"] / o["w"] for r, o in rows if r["w"] >= 40 and o["w"] > 0]
        tag = " [Windows OCR]" if backend == "winrt" else ""
        print(f"TEXT{tag}: {len(rows)} lines matched, {len(missing)} missing in render, {len(extra)} extra in render")
        if ratios:
            med_ratio = statistics.median(ratios)
            hint = "render text is too small" if med_ratio > 1.03 else "render text is too large" if med_ratio < 0.97 else "text size is about right"
            print(f"  median width ratio (reference / render) = {med_ratio:.3f}: {hint}. Multiply font-sizes by {med_ratio:.2f}.")
        for r, o in rows:
            ratio = r["w"] / max(o["w"], 1)
            dx, dy = abs(o["x"] - r["x"]), abs(o["y"] - r["y"])
            ocr_box_artifact = (
                dx <= 1 and dy <= 1 and abs(o["h"] - r["h"]) <= 1
                and _patch_pixel_close(ref_arr, out_arr, r, o)
            )
            if (r["w"] >= 40 and not ocr_box_artifact and (ratio < 0.98 or ratio > 1.02)) or dx > 1 or dy > 1:
                text_outliers += 1
            if (r["w"] >= 40 and (ratio < 0.92 or ratio > 1.08)) or dx > 4 or dy > 4:
                struct_text_outliers += 1
        text_outliers += len(missing) + len(extra)
        # In offline fallback-font mode, ignore token-split sub-tokens covered by an aligned line on the other side.
        real_missing = []
        for r in missing:
            nr = norm(r["text"])
            if len(nr) < 4:
                continue
            covered = any(abs(o["y"] - r["y"]) <= 8 and nr in norm(o["text"]) for o in out_text)
            if not covered:
                real_missing.append(r)
        real_extra = []
        for o in extra:
            no = norm(o["text"])
            if len(no) < 4:
                continue
            band = sorted([r for r in ref_text if abs(r["y"] - o["y"]) <= 8], key=lambda r: r["x"])
            band_norm = "".join(norm(r["text"]) for r in band)
            x_band = [r for r in band if r["x"] + r["w"] >= o["x"] - 16 and r["x"] <= o["x"] + o["w"] + 16]
            x_norm = "".join(norm(r["text"]) for r in x_band)
            covered = (
                any(no in norm(r["text"]) for r in band)
                or (bool(band_norm) and no in band_norm)
                or (bool(x_norm) and difflib.SequenceMatcher(None, no, x_norm).ratio() >= 0.85)
            )
            if not covered and _box_lacks_ref_ink(ref_arr, o):
                real_extra.append(o)
        struct_text_outliers += len(real_missing) + len(real_extra)
        if len(ratios) >= 3 and (med_ratio < 0.96 or med_ratio > 1.04):
            struct_text_outliers += 1
        rows.sort(key=lambda p: -max(abs(p[1]["x"] - p[0]["x"]), abs(p[1]["y"] - p[0]["y"]), abs(p[1]["w"] - p[0]["w"])))
        print(f"  worst {min(top, len(rows))} (text | dx dy dw dh | ratio):")
        for r, o in rows[:top]:
            print(f"    {r['text'][:30]:30s} | {o['x'] - r['x']:+5d} {o['y'] - r['y']:+5d} {o['w'] - r['w']:+5d} {o['h'] - r['h']:+4d} | {r['w'] / max(o['w'], 1):.2f}")
        for r in missing[:top]:
            print(f"    MISSING in render: {r['text'][:40]} at x={r['x']} y={r['y']}")
        for o in extra[:top]:
            print(f"    EXTRA in render:   {o['text'][:40]} at x={o['x']} y={o['y']}")
    else:
        print("TEXT: not compared (no OCR backend available).")

    rows, unmatched = [], []
    for r in ref_blocks:
        best = max(out_blocks, key=lambda o: iou(r, o), default=None)
        if best is None or iou(r, best) < 0.3:
            unmatched.append(r)
            continue
        cd = int(np.abs(r["mean"] - best["mean"]).sum())
        rows.append((r, best, cd))
    block_outliers = len(unmatched)
    struct_block_outliers = len(unmatched)
    for r, o, cd in rows:
        drift = max(abs(o["x"] - r["x"]), abs(o["y"] - r["y"]), abs(o["w"] - r["w"]), abs(o["h"] - r["h"]))
        if drift > 1 or cd > BLOCK_COLOR_TOL:
            block_outliers += 1
        if drift > 3 or cd > STRUCT_BLOCK_COLOR_TOL:
            struct_block_outliers += 1
    print(f"BLOCKS: {len(rows)} matched, {len(unmatched)} reference blocks with no match in render")
    rows.sort(key=lambda p: -(max(abs(p[1]["x"] - p[0]["x"]), abs(p[1]["y"] - p[0]["y"]),
                                  abs(p[1]["w"] - p[0]["w"]), abs(p[1]["h"] - p[0]["h"])) + p[2] / 8))
    print(f"  worst {min(top, len(rows))} (reference box | dx dy dw dh | color change):")
    for r, o, cd in rows[:top]:
        print(f"    {r['x']:5d} {r['y']:5d} {r['w']:5d} {r['h']:5d} | {o['x'] - r['x']:+4d} {o['y'] - r['y']:+4d} {o['w'] - r['w']:+4d} {o['h'] - r['h']:+4d} | {cd:3d}  ref {r['color']} render {o['color']}")
    for r in unmatched[:top]:
        print(f"    NO MATCH: {r['x']} {r['y']} {r['w']} {r['h']} {r['color']}")
    print(f"COMPARE_SUMMARY: block_outliers={block_outliers} text_outliers={text_outliers} structural_block={struct_block_outliers} structural_text={struct_text_outliers} median_ratio={med_ratio:.3f} ocr_backend={backend}")
    if offline:
        return struct_block_outliers, struct_text_outliers
    return block_outliers, text_outliers


def _cache_entry(work, path):
    folder = pathlib.Path(work) / ".measure-cache"
    try:
        folder.mkdir(exist_ok=True, mode=0o700)
        info = folder.lstat()
        if not stat.S_ISDIR(info.st_mode) or folder.resolve().parent != folder.parent.resolve():
            return None
        if os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077):
            return None
        return folder / (hashlib.sha256(os.fsencode(path)).hexdigest() + ".json")
    except OSError:
        return None


def _read_cache(path, key):
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_CACHE_BYTES:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["key"] != key:
            return None
        lines = data["text"]
        if (lines is None) != (key["backend"] == "none"):
            return None
        if lines is not None and not isinstance(lines, list):
            return None
        if not isinstance(data["blocks"], list):
            return None
        for item in data["blocks"] + (lines or []):
            if not all(type(item[k]) is int for k in ("x", "y", "w", "h")):
                return None
        if not all(isinstance(t[k], str) for t in lines or [] for k in ("text", "fg", "bg")):
            return None
        if not all(isinstance(b["color"], str) and type(b["area"]) is int for b in data["blocks"]):
            return None
        blocks = [{**b, "mean": np.asarray(b["mean"], dtype=float)} for b in data["blocks"]]
        if any(b["mean"].shape != (3,) or not np.isfinite(b["mean"]).all() for b in blocks):
            return None
        return blocks, lines
    except (OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError):
        return None


def _write_cache(path, key, blocks, lines):
    payload = {"key": key, "text": lines,
               "blocks": [{**b, "mean": b["mean"].tolist()} for b in blocks]}
    try:
        encoded = json.dumps(payload).encode("utf-8")
        if len(encoded) > MAX_CACHE_BYTES:
            return
        with tempfile.TemporaryDirectory(dir=path.parent) as temp:
            with tempfile.NamedTemporaryFile(dir=temp, delete=False) as staged:
                staged.write(encoded)
            pathlib.Path(staged.name).replace(path)
    except OSError as exc:
        print(f"Skipping measurement cache: {exc}", file=sys.stderr)


def reference_measurements(path, ref, work, min_area=1200, crop=None, max_blocks=10 ** 6):
    path = pathlib.Path(path).resolve()
    stat = path.stat()
    backend = _ocr_backend()
    key = {"format": [1, EDGE_TOL, INK_DIST], "size": stat.st_size, "mtime": stat.st_mtime_ns, "backend": backend,
           "min_area": min_area, "crop": list(crop) if crop else None, "dimensions": list(ref.size),
           "pixels": hashlib.sha256(ref.tobytes()).hexdigest()}
    entry = _cache_entry(work, path)
    cached = _read_cache(entry, key) if entry else None
    if cached is None:
        blocks, _ = find_blocks(ref, min_area, None)
        lines, actual = find_text(ref)
        if actual == backend and entry:
            _write_cache(entry, key, blocks, lines)
        backend = actual
    else:
        blocks, lines = cached
    # A spec takes the largest 60 regions. The gate needs every region and its unrounded mean.
    ordered = sorted(blocks[:max_blocks], key=lambda b: (b["y"], b["x"]))
    return ordered, lines, backend


def main(argv=None, *, work=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ref")
    ap.add_argument("--compare", metavar="OUT.png")
    ap.add_argument("--masks", help="masks.json to exclude placeholder/photo boxes from compare")
    ap.add_argument("--crop", help="x,y,w,h in the reference image")
    ap.add_argument("--save-crop", metavar="PATH")
    ap.add_argument("--crop-only", action="store_true")
    ap.add_argument("--min-area", type=int, default=1200)
    ap.add_argument("--max-blocks", type=int, default=60)
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--json", metavar="OUT.json", help="save measured blocks and text to JSON")
    ap.add_argument("--strict", action="store_true", help="exit 1 if block or text outliers remain")
    ap.add_argument("--offline", action="store_true", help="calibrate layout/text parity for fallback system fonts")
    a = ap.parse_args(argv)

    if a.crop is not None:
        try:
            parse_crop(a.crop)
        except ValueError as exc:
            ap.error(str(exc))
    raw_ref = load(a.ref)
    raw_ref_size = raw_ref.size
    if a.crop is not None:
        try:
            crop = parse_crop(a.crop, raw_ref_size)
        except ValueError as exc:
            ap.error(str(exc))
    else:
        crop = None
    ref = raw_ref.crop((crop[0], crop[1], crop[0] + crop[2], crop[1] + crop[3])) if crop else raw_ref
    if a.save_crop:
        pathlib.Path(a.save_crop).parent.mkdir(parents=True, exist_ok=True)
        ref.save(a.save_crop)
        print(f"saved crop {a.save_crop}: {ref.width}x{ref.height}")
    if a.crop_only:
        return 0
    print(f"image {ref.width}x{ref.height}")

    if a.compare:
        raw_out = load(a.compare)
        out = (
            raw_out.crop((crop[0], crop[1], crop[0] + crop[2], crop[1] + crop[3]))
            if crop and raw_out.size == raw_ref_size
            else raw_out
        )
        if out.size != ref.size:
            print(f"NOTE: render is {out.width}x{out.height}, reference is {ref.width}x{ref.height}. Fix the canvas first.")
        masks = load_masks(a.masks)
        rb, rt, b1 = reference_measurements(a.ref, ref, work or pathlib.Path(a.compare).parent, a.min_area, crop)
        ob, _ = find_blocks(out, a.min_area, 10 ** 6)
        ot, b2 = find_text(out)
        backend = b1 if b1 == b2 else (b1 if rt is not None else "none")
        bo, to = compare(rb, ob, rt, ot, backend, masks, a.top, np.asarray(ref, dtype=np.int16), np.asarray(out, dtype=np.int16), offline=a.offline)
        canvas_mismatch = abs(out.width - ref.width) > 2 or abs(out.height - ref.height) > 2
        if a.strict and (canvas_mismatch or bo > 0 or (rt is not None and to > 0)):
            return 1
        return 0
    else:
        blocks, dropped = find_blocks(ref, a.min_area, a.max_blocks)
        show_blocks(blocks, dropped)
        lines, backend = find_text(ref)
        show_text(lines, backend)
        if a.json:
            payload = {
                "image": {"w": ref.width, "h": ref.height, "dsf_machine": detect_machine_dsf()},
                "blocks": [{k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in b.items() if k != "mean"} for b in blocks],
                "text": lines or [],
                "ocr_backend": backend,
            }
            pathlib.Path(a.json).write_text(json.dumps(payload, indent=1), encoding="utf-8")
        return 0


if __name__ == "__main__":
    sys.exit(main())
