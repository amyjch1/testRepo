"""Rules-first category assignment."""

from __future__ import annotations

import pandas as pd


def load_rules(rules_path: str) -> pd.DataFrame:
    rules = pd.read_csv(rules_path)
    rules["active"] = rules["active"].astype(str).str.lower().isin(["true", "1", "yes"])
    rules["priority"] = pd.to_numeric(rules["priority"], errors="coerce").fillna(9999)
    rules["pattern"] = rules["pattern"].fillna("").astype(str).str.lower().str.strip()
    rules["match_type"] = rules["match_type"].fillna("contains").astype(str).str.lower()
    active_rules = rules[rules["active"]].sort_values(["priority", "pattern"])
    return active_rules.reset_index(drop=True)


def _matches(merchant_clean: str, rule: pd.Series) -> bool:
    pattern = str(rule["pattern"])
    if not pattern:
        return False
    if rule["match_type"] == "exact":
        return merchant_clean == pattern
    return pattern in merchant_clean


def apply_rules(df: pd.DataFrame, rules_df: pd.DataFrame) -> pd.DataFrame:
    categorized = df.copy()
    for idx, row in categorized.iterrows():
        merchant = str(row.get("merchant_clean", ""))
        for _, rule in rules_df.iterrows():
            if _matches(merchant, rule):
                categorized.at[idx, "category"] = rule["category"]
                categorized.at[idx, "subcategory"] = rule["subcategory"]
                categorized.at[idx, "category_confidence"] = 0.95
                categorized.at[idx, "category_reason"] = (
                    f"rule:{rule['match_type']}:{rule['pattern']}"
                )
                categorized.at[idx, "needs_review"] = False
                break
    return categorized

