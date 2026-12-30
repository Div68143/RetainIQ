from pathlib import Path
import json
import numpy as np
import pandas as pd
import pytest
from src.cohorts import clean, snapshot, cohort, DAY
from src.evaluate import split, policy, design

T = pd.Timestamp("2011-05-01")


def events():
    records = [
        ("a", -65, 3),
        ("b", -40, 1),
        ("z", -4, 7),
        ("C1", 0, -7),
        ("d", 1, 1),
        ("C2", 2, -1),
        ("e", 90, 9),
    ]
    return pd.DataFrame(
        [
            dict(
                invoice=i,
                sku="S",
                qty=q,
                price=10,
                date=T + d * DAY,
                id=12345,
                country="UK",
                sheet=1,
            )
            for i, d, q in records
        ]
    )


def test_future_invariance():
    x = events()
    original = snapshot(clean(x)[0], T)
    truncated = snapshot(clean(x[x.date < T])[0], T)
    pd.testing.assert_frame_equal(original, truncated)
    x.loc[x.date >= T, "qty"] *= 1000
    pd.testing.assert_frame_equal(snapshot(clean(x)[0], T), original)
    assert original.loc[12345, "orders"] == 2
    assert original.loc[12345, "spend"] == 165


def test_late_credit_is_invisible_and_recent_purchase_embargoed():
    x = events()
    f = snapshot(clean(x)[0], T)
    assert f.days.iloc[0] == 40
    assert f.value.iloc[0] == 60
    assert snapshot(clean(x)[0], T + DAY).spend.iloc[0] == 60


def test_partial_credit():
    x = events()
    x.loc[3, "date"] = T - 2 * DAY
    x.loc[3, "qty"] = -2
    assert snapshot(clean(x)[0], T).spend.iloc[0] == 135


def test_label_boundaries_and_reversals():
    x = events()
    assert cohort(clean(x)[0], T).left.iloc[0] == 1
    assert cohort(clean(x.drop(5))[0], T).left.iloc[0] == 0


def test_no_overlapping_training_labels():
    x = pd.DataFrame(
        dict(cut=[T - 90 * DAY, T - 89 * DAY, T, T + DAY], id=[1, 2, 3, 4])
    )
    past, now = split(x, T)
    assert past.id.tolist() == [1] and now.id.tolist() == [3]


def test_exact_reconciliation():
    x = pd.read_csv("reports/ledger.csv", index_col=0)
    pd.testing.assert_series_equal(
        x.drop(["RAW", "NET"]).sum(), x.loc["RAW"], check_names=False
    )
    pd.testing.assert_series_equal(
        x.loc[["sales", "credits"]].sum(), x.loc["NET"], check_names=False
    )


def test_published_model_and_policy():
    import joblib

    x = pd.read_csv("reports/customers.csv")
    assert x.id.is_unique and len(x) == 2786
    model = joblib.load("reports/model.joblib")
    np.testing.assert_allclose(model.predict_proba(design(x))[:, 1], x.p)
    for (_, gain), expected in zip(policy(x), [-3953.16, -4564.51, 11160.08]):
        assert len(gain) == 333
        assert gain.sum() == pytest.approx(expected, abs=0.005)
    assert not any(len(g) for _, g in policy(x, budget=14))
    assert len(list(policy(x, rate=0))[-1][1]) == 0


def test_all_windows():
    data = json.loads(Path("app/data.js").read_text().split("=", 1)[1].rstrip(";\n"))
    times = pd.to_datetime([r["date"] for r in data["windows"]])
    assert len(times) == 6 and (np.diff(times) == 90 * DAY).all()
    assert len(data["profits"]) == 18
    assert all(r["low"] <= r["profit"] <= r["high"] for r in data["profits"])


@pytest.mark.skipif(
    not Path("data/uci.parquet").exists(), reason="run src.build for full-data replay"
)
def test_real_last_cutoff_replay():
    from src.ingest import load

    ledger, _ = clean(load())
    t = pd.Timestamp("2011-09-06")
    full = snapshot(ledger, t)
    past = snapshot(ledger[ledger.date < t], t)
    pd.testing.assert_frame_equal(full, past)
    assert len(past) == 2786


def test_prefixed_cancellation_with_positive_units():
    x = events()
    x.loc[3, "qty"] = 7
    assert snapshot(clean(x)[0], T + DAY).spend.iloc[0] == 60
