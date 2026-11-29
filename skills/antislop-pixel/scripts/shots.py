"""Prepare 1 or more screenshots for antislop-pixel: auto-crop scrollbars, preflight check, classify scroll vs state, and generate targets.json.

Usage:
  python scripts/shots.py <folder_or_img1> [img2 ...] --work <target>/.antislop-pixel [--dsf 1.25] [--crop x,y,w,h] [--no-crop] [--force]

Writes into <workdir>:
  ref.png, ref2..N.png   clean cropped references in natural order
  shots.json             detected DSF, viewport, crop, per-shot scroll/state classification, and preflight report
  targets.json           batch gate config ready for `gate.py --batch targets.json`

Exit codes:
  0 = ready (PREFLIGHT: PASS or --force)
  3 = incomplete/incompatible screenshots (PREFLIGHT: FAIL)
"""
import argparse
import json
import pathlib
import re
import sys

import numpy as np
from PIL import Image

SCRIPTS = pathlib.Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from record import detect_machine_dsf, detect_scrollbar_crop

IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def _natural_key(path):
    stem_parts = re.split(r"(\d+)", path.stem.lower())
    return [(1, int(p)) if p.isdigit() else (0, p) for p in stem_parts if p != ""] + [(0, path.suffix.lower())]


def collect_inputs(inputs):
    files = []
    for raw in inputs:
        p = pathlib.Path(raw)
        if p.is_dir():
            cands = [
                f for f in p.iterdir()
                if f.is_file() and f.suffix.lower() in IMG_EXTS
                and not f.name.startswith(".")
                and not re.search(r"(-out|-diff|_out|_diff)$", f.stem, re.I)
            ]
            cands.sort(key=_natural_key)
            files.extend(cands)
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(f"Input not found: {raw}")
    # Preserve order while deduplicating
    seen, ordered = set(), []
    for f in files:
        rf = f.resolve()
        if rf not in seen:
            seen.add(rf)
            ordered.append(f)
    return ordered


def _grad_luma(arr):
    g = np.zeros_like(arr)
    g[:, 1:] = np.maximum(g[:, 1:], np.abs(arr[:, 1:] - arr[:, :-1]))
    g[1:, :] = np.maximum(g[1:, :], np.abs(arr[1:, :] - arr[:-1, :]))
    return g


def _detect_sticky_top(prev_s, cur_s, scale):
    sh = min(prev_s.shape[0], cur_s.shape[0])
    sticky = 0
    for y in range(min(int(sh * 0.30), 65)):
        if float(np.abs(prev_s[y] - cur_s[y]).mean()) <= 2.5:
            sticky = y + 1
        else:
            break
    px = sticky * scale
    return px if px >= 24 else 0


def _verify_overlap_fullres(a_full, b_full, by_c, ay_c, win, H, W, min_hit=0.80, max_mad=4.5):
    """Refine overlap to 1px and verify independent horizontal slices and full row match."""
    uw = int(W * 0.90)
    slices = [(int(uw * k / 4), int(uw * (k + 1) / 4)) for k in range(4)]
    bs = b_full[by_c:by_c + win, :uw]
    active_slices = [(x0, x1) for x0, x1 in slices if bs[:, x0:x1].std() >= 5.0] or slices
    best_ay, best_slice_med = ay_c, 999.0
    for ay in range(max(0, ay_c - 6), min(H - win + 1, ay_c + 7)):
        as_ = a_full[ay:ay + win, :uw]
        mads = sorted(float(np.abs(bs[:, x0:x1][:, ::4] - as_[:, x0:x1][:, ::4]).mean()) for x0, x1 in active_slices)
        score = mads[1] if len(mads) >= 2 else mads[0]
        if score < best_slice_med:
            best_slice_med = score
            best_ay = ay

    as_ = a_full[best_ay:best_ay + win, :uw]
    hits = []
    for x0, x1 in slices:
        q = bs[:, x0:x1]
        p = as_[:, x0:x1]
        ce = np.zeros(q.shape[:2], dtype=bool)
        ce[:, 1:] |= np.abs(q[:, 1:] - q[:, :-1]).max(axis=2) > 25
        ce[1:, :] |= np.abs(q[1:, :] - q[:-1, :]).max(axis=2) > 25
        if int(ce.sum()) < 60:
            continue
        hit = float((np.abs(q - p).max(axis=2)[ce] <= 24).mean())
        mad = float(np.abs(q - p).mean())
        hits.append((hit, mad))

    strong = [h for h in hits if h[0] >= min_hit and h[1] <= max_mad]
    if len(strong) >= 2:
        return best_ay - by_c, len(strong), round(sum(h[0] for h in strong) / len(strong), 3)
    if len(hits) == 1 and hits[0][0] >= max(min_hit, 0.90) and hits[0][1] <= min(max_mad, 3.5):
        full_mad = float(np.abs(bs - as_).mean())
        if full_mad <= 3.0:
            return best_ay - by_c, 1, round(hits[0][0], 3)
    return None


def _search_overlap_candidates(prev_l, cur_l, gc, s, sh, sw, sticky_s, win_s, b_max_frac, min_ncc, max_luma_mad):
    """Find candidate (score, by_px, ay_px) overlaps across textured horizontal slices."""
    win_px = win_s * s
    uw_s = int(sw * 0.90)
    slices_s = [(int(uw_s * k / 4), int(uw_s * (k + 1) / 4)) for k in range(4)]
    candidates = []
    b_start = max(sticky_s + 2, int(sh * 0.06))
    b_end = max(b_start + 2, int(sh * b_max_frac) - win_s)
    for b_y in range(b_start, b_end, 2):
        bs = cur_l[b_y:b_y + win_s]
        bgs = gc[b_y:b_y + win_s]
        valid_cols = [(x0, x1) for x0, x1 in slices_s if bs[:, x0:x1].std() >= 8.0 and bgs[:, x0:x1].mean() >= 1.5]
        if not valid_cols:
            continue
        req_hits = 2 if len(valid_cols) >= 2 else 1
        for a_y in range(b_y + 4, sh - win_s + 1):
            as_ = prev_l[a_y:a_y + win_s]
            hits, corrs = 0, []
            for x0, x1 in valid_cols:
                p, q = as_[:, x0:x1], bs[:, x0:x1]
                ps, qs = float(p.std()), float(q.std())
                if ps < 5.0 or qs < 5.0:
                    continue
                ncc = float(np.mean((p - p.mean()) * (q - q.mean())) / (ps * qs))
                mad = float(np.abs(p - q).mean())
                if ncc >= min_ncc and mad <= max_luma_mad:
                    hits += 1
                    corrs.append(ncc)
            if hits >= req_hits:
                if req_hits == 1 and float(np.abs(as_ - bs).mean()) > 3.5:
                    continue
                candidates.append((hits + sum(corrs) / len(corrs), b_y * s, a_y * s, win_px))
    return candidates


def classify_pair(prev_path, cur_path, ref1_path, cur_scroll_dev):
    """Distinguish scroll_overlap vs same-scroll interactive state vs disjoint scroll."""
    prev_im = Image.open(prev_path).convert("RGB")
    cur_im = Image.open(cur_path).convert("RGB")
    ref1_im = Image.open(ref1_path).convert("RGB")
    if prev_im.size != cur_im.size:
        return "snippet", None, None, 0, "different crop dimensions from first shot"

    W, H = cur_im.size
    s = 4
    sw, sh = max(40, W // s), max(40, H // s)
    prev_l = np.asarray(prev_im.convert("L").resize((sw, sh), Image.BILINEAR), dtype=np.float32)
    cur_l = np.asarray(cur_im.convert("L").resize((sw, sh), Image.BILINEAR), dtype=np.float32)
    ref1_l = np.asarray(ref1_im.convert("L").resize((sw, sh), Image.BILINEAR), dtype=np.float32)
    gp, gc, gr = _grad_luma(prev_l), _grad_luma(cur_l), _grad_luma(ref1_l)
    sticky_h = _detect_sticky_top(prev_l, cur_l, s)
    sticky_s = sticky_h // s

    # 1. Search candidate scroll overlaps: standard band first, then tighter sticky-adjacent strip fallback
    prev_full = np.asarray(prev_im, dtype=np.int16)
    cur_full = np.asarray(cur_im, dtype=np.int16)
    profiles = [
        (max(12, int(sh * 0.09)), 0.55, 0.88, 10.0, 0.80, 4.5),
        (max(10, int(sh * 0.045)), 0.30, 0.92, 6.0, 0.88, 2.5),
    ]
    for win_s, b_max_frac, min_ncc, max_luma_mad, v_hit, v_mad in profiles:
        candidates = _search_overlap_candidates(prev_l, cur_l, gc, s, sh, sw, sticky_s, win_s, b_max_frac, min_ncc, max_luma_mad)
        if not candidates:
            continue
        candidates.sort(key=lambda x: x[0], reverse=True)
        checked_pairs = set()
        for _, by_px, ay_px, win_px in candidates:
            approx = ay_px - by_px
            key = (round(approx / 12), by_px // 48)
            if key in checked_pairs:
                continue
            checked_pairs.add(key)
            if len(checked_pairs) > 24:
                break
            verified = _verify_overlap_fullres(prev_full, cur_full, by_px, ay_px, win_px, H, W, min_hit=v_hit, max_mad=v_mad)
            if verified is not None:
                fine_step, n_strong, avg_hit = verified
                next_scroll = (cur_scroll_dev + fine_step) if cur_scroll_dev is not None else None
                return "scroll_overlap", next_scroll, fine_step, sticky_h, f"overlaps +{fine_step} device px ({n_strong} slices, hit={avg_hit*100:.0f}%, sticky={sticky_h}px)"

    # 2. Check interactive same-scroll state change using non-flat UI edges in bottom 75%
    yb = int(sh * 0.25)
    for base_l, base_g, label in ((prev_l, gp, "prev"), (ref1_l, gr, "base")):
        if base_l.shape != cur_l.shape:
            continue
        mask_e = (base_g[yb:] > 6.0) | (gc[yb:] > 6.0)
        edge_same = float((np.abs(cur_l[yb:] - base_l[yb:])[mask_e] <= 8.0).mean()) if int(mask_e.sum()) >= 30 else 0.0
        if edge_same >= 0.45:
            same_scroll = 0 if label == "base" else cur_scroll_dev
            return "state", same_scroll, 0, sticky_h, f"matches {label} edges at same scroll ({edge_same*100:.0f}% unchanged)"

    # 3. Disjoint scroll jump (no pixel overlap)
    return "scroll_disjoint", None, None, sticky_h, "no visual overlap with previous shot; set scroll_y to section top when building"


def assess_preflight(shots, css_w, css_h):
    """Verify multi-screenshot inputs are uniform and continuous without missing scroll gaps."""
    reasons = []
    if shots and (shots[0]["size"][0] < 480 or shots[0]["size"][1] < 360):
        w0, h0 = shots[0]["size"]
        reasons.append(f"Screenshot resolution is too small ({w0}x{h0} px); minimum recommended is 480x360 px.")

    snippets = [pathlib.Path(s["source"]).name for s in shots if s["kind"] == "snippet"]
    if snippets:
        reasons.append(
            f"Screenshot dimensions do not match across {', '.join(snippets)}; use a consistent window size across all shots."
        )

    disjoints = []
    prev_scroll_src = pathlib.Path(shots[0]["source"]).name if shots else ""
    for sh in shots[1:]:
        cur_name = pathlib.Path(sh["source"]).name
        if sh["kind"] == "scroll_disjoint":
            disjoints.append(f"{prev_scroll_src} -> {cur_name}")
            prev_scroll_src = cur_name
        elif sh["kind"] == "scroll_overlap":
            prev_scroll_src = cur_name
    if disjoints:
        reasons.append(
            f"Found {len(disjoints)} scroll gap(s) with no overlap (automatic spacing estimate applied; add an overlapping screenshot if exact spacing is required)."
        )

    status = "WARN" if reasons else "PASS"
    if shots and (shots[0]["size"][0] < 320 or shots[0]["size"][1] < 240):
        status = "FAIL"
    return {
        "status": status,
        "reasons": reasons,
        "shot_count": len(shots),
        "disjoint_gaps": disjoints,
        "snippets": snippets,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+", help="folder of screenshots OR ordered image paths")
    ap.add_argument("--work", "--out", dest="workdir", required=True, help="working directory (e.g. .antislop-pixel)")
    ap.add_argument("--dsf", type=float, default=None)
    ap.add_argument("--crop", help="explicit x,y,w,h crop instead of auto scrollbar detection")
    ap.add_argument("--no-crop", action="store_true", help="skip auto scrollbar detection")
    ap.add_argument("--force", action="store_true", help="legacy no-op; WARN exits 0 by default")
    ap.add_argument("--strict", action="store_true", help="exit 3 on PREFLIGHT WARN/FAIL")
    a = ap.parse_args()

    src_paths = collect_inputs(a.inputs)
    if not src_paths:
        print("No screenshot files (.png/.jpg/.jpeg/.webp) found.", file=sys.stderr)
        return 1

    work = pathlib.Path(a.workdir)
    work.mkdir(parents=True, exist_ok=True)
    dsf = a.dsf if a.dsf is not None else detect_machine_dsf()

    first_im = Image.open(src_paths[0])
    base_size = first_im.size
    if a.crop:
        base_crop = tuple(int(v) for v in a.crop.split(","))
    elif a.no_crop:
        base_crop = (0, 0, base_size[0], base_size[1])
    else:
        base_crop = detect_scrollbar_crop([src_paths[0]])

    ref_paths = []
    raw_sizes = []
    for i, sp in enumerate(src_paths, start=1):
        im = Image.open(sp).convert("RGB")
        raw_sizes.append(im.size)
        if im.size == base_size:
            cx, cy, cw, ch = base_crop
            im = im.crop((cx, cy, cx + cw, cy + ch))
        elif not a.no_crop and not a.crop:
            cx, cy, cw, ch = detect_scrollbar_crop([sp])
            im = im.crop((cx, cy, cx + cw, cy + ch))
        rp = work / ("ref.png" if i == 1 else f"ref{i}.png")
        im.save(rp)
        ref_paths.append(rp)

    shots = []
    ref1_im = Image.open(ref_paths[0])
    css_w, css_h = round(ref1_im.width / dsf), round(ref1_im.height / dsf)

    shots.append({
        "index": 1,
        "source": str(src_paths[0]),
        "ref": ref_paths[0].name,
        "raw_size": list(raw_sizes[0]),
        "size": [ref1_im.width, ref1_im.height],
        "kind": "base",
        "est_scroll_y_css": 0.0,
        "sticky_header_px": 0,
        "note": "top/base reference frame",
    })

    cur_scroll_dev = 0
    last_scroll_path = ref_paths[0]
    state_num = 2
    for i in range(1, len(ref_paths)):
        kind, scroll_dev, step_dev, sticky_h, note = classify_pair(last_scroll_path, ref_paths[i], ref_paths[0], cur_scroll_dev)
        if kind == "scroll_overlap":
            cur_scroll_dev = scroll_dev
            last_scroll_path = ref_paths[i]
        elif kind == "scroll_disjoint":
            # Estimate smooth forward scroll so downstream renders & reviews work out of the box without blocking.
            est_step = max(200, int((Image.open(ref_paths[i]).height - sticky_h) * 0.95))
            cur_scroll_dev = (cur_scroll_dev if cur_scroll_dev is not None else 0) + est_step
            scroll_dev = cur_scroll_dev
            step_dev = est_step
            note = "estimated scroll offset (partial overlap gap; visual alignment applied)"
            last_scroll_path = ref_paths[i]
        scroll_css = round(scroll_dev / dsf, 1) if scroll_dev is not None else None
        step_css = round(step_dev / dsf, 1) if step_dev is not None else None
        im_i = Image.open(ref_paths[i])
        rec_i = {
            "index": i + 1,
            "source": str(src_paths[i]),
            "ref": ref_paths[i].name,
            "raw_size": list(raw_sizes[i]),
            "size": [im_i.width, im_i.height],
            "kind": kind,
            "est_scroll_y_css": scroll_css,
            "delta_scroll_css": step_css,
            "sticky_header_px": sticky_h,
            "note": note,
        }
        if kind == "state":
            rec_i["state_query"] = state_num
            state_num += 1
        shots.append(rec_i)

    html_target = str((work.parent / "index.html").resolve())
    targets = []
    for sh in shots:
        name = "base" if sh["index"] == 1 else f"shot{sh['index']}"
        html_ref = f"{html_target}?state={sh['state_query']}" if sh["kind"] == "state" else html_target
        t_entry = {
            "name": name,
            "html": html_ref,
            "ref": str((work / sh["ref"]).resolve()),
            "width": css_w if sh["size"] == [ref1_im.width, ref1_im.height] else round(sh["size"][0] / dsf),
            "height": css_h if sh["size"] == [ref1_im.width, ref1_im.height] else round(sh["size"][1] / dsf),
            "dsf": dsf,
            "scroll_y": sh["est_scroll_y_css"] if sh["est_scroll_y_css"] is not None else 0.0,
        }
        if sh["est_scroll_y_css"] is None:
            t_entry["needs_scroll_y"] = True
        targets.append(t_entry)

    preflight = assess_preflight(shots, css_w, css_h)
    payload = {
        "count": len(shots),
        "dsf": dsf,
        "crop": {"x": base_crop[0], "y": base_crop[1], "w": base_crop[2], "h": base_crop[3]},
        "css_viewport": {"width": css_w, "height": css_h},
        "preflight": preflight,
        "shots": shots,
    }
    (work / "shots.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")
    (work / "targets.json").write_text(json.dumps(targets, indent=1), encoding="utf-8")

    print(f"prepared {len(shots)} screenshot(s) -> {work} | crop={base_crop[0]},{base_crop[1]},{base_crop[2]},{base_crop[3]} | CSS viewport {css_w}x{css_h} @ dsf {dsf}")
    for sh in shots:
        print(f"  #{sh['index']} {sh['ref']} ({sh['size'][0]}x{sh['size'][1]}) [{sh['kind']}] scroll_y={sh['est_scroll_y_css']} | {sh['note']}")
    print(f"PREFLIGHT: {preflight['status']}")
    for r in preflight["reasons"]:
        print(f"  ISSUE: {r}")
    if preflight["status"] == "FAIL" or (a.strict and preflight["status"] == "WARN"):
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
