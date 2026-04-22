"""Amazon expense ingestion."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .common import RAW_SCHEMA_COLUMNS, init_raw_frame, normalize_columns, read_csv_loose

AMAZON_DATE_CANDIDATES = ["order_date", "date", "transaction_date"]
AMAZON_AMOUNT_CANDIDATES = ["item_total", "total", "amount", "order_total"]
AMAZON_MERCHANT_CANDIDATES = ["merchant", "seller", "description", "title"]
AMAZON_MEMO_CANDIDATES = ["order_id", "order_number", "memo"]
AMAZON_ACCOUNT_CANDIDATES = ["payment_method", "account"]
AMAZON_CURRENCY_CANDIDATES = ["currency", "curr"]


def _first_existing(df: pd.DataFrame, candidates: list[str]) -> str | None:
    for candidate in candidates:
        if candidate in df.columns:
            return candidate
    return None


def ingest_amazon_csv(file_path: Path) -> pd.DataFrame:
    raw = read_csv_loose(file_path)
    if raw.empty:
        return init_raw_frame()
    raw.columns = normalize_columns(raw.columns)

    date_col = _first_existing(raw, AMAZON_DATE_CANDIDATES)
    amount_col = _first_existing(raw, AMAZON_AMOUNT_CANDIDATES)
    merchant_col = _first_existing(raw, AMAZON_MERCHANT_CANDIDATES)
    memo_col = _first_existing(raw, AMAZON_MEMO_CANDIDATES)
    account_col = _first_existing(raw, AMAZON_ACCOUNT_CANDIDATES)
    currency_col = _first_existing(raw, AMAZON_CURRENCY_CANDIDATES)

    amount = (
        pd.to_numeric(raw[amount_col], errors="coerce")
        if amount_col
        else pd.Series([None] * len(raw))
    )

    staged = pd.DataFrame(
        {
            "transaction_date": raw[date_col] if date_col else None,
            "posted_date": raw[date_col] if date_col else None,
            "amount": amount * -1,  # spending represented as negative outflow
            "currency": raw[currency_col] if currency_col else "USD",
            "merchant_raw": raw[merchant_col] if merchant_col else "amazon",
            "memo": raw[memo_col] if memo_col else None,
            "account": raw[account_col] if account_col else None,
            "source": "amazon",
            "source_type": "csv",
            "source_file": file_path.name,
        }
    )
    return staged.reindex(columns=RAW_SCHEMA_COLUMNS)


def ingest_amazon_dir(directory: Path) -> pd.DataFrame:
    frames = []
    for file_path in sorted(directory.glob("*.csv")):
        frame = ingest_amazon_csv(file_path)
        if not frame.empty:
            frames.append(frame)
    if not frames:
        return init_raw_frame()
    return pd.concat(frames, ignore_index=True).reindex(columns=RAW_SCHEMA_COLUMNS)

