from .ingest import load
from .cohorts import clean, cohort
import pandas as pd
from pathlib import Path


def build():
    Path("reports").mkdir(exist_ok=True)
    ledger, report = clean(load())
    print(report)
    report.to_csv("reports/ledger.csv")
    dates = pd.date_range("2010-03-15", periods=7, freq="90D")
    assert dates[-1] + pd.Timedelta(days=90) <= ledger.date.max()
    df = pd.concat([cohort(ledger, t) for t in dates], ignore_index=True)
    print(df.groupby("cut").left.agg(["size", "mean"]))
    df.to_parquet("data/cohorts.parquet", index=False)


if __name__ == "__main__":
    build()
