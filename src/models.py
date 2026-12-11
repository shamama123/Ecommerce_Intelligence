"""Model builders that accept any feature subset (D-020, D-021).

What: logistic regression with log1p on the skewed features and scaling, so experiments can
drop or add features without rewriting the pipeline.
Why: the tenure experiment and later tuning refit the same model on different columns.
Objective: Objective 6 (model comparison).
"""
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from src.train_baselines import LOG_FEATURES


def make_logistic(features):
    """Logistic regression on the given columns; no class weights, to keep probabilities honest."""
    log_columns = [c for c in features if c in LOG_FEATURES]
    prep = ColumnTransformer(
        [("log", FunctionTransformer(np.log1p), log_columns)], remainder="passthrough"
    )
    steps = [("prep", prep), ("scale", StandardScaler()), ("model", LogisticRegression(max_iter=1000))]
    return Pipeline(steps)
