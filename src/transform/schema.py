"""Canonical transaction schema used across the pipeline."""

CANONICAL_COLUMNS = [
    "transaction_date",
    "posted_date",
    "amount",
    "currency",
    "merchant_raw",
    "merchant_clean",
    "source",
    "source_type",
    "account",
    "memo",
    "transaction_id",
    "category",
    "subcategory",
    "category_confidence",
    "category_reason",
    "needs_review",
]

DERIVED_COLUMNS = [
    "year",
    "month",
    "year_month",
    "is_amazon",
    "is_transfer",
]
