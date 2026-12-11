"""CLI script to chunk quality_checked_pages.jsonl with a chosen strategy."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.chunking import ChunkConfig, chunk_corpus, load_pages, save_chunks

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Chunk cleaned corpus pages.")
    parser.add_argument(
        "--strategy",
        choices=["fixed_token", "recursive_char", "sentence"],
        default="fixed_token",
    )
    parser.add_argument("--chunk-size", type=int, default=512)
    parser.add_argument("--overlap", type=int, default=64)
    parser.add_argument("--cross-page", action="store_true")
    parser.add_argument(
        "--input",
        type=Path,
        default=ROOT_DIR / "data" / "processed" / "quality_checked_pages.jsonl",
    )
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    out_path = args.output or (
        ROOT_DIR
        / "data"
        / "processed"
        / f"chunks_{args.strategy}_{args.chunk_size}.jsonl"
    )
    cfg = ChunkConfig(
        strategy=args.strategy,
        chunk_size=args.chunk_size,
        overlap=args.overlap,
        cross_page=args.cross_page,
    )
    pages = load_pages(args.input)
    chunks = chunk_corpus(pages, cfg)
    save_chunks(chunks, out_path)
    logger.info(
        "Generated %d chunks (%s, size=%d, overlap=%d) -> %s",
        len(chunks),
        cfg.strategy,
        cfg.chunk_size,
        cfg.overlap,
        out_path,
    )


if __name__ == "__main__":
    main()
