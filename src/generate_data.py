import os
import sqlite3
import numpy as np
import pandas as pd

def build_database():
    os.makedirs("data", exist_ok=True)
    np.random.seed(108)
    n_users = 10000

    signup_months = np.random.choice(
        ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09"],
        size=n_users,
        p=[0.13, 0.15, 0.16, 0.18, 0.19, 0.19]
    )
    acquisition_channel = np.random.choice(
        ["Organic Search", "Paid Ads", "Referral", "Direct"],
        size=n_users,
        p=[0.35, 0.30, 0.20, 0.15]
    )
    ab_variant = np.random.choice(["Control_Standard", "Treatment_Guided"], size=n_users)
    plan_tier = np.random.choice(["Starter_Free", "Growth_Pro", "Business_Scale"], size=n_users, p=[0.58, 0.30, 0.12])

    # Guided onboarding improves core feature activation
    completed_onboarding = [
        np.random.binomial(1, 0.71 if v == "Treatment_Guided" else 0.54)
        for v in ab_variant
    ]
    used_core_feature = [
        np.random.binomial(1, 0.78 if ob == 1 else 0.29)
        for ob in completed_onboarding
    ]
    weekly_active_days = [
        min(7, np.random.poisson(4.2 if cf == 1 else 1.3))
        for cf in used_core_feature
    ]
    support_tickets = np.random.poisson(0.4, size=n_users)

    # Realistic churn logic driven by activation, feature adoption & support friction
    churned = []
    for ob, cf, wad, tix, tier in zip(completed_onboarding, used_core_feature, weekly_active_days, support_tickets, plan_tier):
        risk = 0.62
        if ob == 1:
            risk -= 0.18
        if cf == 1:
            risk -= 0.22
        if wad >= 3:
            risk -= 0.14
        if tier != "Starter_Free":
            risk -= 0.08
        risk += (tix * 0.07)
        churned.append(np.random.binomial(1, np.clip(risk, 0.04, 0.92)))

    mrr_inr = [
        0 if t == "Starter_Free" else (799 if t == "Growth_Pro" else 2499)
        for t in plan_tier
    ]

    df = pd.DataFrame({
        "user_id": [f"USR_{20000 + i}" for i in range(n_users)],
        "signup_month": signup_months,
        "acquisition_channel": acquisition_channel,
        "ab_variant": ab_variant,
        "plan_tier": plan_tier,
        "completed_onboarding": completed_onboarding,
        "used_core_feature": used_core_feature,
        "weekly_active_days": weekly_active_days,
        "support_tickets": support_tickets,
        "mrr_inr": mrr_inr,
        "churned": churned
    })

    conn = sqlite3.connect("data/product_analytics.db")
    df.to_sql("user_subscriptions", conn, if_exists="replace", index=False)
    conn.close()
    print("Database built successfully: data/product_analytics.db (10,000 rows)")

if __name__ == "__main__":
    build_database()