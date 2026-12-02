import sqlite3
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

def get_churn_insights():
    conn = sqlite3.connect("data/product_analytics.db")
    df = pd.read_sql_query("SELECT * FROM user_subscriptions", conn)
    conn.close()

    features = [
        "completed_onboarding",
        "used_core_feature",
        "weekly_active_days",
        "support_tickets"
    ]
    X = df[features]
    y = df["churned"]

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = LogisticRegression(random_state=42)
    model.fit(X_scaled, y)

    # Predict churn probability for every user
    df["churn_risk_score"] = (model.predict_proba(X_scaled)[:, 1] * 100).round(1)

    # Extract standardized impact coefficients
    impact_df = pd.DataFrame({
        "Feature": [
            "Core Feature Adoption",
            "Completed Onboarding",
            "Weekly Active Days",
            "Support Tickets Raised"
        ],
        "Impact_Score": [
            model.coef_[0][1],
            model.coef_[0][0],
            model.coef_[0][2],
            model.coef_[0][3]
        ]
    }).sort_values(by="Impact_Score")

    return df, impact_df