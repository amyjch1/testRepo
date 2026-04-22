#!/usr/bin/env python3
"""Validate processed outputs for QA checks."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd


def fail(message: str) -> None:
    print(f"[FAIL] {message}")
    sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate processed transaction outputs.")
    parser.add_argument(
        "--processed-dir",
        default="data/processed",
        help="Directory containing transactions_clean.csv and related files.",
    )
    parser.add_argument("--max-uncategorized-rate", type=float, default=0.15)
    parser.add_argument("--max-duplicate-rate", type=float, default=0.001)
    args = parser.parse_args()

    processed_dir = Path(args.processed_dir)
    tx_path = processed_dir / "transactions_clean.csv"
    if not tx_path.exists():
        fail(f"Missing required output: {tx_path}")

    tx = pd.read_csv(tx_path)
    if tx.empty:
        print("[WARN] transactions_clean.csv is empty.")
        sys.exit(0)

    required_cols = ["transaction_id", "transaction_date", "amount", "category", "source"]
    missing = [c for c in required_cols if c not in tx.columns]
    if missing:
        fail(f"Missing required columns: {missing}")

    null_critical = tx[required_cols].isna().sum().to_dict()
    duplicate_rate = tx["transaction_id"].duplicated().mean()
    uncategorized_rate = (
        tx["category"].fillna("Uncategorized").eq("Uncategorized").mean()
    )

    print(f"Rows: {len(tx)}")
    print(f"Duplicate transaction_id rate: {duplicate_rate:.4%}")
    print(f"Uncategorized rate: {uncategorized_rate:.4%}")
    print(f"Null critical fields: {null_critical}")

    if duplicate_rate > args.max_duplicate_rate:
        fail(
            f"Duplicate rate {duplicate_rate:.4%} exceeds threshold {args.max_duplicate_rate:.4%}"
        )
    if uncategorized_rate > args.max_uncategorized_rate:
        fail(
            f"Uncategorized rate {uncategorized_rate:.4%} exceeds threshold {args.max_uncategorized_rate:.4%}"
        )
    if any(value > 0 for value in null_critical.values()):
        fail("Critical null checks failed.")

    print("[PASS] Output validation passed.")


if __name__ == "__main__":
    main()

