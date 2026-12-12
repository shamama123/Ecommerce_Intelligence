"""Tests for src/segment_value.py: segment summary and bootstrap interval."""
import numpy as np
import pandas as pd
import pytest

from src.rfm_segments import SEGMENT_ORDER
from src.segment_value import median_interval, summarise


def make_table():
    rows = []
    for i, name in enumerate(SEGMENT_ORDER):
        for j in range(20):
            revenue = 100.0 * (i + 1) + j
            rows.append({"segment": name, "revenue": revenue, "earlier_revenue": revenue / 2})
    return pd.DataFrame(rows)


def test_summary_has_one_row_per_segment_and_shares_sum_to_one():
    result = summarise(make_table())
    assert list(result["segment"]) == SEGMENT_ORDER
    assert (result["customers"] == 20).all()
    assert result["revenue_share"].sum() == pytest.approx(1.0)
    assert result["earlier_share"].sum() == pytest.approx(1.0)
    assert result.loc[0, "median_revenue"] == pytest.approx(109.5)


def test_interval_surrounds_the_median_and_is_ordered():
    values = np.arange(1, 201)
    low, high = median_interval(values, np.random.default_rng(0))
    assert low <= np.median(values) <= high
    assert low < high
