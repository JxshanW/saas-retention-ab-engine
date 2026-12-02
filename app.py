import os
import sqlite3
import pandas as pd
import plotly.express as px
from scipy.stats import chi2_contingency
import streamlit as st

from src.generate_data import build_database
from src.churn_model import get_churn_insights

st.set_page_config(page_title="SaaS Retention & A/B Engine", layout="wide")

# Auto-build DB if deployed on Streamlit Cloud for the first time
if not os.path.exists("data/product_analytics.db"):
    build_database()

@st.cache_data
def run_sql(query):
    conn = sqlite3.connect("data/product_analytics.db")
    res = pd.read_sql_query(query, conn)
    conn.close()
    return res

st.title("📊 Customer Retention, Funnel & A/B Experimentation Engine")
st.markdown("**End-to-End Product & Business Analytics Solution** | `SQLite` · `Python` · `SciPy` · `Scikit-Learn` · `Plotly`")

# Top KPI Cards
kpi_df = run_sql("""
SELECT 
    COUNT(*) AS total_users,
    ROUND(AVG(completed_onboarding) * 100, 1) AS onboarding_rate,
    ROUND((1 - AVG(churned)) * 100, 1) AS retention_rate,
    SUM(CASE WHEN churned = 1 THEN mrr_inr ELSE 0 END) AS churned_mrr
FROM user_subscriptions;
""").iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Users Analyzed", f"{int(kpi_df['total_users']):,}")
c2.metric("Onboarding Completion", f"{kpi_df['onboarding_rate']}%")
c3.metric("Overall Retention Rate", f"{kpi_df['retention_rate']}%")
c4.metric("Churned Monthly Revenue", f"₹{int(kpi_df['churned_mrr']):,}")

st.divider()

tab1, tab2, tab3, tab4 = st.tabs([
    "🧪 A/B Test Analyzer",
    "📈 Cohort & Channel Analytics",
    "🤖 ML Churn Drivers",
    "🚨 High-Risk Account List"
])

# TAB 1: A/B Experimentation
with tab1:
    st.subheader("Onboarding Flow Experiment: Control vs. Guided Treatment")
    ab_df = run_sql("""
    SELECT 
        ab_variant,
        COUNT(*) AS users,
        SUM(completed_onboarding) AS onboarded,
        ROUND(AVG(completed_onboarding) * 100, 2) AS onboarding_pct,
        ROUND(AVG(used_core_feature) * 100, 2) AS feature_adoption_pct,
        ROUND((1 - AVG(churned)) * 100, 2) AS retention_pct
    FROM user_subscriptions
    GROUP BY ab_variant;
    """)
    st.dataframe(ab_df, use_container_width=True)

    ctrl = ab_df[ab_df["ab_variant"] == "Control_Standard"].iloc[0]
    treat = ab_df[ab_df["ab_variant"] == "Treatment_Guided"].iloc[0]

    table = [
        [ctrl["onboarded"], ctrl["users"] - ctrl["onboarded"]],
        [treat["onboarded"], treat["users"] - treat["onboarded"]]
    ]
    _, p_val, _, _ = chi2_contingency(table)
    lift = round(treat["onboarding_pct"] - ctrl["onboarding_pct"], 2)

    if p_val < 0.05:
        st.success(f"✅ **Statistically Significant Lift (+{lift}%):** `p-value = {p_val:.6f}` (< 0.05). **Action:** Roll out `Treatment_Guided` onboarding to 100% of new signups.")
    else:
        st.info(f"ℹ️ `p-value = {p_val:.4f}` — Continue collecting experiment sample size.")

# TAB 2: Cohort & Acquisition Channel SQL Analysis
with tab2:
    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("Cohort Retention by Subscription Tier")
        cohort_df = run_sql("""
        SELECT signup_month, plan_tier, ROUND((1 - AVG(churned)) * 100, 1) AS retention_pct
        FROM user_subscriptions
        GROUP BY signup_month, plan_tier
        ORDER BY signup_month;
        """)
        fig_cohort = px.line(
            cohort_df, x="signup_month", y="retention_pct", color="plan_tier",
            markers=True, labels={"signup_month": "Signup Cohort", "retention_pct": "Retention (%)"}
        )
        st.plotly_chart(fig_cohort, use_container_width=True)

    with col_right:
        st.subheader("Retained MRR by Acquisition Channel")
        chan_df = run_sql("""
        SELECT 
            acquisition_channel,
            COUNT(*) AS signups,
            ROUND((1 - AVG(churned)) * 100, 1) AS retention_pct,
            SUM(CASE WHEN churned = 0 THEN mrr_inr ELSE 0 END) AS retained_mrr
        FROM user_subscriptions
        GROUP BY acquisition_channel
        ORDER BY retained_mrr DESC;
        """)
        fig_chan = px.bar(
            chan_df, x="acquisition_channel", y="retained_mrr", color="retention_pct",
            text_auto=True, labels={"acquisition_channel": "Channel", "retained_mrr": "Retained MRR (₹)"}
        )
        st.plotly_chart(fig_chan, use_container_width=True)

# TAB 3: ML Churn Driver Analysis
with tab3:
    st.subheader("Key Behavioral Drivers of Customer Churn (Standardized Logistic Regression)")
    scored_df, impact_df = get_churn_insights()
    fig_imp = px.bar(
        impact_df, x="Impact_Score", y="Feature", orientation="h",
        color="Impact_Score", color_continuous_scale="RdYlGn_r",
        title="Negative Values = Reduces Churn | Positive Values = Increases Churn"
    )
    st.plotly_chart(fig_imp, use_container_width=True)
    st.caption("Insight: Core feature adoption and guided onboarding are the strongest predictors of long-term retention, whereas unresolved support tickets sharply elevate churn risk.")

# TAB 4: High-Risk Account Explorer
with tab4:
    st.subheader("Prioritized Paid Accounts for Customer Success Outreach")
    scored_df, _ = get_churn_insights()
    tier_filter = st.selectbox("Select Paid Plan Tier:", ["Growth_Pro", "Business_Scale"])
    min_risk = st.slider("Minimum Churn Risk Score (%):", 50, 90, 65)

    at_risk = scored_df[
        (scored_df["plan_tier"] == tier_filter) &
        (scored_df["churned"] == 0) &
        (scored_df["churn_risk_score"] >= min_risk)
    ][["user_id", "signup_month", "acquisition_channel", "completed_onboarding", "used_core_feature", "support_tickets", "mrr_inr", "churn_risk_score"]].sort_values(by="churn_risk_score", ascending=False)

    st.write(f"Identified **{len(at_risk)}** active paying accounts at high risk of churning:")
    st.dataframe(at_risk.head(50), use_container_width=True)