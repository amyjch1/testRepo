#!/usr/bin/env python3
"""Run the expense data prep pipeline."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pipeline import run_pipeline  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run expense data prep pipeline.")
    parser.add_argument("--data-root", default=str(ROOT / "data"))
    parser.add_argument("--config-root", default=str(ROOT / "config"))
    parser.add_argument("--output-root", default=str(ROOT / "data" / "processed"))
    parser.add_argument("--disable-ai", action="store_true")
    parser.add_argument("--ai-model", default="gpt-4o-mini")
    parser.add_argument("--ai-confidence-threshold", type=float, default=0.7)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    stats = run_pipeline(
        data_root=Path(args.data_root),
        config_root=Path(args.config_root),
        output_root=Path(args.output_root),
        ai_enabled=not args.disable_ai,
        ai_model=args.ai_model,
        ai_confidence_threshold=args.ai_confidence_threshold,
    )
    print("Pipeline completed.")
    for key, value in stats.items():
        print(f"- {key}: {value}")


if __name__ == "__main__":
    main()

