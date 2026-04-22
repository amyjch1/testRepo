"""Bank/credit statement CSV ingestion."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .common import RAW_SCHEMA_COLUMNS, init_raw_frame, normalize_columns, read_csv_loose

DATE_CANDIDATES = ["transaction_date", "date", "trans_date"]
POSTED_DATE_CANDIDATES = ["posted_date", "post_date", "posting_date"]
DESCRIPTION_CANDIDATES = ["description", "merchant", "payee", "name"]
MEMO_CANDIDATES = ["memo", "note", "details"]
ACCOUNT_CANDIDATES = ["account", "account_name", "account_number"]
AMOUNT_CANDIDATES = ["amount", "transaction_amount"]
DEBIT_CANDIDATES = ["debit", "withdrawal", "payment"]
CREDIT_CANDIDATES = ["credit", "deposit"]
CURRENCY_CANDIDATES = ["currency", "curr"]


def _first_existing(df: pd.DataFrame, candidates: list[str]) -> str | None:
    for candidate in candidates:
        if candidate in df.columns:
            return candidate
    return None


def _coalesce_amount(df: pd.DataFrame) -> pd.Series:
    amount_col = _first_existing(df, AMOUNT_CANDIDATES)
    if amount_col:
        return pd.to_numeric(df[amount_col], errors="coerce")

    debit_col = _first_existing(df, DEBIT_CANDIDATES)
    credit_col = _first_existing(df, CREDIT_CANDIDATES)
    if debit_col or credit_col:
        debit = pd.to_numeric(df[debit_col], errors="coerce") if debit_col else 0
        credit = pd.to_numeric(df[credit_col], errors="coerce") if credit_col else 0
        return credit.fillna(0) - debit.fillna(0)

    return pd.Series([None] * len(df))


def ingest_statement_csv(file_path: Path) -> pd.DataFrame:
    raw = read_csv_loose(file_path)
    if raw.empty:
        return init_raw_frame()

    raw.columns = normalize_columns(raw.columns)

    date_col = _first_existing(raw, DATE_CANDIDATES)
    posted_col = _first_existing(raw, POSTED_DATE_CANDIDATES) or date_col
    desc_col = _first_existing(raw, DESCRIPTION_CANDIDATES)
    memo_col = _first_existing(raw, MEMO_CANDIDATES)
    account_col = _first_existing(raw, ACCOUNT_CANDIDATES)
    currency_col = _first_existing(raw, CURRENCY_CANDIDATES)

    staged = pd.DataFrame(
        {
            "transaction_date": raw[date_col] if date_col else raw[posted_col],
            "posted_date": raw[posted_col] if posted_col else None,
            "amount": _coalesce_amount(raw),
            "currency": raw[currency_col] if currency_col else "USD",
            "merchant_raw": raw[desc_col] if desc_col else None,
            "memo": raw[memo_col] if memo_col else None,
            "account": raw[account_col] if account_col else None,
            "source": "statement",
            "source_type": "csv",
            "source_file": file_path.name,
        }
    )
    return staged.reindex(columns=RAW_SCHEMA_COLUMNS)


def ingest_statement_csv_dir(directory: Path) -> pd.DataFrame:
    frames = []
    for file_path in sorted(directory.glob("*.csv")):
        frame = ingest_statement_csv(file_path)
        if not frame.empty:
            frames.append(frame)
    if not frames:
        return init_raw_frame()
    return pd.concat(frames, ignore_index=True).reindex(columns=RAW_SCHEMA_COLUMNS)

