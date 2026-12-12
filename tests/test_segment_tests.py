"""Tests for src/segment_tests.py: effect size and pairwise table."""
import pandas as pd
import pytest

from src import segment_tests as st


def test_cliffs_delta_is_one_when_the_first_group_always_wins():
    delta, p_value = st.compare([10, 11, 12, 13], [1, 2, 3, 4])
    assert delta == pytest.approx(1.0)
    assert p_value < 0.05


def test_cliffs_delta_is_zero_for_identical_groups_and_flips_sign():
    delta, _ = st.compare([1, 2, 3, 4], [1, 2, 3, 4])
    assert delta == pytest.approx(0.0)
    reverse, _ = st.compare([1, 2, 3, 4], [10, 11, 12, 13])
    assert reverse == pytest.approx(-1.0)


def test_pairwise_covers_all_pairs_and_holm_never_lowers_p_values():
    rows = [{"segment": name, "revenue": 100.0 * i + j} for i, name in enumerate(st.SEGMENT_ORDER) for j in range(5)]
    result = st.pairwise_tests(pd.DataFrame(rows), "revenue")
    assert len(result) == 15
    assert (result["p_holm"] >= result["p_value"] - 1e-12).all()
    assert (result["cliffs_delta"] < 0).all()
