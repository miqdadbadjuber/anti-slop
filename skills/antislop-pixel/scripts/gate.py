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
import json
import pathlib
import subprocess
import sys

SCRIPTS = pathlib.Path(__file__).resolve().parent


def run_step(cmd):
    res = subprocess.run([sys.executable] + cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.stdout:
        print(res.stdout, end="")
    if res.stderr:
        print(res.stderr, end="", file=sys.stderr)
    return res.returncode


def check_target(t, work, link_mode, exact_pixel, custom_target, custom_tol):
    name = t.get("name", "base")
    html = t["html"]
    ref = t["ref"]
    w = str(t["width"])
    h = str(t["height"])
    dsf = str(t.get("dsf", 1.25))
    masks = t.get("masks")
    scroll_y = str(t.get("scroll_y", 0))
    full = bool(t.get("full", False))

    offline = (not link_mode) and (not exact_pixel)
    pixel_target = str(custom_target if custom_target is not None else (6.0 if offline else 1.0))
    pixel_tol = str(custom_tol if custom_tol is not None else (16 if offline else 12))

    out_png = work / f"{name}-out.png"
    diff_png = work / f"{name}-diff.png"
    print(f"================ GATE [{name}] ({'link' if link_mode else ('offline-exact' if exact_pixel else 'offline-structural')}) ================")

    rc_r = run_step([
        str(SCRIPTS / "render.py"), html, str(out_png),
        "--width", w, "--height", h, "--dsf", dsf, "--ref", ref,
        *(["--full"] if full else ["--scroll-y", scroll_y]),
        *([] if link_mode else ["--strict"]),
    ])

    diff_cmd = [
        str(SCRIPTS / "diff.py"), ref, str(out_png),
        "--scale", "1.0", "--tol", pixel_tol, "--target", pixel_target,
        "--png", str(diff_png), "--fail-exit",
    ]
    if masks:
        diff_cmd += ["--masks", masks]
    rc_d1 = run_step(diff_cmd)

    diag_cmd = [str(SCRIPTS / "diff.py"), ref, str(out_png), "--scale", "0.5", "--tol", pixel_tol, "--target", pixel_target]
    if masks:
        diag_cmd += ["--masks", masks]
    run_step(diag_cmd)

    cmp_cmd = [str(SCRIPTS / "measure.py"), ref, "--compare", str(out_png), "--strict"]
    if offline:
        cmp_cmd.append("--offline")
    if masks:
        cmp_cmd += ["--masks", masks]
    rc_m = run_step(cmp_cmd)

    ok = (rc_r == 0) and (rc_d1 == 0) and (rc_m == 0)
    tag = "PASS" if ok else "FAIL"
    print(f"RESULT [{name}]: {tag} (render={rc_r}, diff={rc_d1}, compare={rc_m})")
    return ok


def main():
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
    a = ap.parse_args()

    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)

    if a.batch:
        targets = json.loads(pathlib.Path(a.batch).read_text(encoding="utf-8-sig"))
    else:
        if not (a.html and a.ref and a.width and a.height):
            ap.error("Provide <html_or_url> <ref.png> --width W --height H, or --batch targets.json")
        targets = [{
            "name": "base", "html": a.html, "ref": a.ref,
            "width": a.width, "height": a.height, "dsf": a.dsf,
            "masks": a.masks, "scroll_y": a.scroll_y, "full": a.full,
        }]

    results = [check_target(t, work, a.link, a.exact_pixel, a.pixel_target, a.tol) for t in targets]
    all_ok = all(results)
    print(f"\nOVERALL GATE: {'PASS' if all_ok else 'FAIL'}")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
