# Objective Feasibility

Based on profiling of `amazon-purchases.csv` (1,850,717 rows, 5,027 respondents). See `DECISIONS.md` for the evidence.

| Objective | Status | Constraint to record |
|---|---|---|
| 1. Data engineering and SQL | Supported | Duplicates, extreme prices and quantities still to be resolved |
| 2. Customer behaviour and KPIs | Supported | No order ID, so an order must be defined. Category analysis covers about 95% of rows |
| 3. Segmentation | Supported | Segment migration uses the 5 complete years (2018-2022) |
| 4. Retention and churn | Supported as a behavioural proxy | Histories end at export time (Nov 2022 - Mar 2023). Cutoff and window still to be set. Strong class imbalance expected |
| 4. Cohort retention | Partly supported | Left-censored. True acquisition cohorts only for customers first seen in 2019 or later (about 745) |
| 5. CLV | Supported | Model on 2018-2022. Holdout period still to be designed |
| 6. ML and forecasting | Supported | 2023 is incomplete and cannot serve as a clean holdout |
| 7. Statistics and optimisation | Supported | Campaign costs are not in the data, so the cost-benefit uses stated assumptions. A/B testing is design only |
| 8. Dashboard and report | Supported | |
| CAC, conversion rate | Not supported | No acquisition cost or funnel data |
