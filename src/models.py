"""Model builders that accept any feature subset (D-020, D-021).

What: logistic regression with log1p on the skewed features and scaling, so experiments can
drop or add features without rewriting the pipeline.
Why: the tenure experiment and later tuning refit the same model on different columns.
Objective: Objective 6 (model comparison).
"""
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from src.train_baselines import LOG_FEATURES, SEED


def make_logistic(features):
    """Logistic regression on the given columns; no class weights, to keep probabilities honest."""
    log_columns = [c for c in features if c in LOG_FEATURES]
    prep = ColumnTransformer(
        [("log", FunctionTransformer(np.log1p, feature_names_out="one-to-one"), log_columns)], remainder="passthrough"
    )
    steps = [("prep", prep), ("scale", StandardScaler()), ("model", LogisticRegression(max_iter=1000))]
    return Pipeline(steps)


BOOSTING_DEFAULTS = {
    "learning_rate": 0.05,
    "max_iter": 200,
    "max_depth": 4,
    "min_samples_leaf": 200,
    "l2_regularization": 1.0,
    "early_stopping": False,
    "random_state": SEED,
}


def make_boosting(**overrides):
    """Gradient boosting with the D-020 settings; overrides change single hyperparameters."""
    return HistGradientBoostingClassifier(**{**BOOSTING_DEFAULTS, **overrides})
