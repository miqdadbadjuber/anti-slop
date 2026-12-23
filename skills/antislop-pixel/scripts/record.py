"""Analyze a screen recording with ffmpeg: adaptive keyframes, continuous scroll tracking, preflight check & targets.json.

Usage:
  python scripts/record.py <video.mp4> <workdir> [--max-kf 0] [--dsf 1.25] [--crop x,y,w,h]
                           [--times 0.05,1.75,...] [--force]

Writes into <workdir> (recommended: .antislop-pixel):
  kf1.png .. kfN.png      extracted raw frames
  ref.png, ref2..N.png    cropped page-only references
  recording.json          detected canvas, dsf, crop, scroll offsets, motion events, and preflight report
  targets.json            batch gate targets ready for `gate.py --batch`

Exit codes:
  0 = ready (PREFLIGHT: PASS or --force)
  3 = input needs re-recording / adjustment (PREFLIGHT: FAIL)
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

MAX_ADAPTIVE_KF = 20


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


def _seconds(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def probe_video(video_path):
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,duration:format=duration",
        "-of", "json", str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    parsed = json.loads(res.stdout)
    info = parsed["streams"][0]
    num, den = (int(x) for x in info["r_frame_rate"].split("/"))
    # Matroska keeps duration on the container, so a .mkv stream has none.
    duration = _seconds(info.get("duration"))
    if duration is None:
        duration = _seconds((parsed.get("format") or {}).get("duration"))
    return {
        "w": int(info["width"]),
        "h": int(info["height"]),
        "fps": round(num / max(den, 1), 2),
        "duration": duration if duration is not None else 0.0,
    }


def _find_edge_bar(arr_slice, size, is_vertical):
    """Detect OS scrollbar gutter on right (x) or bottom (y) via centered neutral thumb + uniform track."""
    limit = min(size, 26)
    scan_lo = max(0, size - limit)
    thumb_lines = []
    neutral_ratios = []
    for idx in range(scan_lo, size):
        vec = arr_slice[:, idx] if is_vertical else arr_slice[idx, :]
        neutral = (vec.max(axis=1) - vec.min(axis=1)) <= 10
        thumb = neutral & (vec.mean(axis=1) < 215)
        nr = float(neutral.mean())
        neutral_ratios.append((idx, nr))
        if nr >= 0.96 and int(thumb.sum()) >= 35:
            thumb_lines.append(idx)

    if thumb_lines:
        groups = [[thumb_lines[0]]]
        for idx in thumb_lines[1:]:
            if idx <= groups[-1][-1] + 2:
                groups[-1].append(idx)
            else:
                groups.append([idx])
        g = groups[-1]
        if 4 <= (g[-1] - g[0] + 1) <= 16:
            margin = (size - 1) - g[-1]
            if 1 <= margin <= 6:
                start = g[0] - margin
                track_ok = all(nr >= 0.94 for idx, nr in neutral_ratios if idx >= start + 1)
                if track_ok and 12 <= (size - start) <= 24:
                    # Trim 1px colored page/hero border if start itself touches page content
                    while start < g[0] and any(idx == start and nr < 0.94 for idx, nr in neutral_ratios):
                        start += 1
                    return start

    if is_vertical:
        track_rgb = np.median(arr_slice[:, -3], axis=0)
        bg_ref = np.median(arr_slice[:, -40:-30], axis=(0, 1)) if arr_slice.shape[1] >= 40 else track_rgb
        sb_start = size
        for idx in range(size - 1, max(size - 24, 0), -1):
            col = arr_slice[:, idx]
            matches_track = float((np.abs(col - track_rgb).sum(axis=1) <= 9).mean())
            diff_from_page = float((np.abs(col - bg_ref).sum(axis=1) >= 12).mean())
            if matches_track >= 0.92 and diff_from_page >= 0.85:
                sb_start = idx
            elif sb_start < size:
                break
        if 14 <= size - sb_start <= 22:
            return sb_start
    return size


def detect_scrollbar_crop(img_paths):
    """Detect classic right vertical and/or bottom horizontal scrollbar gutters."""
    im = np.asarray(Image.open(img_paths[0]).convert("RGB"), dtype=np.int16)
    H, W = im.shape[:2]
    cw = _find_edge_bar(im[:max(40, H - 24), :], W, is_vertical=True) if H > 80 and W > 80 else W
    ch = _find_edge_bar(im[:, :max(40, cw - 24)], H, is_vertical=False) if H > 80 and cw > 80 else H
    return (0, 0, cw, ch)


def _detect_sticky_top_arrs(lumas):
    """Find persistent sticky header height on scaled frames (e.g. rows unchanging across motion)."""
    if len(lumas) < 2:
        return 0
    sh = lumas[0].shape[0]
    diff_acc = np.zeros(sh, dtype=np.float32)
    active = 0
    for i in range(1, len(lumas)):
        row_d = np.abs(lumas[i] - lumas[i - 1]).mean(axis=1)
        if float(row_d.mean()) > 4.0:
            diff_acc += row_d
            active += 1
    if active == 0:
        return int(sh * 0.14)
    diff_acc /= active
    sticky = 0
    for y in range(min(int(sh * 0.25), sh)):
        if diff_acc[y] <= 2.5:
            sticky = y + 1
        else:
            break
    return sticky


def _match_vertical_shift(prev_l, cur_l, sticky_rows):
    """Track signed vertical scroll dy (positive = scrolled down), tolerant of repeating tables and dropdown overlays."""
    sh, sw = cur_l.shape
    bot = int(sh * 0.94)
    usable_h = bot - sticky_rows
    if usable_h < 80:
        return 0.0, False

    # 0. Detect UI state overlay (dropdown/modal) at same scroll via lower/side band edge similarity
    lo_y = sticky_rows + int(usable_h * 0.62)
    q_lo, p_lo = cur_l[lo_y:bot, int(sw * 0.04):int(sw * 0.94)], prev_l[lo_y:bot, int(sw * 0.04):int(sw * 0.94)]
    if float(q_lo.std()) >= 3.0 and float(p_lo.std()) >= 3.0:
        ncc0 = float(np.mean((q_lo - q_lo.mean()) * (p_lo - p_lo.mean())) / (q_lo.std() * p_lo.std()))
        if ncc0 >= 0.92 and float(np.abs(q_lo - p_lo).mean()) <= 16.0:
            return 0.0, True

    # 1. Global full-width band correlation (handles uniform tables & horizontal grids accurately)
    win = max(44, int(usable_h * 0.34))
    cy0 = sticky_rows + max(8, (usable_h - win) // 2)
    cy1 = cy0 + win
    max_start = bot - win
    gx0, gx1 = int(sw * 0.05), int(sw * 0.92)
    qg = cur_l[cy0:cy1, gx0:gx1]
    qgs = float(qg.std())
    if qgs >= 4.0:
        qgm = qg - qg.mean()
        best_py, best_ncc, best_mad = None, -1.0, 999.0
        for py in range(sticky_rows, max_start + 1, 2):
            pg = prev_l[py:py + win, gx0:gx1]
            pgs = float(pg.std())
            if pgs < 4.0:
                continue
            ncc = float(np.mean(qgm * (pg - pg.mean())) / (qgs * pgs))
            if ncc > best_ncc:
                best_ncc = ncc
                best_py = py
                best_mad = float(np.abs(qg - pg).mean())
        if best_py is not None and best_ncc >= 0.88 and best_mad <= 14.0:
            for py in range(max(sticky_rows, best_py - 1), min(max_start, best_py + 1) + 1):
                pg = prev_l[py:py + win, gx0:gx1]
                pgs = float(pg.std())
                if pgs >= 4.0:
                    ncc = float(np.mean(qgm * (pg - pg.mean())) / (qgs * pgs))
                    if ncc > best_ncc:
                        best_ncc = ncc
                        best_py = py
            return float(best_py - cy0), True

    # 2. Fallback: 3 horizontal slices median (tolerant if one animated widget changes)
    uw = int(sw * 0.90)
    cols = [(int(uw * k / 3), int(uw * (k + 1) / 3)) for k in range(3)]
    dys, nccs = [], []
    for x0, x1 in cols:
        q = cur_l[cy0:cy1, x0:x1]
        qs = float(q.std())
        if qs < 4.0:
            continue
        qm = q - q.mean()
        best_py, best_ncc, best_mad = None, -1.0, 999.0
        for py in range(sticky_rows, max_start + 1, 2):
            p = prev_l[py:py + win, x0:x1]
            ps = float(p.std())
            if ps < 4.0:
                continue
            ncc = float(np.mean(qm * (p - p.mean())) / (qs * ps))
            if ncc > best_ncc:
                best_ncc = ncc
                best_py = py
                best_mad = float(np.abs(q - p).mean())
        if best_py is not None and best_ncc >= 0.80 and best_mad <= 14.0:
            dys.append(float(best_py - cy0))
            nccs.append(best_ncc)

    if len(dys) >= 2 or (len(dys) == 1 and nccs[0] >= 0.90):
        return float(np.median(dys)), True
    return None, False


def analyze_timeline(video_path, duration, max_kf, crop, dsf):
    cx, cy, cw, ch = crop
    sw = 480
    sh = max(120, round(sw * ch / max(cw, 1)))
    css_per_thumb_y = (ch / dsf) / sh

    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(video_path),
             "-vf", f"crop={cw}:{ch}:{cx}:{cy},fps=6,scale={sw}:{sh}", str(tmp / "f_%04d.png")],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        files = sorted(tmp.glob("f_*.png"))
        arrs = [np.asarray(Image.open(f).convert("RGB"), dtype=np.int16) for f in files]
        lumas = [np.asarray(Image.open(f).convert("L"), dtype=np.float32) for f in files]

    if not arrs:
        return [0.05], [0.0], [], [], {"lost_segments": ["No readable frames decoded."], "max_diff_pct": 0.0, "max_scroll_css": 0.0}

    diffs = [0.0]
    for i in range(1, len(arrs)):
        d = float((np.abs(arrs[i] - arrs[i - 1]).sum(axis=2) > 15).mean() * 100)
        diffs.append(d)

    # Identify animation / scroll intervals
    animations = []
    in_anim = False
    anim_start = 0.0
    peak_d = 0.0
    for i, d in enumerate(diffs):
        t = round(i / 6.0, 2)
        if d >= 0.8 and not in_anim:
            in_anim = True
            anim_start = t
            peak_d = d
        elif in_anim:
            peak_d = max(peak_d, d)
            if d < 0.8 or i == len(diffs) - 1:
                kind = "scroll" if peak_d >= 12.0 else "ui_transition"
                animations.append({
                    "start_s": anim_start, "end_s": t,
                    "duration_ms": round((t - anim_start) * 1000),
                    "kind": kind, "peak_diff_pct": round(peak_d, 2),
                })
                in_anim = False

    # Continuous frame-by-frame vertical scroll tracking across the whole timeline
    sticky_rows = _detect_sticky_top_arrs(lumas)
    scroll_css = [0.0]
    lost_segments = []
    cum_thumb_y = 0.0
    for i in range(1, len(lumas)):
        if diffs[i] < 1.2:
            scroll_css.append(scroll_css[-1])
            continue
        dy, ok = _match_vertical_shift(lumas[i - 1], lumas[i], sticky_rows)
        if ok and dy is not None:
            cum_thumb_y = max(0.0, cum_thumb_y + dy)
            scroll_css.append(round(cum_thumb_y * css_per_thumb_y, 1))
        else:
            # Try bridging against 2 frames back before flagging lost tracking
            bridged = False
            if i >= 2 and diffs[i] > 5.0:
                dy2, ok2 = _match_vertical_shift(lumas[i - 2], lumas[i], sticky_rows)
                if ok2 and dy2 is not None:
                    cum_thumb_y = max(0.0, (scroll_css[-2] / css_per_thumb_y) + dy2)
                    scroll_css.append(round(cum_thumb_y * css_per_thumb_y, 1))
                    bridged = True
            if not bridged:
                scroll_css.append(scroll_css[-1])
                if diffs[i] >= 18.0:
                    lost_segments.append(f"t={i/6.0:.1f}s (diff={diffs[i]:.0f}%)")

    # Collect steady pause candidates
    steady_indices = [0]
    run_start = None
    for i in range(1, len(diffs)):
        if diffs[i] < 1.0:
            if run_start is None:
                run_start = i
        else:
            if run_start is not None and (i - run_start) >= 2:
                mid = (run_start + i - 1) // 2
                if mid - steady_indices[-1] >= 4:
                    steady_indices.append(mid)
            run_start = None
    if run_start is not None and (len(diffs) - run_start) >= 2:
        mid = (run_start + len(diffs) - 1) // 2
        if mid - steady_indices[-1] >= 4:
            steady_indices.append(mid)

    css_h = ch / dsf
    step_target = 0.72 * css_h
    # Collect the full adaptive trajectory first so a smaller --max-kf thins across the whole scroll, not just the top.
    eff_cap = max(max_kf, MAX_ADAPTIVE_KF) if max_kf and max_kf > 0 else MAX_ADAPTIVE_KF

    # Pass A: ensure adaptive vertical scroll coverage (~<= 0.72 * viewport height per step)
    scroll_chosen = [0]
    last_scroll = scroll_css[0]
    i = 1
    while i < len(arrs) and len(scroll_chosen) < eff_cap:
        ds = scroll_css[i] - last_scroll
        if ds >= step_target:
            # Snap to nearby steady frame within +-4 frames (+-0.67s) without jumping backwards
            best_i = i
            for si in steady_indices:
                if si > scroll_chosen[-1] and abs(si - i) <= 4 and abs(scroll_css[si] - scroll_css[i]) <= 90:
                    best_i = si
                    break
            if best_i > scroll_chosen[-1]:
                scroll_chosen.append(best_i)
                last_scroll = scroll_css[best_i]
                i = best_i + 1
                continue
        i += 1

    # Always cover end of scroll range if bottom exceeded 0.15 * viewport height past last chosen frame
    max_idx = max(range(len(scroll_css)), key=lambda idx: scroll_css[idx])
    if scroll_css[max_idx] - last_scroll > 0.15 * css_h and len(scroll_chosen) < eff_cap:
        snap = min((si for si in steady_indices if si > scroll_chosen[-1] and si >= max_idx - 4 and abs(scroll_css[si] - scroll_css[max_idx]) <= 45), default=max_idx)
        if snap not in scroll_chosen:
            scroll_chosen.append(snap)

    # Pass B: add steady interactive state pauses (different visual frame >= 4%, e.g. navbar dropdowns at scroll stops)
    state_chosen = []
    for si in steady_indices:
        if len(scroll_chosen) + len(state_chosen) >= eff_cap:
            break
        if si in scroll_chosen or si in state_chosen:
            continue
        prior = scroll_chosen + state_chosen
        near_same_scroll = any(abs(scroll_css[si] - scroll_css[ci]) <= 60.0 for ci in prior)
        diff_from_chosen = min(float((np.abs(arrs[si] - arrs[ci]).sum(axis=2) > 18).mean() * 100) for ci in prior)
        if near_same_scroll and diff_from_chosen >= 4.0:
            state_chosen.append(si)

    # Respect --max-kf across the full scroll span before spending remaining slots on state pauses.
    by_scroll = sorted(set(scroll_chosen), key=lambda idx: (scroll_css[idx], idx))
    if max_kf and max_kf > 0:
        if len(by_scroll) >= max_kf:
            state_chosen = []
            if max_kf == 1:
                by_scroll = by_scroll[:1]
            else:
                while len(by_scroll) > max_kf:
                    drop = min(
                        range(1, len(by_scroll) - 1),
                        key=lambda k: scroll_css[by_scroll[k + 1]] - scroll_css[by_scroll[k - 1]],
                    )
                    by_scroll.pop(drop)
        else:
            state_chosen = state_chosen[:max_kf - len(by_scroll)]
    chosen = sorted(set(by_scroll + state_chosen))

    times = [0.05 if idx == 0 else round(idx / 6.0, 2) for idx in chosen]
    kf_scrolls = [round(scroll_css[idx], 1) for idx in chosen]
    kf_kinds = []
    seen_scrolls = []
    for k_idx, s_val in zip(chosen, kf_scrolls):
        if k_idx == 0:
            kf_kinds.append("base")
        elif seen_scrolls and any(abs(s_val - prev_s) <= 35.0 for prev_s in seen_scrolls):
            kf_kinds.append("state")
        else:
            kf_kinds.append("scroll")
        seen_scrolls.append(s_val)

    track_meta = {
        "lost_segments": lost_segments,
        "max_diff_pct": round(max(diffs), 2),
        "max_scroll_css": round(max(scroll_css), 1),
        "sticky_header_css": round(sticky_rows * css_per_thumb_y, 1),
        "timeline_scroll_css": scroll_css,
    }
    return times, kf_scrolls, kf_kinds, animations, track_meta


def assess_preflight(info, crop, css_w, css_h, times, kf_scrolls, kf_kinds, track_meta):
    """Evaluate recording readiness before building so broken/incomplete recordings fail fast."""
    reasons = []
    cx, cy, cw, ch = crop
    if info["duration"] < 0.5:
        reasons.append("Video duration is too short (< 0.5s).")
    if cw < 640 or ch < 400:
        reasons.append(f"Cropped page area is too small ({cw}x{ch} px).")
    if track_meta["max_diff_pct"] < 0.2 and info["duration"] > 1.0:
        reasons.append("Video appears frozen or static with no visible movement.")

    lost = track_meta.get("lost_segments") or []
    if len(lost) >= 2:
        reasons.append(
            f"Recording jumped or broke tracking in {len(lost)} segments ({', '.join(lost[:3])}) due to fast scrolling or video cuts; re-record scrolling more slowly."
        )

    scroll_only = sorted(float(s) for s, k in zip(kf_scrolls, kf_kinds) if k in ("base", "scroll") and s is not None)
    total_scroll = round(float(track_meta.get("max_scroll_css") or 0.0), 1)
    max_gap_css = 0.0
    worst_pair = None
    for a, b in zip(scroll_only, scroll_only[1:]):
        gap = round(b - a, 1)
        if gap > max_gap_css:
            max_gap_css = gap
            worst_pair = (a, b)
    if max_gap_css > css_h * 0.98:
        reasons.append(
            f"Uncovered scroll gap of {max_gap_css:.0f}px (exceeds one viewport of {css_h}px) between Y={worst_pair[0]:.0f}..{worst_pair[1]:.0f}; capture more keyframes or scroll more slowly."
        )
    # Match the 0.15 * css_h / 45px end-snap slack above so truncated caps or partial --times fail fast.
    end_tol = max(css_h * 0.20, 60.0)
    if not scroll_only:
        reasons.append("No base or scroll keyframes were selected.")
    else:
        head_gap = round(scroll_only[0], 1)
        if head_gap > end_tol:
            max_gap_css = max(max_gap_css, head_gap)
            reasons.append(
                f"Uncovered leading scroll of {head_gap:.0f}px between Y=0..{scroll_only[0]:.0f}; include an initial top-of-page keyframe."
            )
        tail_gap = round(total_scroll - scroll_only[-1], 1)
        if tail_gap > end_tol:
            max_gap_css = max(max_gap_css, tail_gap)
            reasons.append(
                f"Uncovered trailing scroll of {tail_gap:.0f}px between Y={scroll_only[-1]:.0f}..{total_scroll:.0f}; raise --max-kf or extend --times to the end of the scroll."
            )

    status = "FAIL" if reasons else "PASS"
    return {
        "status": status,
        "reasons": reasons,
        "keyframe_count": len(times),
        "max_scroll_gap_css": round(max_gap_css, 1),
        "viewport_h_css": css_h,
        "total_scroll_css": track_meta["max_scroll_css"],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", help="screen recording file (.mp4/.mov/.mkv)")
    ap.add_argument("workdir", help="working directory (e.g. .antislop-pixel)")
    ap.add_argument("--max-kf", type=int, default=0, help="0 = adaptive coverage (default); >0 caps total keyframes")
    ap.add_argument("--dsf", type=float, default=None)
    ap.add_argument("--crop", help="explicit x,y,w,h crop instead of auto scrollbar detection")
    ap.add_argument("--times", help="comma-separated seconds (e.g. 0.05,1.75,5.17)")
    ap.add_argument("--force", action="store_true", help="exit 0 even if PREFLIGHT reports FAIL")
    a = ap.parse_args()

    if a.crop is not None:
        try:
            parse_crop(a.crop)
        except ValueError as exc:
            ap.error(str(exc))

    vid = pathlib.Path(a.video)
    work = pathlib.Path(a.workdir)
    dsf = a.dsf if a.dsf is not None else detect_machine_dsf()

    info = probe_video(vid)
    if a.crop is not None:
        try:
            crop = parse_crop(a.crop, (info["w"], info["h"]))
        except ValueError as exc:
            ap.error(str(exc))
        work.mkdir(parents=True, exist_ok=True)
    else:
        work.mkdir(parents=True, exist_ok=True)
        probe_kf = work / "_probe0.png"
        subprocess.run(
            ["ffmpeg", "-y", "-ss", "0.05", "-i", str(vid), "-frames:v", "1", str(probe_kf)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        crop = detect_scrollbar_crop([probe_kf])
        probe_kf.unlink(missing_ok=True)

    cx, cy, cw, ch = crop
    if a.times:
        times = [float(x.strip()) for x in a.times.split(",") if x.strip()]
        if a.max_kf > 0:
            times = times[:a.max_kf]
        _, _, _, animations, track_meta = analyze_timeline(vid, info["duration"], 0, crop, dsf)
        tl_scrolls = track_meta.get("timeline_scroll_css") or [0.0]
        scroll_offsets = [
            round(tl_scrolls[min(len(tl_scrolls) - 1, max(0, int(round(t * 6.0))))], 1)
            for t in times
        ]
        kf_kinds = []
        seen_s = []
        for idx_t, sy in enumerate(scroll_offsets):
            if idx_t == 0:
                kf_kinds.append("base")
            elif any(abs(sy - p) <= 35.0 for p in seen_s):
                kf_kinds.append("state")
            else:
                kf_kinds.append("scroll")
            seen_s.append(sy)
    else:
        times, scroll_offsets, kf_kinds, animations, track_meta = analyze_timeline(vid, info["duration"], a.max_kf, crop, dsf)

    kf_paths = []
    ref_paths = []
    for i, t in enumerate(times, start=1):
        out_kf = work / f"kf{i}.png"
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(t), "-i", str(vid), "-frames:v", "1", str(out_kf)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        kf_paths.append(out_kf)
        im = Image.open(out_kf).convert("RGB").crop((cx, cy, cx + cw, cy + ch))
        ref_name = "ref.png" if i == 1 else f"ref{i}.png"
        rp = work / ref_name
        im.save(rp)
        ref_paths.append(rp)

    css_w, css_h = round(cw / dsf), round(ch / dsf)
    preflight = assess_preflight(info, crop, css_w, css_h, times, scroll_offsets, kf_kinds, track_meta)

    html_target = str((work.parent / "index.html").resolve())
    targets = []
    state_n = 2
    keyframes_meta = []
    for i, (t, kp, rp, sy, knd) in enumerate(zip(times, kf_paths, ref_paths, scroll_offsets, kf_kinds), start=1):
        kf_entry = {"index": i, "time_s": t, "raw": kp.name, "ref": rp.name, "kind": knd, "est_scroll_y_css": sy}
        if knd == "state":
            kf_entry["state_query"] = state_n
            h_ref = f"{html_target}?state={state_n}"
            state_n += 1
        else:
            h_ref = html_target
        keyframes_meta.append(kf_entry)
        targets.append({
            "name": f"kf{i}",
            "html": h_ref,
            "ref": str(rp.resolve()),
            "width": css_w,
            "height": css_h,
            "dsf": dsf,
            "scroll_y": sy if sy is not None else 0.0,
        })

    report = {
        "video": str(vid),
        "raw_px": [info["w"], info["h"]],
        "fps": info["fps"],
        "duration_s": round(info["duration"], 2),
        "dsf": dsf,
        "crop": {"x": cx, "y": cy, "w": cw, "h": ch},
        "css_viewport": {"width": css_w, "height": css_h},
        "sticky_header_css": track_meta.get("sticky_header_css", 0.0),
        "preflight": preflight,
        "keyframes": keyframes_meta,
        "motion_events": animations,
    }
    (work / "recording.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    (work / "targets.json").write_text(json.dumps(targets, indent=1), encoding="utf-8")

    print(f"extracted {len(kf_paths)} keyframes from {vid.name} ({info['w']}x{info['h']} @ {info['fps']}fps, {info['duration']:.1f}s)")
    print(f"crop={cx},{cy},{cw},{ch} -> CSS viewport {css_w}x{css_h} @ dsf {dsf} | scroll span 0..{track_meta['max_scroll_css']} CSS px")
    for k in keyframes_meta:
        print(f"  kf{k['index']} t={k['time_s']:.2f}s [{k['kind']}] -> {k['ref']} (est scroll_y={k['est_scroll_y_css']} CSS px)")
    if animations:
        print(f"motion events detected: {len(animations)}")
        for ev in animations[:8]:
            print(f"  {ev['start_s']:.2f}s->{ev['end_s']:.2f}s ({ev['duration_ms']}ms) [{ev['kind']}] peak={ev['peak_diff_pct']}%")
    print(f"PREFLIGHT: {preflight['status']} (max scroll gap {preflight['max_scroll_gap_css']}px / viewport {css_h}px)")
    for r in preflight["reasons"]:
        print(f"  ISSUE: {r}")

    if preflight["status"] == "FAIL" and not a.force:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
