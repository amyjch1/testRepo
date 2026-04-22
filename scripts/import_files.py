#!/usr/bin/env python3
"""Import source files into pipeline raw folders.

This script is designed for the common workflow where a user has downloaded
mixed files (bank CSVs, statement PDFs, Amazon CSVs) into one folder.
"""

from __future__ import annotations

import argparse
import csv
import shutil
from pathlib import Path


AMAZON_HEADER_HINTS = {
    "order_id",
    "order_number",
    "item_total",
    "seller",
    "payment_method",
    "shipment_date",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Import downloaded statement and Amazon files into raw folders."
    )
    parser.add_argument(
        "--source-dir",
        required=True,
        help="Folder containing downloaded CSV/PDF files (searched recursively).",
    )
    parser.add_argument(
        "--data-root",
        default="data",
        help="Pipeline data root. Defaults to ./data",
    )
    parser.add_argument(
        "--move",
        action="store_true",
        help="Move files instead of copying them.",
    )
    return parser.parse_args()


def read_csv_headers(path: Path) -> set[str]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            row = next(reader, [])
        return {cell.strip().lower().replace(" ", "_") for cell in row if cell}
    except Exception:
        return set()


def is_amazon_csv(path: Path) -> bool:
    lower_name = path.name.lower()
    if "amazon" in lower_name:
        return True
    headers = read_csv_headers(path)
    return bool(headers.intersection(AMAZON_HEADER_HINTS))


def unique_destination(dest_dir: Path, filename: str) -> Path:
    candidate = dest_dir / filename
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    suffix = candidate.suffix
    index = 1
    while True:
        candidate = dest_dir / f"{stem}_{index}{suffix}"
        if not candidate.exists():
            return candidate
        index += 1


def import_files(source_dir: Path, data_root: Path, move_files: bool) -> dict[str, int]:
    statements_csv = data_root / "raw" / "statements_csv"
    statements_pdf = data_root / "raw" / "statements_pdf"
    amazon_dir = data_root / "raw" / "amazon"
    for folder in (statements_csv, statements_pdf, amazon_dir):
        folder.mkdir(parents=True, exist_ok=True)

    counts = {"statement_csv": 0, "statement_pdf": 0, "amazon_csv": 0, "skipped": 0}
    operation = shutil.move if move_files else shutil.copy2

    for path in sorted(source_dir.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            dest = unique_destination(statements_pdf, path.name)
            operation(str(path), str(dest))
            counts["statement_pdf"] += 1
        elif suffix == ".csv":
            if is_amazon_csv(path):
                dest = unique_destination(amazon_dir, path.name)
                operation(str(path), str(dest))
                counts["amazon_csv"] += 1
            else:
                dest = unique_destination(statements_csv, path.name)
                operation(str(path), str(dest))
                counts["statement_csv"] += 1
        else:
            counts["skipped"] += 1
    return counts


def main() -> None:
    args = parse_args()
    source_dir = Path(args.source_dir).expanduser().resolve()
    if not source_dir.exists() or not source_dir.is_dir():
        raise SystemExit(f"Source dir does not exist or is not a directory: {source_dir}")

    data_root = Path(args.data_root).expanduser().resolve()
    counts = import_files(source_dir=source_dir, data_root=data_root, move_files=args.move)

    print("Import complete.")
    print(f"- statement csv copied: {counts['statement_csv']}")
    print(f"- statement pdf copied: {counts['statement_pdf']}")
    print(f"- amazon csv copied: {counts['amazon_csv']}")
    print(f"- skipped files: {counts['skipped']}")


if __name__ == "__main__":
    main()

