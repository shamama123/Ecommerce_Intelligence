import pandas as pd
import pytest

from src.modeling_data import HORIZON_DAYS, TEST_FIRST_REF
from src.time_cv import rolling_folds


def make_frame():
    refs = pd.date_range("2019-01-01", "2022-08-01", freq="MS")
    return pd.DataFrame({"ref_date": refs, "x": range(len(refs))})


def test_validation_starts_after_training_labels_end():
    for train, valid in rolling_folds(make_frame()):
        gap = valid["ref_date"].min() - train["ref_date"].max()
        assert gap >= pd.Timedelta(days=HORIZON_DAYS)


def test_validation_labels_end_before_the_test_period():
    for _, valid in rolling_folds(make_frame()):
        assert valid["ref_date"].max() + pd.Timedelta(days=HORIZON_DAYS) < pd.Timestamp(TEST_FIRST_REF)


def test_overlapping_fold_is_refused():
    with pytest.raises(ValueError):
        list(rolling_folds(make_frame(), [("2020-03-01", "2020-04-01", "2020-09-01")]))
