#!/usr/bin/env python3
"""Build apple-music-helper-1.0.0.nvda-addon (stdlib only).

Validates addon/manifest.ini, copies the shared voice.py
(Christina's Fish Audio voice, wired in) and autoplay.py (auto play
next song logic) into addon/appModules/, py-compiles
addon/appModules/applemusic.py, voice.py, autoplay.py and
main_wx.py, then zips addon/ into
apple-music-helper-1.0.0.nvda-addon in the project root. Run from
the project root:

    python build.py
"""
import configparser
import hashlib
import py_compile
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ADDON_DIR = ROOT / "addon"
MANIFEST = ADDON_DIR / "manifest.ini"

REQUIRED_MANIFEST_FIELDS = (
    "name",
    "summary",
    "description",
    "author",
    "version",
    "minimumNVDAVersion",
    "lastTestedNVDAVersion",
)


def main():
    if not MANIFEST.is_file():
        print("ERROR: manifest.ini not found at", MANIFEST)
        return 1

    parser = configparser.ConfigParser()
    # manifest.ini has no section header; read it under a fake section.
    text = MANIFEST.read_text(encoding="utf-8")
    parser.read_string("[addon]\n" + text)
    manifest = parser["addon"]
    missing = [f for f in REQUIRED_MANIFEST_FIELDS if not manifest.get(f)]
    if missing:
        print("ERROR: manifest.ini is missing:", ", ".join(missing))
        return 1
    version = manifest["version"].strip()
    name = manifest["name"].strip()
    print(f"Manifest OK: {name} version {version}")

    # voice.py and autoplay.py are the single sources of truth for
    # Christina's voice and for the auto-play-next logic. The wx app
    # imports them from the project root; the NVDA add-on needs its
    # own copies inside addon/appModules/, so copy them in and check
    # each copy matches the original.
    for shared in ("voice.py", "autoplay.py", "sharing.py", "bookmarks.py"):
        src = ROOT / shared
        dst = ADDON_DIR / "appModules" / shared
        if not src.is_file():
            print("ERROR: missing", src)
            return 1
        shutil.copyfile(src, dst)
        if hashlib.sha256(src.read_bytes()).hexdigest() != hashlib.sha256(
            dst.read_bytes()
        ).hexdigest():
            print(f"ERROR: {shared} copy does not match the original")
            return 1
        print(f"Copied {shared} into addon/appModules/{shared}")

    for rel in (
        "appModules/applemusic.py",
        "appModules/voice.py",
        "appModules/autoplay.py",
        "appModules/sharing.py",
        "appModules/bookmarks.py",
    ):
        path = ADDON_DIR / rel
        if not path.is_file():
            print("ERROR: missing", path)
            return 1
        py_compile.compile(str(path), doraise=True)
        print(f"Compiled OK: {rel}")

    # NVDA lowercases the program name (AppleMusic.exe -> applemusic)
    # and imports the app module with exactly that name. A file named
    # AppleMusic.py is silently never loaded, so refuse to build one.
    for path in (ADDON_DIR / "appModules").glob("*.py"):
        if path.name != path.name.lower():
            print(f"ERROR: app module {path.name} must be all lowercase, "
                  f"or NVDA will never load it")
            return 1

    # main_wx.py is the companion app, not part of the .nvda-addon zip.
    wx_path = ROOT / "main_wx.py"
    if wx_path.is_file():
        py_compile.compile(str(wx_path), doraise=True)
        print("Compiled OK: main_wx.py")
    else:
        print("WARNING: main_wx.py not found; continuing without it")

    out_name = f"apple-music-helper-{version}.nvda-addon"
    out_path = ROOT / out_name
    files = sorted(
        p for p in ADDON_DIR.rglob("*") if p.is_file() and "__pycache__" not in p.parts
    )
    if not files:
        print("ERROR: no files found under addon/")
        return 1
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            zf.write(path, path.relative_to(ADDON_DIR))
    print(f"Built: {out_path}")
    for path in files:
        print("  -", path.relative_to(ADDON_DIR))
    return 0


if __name__ == "__main__":
    sys.exit(main())
