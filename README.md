# RetainIQ

**Which customers should receive a retention offer when the budget is fixed?**

[Open the interactive planner](https://div68143.github.io/RetainIQ/) · [Technical notes](METHOD.md) · [Customer table](reports/customers.csv) · [Validation results](reports/scores.csv)

Python 3.12 · scikit-learn · 1,067,371 source lines · 6 forward tests · browser-based simulator

## Recommendation

Pilot positive expected value targeting with a randomized holdout. With a $5,000 budget, 333 offers cost $4,995 and yield an estimated $11,160 net over the final 90 days. The biggest risk is that an offer may save far fewer than 25% of otherwise lost customers, especially among high spenders.

### Final test · 6 September through 4 December 2011

| Selection rule | Offers | Simulated profit | ROI | Conditional 95% interval |
|---|---:|---:|---:|---:|
| A · Longest time since purchase | 333 | −$3,953 | −79.1% | −$4,501 to −$3,342 |
| B · Highest churn probability | 333 | −$4,565 | −91.4% | −$4,801 to −$4,275 |
| C · Highest positive expected value | 333 | $11,160 | 223.4% | $4,617 to $21,532 |

Policy C led in every [forward window](reports/profits.csv). Risk alone spends money on people with little recent revenue. These simulations use observed churn and assumed intervention effects. They cannot establish causal lift.

| Model | PR-AUC (AP) | ROC-AUC | Brier ↓ | ECE ↓ |
|---|---:|---:|---:|---:|
| Recency rule | .5574 | .6702 | .2308 | .0825 |
| L2 logistic | .5986 | .7333 | .2096 | .0908 |
| Logistic + Platt | .5986 | .7333 | .2234 | .1435 |

The logistic model ranks customers better. The simple rule wins on final calibration error. Platt scaling transferred poorly from June to September, so the simulator keeps the original logistic probabilities.

## Try it locally

Open **app/index.html** directly in a browser. No server, installation or API key is required for the dashboard. The budget, cost, margin and save rate controls rerun the selection on all 2,786 final customers. Try customer 15098, set the budget to zero, then reset. Open **Backtest** to change the evaluation cutoff and inspect the reliability plot.

## Reproduce from source

Use Python 3.12. Run from the repository root. The first command after installation downloads the original UCI workbook, verifies the archive and caches both sheets. Allow several GB of RAM for Excel parsing. Delete the local data directory to force a clean rebuild.

~~~sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.build
python -m src.evaluate
python -m pytest -q
node tests/policy.cjs
~~~

On Windows PowerShell activate with `.venv\Scripts\Activate.ps1`. Node is only needed for the JavaScript parity check. CI runs the lightweight checks on committed outputs. The full-data replay runs after ingestion.

## Repository guide

| Path | Contents |
|---|---|
| [src/ingest.py](src/ingest.py) | Source download, digest and cache |
| [src/cohorts.py](src/cohorts.py) | Ledger reconciliation, historical snapshots and outcome labels |
| [src/build.py](src/build.py) | Seven dated cohorts, the first reserved for training |
| [src/evaluate.py](src/evaluate.py) | Expanding fits, calibration, drift, segment audit, uncertainty, policy simulations and app export |
| [app/](app/) | Static HTML, CSS, JavaScript and precomputed scores |
| [reports/](reports/) | Audit CSVs, customer table and final fitted pipeline |
| [tests/](tests/) | Synthetic time-boundary checks, real-data replay and cross-language parity |
| [render.yaml](render.yaml) | Render static deployment specification |

## Hosting

[GitHub Pages](https://div68143.github.io/RetainIQ/) serves the dashboard. The [deployment workflow](.github/workflows/pages.yml) checks policy calculations and publishes only `app/` when that directory changes on `main`. For Render, deploy the repository as a static site using the included blueprint, or set the publish directory to `app` and the build command to `echo ready`. No backend or training job is needed at request time. Publish only the app directory as web assets.

## Data credit

Daqing Chen, [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), UCI Machine Learning Repository, [DOI 10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Derived data have been cleaned, aggregated, converted to scenario dollars and scored. The raw workbook is excluded from Git.
