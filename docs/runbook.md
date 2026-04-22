# Expense Pipeline Runbook

## One-time setup
1. Create a Python environment and install dependencies:
   - `python3 -m venv .venv`
   - `source .venv/bin/activate`
   - `pip install -r requirements.txt`
2. (Optional) Enable AI suggestions:
   - `export OPENAI_API_KEY=your_key`

## Monthly refresh workflow
1. Import from your downloaded folder:
   - `python scripts/import_files.py --source-dir "/path/to/downloaded-files"`
   - Optional: use `--move` to move files instead of copying.
2. (Alternative) Drop files manually into:
   - `data/raw/statements_csv/`
   - `data/raw/statements_pdf/`
   - `data/raw/amazon/`
3. Review or update mapping config:
   - `config/category_rules.csv`
   - `config/categories.csv`
4. Run the pipeline:
   - `python scripts/run_pipeline.py`
5. Validate quality checks:
   - `python scripts/validate_outputs.py`
6. Review uncertain classifications:
   - `data/processed/ai_suggestions_review.csv`
   - Any row with `needs_review=true` should be manually reviewed.
7. Promote approved mappings:
   - Add recurring merchant patterns back to `config/category_rules.csv`.
   - Re-run pipeline and validation.

## Tableau inputs
Use these files as Tableau data sources:
- `data/processed/transactions_clean.csv`
- `data/processed/categories.csv`
- `data/processed/monthly_summary.csv`

## Notes
- In this pipeline, spending is usually negative amount and income positive amount.
- PDF extraction quality depends on statement format. If a PDF parser misses rows, export CSV from the bank when possible.
