"""Unit tests for the YouTube Playlist Downloader."""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import downloader


class TestValidation(unittest.TestCase):
    def test_validate_limit_accepts_1_to_100(self) -> None:
        self.assertEqual(downloader.validate_limit(1), 1)
        self.assertEqual(downloader.validate_limit(50), 50)
        self.assertEqual(downloader.validate_limit(100), 100)

    def test_validate_limit_rejects_out_of_range(self) -> None:
        for invalid in (0, -5, 101, 500):
            with self.assertRaises(ValueError):
                downloader.validate_limit(invalid)

    def test_validate_playlist_url(self) -> None:
        url = "https://www.youtube.com/playlist?list=PL12345"
        self.assertEqual(downloader.validate_playlist_url(f"  {url}  "), url)

        for bad_url in ("", "   ", "youtube.com/playlist?list=123", "ftp://example.com"):
            with self.assertRaises(ValueError):
                downloader.validate_playlist_url(bad_url)

    def test_validate_format(self) -> None:
        self.assertEqual(downloader.validate_format("MP3"), "mp3")
        self.assertEqual(downloader.validate_format("best"), "best")
        with self.assertRaises(ValueError):
            downloader.validate_format("aac")

    def test_validate_quality(self) -> None:
        self.assertEqual(downloader.validate_quality("highest"), "320")
        self.assertEqual(downloader.validate_quality("v0"), "0")
        self.assertEqual(downloader.validate_quality("320"), "320")
        with self.assertRaises(ValueError):
            downloader.validate_quality("999")


class TestBuildOptions(unittest.TestCase):
    def test_playlist_limit_and_archive_options(self) -> None:
        opts = downloader.build_ydl_options(
            output_dir=Path("/tmp/music"),
            limit=75,
            audio_format="mp3",
            use_archive=True,
            ffmpeg_available=True,
        )
        self.assertEqual(opts["playlistend"], 75)
        self.assertTrue(opts["ignoreerrors"])
        self.assertEqual(opts["download_archive"], "/tmp/music/.downloaded_archive.txt")
        self.assertEqual(opts["postprocessors"][0]["key"], "FFmpegExtractAudio")
        self.assertEqual(opts["postprocessors"][0]["preferredcodec"], "mp3")
        self.assertEqual(opts["postprocessors"][0]["preferredquality"], "320")
        self.assertTrue(opts["writethumbnail"])

    def test_without_ffmpeg_skips_postprocessors(self) -> None:
        opts = downloader.build_ydl_options(
            output_dir=Path("/tmp/music"),
            limit=100,
            audio_format="mp3",
            use_archive=False,
            ffmpeg_available=False,
        )
        self.assertEqual(opts["playlistend"], 100)
        self.assertNotIn("postprocessors", opts)
        self.assertNotIn("download_archive", opts)


class TestDownloadPlaylist(unittest.TestCase):
    def test_download_playlist_counts_entries(self) -> None:
        fake_yt_dlp = MagicMock()
        ydl_instance = MagicMock()
        ydl_instance.extract_info.return_value = {
            "title": "My Top Songs",
            "entries": [{"id": "1"}, None, {"id": "3"}],
        }
        fake_yt_dlp.YoutubeDL.return_value.__enter__.return_value = ydl_instance

        with patch.dict(sys.modules, {"yt_dlp": fake_yt_dlp}), patch.object(
            downloader, "has_ffmpeg", return_value=True
        ):
            summary = downloader.download_playlist(
                url="https://www.youtube.com/playlist?list=PL123",
                output_dir=Path("/tmp/test_downloads"),
                limit=100,
                audio_format="mp3",
            )

        self.assertEqual(summary.playlist_title, "My Top Songs")
        self.assertEqual(summary.total_found, 3)
        self.assertEqual(summary.downloaded, 2)
        self.assertEqual(summary.skipped_or_failed, 1)

    def test_cli_rejects_limit_over_100(self) -> None:
        exit_code = downloader.main(
            ["https://www.youtube.com/playlist?list=PL123", "--limit", "101"]
        )
        self.assertEqual(exit_code, 1)

    def test_cli_mp3_highest_sets_mp3_320(self) -> None:
        with patch.object(
            downloader,
            "download_playlist",
            return_value=downloader.DownloadSummary(
                playlist_title="Test",
                total_found=1,
                downloaded=1,
                skipped_or_failed=0,
                output_dir=Path("/tmp/out"),
            ),
        ) as mock_download:
            exit_code = downloader.main(
                [
                    "https://www.youtube.com/playlist?list=PL123",
                    "-f",
                    "wav",
                    "-q",
                    "128",
                    "--mp3-highest",
                ]
            )
        self.assertEqual(exit_code, 0)
        self.assertEqual(mock_download.call_args.kwargs["audio_format"], "mp3")
        self.assertEqual(mock_download.call_args.kwargs["quality"], "320")


if __name__ == "__main__":
    unittest.main()
