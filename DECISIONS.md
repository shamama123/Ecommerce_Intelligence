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
- No single global cutoff date for inactivity. Churn windows must account for each customer's observation end. Resolved by D-010: one common cutoff (2022-10-31), placed before the earliest export dates, is fair to every customer.
- Cohort retention is meaningful only for customers first seen in 2019 or later. The 2018 group is an "established at window start" baseline, not an acquisition cohort.
- Modelling uses data up to the D-010 cutoff (2022-10-31). 2023 is treated as incomplete, not as a holdout. **Open.**
- Churn is a behavioural proxy (no cancellation data exists).

## D-002: Out-of-window records (2026-12-01)

- 17 rows (May-Sep 2023) belong to one customer with a realistic purchase pattern. Decision: keep.
- 1 row (2024-08-15) is the customer's only record. Decision: exclude this customer as a likely entry error. Assumption, not proven.

## D-003: Data quality observations (2026-12-01)

- Missing: state 87,812; title 89,740; category 89,458; product code 973. Date, price, quantity and customer ID are complete.
- 11,624 fully duplicated rows. **Open:** decide whether they are repeat purchases or errors. Resolved in D-006.
- Price ranges from 0.01 to 6,398.95; quantity up to 339. **Open:** inspect extremes. Resolved in D-008.
- No order ID. **Open:** define an order, likely as one customer on one date. Resolved in D-011.

## D-004: Sensitive survey fields (2026-12-01)

- The survey holds health, substance use, sexual orientation, race and income data.
- Decision: do not use these as model features. Coarse, non-sensitive attributes may be used for segment profiling only. Review in Week 2.

## D-005: Unsupported KPIs (2026-12-01)

- CAC and conversion rate cannot be computed (no acquisition cost or funnel data). They are out of scope and will not be claimed.

## D-006: Exact duplicate rows are kept (2026-12-02)

**Question.** Are the 11,624 fully identical rows (0.6% of 1,850,717) recording errors or genuine repeat purchases? This resolves the duplicate item left open in D-003.

**Evidence**
- 1,994 of 5,027 customers (40%) have at least one duplicate group.
- 5,597 of 6,875 duplicate groups (81%) are pairs.
- 229 groups (3%) have 10 or more copies and hold 2,842 of the extra rows (24%). Of those, 98% are gift cards priced at 1.00, 1.01 or 5.00, bought repeatedly by 28 customers. This points to deliberate bulk buying, not an export fault.
- Removing all duplicates lowers revenue by 0.4% and rows by 0.6%, and leaves the order count (one order per customer per day) unchanged.

**Decision.** Keep exact duplicates as separate purchase lines.

**Consequences**
- The cleaning pipeline does not drop rows for being duplicates.
- Order-level metrics use one order per customer per day, so they are unaffected. Line-level metrics change by about 0.6% overall.
- The pattern is a judgement, not proof: the data cannot show whether an individual duplicate is a real purchase.
- **Resolved:** the customer with the most duplicates (782 extra rows in 247 groups, at most 8 copies in a group) was examined; it is one of 12 customers with 100 or more extra rows, see the extent check below.

**Extent check (2026-12-04):** exact duplicate rows total 11,624 extra rows across 1,994 customers, which is 0.63% of purchase lines and 0.41% of revenue. Order counts are unaffected because an order is one customer on one date. The decision to keep duplicates stands.

## D-007: Gift cards are kept and flagged (2026-12-02)

**Evidence.** Rows whose category contains GIFT_CARD number 36,753 (2.0% of rows). They account for 2.7% of revenue and 16,152 customer-days with only gift cards (2.0% of orders).

**Decision.** Keep gift cards in the cleaned data with a boolean column `is_gift_card`.

**Consequences**
- Product and category analysis reports gift cards separately, because they are stored value, not product consumption.
- Revenue and frequency KPIs state whether gift cards are included.
- **Open:** whether gift-card purchases count as customer activity for churn labels is tested when churn is defined.

## D-008: Extreme prices and quantities are kept (2026-12-02)

**Question.** Are the extreme prices (0.01 to 6,398.95) and quantities (up to 339) errors or genuine? This resolves the price and quantity item left open in D-003.

**Evidence**
- The ten highest prices are real-looking products (a 96TB storage array, a 4K projector, gaming computers) at plausible prices.
- The ten largest quantities are all photo prints priced 0.12 to 0.17 each; the largest line is worth 50.85.
- The largest line values are plausible bulk or business purchases (batteries, phones, vacuums) and bulk eGift cards, already covered by D-007.
- Only 260 rows (0.014%) are priced at 0.10 or less; a few dozen of them (jewellery, books) look like promotions or placeholders.
- The top 0.1% of lines (1,850 rows) hold 4.2% of revenue.

**Decision.** Keep all extreme prices and quantities. No rows are deleted or capped in the cleaning step.

**Consequences**
- Analysis uses medians, log scales and, where a model needs it, documented capping at feature level.
- Some product titles contain encoding damage. This does not affect numeric analysis.
- **Open:** 71 rows priced at 0.10 or less have no category, and three high-priced rows have no category or title. They cannot be checked.

## D-009: Missing values are kept and labelled (2026-12-02)

**Question.** Why are state (87,812 rows), title (89,740), category (89,458) and product code (973) missing, and how should they be treated? This resolves the missing-value item left open in D-003.

**Evidence**
- Title and category are missing together: 98.9% of rows without a title also lack a category.
- Title and category are missing far more often for older purchases: 10.5% of rows in 2018, falling to 0.6% in 2023. A plausible cause is products that have since left the Amazon catalogue. This is an inference, not proven.
- State is missing independently of title and category (about 2,000 rows overlap) and at a steady 4.4% to 5.0% in every year. The affected rows are mostly gift cards and downloadable games and software, which are not shipped.
- Missing titles are spread across 4,694 of 5,027 customers, and the top 10 customers hold 2.8%.
- Rows without a title are slightly pricier (median 15.97 against 13.99) and hold 5.3% of revenue.
- Product code is missing in 973 rows (0.05%).

**Decision.** Keep all rows. Do not impute or drop values for state, title, category or product code.

**Consequences**
- Missing category and state appear as an explicit "unknown" label in analysis.
- Category results report coverage by year, because coverage varies from about 90% (2018) to about 99% (2023), which can distort trends in category mix. This refines the "about 95%" overall figure in the feasibility table.
- Missing state is structural (nothing shipped), so it is not used as a plain geographic feature.
- Titles are not used as text: many are missing and some contain encoding damage.

## D-010: Observation window ends 2022-10-31 (2026-12-03)

**Evidence:** about 85% of customers have their last order inside a five-month band (Nov 2022 to Mar 2023), while a typical earlier month holds 10 to 66 last orders. Monthly revenue and active customers fall sharply in the same period. This matches per-customer export dates, so the final months are incomplete rather than a real decline.

**Decision:** data after 2022-10-31 stays in the database but is excluded from KPI trends and churn labelling. Churn is assessed as of 2022-10-31 for every customer.

**Trade-off:** about five months of recent data are unused for most customers. The choice of cutoff was tested against earlier cutoffs (see Sensitivity below).

**Sensitivity:** ending the window at 2022-08-31, 2022-09-30 or 2022-10-31 changes totals by about 4.4% (more months, more orders) but leaves ratio KPIs stable: average order value 53.09 to 53.14, repeat rate 99.6% to 99.7%. Monthly added orders stay steady through October, so October is not visibly truncated. The cutoff is kept.

**Status:** accepted. The one customer with orders after March 2023 (41 lines after the cutoff) needs no special handling, because the cutoff already excludes them.

## D-011: An order is one customer on one date (2026-12-03)

**Evidence:** the data has no order identifier. Grouping purchase lines by customer and date gives 824,910 orders from 1,850,716 lines (2.24 lines per order on average; 52.2% single-line orders). Counting every line as an order would overstate purchase frequency and understate average order value by more than a factor of two.

**Decision:** an order is the set of purchase lines of one customer on one date. All order-based KPIs (AOV, purchase frequency, repeat purchase rate, inter-purchase intervals) use this definition.

**Sensitivity:** splitting an order by shipping state would give 844,963 orders (+2.4%). Part of this difference is likely caused by missing states labelled UNKNOWN, so the true effect is smaller. The simpler definition is kept.

**Status:** accepted.

## D-012: Category analysis is descriptive, with a top-N view (2026-12-04)

**Evidence:** there are 1,870 distinct category labels (excluding UNKNOWN; gift-card labels are included). Reaching 50% of categorised revenue takes 106 categories, and reaching 80% takes 398. UNKNOWN alone holds 5.6% of revenue, and the 14 largest named categories together hold about 18%. Among the 15 largest labels, average line value ranges from about 15 (books) to about 577 (notebook computers).

**Decision:** category is used for descriptive reporting: the largest categories are shown individually, the rest as "other", with UNKNOWN and gift cards reported separately. Category is not used for segmentation or as a direct model input. If it is needed later, categories are first grouped into a small number of broader groups and the grouping is documented.

**Status:** accepted.
## D-013: Frequency is measured over a fixed 365-day window (2026-12-07)

**Question.** Over what period should purchase frequency be measured, so that every customer is judged over the same time? Lifetime order counts mix behaviour with how long a customer was observed.

**Evidence.** Four windows ending at the D-010 cutoff, 5,015 customers:

| Window | Customers with no order | Average orders |
|---|---|---|
| 90 days | 12.7% (635) | 9.7 |
| 180 days | 6.8% (342) | 19.6 |
| 365 days | 3.0% (148) | 40.1 |
| 730 days | 1.0% (49) | 80.2 |

- Average orders roughly double as the window doubles, so purchasing runs at a steady rate and order count over a window is a fair measure of behaviour.
- 487 customers bought in the last 365 days but not in the last 90, so a 90-day silence is weak evidence of churn. This applies when churn is defined.
- A 365-day window contains one complete holiday season. A 90- or 180-day window ending on 31 October would exclude the November to December peak.
- Only 48 customers (1.0%) have a first order inside the window and therefore less than a full year of history.

**Decision.** Frequency is the number of orders (D-011) in the 365 days up to and including the cutoff, that is, order dates after 2021-10-31 and up to 2022-10-31.

**Consequences**
- Customers with a first order inside the window are flagged as partial-window and kept. Their frequency is understated; results are checked with and without them.
- Whether the choice of window changes who counts as a high-frequency customer is tested when RFM scores are built.
- Lifetime order counts are reported descriptively only, not used as a frequency measure.

**Status:** accepted.

**Sensitivity (2026-12-07):** the rank correlation of frequency between the 365-day window and both the 180-day and 730-day windows is 0.97. Of the busiest fifth of customers at 365 days (1,011 customers), 88.0% are also in the busiest fifth at 180 days and 89.4% at 730 days. The window changes about one in nine of the top customers, so the choice is not material and 365 days stays.

## D-014: RFM inputs and what each segmentation uses (2026-12-07)

**Question.** Are recency, frequency and monetary value separate enough to score or cluster as they stand?

**Evidence** (5,015 customers, 365-day window for frequency and monetary value):
- Recency: median 9 days, 95th percentile 243, skew 5.9. 635 customers (12.7%) have 90 or more days, 342 (6.8%) have 180 or more and 148 (3.0%) have 365 or more. These match the no-order counts of the window query.
- Frequency: median 28, mean 40.1. Monetary value: median 1,327.64, mean 2,213.83. Average order value: median 47.80.
- Rank correlations: frequency with monetary value 0.92; recency with frequency -0.70; average order value with frequency 0.08, with recency -0.06, with monetary value 0.44.
- The lower quarter of recency lies within 3 days, so equal-size score groups would split differences of a day or two and lump the genuinely inactive into one group.

**Decision**
- Rule-based RFM uses recency, frequency and monetary value over the D-013 window. Recency is scored in fixed day bands, not equal-size groups. Frequency and monetary value are scored by quintile.
- Clustering uses log(1 + x) of recency, frequency and average order value, standardised. Monetary value is kept for profiling and revenue contribution but not used as a clustering input, because it repeats frequency.

**Consequences**
- The two segmentations are compared for agreement and stability before either is relied on.
- The 148 customers with no order in the window have no average order value; their handling is recorded when clustering is built.
- The 48 partial-window customers (D-013) stay flagged.

**Open:** the exact recency bands and the number of clusters.

**Status:** accepted for the inputs; settings open.

## D-015: Rule-based RFM segments (2026-12-07)

**Question.** Can customers be grouped into a small number of segments that differ in behaviour and value, using the RFM scores?

**Evidence** (5,015 customers)
- Recency is scored in fixed bands (0-7, 8-29, 30-89, 90-179 and 180 or more days); frequency and monetary value are scored by quintile.
- 45% of customers score 5 on recency, so recency separates active from inactive customers but not active customers from each other.
- 332 of the 342 customers with recency score 1 also have frequency score 1.
- The busiest fifth by frequency holds 52% of 365-day revenue; customers with recency score 5 hold 71%.

**Decision.** Six segments, using recency score r and the average of the frequency and monetary scores fm:

| Segment | Rule | Customers | Share of customers | Share of 365-day revenue |
|---|---|---|---|---|
| Champions | r 4-5, fm 4 or more | 1,695 | 33.8% | 73.1% |
| Regular | r 4-5, fm 2.5 to below 4 | 1,272 | 25.4% | 17.0% |
| Light | r 4-5, fm below 2.5 | 731 | 14.6% | 3.0% |
| Slipping | r 3 (30-89 days) | 682 | 13.6% | 5.5% |
| At risk | r 2 (90-179 days) | 293 | 5.8% | 1.1% |
| Inactive | r 1 (180 or more days) | 342 | 6.8% | 0.3% |

**Limits**
- Revenue shares use trailing 365-day spend. For quiet customers this is partly circular (they spent less because they stopped), so it cannot size revenue at risk. That needs spend before the gap.
- Absolute recency bands treat a customer who buys every 5 days and one who buys every 70 days alike. A churn definition relative to each customer's own purchase interval is tested when churn is defined.
- The segments describe behaviour and do not show what drives it.
- **Open:** stability over time and agreement with clustering.

**Status:** accepted as the first segmentation.

## D-016: K-means clustering with four clusters (2026-12-07)

**Question.** Does clustering on recency, frequency and average order value find structure that the rule-based segments (D-015) miss, and how many clusters can be defended?

**Evidence** (4,867 customers with at least one order in the 365-day window; the 148 without are excluded and counted as inactive)
- Inputs are log(1 + x) of recency, frequency and average order value, standardised.
- Silhouette scores fall from 0.351 (2 clusters) to 0.239 (8 clusters): weak structure, consistent with a continuum and not separate groups.
- Stability under 20 resamples of 80% of the customers (mean adjusted Rand index): 0.982 for 2 clusters, 0.966 for 3, 0.967 for 4, 0.934 for 5 and 0.774 for 6.
- Agreement with the rule-based segments: adjusted Rand index 0.333.

**Decision.** Use four clusters. This is the largest number whose worst resample stays above 0.9. It is a choice of granularity, not evidence of four natural groups.

| Cluster | Customers | Share of customers | Share of revenue | Median recency (days) | Median orders | Median order value |
|---|---|---|---|---|---|---|
| 1 | 1,579 | 32.4% | 65.7% | 2 | 72 | 54.0 |
| 2 | 1,456 | 29.9% | 15.4% | 9 | 29 | 36.4 |
| 3 | 1,024 | 21.0% | 17.3% | 20 | 16 | 83.2 |
| 4 | 808 | 16.6% | 1.6% | 83 | 5 | 34.2 |

Shares are of the 4,867 clustered customers and use trailing 365-day revenue.

**Reading**
- Cluster 1: frequent, recent buyers. 79% of the Champions (1,335 of 1,695) are in it.
- Cluster 2: steady buyers with small baskets.
- Cluster 3: larger baskets and fewer orders. It has roughly half the orders of cluster 2 but a higher median spend (1,251 against 1,026), a difference that rule-based RFM on total spend cannot show.
- Cluster 4: low engagement, with a median of 5 orders and 83 days since the last one. It includes 137 customers who ordered recently but rarely.

**Limits**
- The rule-based segments stay in use for recency-driven lifecycle actions, and the clusters add basket size as a second view. They are two descriptions of the same customers, not competing truths.
- Cluster names describe medians; they are not discovered customer types.
- Stability was tested at one point in time. Stability over time and migration between segments need earlier cutoffs. **Open.**
- Observational: no claim about what drives membership.

**Status:** accepted.
## D-017: Churn is defined as 90 days without an order (2026-12-08)

**Question.** How should churn be labelled when there are no cancellations (D-001) and customers often pause and return?

**Evidence**
- After a silence of 30, 90 and 180 days, 97.3%, 93.8% and 90.0% of silences ended in a return. These are lower bounds, because open gaps may still end in a return.
- At a reference date 180 days before the cutoff (4,946 customers with at least 3 earlier orders), 93.5% ordered in the next 180 days. Silence measured against the customer's own average gap separated better than silence in days (52.3% returned at 8 or more own gaps, 67.3% at 90 or more days). Absolute silence caught more of the customers who did not return: about 73% of them had been silent for 60 or more days, against about a third for 4 or more own gaps.
- About a third of the customers who did not return had been within one of their own gaps at the reference date, so part of churn is abrupt and cannot be seen from silence. This is an estimate from rounded percentages.
- Label horizon, with no order in the next 60, 90, 120 and 180 days: 16.6%, 11.7%, 9.2% and 6.5% of customers (822, 580, 457 and 320). Of the 60-day and 90-day churners, 61.1% and 44.8% ordered again before the cutoff. Follow-up differs by row (120, 90, 60 and 0 days), so these shares are not like-for-like.

**Decision.** Churn is "no order in the 90 days after the reference date", called 90-day inactivity. It is a behavioural proxy, not a cancellation. A 180-day label serves as the robustness check: model quality and main drivers are tested against it.
- Features use data up to the reference date only.
- The label window must end by 2022-10-31 (D-010), so the latest reference date is 2022-08-02 for the 90-day label and 2022-05-04 for the 180-day label.
- Customers need at least 3 orders before the reference date.

**Limits**
- Nearly half of the 90-day positives are temporary pauses, so results speak of inactivity, and revenue at risk is described as at risk, not lost.
- The positive class is small (about 12% at one reference date). Imbalance is handled in modelling with a later-period test, precision-recall measures and calibration, not accuracy.
- Several reference dates are used for training to give the model more positives, with testing on a later date.

**Status:** accepted.


## D-018: Retention is high; churn is defined on a 90-day inactivity label, not annual retention (2026-12-08)

**Status:** Accepted

**Context:** Annual retention (customers active January to October of one year and again the next) is 95.4% (2018), 96.4% (2019), 97.6% (2020) and 97.4% (2021). Cohort retention for customers first seen in 2019, 2020 and 2021 (300, 192 and 85 customers) is 86.7%, 90.1% and 95.3% in year 1.

**Decision:** Annual retention is reported as a KPI but is not used as the modelling target. It is too blunt for a base that orders about monthly. Cohort retention is reported with its limits: the 2018 group is left-censored (history starts at the left edge of the data) and survivor-biased, and the later cohorts are small, so differences between them are not treated as trends.

**Consequence:** The churn target stays the 90-day inactivity label from D-017. No claim is made that customers become more loyal over time; the data supports only what the cohort table shows.

## D-019: Churn models are tested on a later period with a gap and scored on recently active customers (2026-12-09)

**Status:** Accepted

**Context:** Snapshots of the same customer are correlated, the label looks 90 days ahead, churn has a seasonal pattern, and the label also counts customers already silent for 90 days or more, which flatters simple rules.

**Decision:** Train on reference dates 2019-01 to 2021-12 (161,470 rows). Drop 2022-01 and 2022-02 (9,820 rows), because their label windows overlap the training period. Test on 2022-03 to 2022-08 (29,680 rows). The primary evaluation group is customers who ordered in the 90 days before the reference date (88.3% of test rows, churn rate 6.6%); all customers (churn rate 12.1%) are reported as a secondary view. Features exclude customer id, reference date and calendar month.

**Consequence:** On the primary group the recency rule scores ROC-AUC 0.796 and PR-AUC 0.223, and logistic regression 0.901 and 0.376. On all customers they score 0.868 and 0.544, and 0.917 and 0.595. Later models must beat logistic regression on the primary group. The test period has no October to December reference dates, so seasonal behaviour is not validated; this goes into the README limitations. Confidence intervals by resampling customers are still to do.

## D-020: Logistic regression on 12 features is the reference churn model; boosting and extra features add nothing measurable (2026-12-09)

**Status:** Accepted, revisited after tuning

**Context:** On customers who ordered in the last 90 days, logistic regression and gradient boosting reach PR-AUC 0.376 and 0.380 (ROC-AUC 0.901 and 0.903). Nine extra rhythm and spend features were added: longest gap, gap spread and regularity, last gap and its ratio to the average, orders in 30 days, spend trend, and silence relative to the longest gap.

**Decision:** Keep logistic regression on the 12 baseline features as the reference model and boosting as the challenger. The extra features are not adopted. Customer-level bootstrap (200 resamples), PR-AUC differences on the primary group: boosting extended minus base +0.002 (-0.005, +0.009); logistic extended minus base -0.004 (-0.010, +0.003); boosting minus logistic on the base features +0.005 (-0.003, +0.014). No interval excludes zero.

**Consequence:** The limit looks like the information in order history, not the algorithm or its inputs. Tuning with time-aware cross-validation, calibration, the decision threshold and SHAP follow. The extended-feature experiment stays in the repository as a documented negative result.

## D-021: Churn probabilities are not stable over time; rank with the model, take expected values from recent observed rates (2026-12-09)

**Status:** Accepted, revisited after the tenure experiment

**Context:** In the test period (March to August 2022), customers who ordered in the last 90 days churned at 0.066. Logistic regression and boosting predicted 0.047 and 0.050 on average (expected calibration error 0.020 and 0.016). Slopes are 0.96 to 1.10, so the shape is right and the level is too low; the top decile is predicted at 0.26 and 0.30 against 0.36 and 0.35 observed. A logistic model trained on active customers only shows the same gap (0.049, error 0.017), while in training the all-customer model was calibrated for active customers (0.068 predicted, 0.071 observed). Active customers in the test period have much longer tenure (+76%) and many more past orders (+93%) than in training. Observed churn fell 7% (0.0713 to 0.066) while predictions fell about 31%. Seasonality does not explain it: the test period has no October to December months and its rate is below the March to August rate of the training years (about 0.076).

**Decision:** Use the models to rank customers, which is the part that carries over. For cost-benefit work, take expected churn rates from observed rates by risk decile in the most recent window, not from the raw probabilities. The cause is not established. The working hypothesis is that the link between long tenure and low churn, learned across customers, does not hold as the same customers age.

**Consequence:** Tuning adds a refit without tenure_days and n_orders to test the hypothesis, and calibration is checked for every later model. Reports label raw probabilities as uncalibrated for the test period. No claim of drift or of a causal tenure effect is made.

## D-022: The churn model uses 10 features without tenure and order count; logistic regression is the final model (2026-12-11)

**Status:** Accepted, test period used for reporting only

**Context:** Three rolling validation windows inside the training period (references 2020-06 to 2021-11, each after a gap as long as the label window), scored on recently active customers. Dropping tenure_days and n_orders left mean PR-AUC unchanged for logistic regression (0.3420 to 0.3427) and raised it for boosting (0.3336 to 0.3434, about one spread across folds of 0.012), and moved the calibration bias from slightly under-predicting (-0.009 and -0.004) to slightly over-predicting (+0.004). Eight boosting settings on the 10 features score 0.343 to 0.346 against 0.3434 for the default; the best beats it by 0.002, far below the spread across folds (0.0145). In the test period the same change lifted mean predicted churn from 0.047 to 0.057 (logistic) and from 0.050 to 0.059 (boosting) against 0.066 observed, with PR-AUC unchanged.

**Decision:** Remove tenure_days and n_orders. Keep boosting at its default settings. Logistic regression (0.3427) and boosting (0.3434) tie on validation, so the simpler model is the final one: its coefficients are directly explainable and it needs no tuning. Boosting stays as the cross-check for SHAP explanations. Choices were made on the validation windows, not on the test period.

**Consequence:** A gap of about 0.01 between predicted and observed churn remains in the test period, so cost-benefit work still uses observed rates by risk decile (D-021). Validation windows include October to December and the test period does not, so calibration levels differ between them.

## D-023: Prioritise customers by expected value at stake, not by churn probability alone (2026-12-11)

**Status:** Accepted, observational, assumptions explicit

**Context:** In the test period (active customers, 10 risk deciles from the logistic model) mean past-year revenue falls from 7,055 in the lowest-risk decile to 653 in decile 9 and 289 in decile 10, while the observed churn rate rises from 0.000 to 0.349. The break-even save rate (cost / (churn rate x margin x past-year revenue)) is therefore lowest in decile 9, not decile 10, at every cost and margin setting tried.

**Decision:** Campaign targeting is ranked by churn rate times customer value, using observed decile churn rates (D-021). Contact cost (1, 3, 10) and margin (10%, 20%, 30%) are stated assumptions, not facts from the data. Save rates are unknown and are reported as break-even thresholds, to be settled by an experiment.

**Consequence:** No claim is made that any campaign saves revenue. A retained customer is assumed to be worth one year of past-year revenue at the stated margin, which ignores that a save may only delay churn. Revenue still includes gift cards (D-007).

## D-024: Churn rates per snapshot, money per monthly campaign, each churner counted once (2026-12-11)

**Status:** Accepted

**Context:** The 26,204 active snapshots in the test period come from 4,747 customers. The 1,730 churned snapshots are 913 customers: 380 appear once, 250 twice, 282 three times and 1 four times, because 90-day labels at monthly dates overlap. Summing past-year revenue over snapshots gives 992,579; counting each churner once gives 568,331.

**Decision:** Churn rates and decile tables stay per snapshot, the unit the model is trained and evaluated on. Money figures (net benefit, contacts, revenue at risk) are reported per monthly campaign, meaning the total divided by the 6 reference dates, and never summed over months. Revenue at risk for the whole period counts each customer once.

**Consequence:** Revenue at risk per monthly campaign is about 165,000 of past-year revenue, a proxy and not a forecast of lost revenue. The test period holds only 4,747 customers, so uncertainty is wide; confidence intervals for the cost-benefit results come from a customer-level bootstrap in the statistics step.

## D-025: Models are explained by feature group, not by single feature (2026-12-11)

**Status:** Accepted

**Context:** SHAP on 3,000 active test snapshots gives single-feature importance ranks that correlate only 0.19 between logistic regression and boosting (top-3 overlap 1 of 3), although both score the same PR-AUC. The features overlap: ten pairs have a rank correlation of 0.8 or more, and order_trend, recent_share and relative_silence are formulas of other features.

**Decision:** Importance is reported for four groups, chosen from the feature correlations before the SHAP values were grouped: frequency and volume, silence, recent change and basket value. A group's value is the sum of its features' SHAP values, which is exact because SHAP is additive. Single-feature rankings are not reported as drivers.

**Consequence:** Per customer, the two models agree on the groups that carry the prediction (correlation 0.98 for frequency and volume, 0.94 for silence), and frequency and volume is about three quarters of the summed importance in both. Recent change matters in the logistic model (0.238) and hardly in boosting (0.059). These are associations inside the model, not causes of churn.

## D-026: Predictive customer value adds a small ranking gain, not a reliable error gain, over last year's revenue (2026-12-12)

**Status:** Accepted

**Context:** Next-365-day revenue on 38,623 test rows from 4,869 customers (references 2021-03-01 to 2021-10-01). Training years grew by a factor of 1.282, the test year by 1.015. Against last year's revenue the Poisson regression has a mean absolute error 15.5 lower (interval -34.4 to +4.5) and a rank correlation 0.017 higher (0.014 to 0.021). Poisson boosting has an error 27.2 higher (8.7 to 45.9), over-predicts the total by 12% and has a rank correlation 0.019 higher.

**Decision:** Last year's revenue (`revenue_365`) is the reference measure of customer value. The Poisson regression is reported as the predictive value model for ranking and explanation, and no claim is made that it improves the error. The second CLV approach (BG/NBD) is dropped: if last year's spend already carries the signal, a model built on recency and frequency has less to add. Value is revenue, and any profit figure uses an assumed margin (D-023).

**Consequence:** Level forecasts have to be rescaled to recently observed growth, the same drift problem as D-021, so customer ranks are the usable output. Intervals come from 200 customer-level bootstrap draws.

## D-027: Historical customer value is reported by tier and RFM segment, with the limits of revenue-based value stated (2026-12-12)

**Status:** Accepted

**Context:** 5,015 customers with orders up to 2022-10-31 (11 ordered only afterwards and are excluded). Mean lifetime revenue 8,227, median 5,373. The top 10% hold 36.3% of revenue, the top 1% hold 6.8%, Gini 0.529. Year to year, 60-63% of the top 10% stay in it and the rank correlation of yearly revenue is 0.77-0.81 (2022 covers ten months). Champions (RFM, as at the cutoff) are 1,695 customers (34%) with 68.1% of lifetime revenue and 66.3% of revenue earned before the last 365 days. Segment medians run from 13,816 (Champions) to 645 (Inactive); the intervals do not overlap except Light and At risk.

**Decision:** Lifetime revenue per customer is the historical customer value, shown by value tier (top 10%, next 40%, bottom 50%) and by RFM segment, with bootstrap intervals (200 customer-level draws) for segment medians. Value is revenue including gift cards (D-007); no cost or margin exists, so profit figures use assumed margins (D-023). Because segments are built from the last 365 days, the segment table also shows revenue earned before that window.

**Consequence:** These figures describe the past; forward-looking value is D-026. Where the assumptions fail: revenue is not profit; lifetime revenue grows with time since first order and tenure is not controlled, so low-value segments may contain young customers; segments are one snapshot at 2022-10-31 and customers move between them (migration not analysed); the top group is only partly stable, so a top-10% list needs refreshing; segment differences are observational, not causal.

## D-028: Revenue is forecast with Holt-Winters, whose gain sits in the November to January peak, and the forward figure is a scenario (2026-12-12)

**Status:** Accepted

**Context:** 58 monthly revenue totals (2018-01 to 2022-10) scored with 32 rolling origins, three months ahead, with at least 24 months of history. Holt-Winters has the lowest error (WAPE 13.3% against 16.2% for last month, MAE 115.6k against 141.1k) but beats last month at only 19 of 32 origins (24 of 32 against seasonal x growth). Its gain sits in November to January (MAE 90.6k against 212.1k for last month, 19 forecasts from two seasons); from February to October the two are tied (121.8k against 123.6k). Prime Day moved between months (2018-07, 2019-07, 2020-10, 2021-06, 2022-07, confirmed from the top days and published dates); leaving those months out lowers seasonal naive's error by 8% and does not change the ranking.

**Decision:** Holt-Winters (damped additive trend, multiplicative seasonality, fixed before scoring, no variants tried) is the reported forecast model, and its claimed advantage is limited to the year-end peak; outside it, last month is as good. The forward forecast for 2022-11 to 2023-01 shows three seasonal methods side by side (3,331k Holt-Winters, 3,119k seasonal x growth, 3,080k seasonal naive) with an 80% band from rolling-origin actual-to-forecast ratios (36% wide one month ahead, 54% three months ahead). It is a planning scenario: data after 2022-10-31 is incomplete (D-010), so it cannot be checked against actual months.

**Consequence:** Only two earlier year-end seasons support the peak result and the forecasts overlap, so no significance is claimed. The band leans upward because the 2020 surge is in its errors, and Holt-Winters implies +8% on last year although January to October 2022 was flat, so the lower methods are the more cautious reading. The series is the spending of a fixed panel of about 5,000 consumers, not a company's revenue. Other models such as SARIMA were not tried.

## D-029: Uncertainty uses customer-level resampling and effect sizes, and the A/B test is a design this panel is too small to run (2026-12-12)

**Status:** Accepted

**Context:** Churn rates by risk decile come from 26,204 test snapshots of 4,747 customers. Treating snapshots as independent understates the uncertainty: the top decile churns at 34.9% with a customer-level bootstrap interval of 32.5 to 37.3% (31% wider than the naive 33.1 to 36.7%, a design effect of about 1.7); decile 9 is 17.3% (15.5 to 19.0) and decile 8 is 7.8% (6.7 to 9.0). Deciles 1 and 2 have no churners, where the bootstrap collapses and the Wilson upper bound of 0.1% applies. At 5% significance and 80% power, a 20% relative drop in churn needs 694 customers per arm in decile 10, 1,716 in decile 9 and 4,206 in decile 8; the top decile has 1,059 distinct customers over six months, enough to detect a drop of about 23% or more. Across the six RFM segments the Kruskal-Wallis H is 3,229 for lifetime revenue and all 15 pairs stay significant after Holm; Champions against Inactive has Cliff's delta 0.98 and Light against At risk the smallest at 0.13.

**Decision:** Rates built from repeated snapshots are reported with customer-level resampling, and with the Wilson interval where events are rare. Segment differences are reported as Cliff's delta with Holm-corrected p-values, never as p-values alone. The effect of a retention campaign is not claimed: the A/B design (customer-level randomisation, each customer enrolled once, no order in the following 90 days as the primary outcome, intention-to-treat analysis) is a design for a business with more customers than this panel, which could detect only drops of about 23% or more in the top decile.

**Consequence:** Sampling noise in the decile churn rates (about 7% to 15% either side in deciles 8 to 10) is small next to the assumed margin, contact cost and save rate, so the cost-benefit conclusions (D-023, D-024) depend on those assumptions and not on sampling. The intervals do not cover drift over time (D-021). The segments are built from the same recency, frequency and spend data as lifetime revenue, so the deltas describe the segments and are not discoveries; on revenue before the last 365 days they shrink by 0.05 to 0.11 and the ordering stays. A bootstrap interval for the net benefit was not computed.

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