"""Plot customer-level distributions and revenue concentration."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.explore_customer_kpis import load_customers

FIGURE_PATH = Path("reports/figures/customer_distributions.png")


def lorenz_points(values: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    """Cumulative share of customers (x) against cumulative share of revenue (y), poorest first."""
    ordered = np.sort(values.to_numpy())
    share_of_total = np.cumsum(ordered) / ordered.sum()
    share_of_customers = np.arange(1, len(ordered) + 1) / len(ordered)
    return np.insert(share_of_customers, 0, 0.0), np.insert(share_of_total, 0, 0.0)


def gini(values: pd.Series) -> float:
    """1 minus twice the area under the Lorenz curve (trapezoid rule)."""
    x, y = lorenz_points(values)
    area = np.sum((x[1:] - x[:-1]) * (y[1:] + y[:-1]) / 2)
    return float(1 - 2 * area)


def plot(customers: pd.DataFrame, path: Path = FIGURE_PATH) -> float:
    path.parent.mkdir(parents=True, exist_ok=True)
    coefficient = gini(customers["revenue"])
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))

    axes[0].hist(customers["orders"], bins=50, color="#4c78a8")
    axes[0].axvline(customers["orders"].median(), color="black", linestyle="--", label="median")
    axes[0].axvline(customers["orders"].mean(), color="red", linestyle=":", label="mean")
    axes[0].set(title="Orders per customer", xlabel="orders", ylabel="customers")
    axes[0].legend()

    bins = np.logspace(np.log10(customers["revenue"].min()), np.log10(customers["revenue"].max()), 50)
    axes[1].hist(customers["revenue"], bins=bins, color="#4c78a8")
    axes[1].set_xscale("log")
    axes[1].axvline(customers["revenue"].median(), color="black", linestyle="--", label="median")
    axes[1].axvline(customers["revenue"].mean(), color="red", linestyle=":", label="mean")
    axes[1].set(title="Revenue per customer (log scale)", xlabel="revenue", ylabel="customers")
    axes[1].legend()

    x, y = lorenz_points(customers["revenue"])
    axes[2].plot(x, y, color="#4c78a8", label=f"Lorenz curve (Gini {coefficient:.2f})")
    axes[2].plot([0, 1], [0, 1], color="grey", linestyle="--", label="perfect equality")
    axes[2].set(title="Revenue concentration", xlabel="share of customers", ylabel="share of revenue")
    axes[2].legend()

    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return coefficient


def main() -> None:
    coefficient = plot(load_customers())
    print(f"Gini coefficient of customer revenue: {coefficient:.3f}")
    print(f"figure saved to {FIGURE_PATH}")


if __name__ == "__main__":
    main()