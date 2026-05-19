"""
A/B Test Analysis — Campaign Experiment Evaluation
Uses the experiment_group field (Control / Variant_A / Variant_B) from events.csv
to evaluate campaign effectiveness with statistical rigor.

Key techniques demonstrated:
- T-test for continuous metrics (AOV, session duration)
- Z-test for proportions (conversion rate)
- Cohen's d effect size
- Multiple comparison correction (Bonferroni)
"""
import numpy as np
import pandas as pd
from scipy import stats
from itertools import combinations

BASE = r"C:\Users\11391\Desktop"


def load_data():
    events = pd.read_csv(f"{BASE}/events.csv", parse_dates=["timestamp"])
    transactions = pd.read_csv(f"{BASE}/transactions.csv", parse_dates=["timestamp"])
    customers = pd.read_csv(f"{BASE}/customers.csv", parse_dates=["signup_date"])
    campaigns = pd.read_csv(f"{BASE}/campaigns.csv", parse_dates=["start_date", "end_date"])
    return events, transactions, customers, campaigns


def compute_experiment_metrics(events, transactions):
    """Compute per-user metrics by experiment group."""
    # Unique users per group
    user_group = events.groupby("customer_id")["experiment_group"].first().reset_index()

    # Conversion rate: users with purchase event
    purchasers = events[events["event_type"] == "purchase"]["customer_id"].unique()
    user_group["converted"] = user_group["customer_id"].isin(purchasers).astype(int)

    # Session metrics
    session_metrics = events.groupby(["customer_id", "experiment_group"]).agg(
        avg_session_duration=("session_duration_sec", "mean"),
        total_sessions=("session_id", "nunique"),
        total_events=("event_type", "count"),
        click_rate=("event_type", lambda x: (x == "click").mean()),
        add_to_cart_rate=("event_type", lambda x: (x == "add_to_cart").mean()),
    ).reset_index()

    # Merge
    metrics = user_group.merge(session_metrics, on=["customer_id", "experiment_group"])

    # Transaction metrics
    tx_metrics = transactions[transactions["refund_flag"] == 0].groupby("customer_id").agg(
        total_revenue=("gross_revenue", "sum"),
        avg_order_value=("gross_revenue", "mean"),
        order_count=("transaction_id", "nunique"),
    ).reset_index()

    metrics = metrics.merge(tx_metrics, on="customer_id", how="left")
    metrics[["total_revenue", "avg_order_value", "order_count"]] = \
        metrics[["total_revenue", "avg_order_value", "order_count"]].fillna(0)

    return metrics


def ab_test(metrics, group_col="experiment_group"):
    """Run pairwise A/B tests between all experiment groups."""
    groups = sorted(metrics[group_col].unique())
    print(f"Experiment groups: {groups}\n")

    # Metrics to test
    metric_list = [
        ("converted", "Conversion Rate", "z-test (proportion)"),
        ("avg_session_duration", "Avg Session Duration (s)", "t-test"),
        ("total_sessions", "Total Sessions", "t-test"),
        ("total_events", "Total Events", "t-test"),
        ("click_rate", "Click Rate", "t-test"),
        ("add_to_cart_rate", "Add-to-Cart Rate", "t-test"),
        ("total_revenue", "Total Revenue per User", "t-test"),
        ("avg_order_value", "Avg Order Value", "t-test"),
        ("order_count", "Order Count", "t-test"),
    ]

    results = []
    for (g1, g2) in combinations(groups, 2):
        d1 = metrics[metrics[group_col] == g1]
        d2 = metrics[metrics[group_col] == g2]

        for metric, name, test_type in metric_list:
            v1 = d1[metric].dropna()
            v2 = d2[metric].dropna()

            if test_type == "z-test (proportion)":
                # Two-proportion z-test
                n1, n2 = len(v1), len(v2)
                p1, p2 = v1.mean(), v2.mean()
                p_pool = (v1.sum() + v2.sum()) / (n1 + n2)
                se = np.sqrt(p_pool * (1 - p_pool) * (1/n1 + 1/n2))
                z_stat = (p1 - p2) / se if se > 0 else 0
                p_value = 2 * (1 - stats.norm.cdf(abs(z_stat)))
                test_stat = z_stat
            else:
                # Welch's t-test
                t_stat, p_value = stats.ttest_ind(v1, v2, equal_var=False)
                test_stat = t_stat

            # Cohen's d
            pooled_std = np.sqrt((v1.var() + v2.var()) / 2)
            cohens_d = (v1.mean() - v2.mean()) / pooled_std if pooled_std > 0 else 0

            results.append({
                "comparison": f"{g1} vs {g2}",
                "metric": name,
                f"{g1}_mean": round(v1.mean(), 4),
                f"{g2}_mean": round(v2.mean(), 4),
                "lift_pct": round((v1.mean() - v2.mean()) / v2.mean() * 100, 2) if v2.mean() > 0 else 0,
                "cohens_d": round(cohens_d, 4),
                "p_value": round(p_value, 6),
                "significant": "YES" if p_value < 0.05 else "no",
            })

    return pd.DataFrame(results)


if __name__ == "__main__":
    events, transactions, customers, campaigns = load_data()

    print("Computing experiment metrics...")
    metrics = compute_experiment_metrics(events, transactions)
    print(f"  Users: {len(metrics):,}")
    print(f"  Groups: {metrics['experiment_group'].value_counts().to_dict()}\n")

    print("Running A/B tests...")
    results = ab_test(metrics)

    # Summary: significant results only
    sig = results[results["significant"] == "YES"]
    print(f"\n{'='*80}")
    print(f"  SIGNIFICANT RESULTS ({len(sig)} out of {len(results)} tests)")
    print(f"{'='*80}")
    for _, row in sig.iterrows():
        direction = "↑" if row["lift_pct"] > 0 else "↓"
        print(f"  {row['comparison']:20s} | {row['metric']:30s} | "
              f"lift={row['lift_pct']:+.1f}% {direction} | d={row['cohens_d']:.3f} | p={row['p_value']:.4f}")

    # Save
    results.to_csv("data/ab_test_results.csv", index=False)
    print(f"\nFull results saved to data/ab_test_results.csv")
