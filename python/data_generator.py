"""
Generate simulated e-commerce data for the operations analysis platform.
Produces ~100,000 user behavior logs and ~10,000 orders.
"""

import random
import uuid
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

# ── Config ──────────────────────────────────────────────
N_USERS = 5000
N_ITEMS = 2000
N_CATEGORIES = 20
START_DATE = datetime(2025, 1, 1)
END_DATE = datetime(2025, 5, 7)
DAYS = (END_DATE - START_DATE).days

CATEGORY_IDS = [f"CAT_{i:04d}" for i in range(1, N_CATEGORIES + 1)]
USER_IDS = [f"USER_{i:06d}" for i in range(1, N_USERS + 1)]
ITEM_IDS = [f"ITEM_{i:06d}" for i in range(1, N_ITEMS + 1)]

# Assign each item to a random category
item_category = {item: random.choice(CATEGORY_IDS) for item in ITEM_IDS}

# ── Power-law user activity (few power users, many casual) ──
user_activity_weights = np.random.pareto(1.5, N_USERS)
user_activity_weights = user_activity_weights / user_activity_weights.sum()

# Category weights (some categories are more popular)
category_popularity = np.random.pareto(1.0, N_CATEGORIES)
category_popularity = category_popularity / category_popularity.sum()
cat_weight_map = dict(zip(CATEGORY_IDS, category_popularity))


def random_date():
    """Random datetime within the configured range, weighted toward recent."""
    offset = np.random.triangular(0, DAYS, DAYS)  # skew right (recent bias)
    return START_DATE + timedelta(days=offset, seconds=random.randint(0, 86399))


def generate_behavior_logs(n_logs=100000):
    """Generate user behavior logs: impression -> click -> cart -> order -> pay."""
    rows = []
    for _ in range(n_logs):
        user = random.choices(USER_IDS, weights=user_activity_weights, k=1)[0]
        item = random.choice(ITEM_IDS)
        cat = item_category[item]
        # Behavior type follows funnel distribution
        behavior = random.choices(
            ["impression", "click", "cart", "order", "pay"],
            weights=[0.50, 0.28, 0.12, 0.07, 0.03],
            k=1,
        )[0]
        ts = random_date()
        session = str(uuid.uuid4())[:12]
        rows.append((user, item, cat, behavior, ts, session))

    df = pd.DataFrame(
        rows,
        columns=["user_id", "item_id", "category_id", "behavior_type", "behavior_time", "session_id"],
    )
    return df


def generate_orders(behavior_df, n_orders=10000):
    """Generate order records from behavior logs that have 'order' or 'pay' behavior."""
    order_users = behavior_df[behavior_df["behavior_type"].isin(["order", "pay"])]
    sampled = order_users.sample(n=min(n_orders, len(order_users)), replace=True)

    rows = []
    for _, row in sampled.iterrows():
        order_id = f"ORD_{uuid.uuid4().hex[:12]}"
        amount = round(random.lognormvariate(3.5, 0.8), 2)
        amount = max(5.0, min(amount, 5000.0))  # clamp
        status = random.choices(
            ["paid", "cancelled", "refunded"], weights=[0.78, 0.15, 0.07], k=1
        )[0]
        rows.append((order_id, row["user_id"], amount, row["behavior_time"], status))

    df = pd.DataFrame(
        rows,
        columns=["order_id", "user_id", "order_amount", "order_time", "order_status"],
    )
    return df


def generate_active_logs(n_days=120):
    """Generate daily active user logs for cohort retention analysis."""
    rows = []
    for day_offset in range(n_days):
        day = START_DATE + timedelta(days=day_offset)
        # Active users follow a weekly cycle + growth trend
        n_active = int(
            800 + 200 * np.sin(day_offset / 7 * 2 * np.pi) + day_offset * 2
        )
        active_users = random.choices(USER_IDS, k=min(n_active, N_USERS))
        for user in set(active_users):
            rows.append((user, day.strftime("%Y-%m-%d")))

    df = pd.DataFrame(rows, columns=["user_id", "active_date"])
    df["active_date"] = pd.to_datetime(df["active_date"])
    return df


if __name__ == "__main__":
    random.seed(42)
    np.random.seed(42)

    print("Generating behavior logs (100,000 records)...")
    behavior_df = generate_behavior_logs(100000)
    behavior_df.to_csv("data/user_behavior_log.csv", index=False)
    print(f"  -> Saved {len(behavior_df)} rows to data/user_behavior_log.csv")

    print("Generating orders (10,000 records)...")
    orders_df = generate_orders(behavior_df, 10000)
    orders_df.to_csv("data/order_info.csv", index=False)
    print(f"  -> Saved {len(orders_df)} rows to data/order_info.csv")

    print("Generating active logs (120 days)...")
    active_df = generate_active_logs(120)
    active_df.to_csv("data/user_active_log.csv", index=False)
    print(f"  -> Saved {len(active_df)} rows to data/user_active_log.csv")

    print("\nData generation complete!")
