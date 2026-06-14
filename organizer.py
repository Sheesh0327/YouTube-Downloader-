"""Helpers for categorizing and organizing downloaded media files."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

CATEGORY_KEYWORDS: dict[str, set[str]] = {
    "Programming": {
        "algorithm",
        "api",
        "code",
        "coding",
        "developer",
        "javascript",
        "python",
        "software",
        "tutorial",
    },
    "AI_ML": {
        "ai",
        "artificial intelligence",
        "deep learning",
        "llm",
        "machine learning",
        "model",
        "neural",
        "training",
    },
    "Business": {
        "brand",
        "business",
        "economy",
        "finance",
        "leadership",
        "management",
        "marketing",
        "startup",
    },
    "Education": {
        "class",
        "course",
        "education",
        "history",
        "lesson",
        "lecture",
        "science",
        "study",
    },
    "Entertainment": {
        "comedy",
        "documentary",
        "episode",
        "entertainment",
        "movie",
        "music",
        "reaction",
        "review",
        "show",
    },
}


def categorize_video(title: str, transcript: str, keywords: list[str]) -> str:
    """Assign a topic folder using transcript and keyword matching."""
    searchable_text = normalize_text(" ".join([title, transcript, " ".join(keywords)]))
    category_scores: dict[str, int] = {}

    for category, terms in CATEGORY_KEYWORDS.items():
        score = sum(searchable_text.count(term) for term in terms)
        category_scores[category] = score

    best_category, best_score = max(category_scores.items(), key=lambda item: item[1])
    return best_category if best_score > 0 else "Unsorted"


def move_download_to_category(source_path: Path, category: str) -> Path:
    """Move a downloaded file into its category folder."""
    resolved_source = source_path.resolve()
    destination_dir = Path("My_Downloads") / category
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination_path = destination_dir / resolved_source.name

    if resolved_source == destination_path.resolve():
        return destination_path.resolve()

    if destination_path.exists():
        destination_path = destination_dir / unique_name(resolved_source.stem, resolved_source.suffix, destination_dir)

    shutil.move(str(resolved_source), str(destination_path))
    return destination_path.resolve()


def unique_name(stem: str, suffix: str, destination_dir: Path) -> str:
    """Generate a non-conflicting filename inside the destination directory."""
    counter = 1
    while True:
        candidate = f"{stem}_{counter}{suffix}"
        if not (destination_dir / candidate).exists():
            return candidate
        counter += 1


def normalize_text(text: str) -> str:
    """Normalize free text into a lowercase token stream."""
    lowered = text.lower()
    return re.sub(r"\s+", " ", lowered)
