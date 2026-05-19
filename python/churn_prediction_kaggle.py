"""
User Churn Prediction — Adapted for Kaggle Marketing & E-Commerce Dataset
Data source: desktop CSV files (customers.csv, events.csv, transactions.csv, products.csv, campaigns.csv)
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import roc_auc_score, classification_report

# ── Paths ──
BASE = r"C:\Users\11391\Desktop"
EVENTS = f"{BASE}/events.csv"
CUSTOMERS = f"{BASE}/customers.csv"
TRANSACTIONS = f"{BASE}/transactions.csv"
PRODUCTS = f"{BASE}/products.csv"
CAMPAIGNS = f"{BASE}/campaigns.csv"


def load_and_merge():
    """Load Kaggle CSVs and merge into a unified feature table."""
    print("Loading data...")
    events = pd.read_csv(EVENTS, parse_dates=["timestamp"])
    customers = pd.read_csv(CUSTOMERS, parse_dates=["signup_date"])
    transactions = pd.read_csv(TRANSACTIONS, parse_dates=["timestamp"])
    products = pd.read_csv(PRODUCTS, parse_dates=["launch_date"])
    campaigns = pd.read_csv(CAMPAIGNS, parse_dates=["start_date", "end_date"])

    print(f"  Events: {events.shape[0]:,} rows")
    print(f"  Customers: {customers.shape[0]:,} rows")
    print(f"  Transactions: {transactions.shape[0]:,} rows")

    # Merge product category into events
    events = events.merge(
        products[["product_id", "category", "brand", "base_price", "is_premium"]],
        on="product_id", how="left"
    )

    return events, customers, transactions, products, campaigns


def build_features(events, customers, transactions):
    """Engineer churn prediction features from Kaggle data."""
    ref_date = events["timestamp"].max()

    # ── Customer demographic features ──
    cust = customers.copy()
    cust["account_age_days"] = (ref_date - cust["signup_date"]).dt.days
    cust["loyalty_score"] = cust["loyalty_tier"].map({
        "Bronze": 1, "Silver": 2, "Gold": 3, "Platinum": 4
    })
    cust = pd.get_dummies(cust, columns=["gender", "acquisition_channel"], drop_first=True)

    # ── Transaction features ──
    tx = transactions.copy()
    tx["is_refunded"] = tx["refund_flag"]
    tx["net_revenue"] = tx["gross_revenue"] * (1 - tx["discount_applied"])

    paid = tx[tx["refund_flag"] == 0]
    tx_features = paid.groupby("customer_id").agg(
        total_orders=("transaction_id", "nunique"),
        total_gmv=("gross_revenue", "sum"),
        total_net_revenue=("net_revenue", "sum"),
        avg_discount=("discount_applied", "mean"),
        avg_order_value=("gross_revenue", "mean"),
        last_order_date=("timestamp", "max"),
        first_order_date=("timestamp", "min"),
    ).reset_index()

    tx_features["recency_days"] = (ref_date - tx_features["last_order_date"]).dt.days
    tx_features["lifespan_days"] = (
        tx_features["last_order_date"] - tx_features["first_order_date"]
    ).dt.days
    tx_features["purchase_frequency"] = tx_features["total_orders"] / (
        tx_features["lifespan_days"] + 1
    )

    # ── Event/behavior features ──
    evt = events.copy()
    behav_agg = evt.groupby("customer_id").agg(
        total_sessions=("session_id", "nunique"),
        total_events=("event_type", "count"),
        distinct_categories=("category", "nunique"),
        distinct_products=("product_id", "nunique"),
        avg_session_duration=("session_duration_sec", "mean"),
        device_mobile_ratio=("device_type", lambda x: (x == "mobile").mean()),
    ).reset_index()

    # Event type pivot (view / click / add_to_cart / purchase / bounce)
    behav_pivot = (
        evt.groupby(["customer_id", "event_type"]).size().unstack(fill_value=0).reset_index()
    )
    behav_pivot.columns = ["customer_id"] + [f"{c}_count" for c in behav_pivot.columns[1:]]

    # ── Campaign exposure features ──
    campaign_exposure = evt.groupby("customer_id").agg(
        distinct_campaigns=("campaign_id", "nunique"),
        control_ratio=("experiment_group", lambda x: (x == "Control").mean()),
        variant_a_ratio=("experiment_group", lambda x: (x == "Variant_A").mean()),
        variant_b_ratio=("experiment_group", lambda x: (x == "Variant_B").mean()),
    ).reset_index()

    # ── Merge all features ──
    features = (
        tx_features
        .merge(behav_agg, on="customer_id", how="left")
        .merge(behav_pivot, on="customer_id", how="left")
        .merge(campaign_exposure, on="customer_id", how="left")
        .merge(cust, on="customer_id", how="left")
    )
    features = features.fillna(0)

    # ── Label: churned if no order in last 60 days ──
    features["churned"] = (features["recency_days"] > 60).astype(int)

    return features


def train_and_evaluate(features):
    """Train Random Forest + XGBoost, evaluate with AUC."""
    exclude = ["customer_id", "churned", "last_order_date", "first_order_date",
               "signup_date", "loyalty_tier", "country"]
    feature_cols = [c for c in features.columns if c not in exclude]

    X = features[feature_cols].select_dtypes(include=[np.number])
    y = features["churned"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=42, stratify=y
    )

    # Random Forest
    rf = RandomForestClassifier(n_estimators=200, max_depth=12, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)
    rf_pred = rf.predict_proba(X_test)[:, 1]
    rf_auc = roc_auc_score(y_test, rf_pred)

    # XGBoost
    from xgboost import XGBClassifier
    xgb = XGBClassifier(n_estimators=200, max_depth=8, learning_rate=0.05, random_state=42)
    xgb.fit(X_train, y_train)
    xgb_pred = xgb.predict_proba(X_test)[:, 1]
    xgb_auc = roc_auc_score(y_test, xgb_pred)

    # Cross-validation
    cv_scores = cross_val_score(rf, X, y, cv=5, scoring="roc_auc")

    return {
        "RF_AUC": rf_auc,
        "XGB_AUC": xgb_auc,
        "RF_CV_Mean": cv_scores.mean(),
        "RF_CV_Std": cv_scores.std(),
        "rf_model": rf,
        "feature_cols": feature_cols,
        "X_test": X_test,
        "y_test": y_test,
    }, features


def predict_churn_risk(model, features, feature_cols):
    """Assign churn risk score and tier."""
    X = features[feature_cols].select_dtypes(include=[np.number])
    probs = model.predict_proba(X)[:, 1]
    out = features[["customer_id", "recency_days"]].copy()
    out["churn_probability"] = probs
    out["risk_tier"] = pd.cut(probs, bins=[0, 0.3, 0.6, 1.0], labels=["Low", "Medium", "High"])
    return out


if __name__ == "__main__":
    events, customers, transactions, products, campaigns = load_and_merge()

    print("\nBuilding features...")
    features = build_features(events, customers, transactions)
    print(f"  Feature matrix: {features.shape}")
    print(f"  Churn rate: {features['churned'].mean():.1%}")

    print("\nTraining models...")
    results, features = train_and_evaluate(features)

    print(f"\n  Random Forest AUC: {results['RF_AUC']:.4f}")
    print(f"  XGBoost AUC:       {results['XGB_AUC']:.4f}")
    print(f"  RF 5-Fold CV:      {results['RF_CV_Mean']:.4f} (+/- {results['RF_CV_Std']:.4f})")

    # Top features
    print("\nTop 10 Features (RF):")
    importances = sorted(
        zip(results["feature_cols"], results["rf_model"].feature_importances_),
        key=lambda x: x[1], reverse=True
    )
    for feat, imp in importances[:10]:
        print(f"  {feat}: {imp:.4f}")

    # Predict
    print("\nPredicting churn risk...")
    risk_df = predict_churn_risk(results["rf_model"], features, results["feature_cols"])
    risk_df.to_csv("data/user_churn_risk_kaggle.csv", index=False)
    print(f"  Saved {len(risk_df)} records")
    print(risk_df["risk_tier"].value_counts())
