"""Tableau-ready exports."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def add_derived_fields(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    transaction_ts = pd.to_datetime(result["transaction_date"], errors="coerce")
    result["year"] = transaction_ts.dt.year
    result["month"] = transaction_ts.dt.month
    result["year_month"] = transaction_ts.dt.strftime("%Y-%m")
    merchant_text = (
        result["merchant_clean"].fillna("").astype(str)
        + " "
        + result["merchant_raw"].fillna("").astype(str)
    )
    merchant_amazon_match = merchant_text.str.contains(
        r"\b(?:amazon|amzn|kindle)\b", case=False, regex=True
    )
    result["is_amazon"] = result["source"].eq("amazon") | merchant_amazon_match
    result["is_transfer"] = result["category"].eq("Transfers")
    return result


def build_monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=["year_month", "category", "subcategory", "transaction_count", "total_amount"]
        )
    grouped = (
        df.groupby(["year_month", "category", "subcategory"], dropna=False)
        .agg(transaction_count=("transaction_id", "count"), total_amount=("amount", "sum"))
        .reset_index()
    )
    return grouped


def export_tableau_outputs(
    transactions_df: pd.DataFrame,
    categories_df: pd.DataFrame,
    suggestions_df: pd.DataFrame,
    output_dir: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    transactions_clean = add_derived_fields(transactions_df)
    rejected_mask = (
        transactions_clean["transaction_id"].isna()
        | transactions_clean["transaction_date"].isna()
        | transactions_clean["amount"].isna()
    )
    rejected_transactions = transactions_clean[rejected_mask].copy()
    transactions_clean = transactions_clean[~rejected_mask].copy()
    monthly_summary = build_monthly_summary(transactions_clean)

    transactions_clean.to_csv(output_dir / "transactions_clean.csv", index=False)
    categories_df.to_csv(output_dir / "categories.csv", index=False)
    monthly_summary.to_csv(output_dir / "monthly_summary.csv", index=False)
    rejected_transactions.to_csv(output_dir / "rejected_transactions.csv", index=False)

    review_columns = [
        "transaction_id",
        "merchant_clean",
        "amount",
        "suggested_category",
        "suggested_subcategory",
        "confidence",
        "reason",
        "needs_review",
    ]
    if suggestions_df.empty:
        pd.DataFrame(columns=review_columns).to_csv(
            output_dir / "ai_suggestions_review.csv", index=False
        )
    else:
        suggestions_df.reindex(columns=review_columns).to_csv(
            output_dir / "ai_suggestions_review.csv", index=False
        )

