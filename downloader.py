#!/usr/bin/env python3
"""YouTube Playlist Downloader (up to 100 songs)."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import shutil
import sys
from typing import Any, Callable, Optional


MAX_SONGS = 100
SUPPORTED_FORMATS = ("mp3", "m4a", "opus", "wav", "flac", "best")
DEFAULT_QUALITY = "320"
QUALITY_ALIASES = {
    "highest": "320",
    "best": "320",
    "max": "320",
    "v0": "0",
}


@dataclass
class DownloadSummary:
    """Summary of a playlist download run."""

    playlist_title: str
    total_found: int
    downloaded: int
    skipped_or_failed: int
    output_dir: Path


def validate_limit(limit: int) -> int:
    """Ensure the requested song limit is between 1 and MAX_SONGS (100)."""
    if limit < 1 or limit > MAX_SONGS:
        raise ValueError(f"Song limit must be between 1 and {MAX_SONGS} (got {limit}).")
    return limit


def validate_playlist_url(url: str) -> str:
    """Validate that the provided URL is a non-empty HTTP(S) URL."""
    cleaned = url.strip()
    if not cleaned:
        raise ValueError("Playlist URL cannot be empty.")
    if not cleaned.startswith(("http://", "https://")):
        raise ValueError("Playlist URL must start with http:// or https://.")
    return cleaned


def validate_format(audio_format: str) -> str:
    """Validate that the requested audio format is supported."""
    fmt = audio_format.strip().lower()
    if fmt not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format '{audio_format}'. Choose from: {', '.join(SUPPORTED_FORMATS)}."
        )
    return fmt


def validate_quality(quality: str) -> str:
    """Validate and normalize audio quality (e.g., 'highest' -> '320', 'v0' -> '0', or 0-320)."""
    cleaned = quality.strip().lower()
    if cleaned in QUALITY_ALIASES:
        return QUALITY_ALIASES[cleaned]
    if cleaned.isdigit() and 0 <= int(cleaned) <= 320:
        return cleaned
    raise ValueError(
        f"Unsupported quality '{quality}'. Use 'highest', 'v0', or a bitrate between 0 and 320."
    )


def find_ffmpeg() -> Optional[str]:
    """Return the path to the ffmpeg executable if available, else None."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        for name in ("ffmpeg", "ffmpeg.exe"):
            bundled = Path(meipass) / name
            if bundled.is_file():
                return str(bundled)

    found = shutil.which("ffmpeg")
    if found:
        return found
    for candidate in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        if Path(candidate).is_file():
            return candidate
    return None


def has_ffmpeg() -> bool:
    """Return True if ffmpeg is available on PATH or standard Homebrew locations."""
    return find_ffmpeg() is not None


def _make_progress_hook() -> Callable[[dict[str, Any]], None]:
    """Create a yt-dlp progress hook that prints concise download progress."""
    last_video_id: Optional[str] = None

    def hook(status_dict: dict[str, Any]) -> None:
        nonlocal last_video_id
        status = status_dict.get("status")
        info = status_dict.get("info_dict") or {}
        video_id = info.get("id")
        title = info.get("title") or "Unknown title"
        index = info.get("playlist_index")

        if status == "downloading":
            if video_id != last_video_id:
                prefix = f"[{index}] " if index is not None else ""
                print(f"\n{prefix}Downloading: {title}")
                last_video_id = video_id
            percent = status_dict.get("_percent_str", "").strip()
            speed = status_dict.get("_speed_str", "").strip()
            if percent:
                line = f"  Progress: {percent}"
                if speed:
                    line += f" ({speed})"
                print(f"\r{line:<50}", end="", flush=True)
        elif status == "finished":
            print(f"\r  Saved: {Path(status_dict.get('filename', title)).name:<50}")

    return hook


def build_ydl_options(
    output_dir: Path,
    limit: int = MAX_SONGS,
    audio_format: str = "mp3",
    quality: str = DEFAULT_QUALITY,
    use_archive: bool = True,
    ffmpeg_available: Optional[bool] = None,
    on_progress: Optional[Callable[[dict[str, Any]], None]] = None,
) -> dict[str, Any]:
    """Build yt-dlp options dictionary for downloading up to `limit` songs."""
    validate_limit(limit)
    fmt = validate_format(audio_format)
    resolved_quality = validate_quality(quality)
    ffmpeg_path = find_ffmpeg()
    ffmpeg_ok = (ffmpeg_path is not None) if ffmpeg_available is None else ffmpeg_available

    options: dict[str, Any] = {
        "format": "bestaudio/best",
        "playlistend": limit,
        "ignoreerrors": True,
        "noplaylist": False,
        "outtmpl": str(output_dir / "%(playlist_title,title)s" / "%(playlist_index)02d - %(title)s.%(ext)s"),
        "progress_hooks": [on_progress or _make_progress_hook()],
        "quiet": True,
        "no_warnings": True,
    }

    if use_archive:
        options["download_archive"] = str(output_dir / ".downloaded_archive.txt")

    if fmt != "best" and ffmpeg_ok:
        if ffmpeg_path:
            options["ffmpeg_location"] = ffmpeg_path
        postprocessors: list[dict[str, Any]] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": fmt,
                "preferredquality": resolved_quality,
            },
            {"key": "FFmpegMetadata"},
        ]
        if fmt in ("mp3", "m4a", "flac", "opus"):
            options["writethumbnail"] = True
            postprocessors.append({"key": "EmbedThumbnail"})
        options["postprocessors"] = postprocessors

    return options


def download_playlist(
    url: str,
    output_dir: Path,
    limit: int = MAX_SONGS,
    audio_format: str = "mp3",
    quality: str = DEFAULT_QUALITY,
    use_archive: bool = True,
    on_progress: Optional[Callable[[dict[str, Any]], None]] = None,
) -> DownloadSummary:
    """Download up to 100 songs from a YouTube playlist URL."""
    cleaned_url = validate_playlist_url(url)
    validated_limit = validate_limit(limit)
    fmt = validate_format(audio_format)

    try:
        import yt_dlp
    except ImportError as exc:
        raise RuntimeError(
            "yt-dlp is not installed. Run: pip install -r requirements.txt"
        ) from exc

    output_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg_ok = has_ffmpeg()

    if fmt != "best" and not ffmpeg_ok:
        print(
            "Warning: ffmpeg is not installed. Downloading best native audio without converting to "
            f"'{fmt}'. Install ffmpeg (e.g. 'brew install ffmpeg') for MP3 conversion and cover art."
        )

    ydl_opts = build_ydl_options(
        output_dir=output_dir,
        limit=validated_limit,
        audio_format=fmt,
        quality=quality,
        use_archive=use_archive,
        ffmpeg_available=ffmpeg_ok,
        on_progress=on_progress,
    )

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(cleaned_url, download=True)

    if not info:
        raise RuntimeError("Could not retrieve playlist or video information.")

    playlist_title = info.get("title") or "YouTube Download"
    entries = info.get("entries")
    if entries is None:
        # Single video URL passed instead of a playlist
        total_found = 1
        downloaded = 1
        skipped_or_failed = 0
    else:
        entry_list = list(entries)
        total_found = len(entry_list)
        downloaded = sum(1 for item in entry_list if item is not None)
        skipped_or_failed = total_found - downloaded

    return DownloadSummary(
        playlist_title=playlist_title,
        total_found=total_found,
        downloaded=downloaded,
        skipped_or_failed=skipped_or_failed,
        output_dir=output_dir,
    )


def _prompt_interactive() -> argparse.Namespace:
    """Prompt the user interactively when no URL is provided via CLI arguments."""
    print("YouTube Playlist Downloader (max 100 songs)")
    print("-" * 44)
    url = input("Playlist URL: ").strip()

    raw_limit = input(f"Number of songs to download [1-{MAX_SONGS}, default {MAX_SONGS}]: ").strip()
    limit = int(raw_limit) if raw_limit else MAX_SONGS

    default_fmt = "mp3" if has_ffmpeg() else "best"
    raw_fmt = input(
        f"Audio format ({'/'.join(SUPPORTED_FORMATS)}, default {default_fmt}): "
    ).strip()
    audio_format = raw_fmt or default_fmt

    quality = DEFAULT_QUALITY
    if audio_format.lower() != "best":
        raw_quality = input(
            "Audio quality (highest/320/256/192/128/v0, default highest [320kbps]): "
        ).strip()
        quality = raw_quality or DEFAULT_QUALITY

    raw_output = input("Output folder (default ./downloads): ").strip()
    output = raw_output or "./downloads"

    return argparse.Namespace(
        url=url,
        limit=limit,
        format=audio_format,
        quality=quality,
        mp3_highest=False,
        output=output,
        no_archive=False,
    )


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description=f"Download up to {MAX_SONGS} songs from a YouTube playlist."
    )
    parser.add_argument(
        "url",
        nargs="?",
        help="YouTube playlist (or video) URL. Omit for interactive mode.",
    )
    parser.add_argument(
        "-n",
        "--limit",
        type=int,
        default=MAX_SONGS,
        help=f"Maximum number of songs to download (1-{MAX_SONGS}, default: {MAX_SONGS}).",
    )
    parser.add_argument(
        "-f",
        "--format",
        default="mp3",
        choices=SUPPORTED_FORMATS,
        help="Output audio format (default: mp3, falls back to native audio if ffmpeg is missing).",
    )
    parser.add_argument(
        "-q",
        "--quality",
        default=DEFAULT_QUALITY,
        help="Audio quality/bitrate in kbps (e.g. highest, 320, 256, 192, v0; default: 320).",
    )
    parser.add_argument(
        "--mp3-highest",
        action="store_true",
        help="Download MP3 in highest quality (320 kbps with metadata and cover art).",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="./downloads",
        help="Output directory (default: ./downloads).",
    )
    parser.add_argument(
        "--no-archive",
        action="store_true",
        help="Do not skip songs recorded in .downloaded_archive.txt.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    """CLI entry point."""
    args = parse_args(argv)
    if not args.url:
        try:
            args = _prompt_interactive()
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
            return 1

    audio_format = "mp3" if args.mp3_highest else args.format
    quality = "320" if args.mp3_highest else args.quality

    try:
        summary = download_playlist(
            url=args.url,
            output_dir=Path(args.output).expanduser().resolve(),
            limit=args.limit,
            audio_format=audio_format,
            quality=quality,
            use_archive=not args.no_archive,
        )
    except Exception as exc:
        print(f"\nError: {exc}", file=sys.stderr)
        return 1

    print("\nDownload complete!")
    print(f"  Playlist : {summary.playlist_title}")
    print(f"  Processed: {summary.downloaded}/{summary.total_found} songs")
    if summary.skipped_or_failed:
        print(f"  Unavailable/failed: {summary.skipped_or_failed}")
    print(f"  Saved to : {summary.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
