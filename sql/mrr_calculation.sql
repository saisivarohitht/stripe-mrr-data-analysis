-- MRR Monthly Summary Calculation
-- ================================
-- This query calculates Monthly Recurring Revenue (MRR) from Stripe subscription data.
-- MRR = The normalized monthly value of active recurring subscriptions.

-- Calculate MRR for each month
SELECT 
    DATE_TRUNC(DATE(s.current_period_start), MONTH) as month,
    FORMAT_DATE('%Y-%m', DATE(s.current_period_start)) as month_year,
    
    -- Total MRR from active subscriptions at end of month
    SUM(CASE WHEN s.status = 'active' THEN s.mrr_amount ELSE 0 END) as total_mrr,
    
    -- Count of active customers
    COUNT(DISTINCT CASE WHEN s.status = 'active' THEN s.customer_id END) as active_customers,
    
    -- New MRR (subscriptions started this month)
    SUM(CASE 
        WHEN s.status = 'active' 
        AND DATE_TRUNC(DATE(s.start_date), MONTH) = DATE_TRUNC(DATE(s.current_period_start), MONTH)
        THEN s.mrr_amount 
        ELSE 0 
    END) as new_mrr,
    
    -- Churned MRR (subscriptions canceled this month)
    SUM(CASE 
        WHEN s.status = 'canceled' 
        AND DATE_TRUNC(DATE(s.canceled_at), MONTH) = DATE_TRUNC(DATE(s.current_period_start), MONTH)
        THEN s.mrr_amount 
        ELSE 0 
    END) as churned_mrr,
    
    -- Count of churned customers
    COUNT(DISTINCT CASE 
        WHEN s.status = 'canceled' 
        AND DATE_TRUNC(DATE(s.canceled_at), MONTH) = DATE_TRUNC(DATE(s.current_period_start), MONTH)
        THEN s.customer_id 
    END) as churned_customers

FROM `PROJECT_ID.stripe_mrr_analytics.subscriptions` s
GROUP BY month, month_year
ORDER BY month;
