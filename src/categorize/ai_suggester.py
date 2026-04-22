"""AI suggestions for uncategorized transactions."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

import pandas as pd

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover
    OpenAI = None


@dataclass
class AISuggestionConfig:
    enabled: bool = True
    confidence_threshold: float = 0.7
    model: str = "gpt-4o-mini"


def _fallback_suggestion(
    merchant_clean: str, memo: str, amount: float
) -> tuple[str, str, float, str]:
    combined_text = f"{merchant_clean} {memo}".lower()
    token_map = {
        "grocery": ("Groceries", "Supermarket"),
        "market": ("Groceries", "Supermarket"),
        "uber": ("Transportation", "Rideshare"),
        "lyft": ("Transportation", "Rideshare"),
        "hotel": ("Travel", "Hotels"),
        "air": ("Travel", "Airfare"),
        "coffee": ("Dining", "Coffee"),
        "restaurant": ("Dining", "Restaurants"),
        "amazon": ("Shopping", "Amazon Shopping"),
    }
    for token, (category, subcategory) in token_map.items():
        if token in combined_text:
            return category, subcategory, 0.6, f"fallback_token:{token}"

    income_tokens = ("payroll", "salary", "direct deposit", "interest", "refund")
    for token in income_tokens:
        if token in combined_text:
            return "Income", "Refund", 0.55, f"fallback_income_token:{token}"

    # Amount sign alone is unreliable because many exports represent expenses as positive values.
    return "Shopping", "General Shopping", 0.4, "fallback_amount_negative_or_zero"


def _llm_suggestion(
    merchant_clean: str, memo: str, amount: float, category_pairs: list[tuple[str, str]], model: str
) -> tuple[str, str, float, str]:
    if OpenAI is None or not os.getenv("OPENAI_API_KEY"):
        return _fallback_suggestion(merchant_clean, memo, amount)

    client = OpenAI()
    options = ", ".join([f"{c}/{s}" for c, s in category_pairs[:100]])
    prompt = (
        "Classify this transaction using one of the provided category/subcategory pairs. "
        "Return JSON only: {\"category\":\"...\",\"subcategory\":\"...\",\"confidence\":0.0-1.0,\"reason\":\"...\"}. "
        f"Options: {options}. "
        f"Transaction merchant='{merchant_clean}', memo='{memo}', amount='{amount}'."
    )
    response = client.responses.create(model=model, input=prompt)
    text = response.output_text.strip()
    try:
        parsed = json.loads(text)
        return (
            parsed.get("category", "Uncategorized"),
            parsed.get("subcategory", "Needs Review"),
            float(parsed.get("confidence", 0.5)),
            f"ai:{parsed.get('reason', 'suggested')}",
        )
    except json.JSONDecodeError:
        return _fallback_suggestion(merchant_clean, memo, amount)


def apply_ai_suggestions(
    df: pd.DataFrame, categories_df: pd.DataFrame, config: AISuggestionConfig
) -> tuple[pd.DataFrame, pd.DataFrame]:
    result = df.copy()
    suggestions = []
    if not config.enabled:
        return result, pd.DataFrame(suggestions)
    category_pairs = list(
        categories_df[["category", "subcategory"]].dropna().drop_duplicates().itertuples(index=False, name=None)
    )

    for idx, row in result.iterrows():
        if row["category"] != "Uncategorized":
            continue
        category, subcategory, confidence, reason = _llm_suggestion(
            merchant_clean=str(row.get("merchant_clean", "")),
            memo=str(row.get("memo", "")),
            amount=float(row.get("amount", 0) or 0),
            category_pairs=category_pairs,
            model=config.model,
        )
        needs_review = confidence < config.confidence_threshold
        result.at[idx, "category"] = category
        result.at[idx, "subcategory"] = subcategory
        result.at[idx, "category_confidence"] = confidence
        result.at[idx, "category_reason"] = reason
        result.at[idx, "needs_review"] = needs_review
        suggestions.append(
            {
                "transaction_id": row.get("transaction_id"),
                "merchant_clean": row.get("merchant_clean"),
                "amount": row.get("amount"),
                "suggested_category": category,
                "suggested_subcategory": subcategory,
                "confidence": confidence,
                "reason": reason,
                "needs_review": needs_review,
            }
        )
    suggestions_df = pd.DataFrame(suggestions)
    return result, suggestions_df

