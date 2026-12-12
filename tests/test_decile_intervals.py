"""Tests for src/decile_intervals.py: customer matrices and the cluster bootstrap."""
import numpy as np
import pandas as pd

from src.decile_intervals import cluster_bootstrap, customer_matrices


def test_customer_matrices_count_rows_and_churned_per_customer_and_decile():
    active = pd.DataFrame({
        "customer_id": ["c1", "c1", "c1", "c2"],
        "decile": [1, 1, 2, 2],
        "churned": [1, 0, 1, 0],
    })
    rows, churned = customer_matrices(active)
    assert rows.tolist() == [[2, 1], [0, 1]]
    assert churned.tolist() == [[1, 1], [0, 0]]


def test_bootstrap_has_no_spread_when_every_customer_is_identical():
    rows = np.ones((50, 2))
    churned = np.array([[1.0, 0.0]] * 50)
    low, high = cluster_bootstrap(rows, churned, n_boot=20)
    assert low.tolist() == [1.0, 0.0]
    assert high.tolist() == [1.0, 0.0]


def test_bootstrap_interval_surrounds_the_observed_rate():
    rows = np.ones((100, 1))
    churned = np.array([[1.0]] * 50 + [[0.0]] * 50)
    low, high = cluster_bootstrap(rows, churned, n_boot=200)
    assert low[0] < 0.5 < high[0]
