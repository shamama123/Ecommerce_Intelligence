# Decisions Log

Every analytical decision, its evidence and its consequence. Open items are marked **Open**.

## Dataset

- Source: Open E-commerce 1.0, Harvard Dataverse, DOI 10.7910/DVN/YGLYDY (public domain).
- Paper: Berke et al. (2024), Scientific Data 11, 491. https://doi.org/10.1038/s41597-024-03329-6
- Files: `amazon-purchases.csv` (1,850,717 rows, 8 columns, 5,027 respondents), `survey.csv`, `fields.csv` (survey dictionary only).

## D-001: Data coverage and censoring (2026-12-01)

**Evidence**
- Complete years: 2018-2022 (about 4,300-4,870 active customers per year).
- 2023 is partial: 17,549 / 15,590 / 6,767 rows in Jan / Feb / Mar.
- About 4,250 of 5,027 customers have their last order between Nov 2022 and Mar 2023. Histories end when each person exported them, not when they stopped buying.
- 4,281 customers (85%) have their first order in 2018, the left edge of the data.

**Consequences**
- No single global cutoff date for inactivity. Churn windows must account for each customer's observation end. **Open.**
- Cohort retention is meaningful only for customers first seen in 2019 or later. The 2018 group is an "established at window start" baseline, not an acquisition cohort.
- Modelling uses 2018-2022. 2023 is treated as incomplete, not as a holdout. **Open.**
- Churn is a behavioural proxy (no cancellation data exists).

## D-002: Out-of-window records (2026-12-01)

- 17 rows (May-Sep 2023) belong to one customer with a realistic purchase pattern. Decision: keep.
- 1 row (2024-08-15) is the customer's only record. Decision: exclude this customer as a likely entry error. Assumption, not proven.

## D-003: Data quality observations (2026-12-01)

- Missing: state 87,812; title 89,740; category 89,458; product code 973. Date, price, quantity and customer ID are complete.
- 11,624 fully duplicated rows. **Open:** decide whether they are repeat purchases or errors.
- Price ranges from 0.01 to 6,398.95; quantity up to 339. **Open:** inspect extremes.
- No order ID. **Open:** define an order, likely as one customer on one date.

## D-004: Sensitive survey fields (2026-12-01)

- The survey holds health, substance use, sexual orientation, race and income data.
- Decision: do not use these as model features. Coarse, non-sensitive attributes may be used for segment profiling only. Review in Week 2.

## D-005: Unsupported KPIs (2026-12-01)

- CAC and conversion rate cannot be computed (no acquisition cost or funnel data). They are out of scope and will not be claimed.

## Naming conventions

| Item | Convention | Example |
|---|---|---|
| Repo | as created on GitHub | `Ecommerce_Intelligence` |
| Folders and Python files | lowercase, underscores | `src/data_cleaning.py` |
| Functions and variables | snake_case | `build_customer_features()` |
| Classes | PascalCase | `ChurnLabelBuilder` |
| Notebooks | numbered | `01_data_profiling.ipynb` |
| SQL files | numbered, descriptive | `01_customer_aggregates.sql` |
| Tests | test_ prefix | `tests/test_cleaning.py` |
| Data files | lowercase, underscores | `purchases_clean.parquet` |
| Commits | short, imperative, specific | `Add churn label with 180-day window` |
