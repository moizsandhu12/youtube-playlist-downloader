# YouTube Playlist Downloader

Download up to **100 songs** from a YouTube playlist as audio files (`mp3`, `m4a`, `opus`, `wav`, `flac`, or native `best` audio).

## Download (v1.0.0)
Pre-built desktop apps are available on the [GitHub Releases page](https://github.com/moizsandhu12/youtube-playlist-downloader/releases/tag/v1.0.0):
- **macOS (Apple Silicon):** `YouTube-Playlist-Downloader-macOS-AppleSilicon.dmg`
- **Windows:** `YouTube-Playlist-Downloader-Windows.exe`

## Features
- Hard-capped at **100 songs** per run (`--limit 1..100`, default `100`).
- Supports both **CLI arguments** and **interactive mode** (run with no arguments).
- Skips unavailable/private videos without stopping the playlist.
- Tracks already-downloaded songs in `.downloaded_archive.txt` so re-runs only fetch new songs.
- Embeds metadata and cover art when `ffmpeg` is installed (gracefully falls back to native audio if `ffmpeg` is not available).

## Setup

1. Create/activate the virtual environment and install `yt-dlp`:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. *(Optional, recommended for MP3 conversion and cover art)* Install `ffmpeg`:
   ```bash
   brew install ffmpeg
   ```

## Usage

**Interactive mode:**
```bash
.venv/bin/python downloader.py
```

**CLI mode:**
```bash
# Download up to 100 songs as highest-quality MP3 (320 kbps) into ./downloads
.venv/bin/python downloader.py "https://www.youtube.com/playlist?list=YOUR_PLAYLIST_ID" --mp3-highest

# Download the first 25 songs as M4A into ~/Music/Playlists
.venv/bin/python downloader.py "https://www.youtube.com/playlist?list=YOUR_PLAYLIST_ID" -n 25 -f m4a -o ~/Music/Playlists
```

## Run Tests
```bash
.venv/bin/python -m unittest discover -s tests -v
```

## Contributors & Tools
Built with the help of:
- **Antigravity**
- **Visual Studio Code**
- **Claude**

## Buy Me a Coffee ☕
If you find this project useful, feel free to support via Bitcoin (Trust Wallet):

```text
bc1qzad2vwyypux6kfgn0jz9wp3q0ngukhsqyaj6sz
```

