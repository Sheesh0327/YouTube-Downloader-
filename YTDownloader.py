"""YouTube downloader with offline transcription and local archive indexing."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yt_dlp


def get_download_options() -> dict[str, object]:
    download_folder = "My_Downloads"

    if not os.path.exists(download_folder):
        os.makedirs(download_folder)
        print(f"Created folder: {download_folder}")

    print("\n---- Download Menu ----")
    print("1. Video (MP4) - Best Quality")
    print("2. Video (MP4) - 1080p (or best quality below it)")
    print("3. Video (MP4) - 720p (or best quality below it)")
    print("4. Video (MP4) - 480p (or best quality below it)")
    print("5. Video (MP4) - 360p (or best quality below it)")
    print("6. Audio (MP3) - High Quality")

    choice = input("\nSelect an option (1-6): ")

    # Base options
    ydl_opts = {
        "outtmpl": "My_Downloads/%(title)s.%(ext)s",
        "noplaylist": True,
    }

    if choice == "1":
        ydl_opts["format"] = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
    elif choice == "2":
        ydl_opts["format"] = (
            "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/"
            "best[height<=1080][ext=mp4]/best"
        )
    elif choice == "3":
        ydl_opts["format"] = (
            "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/"
            "best[height<=720][ext=mp4]/best"
        )
    elif choice == "4":
        ydl_opts["format"] = (
            "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/"
            "best[height<=480][ext=mp4]/best"
        )
    elif choice == "5":
        ydl_opts["format"] = (
            "bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/"
            "best[height<=360][ext=mp4]/best"
        )
    elif choice == "6":
        ydl_opts.update(
            {
                "format": "bestaudio/best",
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
            }
        )

    else:
        print("Invalid choice. Defaulting to Best Quality Video.")
        ydl_opts["format"] = "bestvideo+bestaudio/best"

    return ydl_opts


def run_downloader() -> None:
    url = input("Paste the YouTube URL here: ")

    options = get_download_options()
    before_download = snapshot_download_directory(Path("My_Downloads"))

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            print("\nStarting download...")
            ydl.download([url])
            print("\nDownload complete! Your file is in the 'My_Downloads' folder.")

        process_downloaded_media(before_download)

    except Exception as e:
        print(f"\nError: {e}")
        print("Please check the URL and try again.")


def main() -> None:
    print("\n=== YouTube Downloader ===\n")
    run_downloader()


def snapshot_download_directory(download_root: Path) -> set[str]:
    """Return a recursive snapshot of files already present before downloading."""
    if not download_root.exists():
        return set()
    return {
        str(path.relative_to(download_root))
        for path in download_root.rglob("*")
        if path.is_file()
    }


def process_downloaded_media(before_download: set[str]) -> None:
    """Run offline archive processing for newly downloaded media."""
    from indexer import build_index_from_transcripts, detect_similar_documents, extract_keywords
    from organizer import categorize_video, move_download_to_category
    from transcriber import (
        TranscriptionDependencyError,
        TranscriptDocument,
        ensure_data_directories,
        save_transcript,
        transcribe_media,
    )

    ensure_data_directories()
    download_root = Path("My_Downloads")
    new_file = find_newest_download(download_root, before_download)
    if new_file is None:
        print("Archive processing skipped: could not determine the downloaded file.")
        return

    print(f"Preparing archive entry for: {new_file.name}")
    try:
        document = transcribe_media(new_file)
    except TranscriptionDependencyError as exc:
        print(f"Archive processing skipped: {exc}")
        return
    except Exception as exc:
        print(f"Archive processing failed during transcription: {exc}")
        return

    keywords = extract_keywords(document.text)
    category = categorize_video(document.title, document.text, keywords)
    final_path = move_download_to_category(document.source_path, category)

    updated_document = TranscriptDocument(
        source_path=final_path,
        title=document.title,
        text=document.text,
        transcript_path=document.transcript_path,
        language=document.language,
        duration_seconds=document.duration_seconds,
        created_at=document.created_at,
        keywords=keywords,
        category=category,
    )
    save_transcript(updated_document)

    index = build_index_from_transcripts()
    duplicates = detect_similar_documents(
        source_path=updated_document.source_path,
        index_data=index,
    )
    report_duplicates(duplicates)
    print(f"Archive updated in category: {category}")


def find_newest_download(download_root: Path, before_download: set[str]) -> Path | None:
    """Locate the file that was added or most recently updated by the download."""
    if not download_root.exists():
        return None

    candidates = [
        path
        for path in download_root.rglob("*")
        if path.is_file() and str(path.relative_to(download_root)) not in before_download
    ]
    if not candidates:
        candidates = [path for path in download_root.rglob("*") if path.is_file()]
        if not candidates:
            return None

    return max(candidates, key=lambda path: path.stat().st_mtime)


def report_duplicates(duplicates: list[Any]) -> None:
    """Print similar-document matches when the new transcript resembles existing items."""
    if not duplicates:
        return

    print("Potential duplicate or highly similar videos detected:")
    for match in duplicates:
        print(f"- {match.title} ({match.similarity:.2%} match)")


if __name__ == "__main__":
    main()
