"""Do the RFM segments differ in lifetime revenue? Kruskal-Wallis, Holm-corrected pairs, effect sizes.

What: tests all six segments together and every pair, for lifetime revenue and for earlier revenue.
Why: lifetime revenue is skewed, so rank tests are used; 15 pairs need a multiple-testing correction.
Objective: Objective 7 (customer segment comparisons, statistical significance).
"""
import itertools
import sqlite3

import pandas as pd
from scipy.stats import kruskal, mannwhitneyu
from statsmodels.stats.multitest import multipletests

from src.build_gap_features import DB_PATH
from src.rfm_segments import SEGMENT_ORDER
from src.segment_value import load_segment_value

MEASURES = ["revenue", "earlier_revenue"]
OUT_PATH = "reports/tables/segment_tests.csv"


def compare(first, second):
    """Cliff's delta (P(first > second) - P(first < second)) and the Mann-Whitney p-value."""
    test = mannwhitneyu(first, second, alternative="two-sided")
    return 2 * test.statistic / (len(first) * len(second)) - 1, test.pvalue


def pairwise_tests(table, measure):
    groups = {name: table.loc[table["segment"] == name, measure] for name in SEGMENT_ORDER}
    rows = []
    for first, second in itertools.combinations(SEGMENT_ORDER, 2):
        delta, p_value = compare(groups[first], groups[second])
        rows.append({"measure": measure, "first": first, "second": second, "cliffs_delta": delta, "p_value": p_value})
    result = pd.DataFrame(rows)
    result["p_holm"] = multipletests(result["p_value"], method="holm")[1]
    return result


def main():
    conn = sqlite3.connect(DB_PATH)
    table = load_segment_value(conn)
    conn.close()
    results = []
    for measure in MEASURES:
        groups = [table.loc[table["segment"] == name, measure] for name in SEGMENT_ORDER]
        h, p = kruskal(*groups)
        print(f"{measure}: Kruskal-Wallis H = {h:.1f}, p = {p:.3g}")
        results.append(pairwise_tests(table, measure))
    results = pd.concat(results)
    results.to_csv(OUT_PATH, index=False)
    print(results.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
