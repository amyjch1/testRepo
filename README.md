# Expense Data Prep Pipeline

This repository contains a Python pipeline to ingest financial statements (CSV/PDF) and Amazon expenses, scrub and standardize transactions, apply hybrid categorization, and export Tableau-ready datasets.

## Project layout
- `data/raw/statements_csv/` - bank/credit CSV statements
- `data/raw/statements_pdf/` - statement PDFs
- `data/raw/amazon/` - Amazon expense/order exports
- `data/intermediate/` - staged/normalized/categorized intermediate outputs
- `data/processed/` - final Tableau files
- `config/categories.csv` - category/subcategory definitions
- `config/category_rules.csv` - rule-based mapping patterns
- `src/` - pipeline source modules
- `scripts/run_pipeline.py` - main runner
- `scripts/validate_outputs.py` - QA checks

## Quick start
1. Create virtual env and install dependencies:
   - `python3 -m venv .venv`
   - `source .venv/bin/activate`
   - `pip install -r requirements.txt`
2. Import files from one download folder (recursive):
   - `python scripts/import_files.py --source-dir "/path/to/your/downloaded-folder"`
   - Add `--move` if you want files moved instead of copied.
3. (Optional) Place files manually in `data/raw/...` folders.
4. Run:
   - `python scripts/run_pipeline.py`
5. Validate:
   - `python scripts/validate_outputs.py`

See `docs/runbook.md` for the monthly workflow and review process.
