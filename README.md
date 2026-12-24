# Retail Sales ETL & Data Quality Pipeline

Combines sales CSVs from two retailers with different schemas, cleans and validates
them, reconciles record counts, loads MySQL and runs SQL reports.

    CSV sources -> extract -> schema mapping -> quality checks -> reconciliation -> MySQL -> SQL reports

## Run
    python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python etl.py --skip-db                                # no database needed

With MySQL, first run `CREATE DATABASE retail_db;`, then:

    export DB_USER=root DB_PASSWORD=your_password          # PowerShell: $env:DB_PASSWORD="..."
    python etl.py
    python -m pytest

## Result on the sample data
| Source | Read | Loaded | Rejected |
|---|---|---|---|
| retailer_a | 4 | 3 | 1 (duplicate) |
| retailer_b | 3 | 2 | 1 (missing quantity) |

Total revenue loaded: 7,400. Rejected rows are saved in `output/rejected_records.csv`.

## Design decisions
- Columns are mapped by name, so a reordered source file cannot silently swap fields.
- A `retailer` column is kept for lineage and retailer-wise reporting.
- Every input row is either loaded or rejected with a reason.
- Reruns are safe: the table is refreshed inside a transaction.
- The database password comes from an environment variable, not the code.

## Limitations
- There is no transaction ID, so identical rows from one retailer are assumed to be
  duplicates. They could be two real sales.
- Full refresh suits small files. Larger volumes would need incremental loads.
- Product aliases are maintained by hand in `etl.py`.

## Put it in Git
    git init && git add . && git commit -m "Add retail sales ETL pipeline"
