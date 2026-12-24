import pandas as pd

from etl import BASE, extract, transform


def rows(*values):
    cols = ["retailer", "product", "quantity", "price", "sale_date"]
    return pd.DataFrame(values, columns=cols)


def test_sample_data():
    raw = extract(BASE / "data")
    clean, rejected = transform(raw)
    assert (len(raw), len(clean), len(rejected)) == (7, 5, 2)
    assert clean["revenue"].sum() == 7400


def test_invalid_values_are_rejected():
    ok = ["a", "soap", "1", "40", "2026-12-01"]
    bad = [["a", "  ", "1", "40", "2026-12-01"], ["a", "soap", "-1", "40", "2026-12-01"],
           ["a", "soap", "1.5", "40", "2026-12-01"], ["a", "soap", "1", "abc", "2026-12-01"],
           ["a", "soap", "1", "40", "2026-13-01"]]
    clean, rejected = transform(rows(ok, *bad))
    assert (len(clean), len(rejected)) == (1, 5)


def test_duplicates_only_within_a_retailer():
    clean, rejected = transform(rows(
        ["a", "Soap ", "1", "40", "2026-12-01"],
        ["a", "soap", "1", "40", "2026-12-01"],
        ["b", "soap", "1", "40", "2026-12-01"]))
    assert len(clean) == 2 and list(rejected["reason"]) == ["duplicate"]
