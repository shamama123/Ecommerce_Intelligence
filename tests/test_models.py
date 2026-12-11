import numpy as np
import pandas as pd

from src.modeling_data import FEATURES
from src.models import make_boosting, make_logistic


def test_logistic_fits_a_feature_subset():
    rng = np.random.default_rng(0)
    cols = [f for f in FEATURES if f not in ("tenure_days", "n_orders")]
    X = pd.DataFrame(rng.uniform(0, 10, (200, len(cols))), columns=cols)
    y = (X["recency_days"] + rng.normal(0, 1, 200) > 5).astype(int)
    model = make_logistic(cols).fit(X, y)
    assert model.predict_proba(X).shape == (200, 2)


def test_boosting_overrides_change_one_setting():
    model = make_boosting(max_depth=3)
    assert model.max_depth == 3 and model.min_samples_leaf == 200
