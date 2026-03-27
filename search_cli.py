"""Command-line search interface for the local transcript archive."""

from __future__ import annotations

import argparse

from indexer import search_index


def build_parser() -> argparse.ArgumentParser:
    """Create the search CLI argument parser."""
    parser = argparse.ArgumentParser(description="Search the offline YouTube transcript archive.")
    parser.add_argument("query", help="Keywords or phrase to search for.")
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Maximum number of results to display.",
    )
    return parser


def main() -> None:
    """Execute a transcript archive search from the terminal."""
    parser = build_parser()
    args = parser.parse_args()
    results = search_index(args.query, top_k=args.top_k)

    if not results:
        print("No matching archive entries found.")
        return

    for index, result in enumerate(results, start=1):
        print(f"{index}. {result.title}")
        print(f"   score: {result.score:.4f}")
        print(f"   category: {result.category}")
        print(f"   path: {result.source_path}")
        if result.keywords:
            print(f"   keywords: {', '.join(result.keywords)}")


if __name__ == "__main__":
    main()
