"""Offline media transcription helpers powered by Whisper."""

from __future__ import annotations

import json
import shutil
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from hashlib import sha1
from pathlib import Path
from typing import Any

try:
    import whisper
except ImportError:  # pragma: no cover - depends on local environment
    whisper = None

DATA_DIR = Path("data")
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"
DEFAULT_MODEL_NAME = "base"


class TranscriptionDependencyError(RuntimeError):
    """Raised when local dependencies required for offline transcription are missing."""


@dataclass(slots=True)
class TranscriptDocument:
    """Represents a persisted transcript and its local archive metadata."""

    source_path: Path
    title: str
    text: str
    transcript_path: Path
    language: str | None
    duration_seconds: float | None
    created_at: str
    keywords: list[str] = field(default_factory=list)
    category: str = "Unsorted"

    def to_dict(self) -> dict[str, Any]:
        """Serialize the document into a JSON-safe mapping."""
        payload = asdict(self)
        payload["source_path"] = str(self.source_path)
        payload["transcript_path"] = str(self.transcript_path)
        return payload

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "TranscriptDocument":
        """Rehydrate a transcript document from JSON data."""
        return cls(
            source_path=Path(payload["source_path"]),
            title=payload["title"],
            text=payload["text"],
            transcript_path=Path(payload["transcript_path"]),
            language=payload.get("language"),
            duration_seconds=payload.get("duration_seconds"),
            created_at=payload["created_at"],
            keywords=list(payload.get("keywords", [])),
            category=payload.get("category", "Unsorted"),
        )


def ensure_data_directories() -> None:
    """Create data directories used by the offline archive."""
    TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)


def transcribe_media(media_path: Path, model_name: str = DEFAULT_MODEL_NAME) -> TranscriptDocument:
    """Generate a transcript document from a local audio or video file."""
    ensure_data_directories()
    validate_transcription_dependencies()

    resolved_path = media_path.resolve()
    model = whisper.load_model(model_name, device="cpu")
    result = model.transcribe(str(resolved_path), fp16=False, verbose=False)

    text = normalize_whitespace(result.get("text", ""))
    if not text:
        raise RuntimeError("Whisper completed but returned an empty transcript.")

    transcript_path = transcript_file_path(resolved_path)
    document = TranscriptDocument(
        source_path=resolved_path,
        title=resolved_path.stem,
        text=text,
        transcript_path=transcript_path,
        language=result.get("language"),
        duration_seconds=read_duration(result),
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    save_transcript(document)
    return document


def save_transcript(document: TranscriptDocument) -> None:
    """Persist transcript metadata and text to disk."""
    ensure_data_directories()
    with document.transcript_path.open("w", encoding="utf-8") as file:
        json.dump(document.to_dict(), file, ensure_ascii=False, indent=2)


def load_transcript(path: Path) -> TranscriptDocument:
    """Load a transcript JSON document from disk."""
    with path.open("r", encoding="utf-8") as file:
        payload = json.load(file)
    return TranscriptDocument.from_dict(payload)


def load_all_transcripts() -> list[TranscriptDocument]:
    """Return every transcript document currently stored in the archive."""
    ensure_data_directories()
    documents: list[TranscriptDocument] = []
    for transcript_path in sorted(TRANSCRIPTS_DIR.glob("*.json")):
        try:
            documents.append(load_transcript(transcript_path))
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            continue
    return documents


def validate_transcription_dependencies() -> None:
    """Verify the local machine can run Whisper transcription fully offline."""
    if whisper is None:
        raise TranscriptionDependencyError(
            "openai-whisper is not installed, so offline transcription is unavailable."
        )
    if shutil.which("ffmpeg") is None:
        raise TranscriptionDependencyError(
            "ffmpeg was not found on PATH, which Whisper requires for local media decoding."
        )


def transcript_file_path(media_path: Path) -> Path:
    """Build a stable transcript file path from the media file path."""
    digest = sha1(str(media_path).encode("utf-8")).hexdigest()[:12]
    safe_stem = "".join(character if character.isalnum() or character in "-_" else "_" for character in media_path.stem)
    return TRANSCRIPTS_DIR / f"{safe_stem}_{digest}.json"


def normalize_whitespace(text: str) -> str:
    """Collapse repeated whitespace into single spaces."""
    return " ".join(text.split())


def read_duration(result: dict[str, Any]) -> float | None:
    """Infer transcript duration from Whisper segments when available."""
    segments = result.get("segments") or []
    if not segments:
        return None
    last_segment = segments[-1]
    end_time = last_segment.get("end")
    return float(end_time) if isinstance(end_time, (int, float)) else None
