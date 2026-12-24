"""Retail sales ETL: extract -> standardise -> validate -> reconcile -> load."""
import argparse
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

BASE = Path(__file__).parent

# Schema mapping: source column -> standard column. Add a retailer by adding an entry.
SOURCES = {
    "retailer_a": {"product": "product", "qty": "quantity",
                   "price": "price", "date": "sale_date"},
    "retailer_b": {"SKU": "product", "units": "quantity",
                   "unit_price": "price", "sale_date": "sale_date"},
}
# Different names for the same product -> one standard name.
PRODUCT_ALIASES = {"tooth paste": "toothpaste", "shampoo bottle": "shampoo"}
COLUMNS = ["retailer", "product", "quantity", "price", "sale_date", "revenue"]


def extract(data_dir):
    """Read each source as text and rename its columns by name, not position."""
    frames = []
    for retailer, mapping in SOURCES.items():
        df = pd.read_csv(data_dir / f"{retailer}.csv", dtype=str)
        missing = set(mapping) - set(df.columns)
        if missing:
            raise ValueError(f"{retailer}: missing columns {sorted(missing)}")
        df = df[list(mapping)].rename(columns=mapping)
        df.insert(0, "retailer", retailer)
        df["source_row"] = df.index + 2  # line number in the CSV
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def transform(raw):
    """Return (clean, rejected). Every input row ends up in exactly one."""
    df = raw.copy()
    name = df["product"].str.strip().str.lower().str.replace(r"\s+", " ", regex=True)
    df["product"] = name.replace(PRODUCT_ALIASES)
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df["sale_date"] = pd.to_datetime(df["sale_date"], format="%Y-%m-%d", errors="coerce")

    reason = pd.Series("", index=df.index)

    def flag(mask, label):
        reason.loc[mask & (reason == "")] = label  # keep the first failure

    flag(df["product"].isna() | (df["product"] == ""), "missing product")
    flag(df["quantity"].isna(), "missing or non-numeric quantity")
    flag(df["price"].isna(), "missing or non-numeric price")
    flag(df["sale_date"].isna(), "missing or invalid date")
    flag((df["quantity"] < 0) | (df["quantity"] % 1 != 0), "invalid quantity")
    flag((df["price"] < 0) | (df["price"] == float("inf")), "invalid price")

    # Duplicates are judged after standardising, and only within one retailer.
    keys = ["retailer", "product", "quantity", "price", "sale_date"]
    valid = reason == ""
    flag(df[valid].duplicated(keys).reindex(df.index, fill_value=False), "duplicate")

    rejected = raw.loc[reason != ""].assign(reason=reason[reason != ""])
    clean = df.loc[reason == ""].copy()
    clean["quantity"] = clean["quantity"].astype(int)
    clean["price"] = clean["price"].round(2)
    clean["revenue"] = (clean["quantity"] * clean["price"]).round(2)
    return clean[COLUMNS].reset_index(drop=True), rejected.reset_index(drop=True)


def reconcile(raw, clean, rejected):
    """Print a per-source record count and fail if any row is unaccounted for."""
    report = pd.DataFrame({
        "source": raw["retailer"].value_counts(),
        "loaded": clean["retailer"].value_counts(),
        "rejected": rejected["retailer"].value_counts(),
    }).fillna(0).astype(int).sort_index()
    print("\nReconciliation\n", report.to_string(), sep="")
    print("\nRejections by reason\n", rejected["reason"].value_counts().to_string(), sep="")
    if not (report["source"] == report["loaded"] + report["rejected"]).all():
        raise RuntimeError("Reconciliation failed: rows unaccounted for")


def get_engine():
    return create_engine(URL.create(
        "mysql+pymysql",
        username=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "retail_db"),
    ))


def load(clean, engine):
    """Full refresh in one transaction, so reruns never duplicate rows."""
    with engine.begin() as conn:
        conn.execute(text((BASE / "sql" / "schema.sql").read_text()))
    with engine.begin() as conn:  # rolls back on any error
        conn.execute(text("DELETE FROM sales"))
        clean.to_sql("sales", conn, if_exists="append", index=False)
        count, total = conn.execute(
            text("SELECT COUNT(*), COALESCE(SUM(revenue), 0) FROM sales")).one()
        if count != len(clean) or abs(float(total) - clean["revenue"].sum()) > 0.01:
            raise RuntimeError("Database totals do not match the cleaned data")
    print(f"\nLoaded {count} rows, total revenue {float(total):,.2f}")


def run_reports(engine):
    blocks = (BASE / "sql" / "reports.sql").read_text().split(";")
    with engine.connect() as conn:
        for block in filter(str.strip, blocks):
            title = block.strip().splitlines()[0].lstrip("- ")
            print(f"\n{title}\n{pd.read_sql(text(block), conn).to_string(index=False)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-db", action="store_true", help="run without MySQL")
    args = parser.parse_args()

    raw = extract(BASE / "data")
    clean, rejected = transform(raw)
    reconcile(raw, clean, rejected)

    out = BASE / "output"
    out.mkdir(exist_ok=True)
    clean.to_csv(out / "clean_sales.csv", index=False)
    rejected.to_csv(out / "rejected_records.csv", index=False)

    if not args.skip_db:
        engine = get_engine()
        load(clean, engine)
        run_reports(engine)


if __name__ == "__main__":
    main()
