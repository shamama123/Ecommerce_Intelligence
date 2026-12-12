"""Historical Customer Lifetime Value: lifetime revenue per customer, concentration and stability.

What: builds customer_value (revenue, orders and span per customer up to the data cutoff).
Why: historical value is a fact about the past; it shows who holds the revenue so far and if that persists.
Objective: Objective 5 (historical CLV, value distribution, high-value customers).
"""
import sqlite3

import pandas as pd

from src.build_gap_features import DB_PATH
from src.build_value_labels import LAST_DATA_DAY

TIERS = [(0.10, "top 10%"), (0.50, "next 40%"), (1.00, "bottom 50%")]


def load_orders(conn):
    orders = pd.read_sql_query("SELECT customer_id, order_date, order_value FROM orders", conn)
    orders["order_value"] = orders["order_value"].fillna(0.0)
    orders = orders[orders["order_date"] <= LAST_DATA_DAY].copy()
    orders["year"] = orders["order_date"].str[:4].astype(int)
    return orders


def customer_value(orders):
    """Lifetime revenue, orders and active span per customer, plus a value tier."""
    table = orders.groupby("customer_id").agg(
        revenue=("order_value", "sum"),
        orders=("order_value", "size"),
        first_order=("order_date", "min"),
        last_order=("order_date", "max"),
    )
    rank = table["revenue"].rank(pct=True, ascending=False)
    table["tier"] = pd.cut(rank, [0] + [edge for edge, _ in TIERS], labels=[name for _, name in TIERS])
    table["aov"] = table["revenue"] / table["orders"]
    return table


def concentration(table, shares=(0.01, 0.10, 0.20)):
    """Share of lifetime revenue held by the top x% of customers, plus the Gini coefficient."""
    ordered = table["revenue"].sort_values(ascending=False).reset_index(drop=True)
    total, n = ordered.sum(), len(ordered)
    result = {f"top {s:.0%}": ordered.iloc[: round(s * n)].sum() / total for s in shares}
    ascending = ordered.iloc[::-1].reset_index(drop=True)
    ranks = pd.Series(range(1, n + 1))
    result["gini"] = 2 * (ranks * ascending).sum() / (n * total) - (n + 1) / n
    return result


def yearly_revenue(orders):
    """Revenue per customer and calendar year (0 where a customer did not order that year)."""
    return orders.pivot_table(
        index="customer_id", columns="year", values="order_value", aggfunc="sum", fill_value=0.0
    )


def year_to_year(yearly, first, second, share=0.10):
    """How much the top group and the ranking of year `first` carry over into `second`."""
    both = yearly[[first, second]]
    k = round(share * len(both))
    top_first = set(both[first].nlargest(k).index)
    top_second = set(both[second].nlargest(k).index)
    return {
        "years": f"{first}->{second}",
        "top_group_kept": len(top_first & top_second) / k,
        "rank_correlation": both[first].corr(both[second], method="spearman"),
    }


def main():
    conn = sqlite3.connect(DB_PATH)
    orders = load_orders(conn)
    table = customer_value(orders)
    table.assign(tier=table["tier"].astype(str)).to_sql("customer_value", conn, if_exists="replace")
    conn.close()
    tiers = table.groupby("tier", observed=True).agg(
        customers=("revenue", "size"),
        revenue=("revenue", "sum"),
        median_revenue=("revenue", "median"),
        mean_orders=("orders", "mean"),
    )
    tiers["revenue_share"] = tiers["revenue"] / tiers["revenue"].sum()
    shares = pd.Series(concentration(table))
    yearly = yearly_revenue(orders)
    years = sorted(yearly.columns)
    pairs = [year_to_year(yearly, a, b) for a, b in zip(years[:-1], years[1:])]
    pairs = pd.DataFrame(pairs)
    tiers.to_csv("reports/tables/value_tiers.csv")
    shares.to_csv("reports/tables/value_concentration.csv", header=["value"])
    pairs.to_csv("reports/tables/value_stability.csv", index=False)
    print(f"customers {len(table)}: mean {table['revenue'].mean():,.0f}, median {table['revenue'].median():,.0f}")
    print(tiers.round(3).to_string())
    print(shares.round(3).to_string())
    print(pairs.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
