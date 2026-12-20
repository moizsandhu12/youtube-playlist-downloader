#!/usr/bin/env python3
"""Desktop GUI for YouTube Playlist Downloader (up to 100 songs)."""

from __future__ import annotations

import os
from pathlib import Path
import platform
import subprocess
import threading
from tkinter import filedialog
from typing import Any

import customtkinter as ctk

import downloader


QUALITY_OPTIONS = {
    "320 kbps (Highest)": "320",
    "256 kbps": "256",
    "192 kbps": "192",
    "128 kbps": "128",
    "V0 (Best VBR)": "0",
}


def open_folder_in_file_manager(path: Path) -> None:
    """Open the target folder in Finder (macOS), Explorer (Windows), or xdg-open (Linux)."""
    system = platform.system()
    if system == "Darwin":
        subprocess.Popen(["open", str(path)])
    elif system == "Windows":
        os.startfile(str(path))  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open", str(path)])


class PlaylistDownloaderApp(ctk.CTk):
    """Simple, modern desktop application for downloading YouTube playlists."""

    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self.title("YouTube Playlist Downloader")
        self.geometry("680x600")
        self.minsize(620, 540)

        self._is_downloading = False
        self._last_song_id: str | None = None
        self._default_output = Path.home() / "Music" / "YouTube Downloads"

        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, padx=24, pady=(20, 10), sticky="ew")
        ctk.CTkLabel(
            header,
            text="YouTube Playlist Downloader",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            header,
            text="Download up to 100 songs in highest-quality MP3 with metadata & cover art",
            font=ctk.CTkFont(size=13),
            text_color=("gray40", "gray70"),
        ).pack(anchor="w", pady=(2, 0))

        # URL Card
        url_card = ctk.CTkFrame(self, corner_radius=12)
        url_card.grid(row=1, column=0, padx=24, pady=8, sticky="ew")
        url_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            url_card,
            text="Playlist URL",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, padx=16, pady=(12, 4), sticky="w")

        self.url_entry = ctk.CTkEntry(
            url_card,
            placeholder_text="https://www.youtube.com/playlist?list=...",
            height=38,
        )
        self.url_entry.grid(row=1, column=0, padx=(16, 8), pady=(0, 14), sticky="ew")

        ctk.CTkButton(
            url_card,
            text="Paste",
            width=76,
            height=38,
            fg_color=("gray75", "gray30"),
            hover_color=("gray65", "gray40"),
            text_color=("gray10", "gray95"),
            command=self._paste_url,
        ).grid(row=1, column=1, padx=(0, 16), pady=(0, 14))

        # Options Card
        opts_card = ctk.CTkFrame(self, corner_radius=12)
        opts_card.grid(row=2, column=0, padx=24, pady=8, sticky="ew")
        opts_card.grid_columnconfigure((0, 1, 2), weight=1)

        # Max songs slider
        self.limit_var = ctk.IntVar(value=downloader.MAX_SONGS)
        self.limit_label = ctk.CTkLabel(
            opts_card,
            text=f"Max Songs: {downloader.MAX_SONGS}",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.limit_label.grid(row=0, column=0, padx=16, pady=(12, 4), sticky="w")

        self.limit_slider = ctk.CTkSlider(
            opts_card,
            from_=1,
            to=downloader.MAX_SONGS,
            number_of_steps=downloader.MAX_SONGS - 1,
            variable=self.limit_var,
            command=self._on_limit_change,
        )
        self.limit_slider.grid(row=1, column=0, padx=16, pady=(0, 14), sticky="ew")

        # Format dropdown
        ctk.CTkLabel(
            opts_card,
            text="Format",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=1, padx=12, pady=(12, 4), sticky="w")

        self.format_menu = ctk.CTkOptionMenu(
            opts_card,
            values=list(downloader.SUPPORTED_FORMATS),
            height=34,
        )
        self.format_menu.set("mp3")
        self.format_menu.grid(row=1, column=1, padx=12, pady=(0, 14), sticky="ew")

        # Quality dropdown
        ctk.CTkLabel(
            opts_card,
            text="Audio Quality",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=2, padx=(12, 16), pady=(12, 4), sticky="w")

        self.quality_menu = ctk.CTkOptionMenu(
            opts_card,
            values=list(QUALITY_OPTIONS.keys()),
            height=34,
        )
        self.quality_menu.set("320 kbps (Highest)")
        self.quality_menu.grid(row=1, column=2, padx=(12, 16), pady=(0, 14), sticky="ew")

        # Output folder row inside opts_card
        ctk.CTkLabel(
            opts_card,
            text="Save Folder",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=2, column=0, columnspan=3, padx=16, pady=(2, 4), sticky="w")

        folder_row = ctk.CTkFrame(opts_card, fg_color="transparent")
        folder_row.grid(row=3, column=0, columnspan=3, padx=16, pady=(0, 14), sticky="ew")
        folder_row.grid_columnconfigure(0, weight=1)

        self.output_entry = ctk.CTkEntry(folder_row, height=36)
        self.output_entry.insert(0, str(self._default_output))
        self.output_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        ctk.CTkButton(
            folder_row,
            text="Browse",
            width=90,
            height=36,
            command=self._browse_folder,
        ).grid(row=0, column=1)

        # Action row
        action_row = ctk.CTkFrame(self, fg_color="transparent")
        action_row.grid(row=3, column=0, padx=24, pady=8, sticky="ew")
        action_row.grid_columnconfigure(0, weight=1)

        self.download_btn = ctk.CTkButton(
            action_row,
            text="Download Playlist",
            height=42,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="#E11D48",
            hover_color="#BE123C",
            command=self._start_download,
        )
        self.download_btn.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        self.open_btn = ctk.CTkButton(
            action_row,
            text="Open Folder",
            width=120,
            height=42,
            fg_color=("gray75", "gray30"),
            hover_color=("gray65", "gray40"),
            text_color=("gray10", "gray95"),
            command=self._open_output_folder,
        )
        self.open_btn.grid(row=0, column=1)

        # Progress & Log Card
        log_card = ctk.CTkFrame(self, corner_radius=12)
        log_card.grid(row=4, column=0, padx=24, pady=(8, 20), sticky="nsew")
        log_card.grid_columnconfigure(0, weight=1)
        log_card.grid_rowconfigure(2, weight=1)

        self.status_label = ctk.CTkLabel(
            log_card,
            text="Ready to download",
            font=ctk.CTkFont(size=13),
            anchor="w",
        )
        self.status_label.grid(row=0, column=0, padx=16, pady=(12, 6), sticky="ew")

        self.progress_bar = ctk.CTkProgressBar(log_card, height=10)
        self.progress_bar.set(0)
        self.progress_bar.grid(row=1, column=0, padx=16, pady=(0, 10), sticky="ew")

        self.log_box = ctk.CTkTextbox(
            log_card,
            font=ctk.CTkFont(family="Menlo" if platform.system() == "Darwin" else "Consolas", size=12),
            state="disabled",
        )
        self.log_box.grid(row=2, column=0, padx=16, pady=(0, 14), sticky="nsew")

    def _on_limit_change(self, value: float) -> None:
        self.limit_label.configure(text=f"Max Songs: {int(round(value))}")

    def _paste_url(self) -> None:
        try:
            text = self.clipboard_get().strip()
        except Exception:
            return
        if text:
            self.url_entry.delete(0, "end")
            self.url_entry.insert(0, text)

    def _browse_folder(self) -> None:
        selected = filedialog.askdirectory(initialdir=self.output_entry.get() or str(Path.home()))
        if selected:
            self.output_entry.delete(0, "end")
            self.output_entry.insert(0, selected)

    def _open_output_folder(self) -> None:
        target = Path(self.output_entry.get().strip() or self._default_output).expanduser()
        target.mkdir(parents=True, exist_ok=True)
        open_folder_in_file_manager(target)

    def _append_log(self, message: str) -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", message + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _set_controls_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        self.url_entry.configure(state=state)
        self.limit_slider.configure(state=state)
        self.format_menu.configure(state=state)
        self.quality_menu.configure(state=state)
        self.output_entry.configure(state=state)
        self.download_btn.configure(
            state=state,
            text="Download Playlist" if enabled else "Downloading...",
        )

    def _start_download(self) -> None:
        if self._is_downloading:
            return

        url = self.url_entry.get().strip()
        output_text = self.output_entry.get().strip() or str(self._default_output)
        output_dir = Path(output_text).expanduser().resolve()
        limit = int(round(self.limit_var.get()))
        audio_format = self.format_menu.get()
        quality = QUALITY_OPTIONS[self.quality_menu.get()]

        try:
            downloader.validate_playlist_url(url)
            downloader.validate_limit(limit)
        except ValueError as exc:
            self.status_label.configure(text=f"Error: {exc}")
            self._append_log(f"Error: {exc}")
            return

        self._is_downloading = True
        self._last_song_id = None
        self.progress_bar.set(0)
        self._set_controls_enabled(False)
        self.status_label.configure(text="Fetching playlist info...")
        self._append_log(f"Starting download (max {limit} songs, {audio_format.upper()} @ {quality} kbps)...")

        thread = threading.Thread(
            target=self._run_download_worker,
            args=(url, output_dir, limit, audio_format, quality),
            daemon=True,
        )
        thread.start()

    def _on_progress_hook(self, status_dict: dict[str, Any]) -> None:
        status = status_dict.get("status")
        info = status_dict.get("info_dict") or {}
        title = info.get("title") or "Unknown title"
        index = info.get("playlist_index")
        video_id = info.get("id")
        prefix = f"[{index}] " if index is not None else ""

        if status == "downloading":
            total = status_dict.get("total_bytes") or status_dict.get("total_bytes_estimate") or 0
            downloaded = status_dict.get("downloaded_bytes") or 0
            fraction = (downloaded / total) if total > 0 else 0.0
            percent_str = status_dict.get("_percent_str", "").strip()

            def update() -> None:
                if video_id and video_id != self._last_song_id:
                    self._last_song_id = video_id
                    self._append_log(f"{prefix}Downloading: {title}")
                self.status_label.configure(text=f"{prefix}{title} ({percent_str})")
                self.progress_bar.set(min(max(fraction, 0.0), 1.0))

            self.after(0, update)

        elif status == "finished":
            filename = Path(status_dict.get("filename", title)).name

            def update_done() -> None:
                self.progress_bar.set(1.0)
                self._append_log(f"  Saved: {filename}")

            self.after(0, update_done)

    def _run_download_worker(
        self,
        url: str,
        output_dir: Path,
        limit: int,
        audio_format: str,
        quality: str,
    ) -> None:
        try:
            summary = downloader.download_playlist(
                url=url,
                output_dir=output_dir,
                limit=limit,
                audio_format=audio_format,
                quality=quality,
                use_archive=True,
                on_progress=self._on_progress_hook,
            )

            def on_success() -> None:
                self.status_label.configure(
                    text=f"Done! {summary.downloaded}/{summary.total_found} songs saved."
                )
                self._append_log(
                    f"\nCompleted: {summary.playlist_title} "
                    f"({summary.downloaded}/{summary.total_found} songs) -> {summary.output_dir}\n"
                )
                self._is_downloading = False
                self._set_controls_enabled(True)

            self.after(0, on_success)
        except Exception as exc:
            def on_error() -> None:
                self.status_label.configure(text=f"Error: {exc}")
                self._append_log(f"Error: {exc}")
                self._is_downloading = False
                self._set_controls_enabled(True)

            self.after(0, on_error)


def main() -> None:
    app = PlaylistDownloaderApp()
    app.mainloop()


if __name__ == "__main__":
    main()
