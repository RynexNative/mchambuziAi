"""CLI: python -m embedding_benchmark --model BAAI/bge-m3 --model sentence-transformers/LaBSE"""

from __future__ import annotations

import argparse
import hashlib
import sys
from datetime import UTC, datetime
from pathlib import Path

from embedding_benchmark.benchmark import evaluate_model
from embedding_benchmark.pairs import PairFileError, PairSet, read_pairs
from embedding_benchmark.report import DatasetInfo, RunReport, to_json, to_markdown

EVAL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_PAIRS = EVAL_DIR / "benchmark" / "jozi_za_sentensi.csv"
DEFAULT_OUT_DIR = EVAL_DIR / "benchmark" / "results"


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        pair_set = read_pairs(args.pairs)
    except PairFileError as exc:
        print(f"error: {args.pairs}: {exc}", file=sys.stderr)
        return 2
    if not pair_set.is_fully_reviewed and not args.allow_unreviewed:
        print(
            f"error: {pair_set.pending} pairs still have hali=inasubiri (not reviewed).\n"
            "Wait for the Kiswahili review, or pass --allow-unreviewed for a provisional run.",
            file=sys.stderr,
        )
        return 2

    from embedding_benchmark.embedders import SentenceTransformerEmbedder

    results = []
    for name in args.model:
        print(f"[{name}] loading...", file=sys.stderr)
        embedder = SentenceTransformerEmbedder(name, device=args.device)
        print(f"[{name}] encoding {len(pair_set.pairs)} pairs...", file=sys.stderr)
        results.append(evaluate_model(embedder, pair_set.pairs))

    report = RunReport(
        created_at=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        device=args.device,
        dataset=_dataset_info(args.pairs, pair_set),
        results=tuple(results),
    )
    _write(report, args.out_dir)
    return 0


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="embedding_benchmark",
        description="Compare embedding models on EN<->SW translation retrieval.",
    )
    parser.add_argument(
        "--model", action="append", required=True, help="Hugging Face id (repeat for each model)"
    )
    parser.add_argument("--pairs", type=Path, default=DEFAULT_PAIRS)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--device", default="cpu", help="cpu, cuda, mps")
    parser.add_argument(
        "--allow-unreviewed",
        action="store_true",
        help="run on unreviewed AI drafts; the report is marked PROVISIONAL",
    )
    return parser.parse_args(argv)


def _dataset_info(path: Path, pair_set: PairSet) -> DatasetInfo:
    try:
        shown = str(path.resolve().relative_to(EVAL_DIR.parent))
    except ValueError:
        shown = str(path)
    return DatasetInfo(
        path=shown,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        pairs_used=len(pair_set.pairs),
        rejected=pair_set.rejected,
        pending_review=pair_set.pending,
    )


def _write(report: RunReport, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = report.created_at.replace(":", "").replace("-", "")
    if report.provisional:
        stem = f"provisional-{stem}"
    markdown = to_markdown(report)
    (out_dir / f"{stem}.json").write_text(to_json(report), encoding="utf-8")
    (out_dir / f"{stem}.md").write_text(markdown, encoding="utf-8")
    print(markdown)
    print(f"Saved {out_dir / stem}.json and .md", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
