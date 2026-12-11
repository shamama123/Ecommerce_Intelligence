"""Expected net benefit of a hypothetical retention campaign, by assumption set.

Rows are customer-snapshots (one per customer and monthly reference date). Labels
look 90 days ahead, so consecutive snapshots overlap and a churner can appear up to
three times. Money is therefore reported per monthly campaign (the total divided by
the number of reference dates), never as a sum over the whole test period.
"""
import itertools

import pandas as pd

from src.cost_benefit import CONTACT_COSTS, MARGINS, load_active
from src.modeling_data import TARGET

SAVE_RATES = [0.10, 0.20, 0.30]  # share of would-be churners kept (assumption)
OUT_PATH = "reports/tables/net_benefit.csv"


def decile_stats(active):
    active["decile"] = pd.qcut(active["p_logistic"], 10, labels=False) + 1
    active["churner_revenue"] = active[TARGET] * active["revenue_365"]
    return active.groupby("decile").agg(
        rows=(TARGET, "size"),
        churners=(TARGET, "sum"),
        churner_revenue=("churner_revenue", "sum"),
    )


def unique_revenue_at_risk(active):
    """Past-year revenue of each churning customer, counted once (first churned snapshot)."""
    churned = active[active[TARGET] == 1].sort_values("ref_date")
    first = churned.drop_duplicates("customer_id", keep="first")
    return len(first), first["revenue_365"].sum()


def run_scenario(stats, cost, margin, save, n_campaigns):
    """Contact every decile whose expected gain exceeds its contact cost."""
    net = stats["churner_revenue"] * margin * save - stats["rows"] * cost
    chosen = net[net > 0]
    rows = stats.loc[chosen.index, "rows"].sum()
    return {
        "cost": cost,
        "margin": margin,
        "save_rate": save,
        "deciles": ",".join(str(d) for d in chosen.index),
        "customers_per_campaign": round(rows / n_campaigns),
        "net_per_campaign": round(chosen.sum() / n_campaigns),
    }


def main():
    active = load_active()
    n_campaigns = active["ref_date"].nunique()
    stats = decile_stats(active)
    total = stats["churner_revenue"].sum()
    stats["share_of_revenue_at_risk"] = stats["churner_revenue"] / total
    print(stats.round(3).to_string())
    n_unique, unique_revenue = unique_revenue_at_risk(active)
    print(f"campaigns: {n_campaigns}; snapshot total {total:,.0f}; "
          f"unique churners {n_unique}, their revenue {unique_revenue:,.0f}")
    grid = itertools.product(CONTACT_COSTS, MARGINS, SAVE_RATES)
    result = pd.DataFrame([run_scenario(stats, *args, n_campaigns) for args in grid])
    print(result.to_string(index=False))
    result.to_csv(OUT_PATH, index=False)
    print(f"saved {OUT_PATH}")


if __name__ == "__main__":
    main()
