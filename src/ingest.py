"""Read the two original sheets once, caching locally."""

import hashlib, zipfile, urllib.request, io
from pathlib import Path
import pandas as pd


def load():
    path = Path("data/uci.zip")
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        urllib.request.urlretrieve(
            "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip", path
        )
    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != "572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb"
    ):
        raise ValueError("Unexpected archive. Check UCI version.")
    cache = path.with_suffix(".parquet")
    if not cache.exists():
        with zipfile.ZipFile(path) as archive:
            sheets = pd.read_excel(
                io.BytesIO(archive.read(archive.namelist()[0])),
                sheet_name=None,
                engine="calamine",
                dtype={"Invoice": str, "StockCode": str},
            )
        df = pd.concat(
            [s.assign(sheet=i) for i, s in enumerate(sheets.values())],
            ignore_index=True,
        )
        df.columns = [
            "invoice",
            "sku",
            "description",
            "qty",
            "date",
            "price",
            "id",
            "country",
            "sheet",
        ]
        df["description"] = df.description.astype("string")
        df.to_parquet(cache, index=False)
    return pd.read_parquet(cache)


if __name__ == "__main__":
    x = load()
    print(x.head(), x.groupby("sheet").date.agg(["min", "max", "size"]))
