# Commercial Intelligence & Predictive Analytics Platform

Customer analytics and prediction on real consumer purchase histories: revenue and customer value, segmentation, a behavioural churn proxy with a temporally validated model, a retention business case, a revenue forecast and an interactive dashboard.

The data are the purchases of a fixed panel of about 5,000 consumers (2018 to October 2022), so every figure describes that panel, not a company.

## Headline results

| Area | Result |
| --- | --- |
| Growth | 2021 revenue 11,120,070 (+19.1% on 2020); orders +13.8%; active customers +2.9%; average order value 54.93 (+4.6%) |
| Value concentration | The top 10% of customers hold 36.3% of lifetime revenue (Gini 0.53). The Champions segment is 34% of customers and holds 68% of lifetime revenue |
| Churn risk (proxy) | Test-period churn 6.6%; the highest-risk decile churns at 34.9% (customer-level bootstrap interval 32.5% to 37.3%), 5.3 times the average |
| Model quality | Precision-recall AUC 0.375 (logistic regression, final model) and 0.38 (boosting cross-check) against 0.255 and 0.223 for two simple rules (fewest recent orders, longest silence) and a 6.6% base rate |
| Retention business case | 796 net benefit per monthly campaign at the default assumptions (cost 3, margin 20%, save rate 20%); the result depends on the assumed margin and save rate |
| Revenue forecast | Holt-Winters had the lowest rolling-origin error (mean absolute error 115,641 against 141,122 for repeating the last month) but beats that baseline at only 19 of 32 origins. Nov 2022 to Jan 2023 scenario: 3,331,213 |

These are observational findings. The data cannot show that any retention action changes behaviour (see Limitations).

## How the analysis is kept honest

- **Temporal validation.** Models train on dates up to 2021-12-01 and are tested on reference dates from 2022-03-01 to 2022-08-01, with a gap between (decision D-019).
- **Leak-free features.** Features use only information from before each reference date.
- **Baselines first.** Every model is compared with simple rules and the base rate.
- **Customer-level uncertainty.** One customer appears in many snapshots, so intervals use a customer-level bootstrap.
- **Calibration checked.** Both models under-predict the churn level slightly (5.7% and 5.9% predicted against 6.6% observed); the cause is not established.
- **Explainability by feature group.** SHAP values are summed by feature group, because single-feature rankings disagree between models (D-025).
- **Statistics.** Segment comparisons use bootstrap intervals, Holm-adjusted tests and an effect size (Cliff's delta).
- **Decisions are recorded.** Every analytical choice, with its evidence, is in `DECISIONS.md` (D-001 onwards).

## Data

Open E-commerce 1.0, Harvard Dataverse: authentic consumer purchase histories, 2018 to 2022. The data are not redistributed here and `data/` is not committed; download them from Harvard Dataverse and check the terms there.

Citation: Berke, A., Calacci, D., Mahari, R., Yabe, T., Larson, K. and Pentland, S. Open e-commerce 1.0, five years of crowdsourced U.S. Amazon purchase histories with user demographics. Scientific Data 11, 491 (2024). https://doi.org/10.1038/s41597-024-03329-6

- Orders after 2022-10-31 are treated as incomplete, because customers exported their histories on different dates (D-010). The cutoff lives in `src/config.py`.
- Revenue is spending, not profit, and includes gift cards (D-007).
- Churn is a behavioural proxy: no order within 90 days after a reference date, for customers with at least 3 earlier orders (D-017). The data hold no confirmed cancellations.

## Repository layout

| Folder or file | Contents |
| --- | --- |
| `src/` | Pipeline scripts, each run as `python -m src.<name>`; `config.py`, `models.py` and `time_cv.py` are shared modules |
| `sql/` | Numbered SQL queries (run with `python -m src.run_sql sql/<file>.sql`) |
| `tests/` | pytest tests for cleaning, features, models, forecasting and the dashboard data loader |
| `dashboard/` | Streamlit dashboard (`app.py`) and its table loader (`data.py`) |
| `reports/tables/` | Aggregate result tables used by the dashboard (committed) |
| `reports/figures/` | Saved figures |
| `docs/` | Feasibility table: which objectives the dataset supports |
| `DECISIONS.md` | Decision log with evidence |

Customer-level tables stay in a local SQLite database and are never committed.

## Getting started

Python 3.12 is assumed. Install dependencies (`requirements-lock.txt` holds the exact versions used):

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Run the dashboard

The dashboard reads only the committed tables in `reports/tables/`, so it runs without the raw data:

```
python -m streamlit run dashboard/app.py
```

### Rebuild the pipeline

Place the downloaded purchases file under `data/raw/` (the expected file name is set in `src/data_cleaning.py`). Run each script from the repository root, for example:

```
python -m src.data_cleaning
```

The stages below follow the order in which scripts read and write each other's output. Each script's docstring states what it does and why.

| Stage | Scripts | Produces |
| --- | --- | --- |
| 1. Data quality | `profile_raw`, `investigate_duplicates`, `investigate_duplicate_blocks`, `investigate_extremes`, `investigate_missing`, `sensitivity_duplicates`, then `data_cleaning` | Findings behind D-006 to D-009; the cleaned Parquet file |
| 2. Database and SQL | `build_database`, `build_orders_table`, `build_customer_table`, `reconcile_sql_pandas`; queries in `sql/` | SQLite tables; SQL totals reconciled with pandas |
| 3. Customer analysis | `explore_customer_kpis`, `plot_customer_distributions`, `rfm_scores`, `explore_rfm`, `explore_rfm_cells`, `rfm_segments`, `cluster_rfm`, `cluster_profile`, `check_cluster_stability`, `check_window_sensitivity` | RFM segments, clusters and sensitivity checks |
| 4. Churn models | `build_churn_dataset`, `build_gap_features`, `train_baselines`, `train_boosting`, `tune_boosting`, `compare_features`, `tenure_experiment`, `check_calibration`, `score_test`, `compare_models` | Churn snapshots, model table, scores and model comparison |
| 5. Business optimisation | `cost_benefit`, `net_benefit`, `decile_intervals`, `ab_design`, `explain_shap`, `explain_groups` | Break-even and net-benefit tables, decile intervals, experiment sizes, SHAP importance |
| 6. Customer value | `build_value_labels`, `predict_value`, `value_uncertainty`, `historical_value`, `segment_value`, `segment_tests` | Value labels, predictive and historical value, segment comparisons |
| 7. Revenue forecast | `forecast_revenue`, `forecast_detail`, `forecast_forward` | Rolling-origin scores and the forward scenario |
| 8. Dashboard tables | `build_dashboard_tables` | Monthly revenue, yearly KPIs and churn trend |

Cohort retention is computed in `sql/22_cohort_retention.sql`; it is not shown in the dashboard.

## Tests

```
pytest
```

The test suite covers cleaning, feature building, models, forecasting, the value model and the dashboard table loader.

## Terminology

| English | Deutsch |
| --- | --- |
| Customer churn | Kundenabwanderung |
| Retention rate | Kundenbindungsrate |
| Customer lifetime value | Kundenlebenszeitwert |
| Customer segmentation | Kundensegmentierung |
| Average order value | Durchschnittlicher Bestellwert |
| Revenue forecasting | Umsatzprognose |
| Predictive analytics | Prädiktive Analytik |
| Customer behaviour | Kundenverhalten |

## Limitations

- **A panel, not a company.** About 5,000 consumers; revenue is their spending, including gift cards, and is not profit.
- **Churn is a proxy.** Inactivity for 90 days, not a confirmed cancellation.
- **No October to December in the churn test period.** Holiday-season churn is untested.
- **Probabilities run slightly low.** The ranking of customers held up on the test period; the absolute level is about one percentage point low.
- **Everything is observational.** Segment differences and feature importances describe the data and the models. They do not show that any action changes behaviour.
- **The retention business case rests on assumptions.** The save rate and margin are not measured. A randomised experiment would be needed, and the panel is too small to run one (decile 10 needs 1,388 customers for a 20% drop; the panel has 1,059 there).
- **The forecast is a scenario.** It cannot be checked against data, because months after October 2022 are incomplete, and its advantage in November to January was measured on 19 forecasts from only two seasons.
- **Not done:** segment migration over time, an interval for the campaign's net benefit, XGBoost and experiment tracking (MLflow).

Executive report: [docs/executive_report.pdf](docs/executive_report.pdf)
