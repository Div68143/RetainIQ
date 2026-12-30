# Design and audit notes

## 1. Reconcile the ledger before aggregating

The two workbook tabs overlap in December 2010. The second tab is authoritative from 1 December onward. Within a tab, identical-looking lines might represent separate purchases, so retain them. Apply exclusions in table order so no line is counted twice. The [ledger](reports/ledger.csv) records integer thousandths of GBP, preserving fractional unit prices.

| Stage | Lines | Signed GBP |
|---|---:|---:|
| Original workbook | 1,067,371 | 19,287,250.568 |
| Remove overlap | 22,523 | 377,488.450 |
| Remove missing customer IDs | 235,287 | 2,566,093.080 |
| Remove nonpositive prices | 70 | 0.000 |
| Remaining sales | 791,045 | 17,431,551.178 |
| Remaining credits | 18,446 | −1,087,882.140 |
| Retained ledger | 809,491 | 16,343,669.038 |

Raw minus exclusions equals sales plus credits. Zero quantities would be excluded separately. Anonymous purchases cannot be linked reliably to a customer. This makes the results conditional on identification.

A C prefix or negative quantity denotes a credit. The ledger retains every qualifying signed credit. For customer features, reverse units from the latest preceding purchase with matching customer, SKU and unit price, exhausting earlier matches if needed. Leftover credits do not create synthetic negative orders. This is an approximation because a credit lacks a reliable original invoice key. Consequently, unmatched credits affect accounting but cannot reduce a specific order in the feature table.

Use the latest mature country per customer, retain the country count and never split an ID by country. Keep unusually large buyers. Define the wholesale proxy as at least $5,000 mature spend, use log transforms for model inputs and inspect these customers separately. Heavy tails remain economically important. GBP is converted at an assumed $1.50 per pound, a scenario convention rather than a historical quote.

## 2. Build snapshots without looking ahead

Let T be midnight on a cutoff date. Use half-open intervals throughout.

1. Filter to events strictly before T **before** matching credits. Only the past determines membership, feature values and decision inputs.
2. Require at least one surviving purchase in [T−208 days, T−28 days). This 180-day history includes occasional customers while excluding dormant accounts. The 28-day wait reduces exposure to unsettled orders and excludes very new customers until a later campaign. The first two snapshots have shortened histories because the data begin in December 2009.
3. Compute recency, age of oldest observed purchase, distinct invoices, mature spend and product breadth in that interval. The only additional model input is a calendar Q4 flag. Separately compute spend on surviving purchases in [T−90 days,T) for the economic rule. It never enters the classifier.
4. For labels only, replay through T+90 days exclusive. A customer churns if no surviving purchase falls in [T,T+90 days). Returns alone cannot establish activity. Returns beyond the horizon never revise that label.
5. Fit on snapshots whose label horizons end at or before T. The first training origin is 15 March 2010. Move forward exactly 90 days per step. Customers may reappear because the deployment problem concerns existing customers. No IDs or future labels enter the design matrix.

**Late cancellation interpretation.** An order in the waiting period contributes no model features. An older order can still be returned after T. Deleting it based on a later credit would reveal the future. We freeze the information available at T, including the economic spend proxy, and never use later cancellation status in the snapshot. The data cannot guarantee that every remaining purchase is irrevocable. A strict guarantee would require an independently known settlement deadline or status.

**Evidence.** The synthetic tests truncate all post-cutoff events and independently mutate quantities, then require identical customer frames. The real-data test replays the final cutoff with and without the entire future. Additional tests check partial refunds, exact boundaries, training-label maturity and selection invariance when outcomes are flipped. Run the full suite after rebuilding for the real-data check.

## 3. Estimate risk and inspect failures

The baseline score is days since the latest mature purchase divided by 208. This monotone scale is a simple probability proxy. The model applies log1p, train-only standardization and L2 logistic regression with C=1. The final model is saved in reports/model.joblib. Load only a trusted artifact. In customers.csv, p and raw are uncalibrated probabilities, rule is the baseline, cal is the diagnostic calibrated prediction, and left is the held-out outcome.

PR-AUC is reported as non-interpolated average precision. Brier is mean squared probability error. ECE is the count-weighted absolute gap between mean forecast and observed rate in ten equal-width bins. The app plots nonempty bins. For each eligible test, Platt scaling fits on logits and outcomes from the preceding out-of-time predictions. This rolling recalibration is evaluated separately. The first test lacks a preceding scored fold.

| Test origin | Customers | Churn | Logistic AP | ROC-AUC | Brier | Value profit |
|---|---:|---:|---:|---:|---:|---:|
| 2010-06-13 | 2,567 | 50.9% | .7207 | .7477 | .2385 | $14,611 |
| 2010-09-11 | 2,829 | 38.8% | .5808 | .7228 | .2106 | $8,916 |
| 2010-12-10 | 3,284 | 64.0% | .8096 | .7442 | .2502 | $31,661 |
| 2011-03-10 | 3,360 | 58.5% | .7681 | .7479 | .2196 | $6,815 |
| 2011-06-08 | 2,921 | 54.4% | .7478 | .7667 | .1959 | $12,054 |
| 2011-09-06 | 2,786 | 40.0% | .5986 | .7333 | .2096 | $11,160 |

September tests include holiday purchasing. The December origin captures the post-Christmas slowdown. A single Q4 origin cannot isolate a stable seasonal effect. [Drift diagnostics](reports/drift.csv) compare each cohort with its predecessor using reference deciles, deduplicated boundaries, half-count smoothing for PSI and a two-sample KS statistic. Final recency PSI is 0.189 and KS is 0.132. Drift metrics are descriptive because customers recur.

The [slice audit](reports/slices.csv) shows that single-order customers have 56.2% observed churn against 67.5% predicted. Repeat customers have 25.4% observed against 32.5% predicted. The 144 wholesale accounts have only 10 churn events. Avoid strong conclusions from this small group.

## 4. Price the decision

Use $15 per offer, 30% gross margin and 25% save rate. Spend is the last 90 days in scenario dollars. Rank A by descending recency, B by descending logistic risk, C by descending positive expected value. Break ties by ascending customer ID. Select at most floor(budget / cost) people.

- Selection value per person = predicted churn × save rate × margin × spend − cost.
- Evaluation profit per selected person = observed churn indicator × save rate × margin × spend − cost.
- ROI = summed profit / offer costs. With no offers, profit is zero and ROI is undefined.

The observed indicator is used only after selection. For a customer with $800 spend at default settings, risk must exceed 25% to clear the $15 cost. A customer spending less than $200 cannot have positive value even at 100% risk.

The heatmap recalculates selection for each margin and save-rate pair. Profit intervals use the 2.5th and 97.5th percentiles of 3,000 fixed-size resamples of selected customer gains with seed 42. They describe variation in the selected mix conditional on the trained model and assumed effects. They omit model refits, policy reselection and uncertainty in actual treatment effects. A randomized offer versus holdout experiment should measure incremental gross profit net of contact costs before expansion.
