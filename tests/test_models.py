import numpy as np
import pandas as pd

from src.modeling_data import FEATURES
from src.models import make_logistic


def test_logistic_fits_a_feature_subset():
    rng = np.random.default_rng(0)
    cols = [f for f in FEATURES if f not in ("tenure_days", "n_orders")]
    X = pd.DataFrame(rng.uniform(0, 10, (200, len(cols))), columns=cols)
    y = (X["recency_days"] + rng.normal(0, 1, 200) > 5).astype(int)
    model = make_logistic(cols).fit(X, y)
    assert model.predict_proba(X).shape == (200, 2)
