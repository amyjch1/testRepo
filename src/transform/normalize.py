"""Normalization and deduplication for staged transactions."""

from __future__ import annotations

import hashlib
import re

import pandas as pd

from .schema import CANONICAL_COLUMNS

CARD_NOISE_PATTERN = re.compile(
    r"(purchase|debit|credit|pos|card\s*\d{2,4}|x{2,}\d{2,4}|#\d{2,})",
    flags=re.IGNORECASE,
)
WHITESPACE_PATTERN = re.compile(r"\s+")


def clean_merchant(merchant: str | None) -> str:
    if not merchant:
        return ""
    value = str(merchant).lower()
    value = CARD_NOISE_PATTERN.sub(" ", value)
    value = re.sub(r"[^a-z0-9& ]+", " ", value)
    value = WHITESPACE_PATTERN.sub(" ", value).strip()
    return value


def build_transaction_id(row: pd.Series) -> str:
    key = "|".join(
        [
            str(row.get("transaction_date", "")),
            str(row.get("posted_date", "")),
            str(row.get("amount", "")),
            str(row.get("merchant_clean", "")),
            str(row.get("account", "")),
            str(row.get("source_file", "")),
        ]
    )
    return hashlib.sha1(key.encode("utf-8")).hexdigest()


def normalize_transactions(staged_df: pd.DataFrame) -> pd.DataFrame:
    df = staged_df.copy()
    if df.empty:
        return pd.DataFrame(columns=CANONICAL_COLUMNS + ["anomaly_reason"])

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"], errors="coerce"
    ).dt.date
    df["posted_date"] = pd.to_datetime(df["posted_date"], errors="coerce").dt.date

    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df["currency"] = df["currency"].fillna("USD").astype(str).str.upper()
    df["merchant_raw"] = df["merchant_raw"].fillna("").astype(str).str.strip()
    df["merchant_clean"] = df["merchant_raw"].map(clean_merchant)
    df["memo"] = df["memo"].fillna("").astype(str).str.strip()
    df["account"] = df["account"].fillna("unknown").astype(str).str.strip()
    df["source"] = df["source"].fillna("unknown")
    df["source_type"] = df["source_type"].fillna("unknown")

    df["transaction_id"] = df.apply(build_transaction_id, axis=1)

    df["anomaly_reason"] = ""
    df.loc[df["transaction_date"].isna(), "anomaly_reason"] += "missing_transaction_date;"
    df.loc[df["amount"].isna(), "anomaly_reason"] += "missing_amount;"
    df.loc[df["amount"].abs() > 50000, "anomaly_reason"] += "outlier_amount;"
    df.loc[df["merchant_clean"] == "", "anomaly_reason"] += "missing_merchant;"

    # Default categorization placeholders set before category engine runs.
    df["category"] = "Uncategorized"
    df["subcategory"] = "Needs Review"
    df["category_confidence"] = 0.0
    df["category_reason"] = "unassigned"
    df["needs_review"] = True

    return df.reindex(columns=CANONICAL_COLUMNS + ["anomaly_reason", "source_file"])


def deduplicate_transactions(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    deduped = df.sort_values(["transaction_date", "posted_date"]).drop_duplicates(
        subset=["transaction_id"], keep="first"
    )
    return deduped.reset_index(drop=True)

