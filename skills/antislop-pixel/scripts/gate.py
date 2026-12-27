"""Strict Definition-of-Done verification runner for antislop-pixel.

Usage:
  python scripts/gate.py <html_or_url> <ref.png> --width 1521 --height 864 --dsf 1.25
                         [--masks masks.json] [--work .antislop-pixel] [--scroll-y 0] [--full] [--link] [--exact-pixel]
  python scripts/gate.py --batch targets.json [--work .antislop-pixel] [--link] [--exact-pixel]

Modes:
  - Link mode (--link): pixel target <= 1.0% (tol 12), exact 1px block/text parity, informational zoom.
  - Offline mode (Screenshot / Recording default):
      1. render.py --strict MUST pass (`zoom check: clean` at 110% & 90% - HARD FAIL)
      2. measure.py --compare --strict --offline MUST pass (`0` unmatched/drifted UI blocks, `0` missing/drifted text lines, median width ratio 0.96..1.04 - HARD FAIL)
      3. diff.py --scale 1.0 --tol 16 --target 6.0 separates fallback system-font AA variance from structural layout parity (use --exact-pixel to enforce 1.0% pixel diff).
"""
import argparse
from contextlib import ExitStack
import json
import math
import pathlib
import re
import subprocess
import sys

DEFAULT_SCRIPTS = pathlib.Path(__file__).resolve().parent
SCRIPTS = DEFAULT_SCRIPTS
SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9_-]+")


def _positive_num(val):
    if isinstance(val, bool) or val in (None, ""):
        return False
    try:
        num = float(val)
    except (TypeError, ValueError):
        return False
    return math.isfinite(num) and num > 0


def sanitize_target_name(raw, fallback="base"):
    if raw is None:
        return fallback
    cleaned = SAFE_NAME_RE.sub("-", str(raw).strip()).strip("-_")[:120].strip("-_")
    return cleaned or fallback


def prepare_targets(raw_targets):
    if not isinstance(raw_targets, list) or not raw_targets:
        raise ValueError("--batch file must contain a non-empty JSON list of target objects.")
    prepared = []
    used = set()
    for idx, item in enumerate(raw_targets, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"--batch target #{idx} must be a JSON object.")
        raw_name = item.get("name")
        if raw_name is not None and (isinstance(raw_name, bool) or not isinstance(raw_name, (str, int))):
            raise ValueError(f"--batch target #{idx} 'name' must be a string.")
        html, ref = item.get("html"), item.get("ref")
        if not (isinstance(html, str) and html.strip() and isinstance(ref, str) and ref.strip()):
            raise ValueError(f"--batch target #{idx} requires non-empty string 'html' and 'ref'.")
        if not (_positive_num(item.get("width")) and _positive_num(item.get("height"))):
            raise ValueError(f"--batch target #{idx} requires positive numeric 'width' and 'height'.")
        if item.get("dsf") is not None and not _positive_num(item.get("dsf")):
            raise ValueError(f"--batch target #{idx} 'dsf' must be a positive number.")
        stem = sanitize_target_name(raw_name)[:100].strip("-_") or "base"
        name = stem
        suffix = 2
        while name.lower() in used:
            name = f"{stem}-{suffix}"
            suffix += 1
        used.add(name.lower())
        prepared.append({**item, "name": name})
    return prepared


def batch_renderer(stack):
    browser = None
    zoom_cache = {}

    def render_one(argv):
        nonlocal browser
        import render
        if browser is None or not browser.is_connected():
            stack.close()
            browser = stack.enter_context(render.browser_session())
        return render.main(argv, browser=browser, zoom_cache=zoom_cache)

    return render_one


def run_step(cmd, *, render_one=None, work=None):
    if SCRIPTS == DEFAULT_SCRIPTS:
        try:
            if cmd[0] == str(SCRIPTS / "render.py"):
                import render
                return (render_one or render.main)(cmd[1:])
            if cmd[0] == str(SCRIPTS / "diff.py"):
                import diff
                return diff.main(cmd[1:], diagnostic=True)
            if cmd[0] == str(SCRIPTS / "measure.py"):
                import measure
                return measure.main(cmd[1:], work=work)
            raise ValueError(f"Unknown verification step: {cmd[0]}")
        except SystemExit as exc:
            return int(exc.code or 0) if isinstance(exc.code, (int, type(None))) else 1
        except Exception as exc:
            print(f"{cmd[0]}: {exc}", file=sys.stderr)
            return 1

    res = subprocess.run([sys.executable] + cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.stdout:
        print(res.stdout, end="")
    if res.stderr:
        print(res.stderr, end="", file=sys.stderr)
    return res.returncode


def check_target(t, work, link_mode, exact_pixel, custom_target, custom_tol, *, render_one=None):
    work = pathlib.Path(work)
    work.mkdir(parents=True, exist_ok=True)
    name = sanitize_target_name(t.get("name"))
    html = t["html"]
    ref = t["ref"]
    w = str(t["width"])
    h = str(t["height"])
    dsf = str(1.25 if t.get("dsf") is None else t["dsf"])
    masks = t.get("masks")
    scroll_y = str(0 if t.get("scroll_y") is None else t["scroll_y"])
    full = bool(t.get("full", False))

    offline = (not link_mode) and (not exact_pixel)
    pixel_target = str(custom_target if custom_target is not None else (6.0 if offline else 1.0))
    pixel_tol = str(custom_tol if custom_tol is not None else (16 if offline else 12))

    base_dir = work.resolve()
    out_png = work / f"{name}-out.png"
    diff_png = work / f"{name}-diff.png"
    # Remove any prior outputs first so a failed render cannot fall back to stale PNGs.
    for p in (out_png, diff_png):
        if p.is_symlink():
            p.unlink()
        if p.resolve().parent != base_dir:
            raise ValueError(f"Target output path escapes work directory: {name!r}")
        p.unlink(missing_ok=True)
    print(f"================ GATE [{name}] ({'link' if link_mode else ('offline-exact' if exact_pixel else 'offline-structural')}) ================")

    rc_r = run_step([
        str(SCRIPTS / "render.py"), html, str(out_png),
        "--width", w, "--height", h, "--dsf", dsf, "--ref", ref,
        *(["--full"] if full else ["--scroll-y", scroll_y]),
        *([] if link_mode else ["--strict"]),
    ], render_one=render_one)
    if not out_png.is_file() or out_png.stat().st_size == 0:
        out_png.unlink(missing_ok=True)
        rc_r = rc_r or 1
        print(f"render did not write {out_png}; skipping diff and compare.")
        print(f"RESULT [{name}]: FAIL (render={rc_r}, diff=1, compare=1)")
        return False

    diff_cmd = [
        str(SCRIPTS / "diff.py"), ref, str(out_png),
        "--scale", "1.0", "--tol", pixel_tol, "--target", pixel_target,
        "--png", str(diff_png), "--fail-exit",
    ]
    if masks:
        diff_cmd += ["--masks", masks]
    rc_d1 = run_step(diff_cmd)

    if SCRIPTS != DEFAULT_SCRIPTS:
        diag_cmd = [str(SCRIPTS / "diff.py"), ref, str(out_png), "--scale", "0.5", "--tol", pixel_tol, "--target", pixel_target]
        if masks:
            diag_cmd += ["--masks", masks]
        run_step(diag_cmd)

    cmp_cmd = [str(SCRIPTS / "measure.py"), ref, "--compare", str(out_png), "--strict"]
    if offline:
        cmp_cmd.append("--offline")
    if masks:
        cmp_cmd += ["--masks", masks]
    rc_m = run_step(cmp_cmd, work=work)

    ok = (rc_r == 0) and (rc_d1 == 0) and (rc_m == 0)
    tag = "PASS" if ok else "FAIL"
    print(f"RESULT [{name}]: {tag} (render={rc_r}, diff={rc_d1}, compare={rc_m})")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("html", nargs="?")
    ap.add_argument("ref", nargs="?")
    ap.add_argument("--width", type=float)
    ap.add_argument("--height", type=float)
    ap.add_argument("--dsf", type=float, default=1.25)
    ap.add_argument("--masks")
    ap.add_argument("--scroll-y", type=float, default=0.0)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--link", action="store_true", help="Link mode: zoom check is informational instead of hard fail")
    ap.add_argument("--exact-pixel", action="store_true", help="Require strict <=1.0%% pixel diff & 1px OCR/block parity even offline")
    ap.add_argument("--pixel-target", type=float, default=None, help="Override diff.py %% target")
    ap.add_argument("--tol", type=int, default=None, help="Override diff.py channel tolerance")
    ap.add_argument("--batch", help="JSON list of targets to verify in one run")
    ap.add_argument("--work", default=".antislop-pixel")
    a = ap.parse_args(argv)

    if a.batch is not None:
        try:
            raw_targets = json.loads(pathlib.Path(a.batch).read_text(encoding="utf-8-sig"))
            targets = prepare_targets(raw_targets)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            ap.error(str(exc))
    else:
        if not (a.html and a.ref and _positive_num(a.width) and _positive_num(a.height)):
            ap.error("Provide <html_or_url> <ref.png> --width W --height H, or --batch targets.json")
        if not _positive_num(a.dsf):
            ap.error("--dsf must be a positive number")
        targets = [{
            "name": "base", "html": a.html, "ref": a.ref,
            "width": a.width, "height": a.height, "dsf": a.dsf,
            "masks": a.masks, "scroll_y": a.scroll_y, "full": a.full,
        }]

    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)

    with ExitStack() as stack:
        render_one = batch_renderer(stack) if a.batch and SCRIPTS == DEFAULT_SCRIPTS else None
        results = [check_target(t, work, a.link, a.exact_pixel, a.pixel_target, a.tol,
                                render_one=render_one) for t in targets]
    all_ok = all(results)
    print(f"\nOVERALL GATE: {'PASS' if all_ok else 'FAIL'}")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
