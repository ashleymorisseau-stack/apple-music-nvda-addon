#!/usr/bin/env python3
"""Build apple-music-helper-1.0.0.nvda-addon (stdlib only).

Validates addon/manifest.ini, copies the shared voice.py
(Christina's Fish Audio voice, wired in) into
addon/appModules/voice.py, py-compiles addon/appModules/AppleMusic.py,
addon/appModules/voice.py and main_wx.py, then zips addon/ into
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

    # voice.py is the single source of truth for Christina's voice.
    # The wx app imports it from the project root; the NVDA add-on
    # needs its own copy inside addon/appModules/, so copy it in
    # and check the copy matches the original.
    voice_src = ROOT / "voice.py"
    voice_dst = ADDON_DIR / "appModules" / "voice.py"
    if not voice_src.is_file():
        print("ERROR: missing", voice_src)
        return 1
    shutil.copyfile(voice_src, voice_dst)
    if hashlib.sha256(voice_src.read_bytes()).hexdigest() != hashlib.sha256(
        voice_dst.read_bytes()
    ).hexdigest():
        print("ERROR: voice.py copy does not match the original")
        return 1
    print("Copied voice.py into addon/appModules/voice.py")

    for rel in ("appModules/AppleMusic.py", "appModules/voice.py"):
        path = ADDON_DIR / rel
        if not path.is_file():
            print("ERROR: missing", path)
            return 1
        py_compile.compile(str(path), doraise=True)
        print(f"Compiled OK: {rel}")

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
