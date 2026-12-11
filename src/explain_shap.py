"""SHAP importance for the final churn models, with a cross-check between them.

What: exact SHAP values for the logistic model and the boosting model on the same
active test customers, compared by global importance, direction and agreement.
Why: a model whose drivers cannot be explained cannot be defended to a business reader.
Objective: Objective 6 (explainability) and Objective 8 (churn-risk indicators).
"""
import pandas as pd
import shap
from scipy.stats import spearmanr

from src.modeling_data import TARGET, add_features, load_snapshots, split_by_time
from src.models import make_boosting, make_logistic
from src.score_test import FINAL_FEATURES
from src.train_baselines import ACTIVE_DAYS, SEED

N_EXPLAIN = 3000
N_BACKGROUND = 2000
OUT_PATH = "reports/tables/shap_importance.csv"


def fit_models(train):
    X, y = train[FINAL_FEATURES], train[TARGET]
    return make_logistic(FINAL_FEATURES).fit(X, y), make_boosting().fit(X, y)


def linear_shap(pipe, background, sample):
    """SHAP values of the logistic model in log-odds, one column per original feature."""
    prep = pipe[:-1]
    masker = shap.maskers.Independent(prep.transform(background), max_samples=N_BACKGROUND)
    explainer = shap.LinearExplainer(pipe[-1], masker)
    values = explainer.shap_values(prep.transform(sample))
    names = [n.split("__", 1)[1] for n in prep.get_feature_names_out()]
    return pd.DataFrame(values, columns=names, index=sample.index)[FINAL_FEATURES]


def tree_shap(model, sample):
    values = shap.TreeExplainer(model).shap_values(sample)
    return pd.DataFrame(values, columns=FINAL_FEATURES, index=sample.index)


def compare(lin, tree, sample):
    table = pd.DataFrame({
        "logistic": lin.abs().mean(),
        "boosting": tree.abs().mean(),
        "shap_corr": [lin[c].corr(tree[c]) for c in FINAL_FEATURES],
        "direction": [sample[c].corr(lin[c], method="spearman") for c in FINAL_FEATURES],
    })
    table["rank_logistic"] = table["logistic"].rank(ascending=False)
    table["rank_boosting"] = table["boosting"].rank(ascending=False)
    return table.sort_values("logistic", ascending=False)


def explain():
    train, test = split_by_time(add_features(load_snapshots()))
    logistic, boosting = fit_models(train)
    active = test[test["recency_days"] < ACTIVE_DAYS]
    sample = active.sample(N_EXPLAIN, random_state=SEED)[FINAL_FEATURES]
    background = train.sample(N_BACKGROUND, random_state=SEED)[FINAL_FEATURES]
    lin = linear_shap(logistic, background, sample)
    tree = tree_shap(boosting, sample)
    return lin, tree, sample


def main():
    lin, tree, sample = explain()
    table = compare(lin, tree, sample)
    print(table.round(3).to_string())
    rho = spearmanr(table["logistic"], table["boosting"]).statistic
    top = {col: set(table[col].nlargest(3).index) for col in ("logistic", "boosting")}
    print(f"rank correlation {rho:.2f}; top-3 overlap {len(top['logistic'] & top['boosting'])} of 3")
    table.to_csv(OUT_PATH)
    print(f"saved {OUT_PATH}")


if __name__ == "__main__":
    main()
