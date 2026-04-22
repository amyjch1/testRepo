"""End-to-end expense data pipeline."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from categorize.ai_suggester import AISuggestionConfig, apply_ai_suggestions
from categorize.rules_engine import apply_rules, load_rules
from export.tableau_export import export_tableau_outputs
from ingest.amazon_ingest import ingest_amazon_dir
from ingest.csv_ingest import ingest_statement_csv_dir
from ingest.pdf_ingest import ingest_statement_pdf_dir
from transform.normalize import deduplicate_transactions, normalize_transactions


def run_pipeline(
    data_root: Path,
    config_root: Path,
    output_root: Path,
    ai_enabled: bool = True,
    ai_model: str = "gpt-4o-mini",
    ai_confidence_threshold: float = 0.7,
) -> dict[str, int]:
    statements_csv_dir = data_root / "raw" / "statements_csv"
    statements_pdf_dir = data_root / "raw" / "statements_pdf"
    amazon_dir = data_root / "raw" / "amazon"
    intermediate_dir = data_root / "intermediate"

    categories_path = config_root / "categories.csv"
    rules_path = config_root / "category_rules.csv"

    csv_df = ingest_statement_csv_dir(statements_csv_dir) if statements_csv_dir.exists() else pd.DataFrame()
    pdf_df = ingest_statement_pdf_dir(statements_pdf_dir) if statements_pdf_dir.exists() else pd.DataFrame()
    amazon_df = ingest_amazon_dir(amazon_dir) if amazon_dir.exists() else pd.DataFrame()

    staged_df = pd.concat([csv_df, pdf_df, amazon_df], ignore_index=True)
    normalized_df = normalize_transactions(staged_df)
    deduped_df = deduplicate_transactions(normalized_df)

    rules_df = load_rules(str(rules_path))
    categories_df = pd.read_csv(categories_path)
    rules_categorized_df = apply_rules(deduped_df, rules_df)

    ai_config = AISuggestionConfig(
        enabled=ai_enabled,
        confidence_threshold=ai_confidence_threshold,
        model=ai_model,
    )
    categorized_df, suggestions_df = apply_ai_suggestions(
        rules_categorized_df, categories_df, ai_config
    )

    intermediate_dir.mkdir(parents=True, exist_ok=True)
    staged_df.to_csv(intermediate_dir / "staged_transactions.csv", index=False)
    normalized_df.to_csv(intermediate_dir / "normalized_transactions.csv", index=False)
    categorized_df.to_csv(intermediate_dir / "categorized_transactions.csv", index=False)

    export_tableau_outputs(
        transactions_df=categorized_df,
        categories_df=categories_df,
        suggestions_df=suggestions_df,
        output_dir=output_root,
    )

    return {
        "staged_rows": len(staged_df),
        "normalized_rows": len(normalized_df),
        "deduped_rows": len(deduped_df),
        "final_rows": len(categorized_df),
        "ai_suggestions": len(suggestions_df),
    }

