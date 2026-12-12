"""Tests for src/ab_design.py: sample size behaves sensibly and the two directions agree."""
import pandas as pd
import pytest

from src.ab_design import detect_table, min_detectable_reduction, per_arm, size_table


def test_sample_size_falls_as_the_effect_grows_and_rises_as_churn_gets_rarer():
    assert per_arm(0.3, 0.3) < per_arm(0.3, 0.1)
    assert per_arm(0.1, 0.2) > per_arm(0.3, 0.2)


def test_detectable_reduction_inverts_the_sample_size():
    n = per_arm(0.35, 0.2)
    assert min_detectable_reduction(0.35, n) == pytest.approx(0.2, abs=1e-3)


def test_tables_cover_every_decile_and_scenario():
    rates = pd.Series({8: 0.08, 9: 0.17, 10: 0.35})
    assert len(size_table(rates)) == 9
    assert len(detect_table(rates)) == 9
    assert (size_table(rates)["per_arm"] > 0).all()
