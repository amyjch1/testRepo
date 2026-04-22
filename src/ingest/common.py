"""Shared helpers for ingest adapters."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

RAW_SCHEMA_COLUMNS = [
    "transaction_date",
    "posted_date",
    "amount",
    "currency",
    "merchant_raw",
    "memo",
    "account",
    "source",
    "source_type",
    "source_file",
]


def normalize_columns(columns: Iterable[str]) -> list[str]:
    normalized = []
    for column in columns:
        cleaned = (
            str(column)
            .strip()
            .lower()
            .replace(" ", "_")
            .replace("-", "_")
            .replace("/", "_")
        )
        normalized.append(cleaned)
    return normalized


def init_raw_frame() -> pd.DataFrame:
    return pd.DataFrame(columns=RAW_SCHEMA_COLUMNS)


def read_csv_loose(path: Path) -> pd.DataFrame:
    """Read CSV while tolerating unknown encodings."""
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(path, encoding=encoding)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(path, encoding="latin-1")

