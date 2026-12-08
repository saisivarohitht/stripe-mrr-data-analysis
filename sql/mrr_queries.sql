-- MRR Trend Analysis Query
-- =========================
-- Returns monthly MRR with growth metrics for dashboard visualization.

SELECT 
    month_year,
    month_start_date,
    total_mrr,
    new_mrr,
    churned_mrr,
    net_new_mrr,
    active_customers,
    churned_customers,
    growth_rate,
    churn_rate,
    average_revenue_per_user
FROM `PROJECT_ID.stripe_mrr_analytics.mrr_monthly_summary`
ORDER BY month_start_date;


-- Current MRR by Plan
-- ===================
SELECT 
    p.name as plan_name,
    pr.nickname as price_nickname,
    COUNT(DISTINCT s.customer_id) as customers,
    SUM(s.mrr_amount) as total_mrr,
    AVG(s.mrr_amount) as avg_mrr_per_customer
FROM `PROJECT_ID.stripe_mrr_analytics.subscriptions` s
JOIN `PROJECT_ID.stripe_mrr_analytics.prices` pr ON s.price_id = pr.price_id
JOIN `PROJECT_ID.stripe_mrr_analytics.products` p ON s.product_id = p.product_id
WHERE s.status = 'active'
GROUP BY p.name, pr.nickname, pr.unit_amount
ORDER BY total_mrr DESC;


-- Customer Churn Analysis
-- =======================
SELECT 
    DATE_TRUNC(DATE(canceled_at), MONTH) as churn_month,
    COUNT(*) as churned_customers,
    SUM(mrr_amount) as churned_mrr,
    AVG(DATE_DIFF(DATE(canceled_at), DATE(start_date), DAY)) as avg_lifetime_days
FROM `PROJECT_ID.stripe_mrr_analytics.subscriptions`
WHERE status = 'canceled' AND canceled_at IS NOT NULL
GROUP BY churn_month
ORDER BY churn_month;


-- Subscription Status Summary
-- ===========================
SELECT 
    status,
    COUNT(*) as count,
    SUM(mrr_amount) as mrr
FROM `PROJECT_ID.stripe_mrr_analytics.subscriptions`
GROUP BY status
ORDER BY count DESC;
