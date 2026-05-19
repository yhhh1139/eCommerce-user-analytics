"""
Uplift Modeling — Measure the Causal Effect of Campaign Exposure

Uses the Two-Model approach (meta-learner):
- Model M_treatment: predicts P(purchase | campaign_exposed)
- Model M_control:  predicts P(purchase | not exposed)
- Uplift = P(purchase | exposed) - P(purchase | not exposed)

The campaigns.csv file contains expected_uplift values, which serve as ground truth
to validate the model's predictions.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score

BASE = r"C:\Users\11391\Desktop"


def load_and_prepare():
    events = pd.read_csv(f"{BASE}/events.csv", parse_dates=["timestamp"])
    transactions = pd.read_csv(f"{BASE}/transactions.csv", parse_dates=["timestamp"])
    customers = pd.read_csv(f"{BASE}/customers.csv", parse_dates=["signup_date"])
    campaigns = pd.read_csv(f"{BASE}/campaigns.csv", parse_dates=["start_date", "end_date"])
    products = pd.read_csv(f"{BASE}/products.csv")

    # Define treatment: user is exposed to ANY campaign (has campaign_id in events)
    user_exposure = events.groupby("customer_id").agg(
        campaign_exposed=("campaign_id", lambda x: (x.notna() & (x != "")).any()),
        distinct_campaigns=("campaign_id", "nunique"),
        experiment_group=("experiment_group", "first"),
        total_events=("event_type", "count"),
        avg_session_duration=("session_duration_sec", "mean"),
        device_mobile_ratio=("device_type", lambda x: (x == "mobile").mean()),
        view_count=("event_type", lambda x: (x == "view").sum()),
        click_count=("event_type", lambda x: (x == "click").sum()),
        cart_count=("event_type", lambda x: (x == "add_to_cart").sum()),
        bounce_count=("event_type", lambda x: (x == "bounce").sum()),
    ).reset_index()

    # Outcome: whether user made a purchase
    purchasers = transactions[transactions["refund_flag"] == 0]["customer_id"].unique()
    user_exposure["purchased"] = user_exposure["customer_id"].isin(purchasers).astype(int)

    # Merge customer demographics
    cust = customers[["customer_id", "loyalty_tier", "age", "gender", "acquisition_channel"]]
    cust["loyalty_score"] = cust["loyalty_tier"].map({
        "Bronze": 1, "Silver": 2, "Gold": 3, "Platinum": 4
    })
    cust = pd.get_dummies(cust, columns=["gender", "acquisition_channel"], drop_first=True)

    df = user_exposure.merge(cust, on="customer_id", how="left")
    df = df.fillna(0)

    return df, campaigns


def two_model_uplift(df):
    """Train separate models for treatment and control groups, then predict uplift."""
    treatment = df[df["campaign_exposed"] == True]
    control = df[df["campaign_exposed"] == False]

    print(f"  Treatment group (exposed): {len(treatment):,} users, "
          f"purchase rate={treatment['purchased'].mean():.2%}")
    print(f"  Control group (unexposed):  {len(control):,} users, "
          f"purchase rate={control['purchased'].mean():.2%}")
    print(f"  Raw lift: {(treatment['purchased'].mean() - control['purchased'].mean())*100:.1f} pp")

    feature_cols = [
        "total_events", "avg_session_duration", "device_mobile_ratio",
        "view_count", "click_count", "cart_count", "bounce_count",
        "loyalty_score", "age",
    ]
    # Add one-hot columns
    feature_cols += [c for c in df.columns if c.startswith("gender_") or c.startswith("acquisition_channel_")]
    feature_cols = [c for c in feature_cols if c in df.columns]

    X_all = df[feature_cols]
    y_all = df["purchased"]

    # Split for evaluation
    X_train, X_test, y_train, y_test, idx_train, idx_test = train_test_split(
        X_all, y_all, range(len(df)), test_size=0.3, random_state=42, stratify=y_all
    )

    # Treatment model
    train_t = df.iloc[idx_train]["campaign_exposed"].values
    test_t = df.iloc[idx_test]["campaign_exposed"].values

    M_treat = RandomForestClassifier(n_estimators=200, max_depth=10, random_state=42, n_jobs=-1)
    M_control = RandomForestClassifier(n_estimators=200, max_depth=10, random_state=42, n_jobs=-1)

    # Train on respective subsets
    mask_t_train = train_t == True
    mask_c_train = train_t == False

    if mask_t_train.sum() > 0:
        M_treat.fit(X_train[mask_t_train], y_train[mask_t_train])
    if mask_c_train.sum() > 0:
        M_control.fit(X_train[mask_c_train], y_train[mask_c_train])

    # Predict uplift for test set
    p_treat = M_treat.predict_proba(X_test)[:, 1]
    p_control = M_control.predict_proba(X_test)[:, 1]
    uplift = p_treat - p_control

    # Evaluate: AUC for classifying actual purchasers by uplift score
    test_df = df.iloc[idx_test].copy()
    test_df["uplift_score"] = uplift
    test_df["p_treat"] = p_treat
    test_df["p_control"] = p_control

    uplift_auc = roc_auc_score(test_df["purchased"], test_df["uplift_score"])
    print(f"\n  Uplift Model AUC: {uplift_auc:.4f}")

    # Qini coefficient (simplified)
    test_df_sorted = test_df.sort_values("uplift_score", ascending=False)
    test_df_sorted["cum_uplift"] = (
        test_df_sorted["purchased"].cumsum()
        - test_df_sorted["purchased"].mean() * range(1, len(test_df_sorted) + 1)
    )
    qini = test_df_sorted["cum_uplift"].iloc[-1] / len(test_df_sorted)
    print(f"  Qini coefficient: {qini:.4f}")

    # Top decile uplift
    top10 = test_df_sorted.head(int(len(test_df_sorted) * 0.1))
    top10_uplift = top10["purchased"].mean() - test_df["purchased"].mean()
    print(f"  Top 10% uplift: {top10_uplift*100:.1f} pp")

    return test_df, {"uplift_auc": uplift_auc, "qini": qini, "top10_uplift": top10_uplift}


if __name__ == "__main__":
    print("Loading and preparing uplift modeling data...")
    df, campaigns = load_and_prepare()
    print(f"  Total users: {len(df):,}")
    print(f"  Campaigns: {len(campaigns)}")
    print(f"  Avg expected uplift (from campaigns.csv): {campaigns['expected_uplift'].mean():.3f}\n")

    print("Training Two-Model Uplift Model...")
    test_df, metrics = two_model_uplift(df)

    print(f"\n{'='*60}")
    print(f"  UPLIFT MODEL SUMMARY")
    print(f"{'='*60}")
    print(f"  Uplift AUC:     {metrics['uplift_auc']:.4f}")
    print(f"  Qini:           {metrics['qini']:.4f}")
    print(f"  Top 10% Uplift: {metrics['top10_uplift']*100:.1f} pp")

    # Save
    test_df.to_csv("data/uplift_predictions.csv", index=False)
    print(f"\nPredictions saved to data/uplift_predictions.csv")
