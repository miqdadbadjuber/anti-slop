"""Check the tools antislop-pixel needs, and print the setup command for each missing one.

Usage:
  python scripts/doctor.py

Exit 0 when every required tool is present. Exit 1 when something is missing; each
missing line names the command so the user can approve running it.
"""
import importlib.util
import pathlib
import shutil
import sys


def module(name):
    return importlib.util.find_spec(name) is not None


def chromium():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            ep = p.chromium.executable_path
            return bool(ep) and pathlib.Path(ep).is_file()
    except Exception:
        return False


def main():
    checks = [
        ("Pillow", module("PIL"), "pip install pillow"),
        ("NumPy", module("numpy"), "pip install numpy"),
        ("SciPy", module("scipy"), "pip install scipy"),
        ("Playwright", module("playwright"), "pip install playwright"),
        ("Playwright Chromium", chromium(), "playwright install chromium"),
        ("ffmpeg", shutil.which("ffmpeg") is not None, "install ffmpeg for your OS"),
        ("ffprobe", shutil.which("ffprobe") is not None, "install ffmpeg for your OS"),
    ]
    if sys.platform == "win32":
        winrt_ok = (
            module("winrt.windows.media.ocr")
            and module("winrt.windows.graphics.imaging")
            and module("winrt.windows.storage.streams")
        )
        checks.append(("Windows OCR (WinRT)", winrt_ok, "pip install -r requirements.txt"))

    missing = 0
    for name, ok, fix in checks:
        print(("ok   " if ok else "MISS ") + name + ("" if ok else " -> " + fix))
        missing += 0 if ok else 1

    optional = module("pytesseract")
    print(("ok   " if optional else "skip ") + "pytesseract (optional; recommended on macOS/Linux)")

    print(f"\n{len(checks) - missing}/{len(checks)} required tools present")
    return 0 if missing == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
