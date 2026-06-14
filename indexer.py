"""TF-IDF indexing, keyword extraction, and similarity search for transcripts."""

from __future__ import annotations

import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from transcriber import DATA_DIR, TranscriptDocument, load_all_transcripts

INDEX_PATH = DATA_DIR / "tfidf_index.pkl"


@dataclass(slots=True)
class SearchResult:
    """A ranked transcript search result."""

    title: str
    source_path: Path
    category: str
    score: float
    keywords: list[str]


@dataclass(slots=True)
class DuplicateMatch:
    """A similarity match for likely duplicate or near-duplicate content."""

    title: str
    source_path: Path
    similarity: float


def extract_keywords(text: str, top_n: int = 8) -> list[str]:
    """Return the top TF-IDF terms for a single transcript."""
    cleaned_text = text.strip()
    if not cleaned_text:
        return []

    vectorizer = TfidfVectorizer(
        stop_words="english",
        lowercase=True,
        ngram_range=(1, 2),
        max_features=256,
    )
    matrix = vectorizer.fit_transform([cleaned_text])
    feature_names = vectorizer.get_feature_names_out()
    scores = matrix.toarray()[0]
    ranked_indices = scores.argsort()[::-1]

    keywords: list[str] = []
    for index in ranked_indices:
        candidate = feature_names[index].strip()
        if not candidate or candidate in ENGLISH_STOP_WORDS:
            continue
        keywords.append(candidate)
        if len(keywords) >= top_n:
            break
    return keywords


def build_index_from_transcripts() -> dict[str, Any]:
    """Rebuild and persist the transcript TF-IDF index."""
    documents = load_all_transcripts()
    if not documents:
        empty_index = {
            "records": [],
            "vectorizer": None,
            "matrix": None,
        }
        persist_index(empty_index)
        return empty_index

    corpus = [document.text for document in documents]
    vectorizer = TfidfVectorizer(
        stop_words="english",
        lowercase=True,
        ngram_range=(1, 2),
        max_features=5000,
        min_df=1,
    )
    matrix = vectorizer.fit_transform(corpus)
    records = [serialize_document(document) for document in documents]

    index_data = {
        "records": records,
        "vectorizer": vectorizer,
        "matrix": matrix,
    }
    persist_index(index_data)
    return index_data


def load_index() -> dict[str, Any]:
    """Load the persisted TF-IDF index from disk when it exists."""
    if not INDEX_PATH.exists():
        return build_index_from_transcripts()

    with INDEX_PATH.open("rb") as file:
        return pickle.load(file)


def persist_index(index_data: dict[str, Any]) -> None:
    """Persist index data to disk with pickle."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with INDEX_PATH.open("wb") as file:
        pickle.dump(index_data, file)


def search_index(query: str, top_k: int = 5) -> list[SearchResult]:
    """Search transcripts by cosine similarity against the persisted TF-IDF index."""
    index_data = load_index()
    vectorizer = index_data.get("vectorizer")
    matrix = index_data.get("matrix")
    records = index_data.get("records", [])
    if not query.strip() or vectorizer is None or matrix is None or not records:
        return []

    query_vector = vectorizer.transform([query])
    scores = cosine_similarity(query_vector, matrix).flatten()
    ranked_indices = scores.argsort()[::-1][:top_k]

    results: list[SearchResult] = []
    for index in ranked_indices:
        score = float(scores[index])
        if score <= 0:
            continue
        record = records[index]
        results.append(
            SearchResult(
                title=record["title"],
                source_path=Path(record["source_path"]),
                category=record.get("category", "Unsorted"),
                score=score,
                keywords=list(record.get("keywords", [])),
            )
        )
    return results


def detect_similar_documents(
    source_path: Path | str,
    index_data: dict[str, Any] | None = None,
    similarity_threshold: float = 0.8,
) -> list[DuplicateMatch]:
    """Find likely duplicate transcript entries using cosine similarity."""
    index_data = index_data or load_index()
    matrix = index_data.get("matrix")
    records = index_data.get("records", [])
    if matrix is None or len(records) < 2:
        return []

    normalized_target = str(Path(source_path).resolve())
    target_index = next(
        (index for index, record in enumerate(records) if record["source_path"] == normalized_target),
        None,
    )
    if target_index is None:
        return []

    similarities = cosine_similarity(matrix[target_index], matrix).flatten()
    matches: list[DuplicateMatch] = []
    for index, similarity in enumerate(similarities):
        if index == target_index or float(similarity) < similarity_threshold:
            continue
        record = records[index]
        matches.append(
            DuplicateMatch(
                title=record["title"],
                source_path=Path(record["source_path"]),
                similarity=float(similarity),
            )
        )
    matches.sort(key=lambda item: item.similarity, reverse=True)
    return matches


def serialize_document(document: TranscriptDocument) -> dict[str, Any]:
    """Convert a transcript document into index metadata."""
    return {
        "title": document.title,
        "source_path": str(document.source_path.resolve()),
        "category": document.category,
        "keywords": list(document.keywords),
        "created_at": document.created_at,
    }
