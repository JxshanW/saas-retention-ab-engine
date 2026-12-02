-- 1. Executive KPI Summary
SELECT 
    COUNT(*) AS total_users,
    ROUND(AVG(completed_onboarding) * 100, 1) AS onboarding_rate,
    ROUND((1 - AVG(churned)) * 100, 1) AS overall_retention_pct,
    SUM(CASE WHEN churned = 1 THEN mrr_inr ELSE 0 END) AS churned_mrr_inr
FROM user_subscriptions;

-- 2. Onboarding A/B Experiment Performance
SELECT 
    ab_variant,
    COUNT(*) AS total_users,
    SUM(completed_onboarding) AS onboarded_users,
    ROUND(AVG(completed_onboarding) * 100, 2) AS onboarding_pct,
    ROUND(AVG(used_core_feature) * 100, 2) AS feature_adoption_pct,
    ROUND((1 - AVG(churned)) * 100, 2) AS retention_pct
FROM user_subscriptions
GROUP BY ab_variant;

-- 3. Cohort Retention with Running Cumulative Signups (Window Function)
WITH monthly_stats AS (
    SELECT 
        signup_month,
        plan_tier,
        COUNT(*) AS new_users,
        ROUND((1 - AVG(churned)) * 100, 1) AS retention_pct,
        SUM(mrr_inr) AS cohort_mrr
    FROM user_subscriptions
    GROUP BY signup_month, plan_tier
)
SELECT 
    signup_month,
    plan_tier,
    new_users,
    SUM(new_users) OVER (PARTITION BY plan_tier ORDER BY signup_month) AS cumulative_users,
    retention_pct,
    cohort_mrr
FROM monthly_stats
ORDER BY signup_month, plan_tier;

-- 4. Channel Performance Ranking by Retained Revenue (CTEs + RANK)
WITH channel_summary AS (
    SELECT 
        acquisition_channel,
        COUNT(*) AS signups,
        ROUND((1 - AVG(churned)) * 100, 1) AS retention_pct,
        SUM(CASE WHEN churned = 0 THEN mrr_inr ELSE 0 END) AS retained_mrr
    FROM user_subscriptions
    GROUP BY acquisition_channel
)
SELECT 
    acquisition_channel,
    signups,
    retention_pct,
    retained_mrr,
    RANK() OVER (ORDER BY retained_mrr DESC) AS revenue_rank
FROM channel_summary;