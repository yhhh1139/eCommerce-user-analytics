"""
User Churn Prediction Model
Uses Random Forest + XGBoost to predict user churn probability.
Applicable Track: Data Analysis, Data Operations
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import (
    classification_report,
    roc_auc_score,
    confusion_matrix,
)
from xgboost import XGBClassifier


def build_features(orders_df: pd.DataFrame, behavior_df: pd.DataFrame) -> pd.DataFrame:
    """Engineer features from raw order and behavior data for churn prediction."""
    orders_df = orders_df.copy()
    orders_df["order_time"] = pd.to_datetime(orders_df["order_time"])
    behavior_df = behavior_df.copy()
    behavior_df["behavior_time"] = pd.to_datetime(behavior_df["behavior_time"])

    ref_date = orders_df["order_time"].max()

    # ── Order-based features ──
    paid = orders_df[orders_df["order_status"] == "paid"]
    order_features = paid.groupby("user_id").agg(
        total_orders=("order_id", "nunique"),
        total_gmv=("order_amount", "sum"),
        avg_order_value=("order_amount", "mean"),
        last_order_date=("order_time", "max"),
        first_order_date=("order_time", "min"),
    ).reset_index()

    order_features["recency_days"] = (
        ref_date - order_features["last_order_date"]
    ).dt.days
    order_features["lifespan_days"] = (
        order_features["last_order_date"] - order_features["first_order_date"]
    ).dt.days
    order_features["purchase_frequency"] = order_features["total_orders"] / (
        order_features["lifespan_days"] + 1
    )

    # ── Behavior-based features ──
    behav_agg = (
        behavior_df.groupby("user_id")
        .agg(
            total_sessions=("session_id", "nunique"),
            total_behaviors=("behavior_type", "count"),
            distinct_categories=("category_id", "nunique"),
        )
        .reset_index()
    )

    # Behavior type pivot
    behav_pivot = (
        behavior_df.groupby(["user_id", "behavior_type"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )
    behav_pivot.columns = ["user_id"] + [
        f"{c}_count" for c in behav_pivot.columns[1:]
    ]

    # ── Merge all features ──
    features = order_features.merge(behav_agg, on="user_id", how="left").merge(
        behav_pivot, on="user_id", how="left"
    )
    features = features.fillna(0)

    # ── Label: churned if no order in last 30 days ──
    features["churned"] = (features["recency_days"] > 30).astype(int)

    return features


def train_and_evaluate(features: pd.DataFrame):
    """Train churn prediction models and return evaluation results."""
    feature_cols = [
        c
        for c in features.columns
        if c not in ("user_id", "churned", "last_order_date", "first_order_date")
    ]

    X = features[feature_cols]
    y = features["churned"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=42, stratify=y
    )

    results = {}

    # ── Random Forest ──
    rf = RandomForestClassifier(n_estimators=200, max_depth=12, random_state=42)
    rf.fit(X_train, y_train)
    rf_pred = rf.predict_proba(X_test)[:, 1]
    rf_auc = roc_auc_score(y_test, rf_pred)
    results["RandomForest"] = {
        "model": rf,
        "auc": rf_auc,
        "feature_importance": dict(
            zip(feature_cols, rf.feature_importances_)
        ),
    }

    # ── XGBoost ──
    xgb = XGBClassifier(
        n_estimators=200, max_depth=8, learning_rate=0.05, random_state=42
    )
    xgb.fit(X_train, y_train)
    xgb_pred = xgb.predict_proba(X_test)[:, 1]
    xgb_auc = roc_auc_score(y_test, xgb_pred)
    results["XGBoost"] = {
        "model": xgb,
        "auc": xgb_auc,
        "feature_importance": dict(
            zip(feature_cols, xgb.feature_importances_)
        ),
    }

    # ── Cross-validation ──
    cv_scores = cross_val_score(rf, X, y, cv=5, scoring="roc_auc")
    results["RF_CV_Mean_AUC"] = cv_scores.mean()
    results["RF_CV_Std"] = cv_scores.std()

    return results, X_test, y_test


def predict_churn_risk(model, features: pd.DataFrame) -> pd.DataFrame:
    """Assign churn risk score and tier to each user."""
    feature_cols = [
        c
        for c in features.columns
        if c not in ("user_id", "churned", "last_order_date", "first_order_date")
    ]
    probs = model.predict_proba(features[feature_cols])[:, 1]
    features = features.copy()
    features["churn_probability"] = probs
    features["risk_tier"] = pd.cut(
        probs, bins=[0, 0.3, 0.6, 1.0], labels=["Low", "Medium", "High"]
    )
    return features[["user_id", "churn_probability", "risk_tier", "recency_days"]]


if __name__ == "__main__":
    # Load data
    orders_df = pd.read_csv("data/order_info.csv")
    behavior_df = pd.read_csv("data/user_behavior_log.csv")

    print("Building features...")
    features = build_features(orders_df, behavior_df)
    print(f"  Feature matrix: {features.shape}")
    print(f"  Churn rate: {features['churned'].mean():.1%}")

    print("\nTraining models...")
    results, X_test, y_test = train_and_evaluate(features)

    for name, res in results.items():
        if isinstance(res, dict) and "auc" in res:
            print(f"  {name} AUC: {res['auc']:.4f}")
        elif isinstance(res, (int, float)):
            pass  # CV scores printed below

    print(f"  RF 5-Fold CV AUC: {results['RF_CV_Mean_AUC']:.4f} "
          f"(+/- {results['RF_CV_Std']:.4f})")

    # ── Top features ──
    print("\nTop 10 Important Features (Random Forest):")
    rf_imp = sorted(
        results["RandomForest"]["feature_importance"].items(),
        key=lambda x: x[1],
        reverse=True,
    )
    for feat, imp in rf_imp[:10]:
        print(f"  {feat}: {imp:.4f}")

    # ── Predict churn risk for all users ──
    print("\nPredicting churn risk...")
    risk_df = predict_churn_risk(results["RandomForest"]["model"], features)
    risk_df.to_csv("data/user_churn_risk.csv", index=False)
    print(f"  Saved {len(risk_df)} user risk scores to data/user_churn_risk.csv")
    print(f"  Risk distribution:\n{risk_df['risk_tier'].value_counts()}")
