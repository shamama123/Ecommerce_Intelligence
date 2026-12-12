"""A/B test design for a retention campaign: required sample size per arm.

What: sample sizes to detect a relative drop in the 90-day churn rate of targeted customers, and the reverse.
Why: retention effects cannot be claimed without an experiment; this sizes one before anything is run.
Objective: Objective 7 (A/B testing strategy design).
"""
import math

import numpy as np
import pandas as pd
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

ALPHA = 0.05
POWER = 0.80
DECILES = [8, 9, 10]
REDUCTIONS = [0.10, 0.20, 0.30]
ARM_SIZES = [200, 500, 1000]
IN_PATH = "reports/tables/decile_intervals.csv"
OUT_SIZES = "reports/tables/ab_sample_sizes.csv"
OUT_DETECT = "reports/tables/ab_detectable.csv"


def per_arm(baseline, reduction):
    """Customers needed in each arm to detect a fall from baseline to baseline * (1 - reduction)."""
    effect = proportion_effectsize(baseline, baseline * (1 - reduction))
    return NormalIndPower().solve_power(effect, alpha=ALPHA, power=POWER, ratio=1.0, alternative="two-sided")


def min_detectable_reduction(baseline, n):
    """Smallest relative drop in churn that n customers per arm can detect."""
    effect = NormalIndPower().solve_power(nobs1=n, alpha=ALPHA, power=POWER, ratio=1.0, alternative="two-sided")
    return 1 - np.sin(np.arcsin(np.sqrt(baseline)) - effect / 2) ** 2 / baseline


def size_table(rates):
    rows = [
        {"decile": d, "baseline": rates.loc[d], "reduction": r, "per_arm": math.ceil(per_arm(rates.loc[d], r))}
        for d in DECILES for r in REDUCTIONS
    ]
    return pd.DataFrame(rows)


def detect_table(rates):
    rows = [
        {"decile": d, "baseline": rates.loc[d], "per_arm": n,
         "detectable_reduction": min_detectable_reduction(rates.loc[d], n)}
        for d in DECILES for n in ARM_SIZES
    ]
    return pd.DataFrame(rows)


def main():
    rates = pd.read_csv(IN_PATH, index_col="decile")["churn_rate"]
    sizes, detect = size_table(rates), detect_table(rates)
    sizes.to_csv(OUT_SIZES, index=False)
    detect.to_csv(OUT_DETECT, index=False)
    print(sizes.round(3).to_string(index=False))
    print(detect.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
