"""PDF statement ingestion via table extraction."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .common import RAW_SCHEMA_COLUMNS, init_raw_frame, normalize_columns

try:
    import pdfplumber
except ImportError:  # pragma: no cover
    pdfplumber = None


def _parse_table_rows(file_path: Path) -> list[list[str]]:
    if pdfplumber is None:
        return []

    rows: list[list[str]] = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables() or []
            for table in tables:
                for row in table:
                    if row:
                        rows.append(row)
    return rows


def _clean_cell(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _rows_to_frame(rows: list[list[str]]) -> pd.DataFrame:
    """Convert variable-width PDF table rows to a stable dataframe."""
    cleaned_rows = [[_clean_cell(cell) for cell in row] for row in rows if row]
    if not cleaned_rows:
        return pd.DataFrame()

    max_cols = max(len(row) for row in cleaned_rows)
    padded_rows = [row + [""] * (max_cols - len(row)) for row in cleaned_rows]

    header_idx = None
    for idx, row in enumerate(padded_rows[:5]):
        normalized = set(normalize_columns(row))
        if {"date", "description", "amount"}.intersection(normalized):
            header_idx = idx
            break

    if header_idx is not None:
        header = normalize_columns(padded_rows[header_idx])
        body = padded_rows[header_idx + 1 :]
    else:
        header = [f"col_{i}" for i in range(max_cols)]
        body = padded_rows

    # Ensure unique/valid column names after normalization.
    seen: dict[str, int] = {}
    unique_header: list[str] = []
    for name in header:
        base = name or "unnamed"
        count = seen.get(base, 0)
        unique_name = f"{base}_{count}" if count else base
        seen[base] = count + 1
        unique_header.append(unique_name)

    return pd.DataFrame(body, columns=unique_header).replace("", pd.NA).dropna(how="all")


def _find_first_col(raw: pd.DataFrame, candidates: list[str]) -> str | None:
    for candidate in candidates:
        if candidate in raw.columns:
            return candidate
    return None


def _parse_amount_series(series: pd.Series) -> pd.Series:
    cleaned = (
        series.fillna("")
        .astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("$", "", regex=False)
        .str.replace("(", "-", regex=False)
        .str.replace(")", "", regex=False)
        .str.strip()
    )
    return pd.to_numeric(cleaned, errors="coerce")


def _empty_series_like(raw: pd.DataFrame) -> pd.Series:
    return pd.Series([pd.NA] * len(raw), index=raw.index)


def ingest_statement_pdf(file_path: Path) -> pd.DataFrame:
    rows = _parse_table_rows(file_path)
    if not rows:
        return init_raw_frame()

    raw = _rows_to_frame(rows)
    if raw.empty:
        return init_raw_frame()

    date_col = _find_first_col(raw, ["date", "transaction_date"])
    posted_col = _find_first_col(raw, ["posted_date", "posting_date"]) or date_col
    amount_col = _find_first_col(
        raw, ["amount", "debit", "credit", "transaction_amount"]
    )
    desc_col = _find_first_col(raw, ["description", "merchant", "details", "memo"])

    staged = pd.DataFrame(
        {
            "transaction_date": raw[date_col] if date_col else _empty_series_like(raw),
            "posted_date": raw[posted_col] if posted_col else _empty_series_like(raw),
            "amount": _parse_amount_series(raw[amount_col])
            if amount_col
            else _empty_series_like(raw),
            "currency": "USD",
            "merchant_raw": raw[desc_col] if desc_col else _empty_series_like(raw),
            "memo": _empty_series_like(raw),
            "account": _empty_series_like(raw),
            "source": "statement",
            "source_type": "pdf",
            "source_file": file_path.name,
        }
    )
    return staged.reindex(columns=RAW_SCHEMA_COLUMNS)


def ingest_statement_pdf_dir(directory: Path) -> pd.DataFrame:
    frames = []
    for file_path in sorted(directory.glob("*.pdf")):
        frame = ingest_statement_pdf(file_path)
        if not frame.empty:
            frames.append(frame)
    if not frames:
        return init_raw_frame()
    return pd.concat(frames, ignore_index=True).reindex(columns=RAW_SCHEMA_COLUMNS)

