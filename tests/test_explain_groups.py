import pandas as pd

from src.explain_groups import GROUPS, group_shap
from src.score_test import FINAL_FEATURES


def test_groups_cover_every_feature_once():
    names = [c for cols in GROUPS.values() for c in cols]
    assert sorted(names) == sorted(FINAL_FEATURES)


def test_group_shap_sums_the_columns_of_each_group():
    values = pd.DataFrame(1.0, index=[0, 1], columns=FINAL_FEATURES)
    result = group_shap(values)
    assert result["silence"].tolist() == [2.0, 2.0]
    assert result["basket value"].tolist() == [1.0, 1.0]
