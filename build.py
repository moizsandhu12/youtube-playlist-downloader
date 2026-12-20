#!/usr/bin/env python3
"""Build script for macOS (.app + .dmg) and Windows (.exe)."""

from __future__ import annotations

import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

import downloader


APP_NAME = "YouTube Playlist Downloader"
ROOT = Path(__file__).resolve().parent
DIST_DIR = ROOT / "dist"
BUILD_DIR = ROOT / "build"


def _find_pyinstaller() -> list[str]:
    return [sys.executable, "-m", "PyInstaller"]


def build_app() -> Path:
    """Bundle gui.py into a standalone .app (macOS) or .exe (Windows)."""
    system = platform.system()
    cmd = _find_pyinstaller() + [
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        APP_NAME,
        "--collect-all",
        "customtkinter",
    ]

    if system == "Windows":
        cmd.append("--onefile")

    ffmpeg_path = downloader.find_ffmpeg()
    if ffmpeg_path:
        sep = ";" if system == "Windows" else ":"
        cmd.extend(["--add-binary", f"{ffmpeg_path}{sep}."])
        print(f"Bundling ffmpeg from: {ffmpeg_path}")
    else:
        print("Warning: ffmpeg not found; building without bundled ffmpeg.")

    cmd.append(str(ROOT / "gui.py"))

    env = os.environ.copy()
    cache_dir = BUILD_DIR / ".pyinstaller_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    env["PYINSTALLER_CONFIG_DIR"] = str(cache_dir)

    print("Running:", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)

    if system == "Darwin":
        return DIST_DIR / f"{APP_NAME}.app"
    if system == "Windows":
        return DIST_DIR / f"{APP_NAME}.exe"
    return DIST_DIR / APP_NAME


def create_dmg(app_path: Path) -> Path:
    """Create a drag-and-drop macOS .dmg containing the .app and an Applications symlink."""
    if not app_path.exists():
        raise FileNotFoundError(f"App bundle not found: {app_path}")

    dmg_path = DIST_DIR / "YouTube-Playlist-Downloader-macOS.dmg"
    staging_dir = BUILD_DIR / "dmg_staging"

    if staging_dir.exists():
        shutil.rmtree(staging_dir)
    staging_dir.mkdir(parents=True)

    shutil.copytree(app_path, staging_dir / app_path.name, symlinks=True)
    (staging_dir / "Applications").symlink_to("/Applications")

    if dmg_path.exists():
        dmg_path.unlink()

    subprocess.run(
        [
            "hdiutil",
            "create",
            "-volname",
            APP_NAME,
            "-srcfolder",
            str(staging_dir),
            "-ov",
            "-format",
            "UDZO",
            str(dmg_path),
        ],
        check=True,
    )
    return dmg_path


def main() -> int:
    artifact = build_app()
    print(f"Built app: {artifact}")

    if platform.system() == "Darwin":
        dmg = create_dmg(artifact)
        print(f"Built DMG: {dmg}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
