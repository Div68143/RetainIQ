"""Expanding-window scoring and fixed-budget scenario accounting."""

import json
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from scipy.special import logit
from scipy.stats import ks_2samp
from joblib import dump
from .cohorts import DAY

FEATURES = ["days", "age", "orders", "value", "products", "q4"]


def design(x):
    return np.log1p(x[FEATURES].astype(float))


def reliability(y, p):
    buckets = []
    for b in range(10):
        mask = np.minimum((p * 10).astype(int), 9) == b
        if mask.any():
            buckets.append(
                [float(p[mask].mean()), float(y[mask].mean()), int(mask.sum())]
            )
    return buckets


def metrics(y, p):
    return dict(
        ap=average_precision_score(y, p),
        auc=roc_auc_score(y, p),
        brier=brier_score_loss(y, p),
        ece=sum(abs(a - b) * n for a, b, n in reliability(y, p)) / len(y),
    )


def policy(x, budget=5000, cost=15, rate=0.25, margin=0.30):
    ev = x.p * rate * margin * x.spend - cost
    for name, key in [("Recency", x.days), ("Risk", x.p), ("Value", ev)]:
        candidates = key[key > 0] if name == "Value" else key
        chosen = x.loc[
            candidates.sort_values(ascending=False, kind="stable").index[
                : int(budget // cost)
            ]
        ]
        gain = chosen.left * rate * margin * chosen.spend - cost
        yield name, gain


def interval(gain):
    if not len(gain):
        return [0, 0]
    samples = np.random.default_rng(42).choice(gain, (3000, len(gain))).sum(axis=1)
    return np.quantile(samples, [0.025, 0.975]).tolist()


def drift(a, b):
    bins = np.unique(np.quantile(a, np.arange(0.1, 1, 0.1)))

    def freq(v):
        counts = np.bincount(np.searchsorted(bins, v), minlength=len(bins) + 1) + 0.5
        return counts / counts.sum()

    u, v = freq(a), freq(b)
    return dict(psi=sum((v - u) * np.log(v / u)), ks=ks_2samp(a, b).statistic)


def split(df, t):
    train = df[df.cut + 90 * DAY <= t]
    test = df[df.cut == t].sort_values("id").reset_index(drop=True)
    assert train.cut.max() + 90 * DAY <= test.cut.min()
    return train, test


def main():
    df = pd.read_parquet("data/cohorts.parquet")
    scores = []
    profits = []
    slices = []
    shifts = []
    windows = []
    prior = None
    for t in sorted(df.cut.unique())[1:]:
        a, b = split(df, t)
        model = make_pipeline(StandardScaler(), LogisticRegression(C=1, max_iter=1000))
        model.fit(design(a), a.left)
        b["raw"] = model.predict_proba(design(b))[:, 1]
        b["rule"] = b.days / 208
        y = b.left.to_numpy()
        methods = ["rule", "raw"]
        if prior is not None:
            platt = LogisticRegression(C=1).fit(logit(prior[["raw"]]), prior.left)
            b["cal"] = platt.predict_proba(logit(b[["raw"]]))[:, 1]
            methods.append("cal")
        prior = b
        b["p"] = b.raw
        date = str(t.date())
        curves = {}
        for key in methods:
            p = b[key].to_numpy()
            scores.append(
                dict(date=date, method=key, n=len(b), churn=y.mean(), **metrics(y, p))
            )
            curves[key] = reliability(y, p)
        for name, gain in policy(b):
            lo, hi = interval(gain)
            profits.append(
                dict(
                    date=date,
                    policy=name,
                    count=len(gain),
                    profit=gain.sum(),
                    roi=gain.sum() / (15 * len(gain)) if len(gain) else None,
                    low=lo,
                    high=hi,
                )
            )
        for col in ["days", "orders", "value", "products"]:
            shifts.append(
                dict(
                    date=date,
                    feature=col,
                    **drift(a[a.cut == a.cut.max()][col], b[col])
                )
            )
        for name, mask in [
            ("Wholesale", b.wholesale),
            ("Retail", ~b.wholesale),
            ("Single", b.orders == 1),
            ("Repeat", b.orders > 1),
            ("UK", b.country == "United Kingdom"),
            ("International", b.country != "United Kingdom"),
        ]:
            s = b[mask]
            slices.append(
                dict(
                    date=date,
                    segment=name,
                    n=len(s),
                    churn=s.left.mean(),
                    predicted=s.p.mean(),
                    brier=brier_score_loss(s.left, s.p),
                )
            )
        windows.append(dict(date=date, n=len(b), churn=y.mean(), curves=curves))
    dump(model, "reports/model.joblib")
    b.to_csv("reports/customers.csv", index=False)
    payload = dict(
        windows=windows,
        customers=b[["id", "days", "orders", "spend", "p", "left"]].values.tolist(),
    )
    for key, rows in dict(
        scores=scores, profits=profits, slices=slices, drift=shifts
    ).items():
        table = pd.DataFrame(rows)
        table.to_csv("reports/" + key + ".csv", index=False)
        payload[key] = rows
    with open("app/data.js", "w") as f:
        f.write("const retail=" + json.dumps(payload, allow_nan=False) + ";")
    print(pd.DataFrame(scores).round(4).to_string(index=False))
    print(pd.DataFrame(profits).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
