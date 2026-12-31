"""Step 4. Credit-risk prototype: predict default using only facts known at approval."""
import json
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler
from config import PROC, REPORTS, LEAKED

LAST_TRAIN_YEAR = 2013          # train on loans issued 2007-2013, test on 2014 to Feb 2016

# Facts from the application and the credit report.
# NOT used here: installment and emi_to_income. They are calculated from int_rate, so they would
# secretly bring LendingClub's own risk view into the "without" model. loan_to_income replaces them.
# NOT used at all: addr_state, because location can stand in for race or ethnicity.
NUM = ["loan_amnt", "term", "log_income", "loan_to_income", "dti", "fico", "revol_util", "delinq_2yrs", "emp_years"]
CAT = ["home_ownership", "verification_status", "purpose"]
LC_NUM = ["int_rate", "emi_to_income", "sub_grade_no"]      # LendingClub's own opinion of the risk

df = pd.read_parquet(PROC / "loans_clean.parquet")
df["log_income"] = np.log(df["annual_inc"])
df["loan_to_income"] = df["loan_amnt"] / df["annual_inc"]
df["sub_grade_no"] = df["sub_grade"].astype(object).map({s: i for i, s in enumerate(sorted(df["sub_grade"].unique()), 1)})
for c in CAT:
    df[c] = df[c].astype(object)

used = NUM + CAT + LC_NUM
assert not set(used) & set(LEAKED), "Leaked column in the model!"

train, test = df[df.issue_year <= LAST_TRAIN_YEAR], df[df.issue_year > LAST_TRAIN_YEAR]
y_tr, y_te = train["default"].to_numpy(), test["default"].to_numpy()
is36 = test["term"].eq(36).to_numpy()


def logistic(num):
    return make_pipeline(ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler()), num),
        ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=200), CAT)]),
        LogisticRegression(max_iter=1000))


def tree(num):
    return make_pipeline(ColumnTransformer([
        ("num", "passthrough", num),
        ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan), CAT)]),
        HistGradientBoostingClassifier(max_iter=200, learning_rate=0.06, max_leaf_nodes=15,
                                       min_samples_leaf=200, l2_regularization=1.0, random_state=42))


grade_rate = train.groupby("grade", observed=True)["default"].mean()
p_test = {"Baseline: same risk for everyone": np.full(len(test), y_tr.mean()),
          "Baseline: grade only": test["grade"].astype(object).map(grade_rate).to_numpy(float)}
p_train, fitted = {}, {}
for name, build, num in [("Logistic, application data", logistic, NUM), ("Tree model, application data", tree, NUM),
                         ("Logistic, plus grade and rate", logistic, NUM + LC_NUM),
                         ("Tree model, plus grade and rate", tree, NUM + LC_NUM)]:
    m = build(num).fit(train[num + CAT], y_tr)
    fitted[name] = m
    p_train[name], p_test[name] = (m.predict_proba(d[num + CAT])[:, 1] for d in (train, test))

# A loan is "flagged" if its score is in the riskiest 20% of TRAINING scores. The test set is not used to choose it.
rows = []
for name, p in p_test.items():
    row = {"model": name, "auc": roc_auc_score(y_te, p), "auc_36m_only": roc_auc_score(y_te[is36], p[is36]),
           "brier": brier_score_loss(y_te, p), "avg_predicted": p.mean(), "actual_rate": y_te.mean()}
    if name in p_train:
        flag = p >= np.quantile(p_train[name], .80)
        row |= {"auc_train": roc_auc_score(y_tr, p_train[name]), "share_flagged": flag.mean(),
                "precision": y_te[flag].mean(), "recall": flag[y_te == 1].mean(), "accuracy": (flag == y_te).mean()}
    rows.append(row)
metrics = pd.DataFrame(rows)
metrics.round(4).to_csv(REPORTS / "model_metrics.csv", index=False)

# ---------- RISK BANDS ----------
# Chosen before looking at test results: the logistic model on application data, because it is explainable
# and independent of LendingClub's grade. Cut-offs: 40th and 80th percentile of training scores.
MAIN = "Logistic, application data"
lo, hi = np.quantile(p_train[MAIN], [.40, .80])
p = p_test[MAIN]
test = test.assign(score=p, risk_band=np.select([p < lo, p < hi], ["1. Low", "2. Medium"], "3. High"))
bands = test.groupby("risk_band").agg(loans=("id", "size"), defaults=("default", "sum"), predicted_rate=("score", "mean"),
                                      actual_rate=("default", "mean"), lent=("funded_amnt", "sum"),
                                      net_received=("net_received", "sum"), principal_lost=("principal_lost", "sum"),
                                      net_gain=("net_gain", "sum")).reset_index()
bands["share_of_loans"] = bands.loans / bands.loans.sum()
bands["share_of_defaults"] = bands.defaults / bands.defaults.sum()
bands["net_gain_pct"] = bands.net_gain / bands.lent
bands.round(4).to_csv(REPORTS / "risk_bands_test.csv", index=False)
bands_term = test.groupby(["risk_band", "term"]).agg(loans=("id", "size"), actual_rate=("default", "mean"),
                                                         lent=("funded_amnt", "sum"), net_gain=("net_gain", "sum")).reset_index()
bands_term["net_gain_pct"] = bands_term.net_gain / bands_term.lent
bands_term.round(4).to_csv(REPORTS / "risk_bands_test_by_term.csv", index=False)

calib = (test.assign(decile=pd.qcut(test.score, 10, labels=range(1, 11))).groupby("decile", observed=True)
         .agg(loans=("id", "size"), predicted=("score", "mean"), actual=("default", "mean")).reset_index())
calib.round(4).to_csv(REPORTS / "calibration.csv", index=False)

# ---------- FAIRNESS LOOK ----------
# Of the borrowers who DID repay, how many would have been marked High risk?
good = test[test["default"].eq(0)]
fair = pd.concat([good.assign(flag=good.risk_band.eq("3. High")).groupby(g, observed=True)["flag"].agg(["size", "mean"])
                  .rename_axis("group").reset_index().assign(split=g) for g in ("income_band", "home_ownership")])
fair.columns = ["group", "loans_repaid", "wrongly_flagged_high", "split"]
fair.round(4).to_csv(REPORTS / "fairness_check.csv", index=False)

lr = fitted[MAIN]
coef = pd.DataFrame({"feature": lr[0].get_feature_names_out(), "coef": lr[1].coef_[0]})
coef["odds_ratio"] = np.exp(coef.coef)          # for numbers: change in odds per 1 standard deviation
coef.sort_values("coef").round(4).to_csv(REPORTS / "logistic_coefficients.csv", index=False)
json.dump({"train_loans": len(train), "test_loans": len(test), "train_rate": round(y_tr.mean(), 4),
           "test_rate": round(y_te.mean(), 4), "low_cut": round(lo, 4), "high_cut": round(hi, 4),
           "features": NUM + CAT, "lender_view_features": LC_NUM,
           "accuracy_if_nobody_flagged": round(1 - y_te.mean(), 4)},
          open(REPORTS / "model_setup.json", "w"), indent=2)
print(metrics.round(4).T.to_string()); print(bands.round(4).T.to_string()); print(bands_term.round(4))
print(calib.round(4)); print(fair.round(3)); print(coef.sort_values("coef").round(3).to_string())
print(open(REPORTS / "model_setup.json").read())
