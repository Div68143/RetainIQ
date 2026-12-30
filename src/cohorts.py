"""Point-in-time ledger. All time ranges are half open."""

import numpy as np
import pandas as pd

DAY = pd.Timedelta(days=1)
FX = 1.5
LAG = 28


def clean(df):
    x = df.copy()
    x["mills"] = (x.price * x.qty * 1000).round().astype("int64")
    x["returning"] = x.invoice.str.upper().str.startswith("C", na=False) | (x.qty < 0)
    reasons = np.select(
        [
            (x.sheet == 0) & (x.date >= "2010-12-01"),
            x.id.isna(),
            x.price <= 0,
            x.qty == 0,
            x.returning,
        ],
        [
            "sheet overlap",
            "missing ID",
            "nonpositive price",
            "zero quantity",
            "credits",
        ],
        default="sales",
    )
    report = x.groupby(reasons).mills.agg(["size", "sum"])
    assert report["size"].sum() == len(x) and report["sum"].sum() == x.mills.sum()
    report.loc["RAW"] = [len(x), x.mills.sum()]
    x = x[np.isin(reasons, ["sales", "credits"])].copy()
    x.id = x.id.astype(int)
    x["line"] = x.index
    x.loc[x.returning, "qty"] = -x.loc[x.returning, "qty"].abs()
    report.loc["NET"] = [len(x), x.mills.sum()]
    report.index.name = "bucket"
    return x.sort_values("date", kind="stable"), report.rename(
        columns={"size": "rows", "sum": "GBP_thousandths"}
    )


def settled(ledger, end):
    """LIFO reversal by customer, product and unit price. No original invoice link."""
    hist = ledger[ledger.date < end]
    sales = hist[~hist.returning].copy()
    credits = hist[hist.returning]
    keys = ["id", "sku", "price"]
    relevant = hist.merge(
        credits[keys].drop_duplicates(), on=keys, how="inner", sort=False
    )
    stacks = {}
    remaining = {}
    for row in relevant.itertuples():
        stack = stacks.setdefault((row.id, row.sku, row.price), [])
        if row.qty > 0:
            stack.append(row.line)
            remaining[row.line] = row.qty
        else:
            need = -row.qty
            while stack and need:
                k = stack[-1]
                used = min(need, remaining[k])
                remaining[k] -= used
                need -= used
                if remaining[k] == 0:
                    stack.pop()
    sales["units"] = sales.line.map(remaining).fillna(sales.qty)
    sales["usd"] = sales.units * sales.price * FX
    return sales[sales.units > 0]


def snapshot(ledger, t):
    sales = settled(ledger, t)
    mature = sales[(sales.date >= t - 208 * DAY) & (sales.date < t - LAG * DAY)]
    assert (mature.date < t - LAG * DAY).all()
    g = mature.groupby("id")
    f = g.agg(
        last=("date", "max"),
        first=("date", "min"),
        orders=("invoice", "nunique"),
        value=("usd", "sum"),
        products=("sku", "nunique"),
        country=("country", "last"),
        countries=("country", "nunique"),
    )
    f["days"] = (t - f.pop("last")).dt.days
    f["age"] = (t - f.pop("first")).dt.days
    f["spend"] = (
        sales[sales.date >= t - 90 * DAY]
        .groupby("id")
        .usd.sum()
        .reindex(f.index, fill_value=0)
        .round(2)
    )
    f["wholesale"] = f.value >= 5000
    f["q4"] = int(t.month >= 10)
    return f


def cohort(ledger, t):
    f = snapshot(ledger, t)
    future = settled(ledger, t + 90 * DAY)
    f["left"] = (~f.index.isin(future.loc[future.date >= t, "id"])).astype(int)
    f["cut"] = t
    return f.reset_index()
