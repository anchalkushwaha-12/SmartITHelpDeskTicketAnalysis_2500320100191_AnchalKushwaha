-- =============================================================================
-- Oracle Analytical SQL Queries (12 Business Queries)
-- Target RDBMS: Oracle Database 19c / 21c+
-- Note: Pure Oracle syntax (NVL, NULLIF, MEDIAN, TO_CHAR, RANK, ROW_NUMBER, LAG)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- QUERY 1: Ticket Volume & Category Share (Pattern 1: Volume by Main Category)
-- Business Question: How are tickets distributed across IT categories, and what
--   share of total workload does each category represent?
-- Explanation: Joins FACT_TICKETS to DIM_CATEGORY, aggregates counts, and uses
--   an analytic SUM() OVER () to calculate category share safely.
-- Expected Output Columns: category_name, ticket_volume, completed_tickets, pct_share
-- -----------------------------------------------------------------------------
SELECT
    c.category_name,
    COUNT(t.ticket_id) AS ticket_volume,
    SUM(CASE WHEN t.status IN ('Resolved', 'Closed') THEN 1 ELSE 0 END) AS completed_tickets,
    ROUND(
        COUNT(t.ticket_id) * 100.0 / NULLIF(SUM(COUNT(t.ticket_id)) OVER (), 0),
        2
    ) AS pct_share
FROM FACT_TICKETS t
JOIN DIM_CATEGORY c ON t.category_id = c.category_id
GROUP BY c.category_name
ORDER BY ticket_volume DESC;


-- -----------------------------------------------------------------------------
-- QUERY 2: Average & Median Resolution Time by Priority (Pattern 2)
-- Business Question: What are the mean and median resolution times (hours) and
--   mean first-response times (mins) across P1-P4 priority tiers?
-- Explanation: Evaluates only tickets with valid non-null durations so open or
--   cancelled rows never distort averages or medians with artificial zeros.
-- Expected Output Columns: priority, resolution_target_hrs, evaluated_tickets,
--   avg_response_mins, avg_resolution_hrs, median_resolution_hrs
-- -----------------------------------------------------------------------------
SELECT
    t.priority,
    p.resolution_target_hrs,
    COUNT(t.resolution_time_hrs) AS evaluated_tickets,
    ROUND(AVG(t.first_response_mins), 2) AS avg_response_mins,
    ROUND(AVG(t.resolution_time_hrs), 2) AS avg_resolution_hrs,
    ROUND(MEDIAN(t.resolution_time_hrs), 2) AS median_resolution_hrs
FROM FACT_TICKETS t
JOIN DIM_SLA_POLICY p ON t.sla_policy_id = p.sla_policy_id
WHERE t.status IN ('Resolved', 'Closed')
GROUP BY t.priority, p.resolution_target_hrs
ORDER BY t.priority;


-- -----------------------------------------------------------------------------
-- QUERY 3: Primary SLA Breach & Compliance Rates by Priority & Channel (Pattern 3)
-- Business Question: What are the SLA breach rate, resolution compliance rate,
--   and first-response compliance rate across priorities and intake channels?
-- Explanation: Uses conditional aggregation (CASE WHEN) with explicit non-null
--   denominators and NULLIF zero-division protection.
-- Expected Output Columns: priority, channel, evaluated_sla_tickets,
--   sla_breached_count, sla_breach_rate_pct, sla_resolution_compliance_pct,
--   sla_response_compliance_pct
-- -----------------------------------------------------------------------------
SELECT
    t.priority,
    t.channel,
    COUNT(t.sla_breach_flag) AS evaluated_sla_tickets,
    SUM(CASE WHEN t.sla_breach_flag = 'Y' THEN 1 ELSE 0 END) AS sla_breached_count,
    ROUND(
        SUM(CASE WHEN t.sla_breach_flag = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.sla_breach_flag), 0),
        2
    ) AS sla_breach_rate_pct,
    ROUND(
        SUM(CASE WHEN t.sla_resolution_met = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.sla_resolution_met), 0),
        2
    ) AS sla_resolution_compliance_pct,
    ROUND(
        SUM(CASE WHEN t.sla_response_met = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.sla_response_met), 0),
        2
    ) AS sla_response_compliance_pct
FROM FACT_TICKETS t
WHERE t.sla_breach_flag IS NOT NULL
GROUP BY t.priority, t.channel
HAVING COUNT(t.sla_breach_flag) >= 20
ORDER BY t.priority, sla_breach_rate_pct DESC;


-- -----------------------------------------------------------------------------
-- QUERY 4: Monthly Trend of Ticket Volume & SLA Breach Rate (Pattern 4)
-- Business Question: How do monthly ticket volume, SLA breach rate, and average
--   resolution hours trend across the 24-month period (2024-2025)?
-- Explanation: Role-plays DIM_DATE on created_date_key to aggregate monthly
--   KPIs chronologically.
-- Expected Output Columns: year_month, total_tickets, evaluated_tickets,
--   sla_breach_rate_pct, avg_resolution_hrs, avg_csat
-- -----------------------------------------------------------------------------
SELECT
    d.year_month,
    COUNT(t.ticket_id) AS total_tickets,
    COUNT(t.sla_breach_flag) AS evaluated_tickets,
    ROUND(
        SUM(CASE WHEN t.sla_breach_flag = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.sla_breach_flag), 0),
        2
    ) AS sla_breach_rate_pct,
    ROUND(AVG(t.resolution_time_hrs), 2) AS avg_resolution_hrs,
    ROUND(AVG(t.csat_score), 2) AS avg_csat
FROM FACT_TICKETS t
JOIN DIM_DATE d ON t.created_date_key = d.date_key
GROUP BY d.year_month
ORDER BY d.year_month;


-- -----------------------------------------------------------------------------
-- QUERY 5: Top 5 & Bottom 5 Agents by SLA Compliance per Support Tier (Pattern 5)
-- Business Question: Which support agents rank highest and lowest in SLA
--   resolution compliance overall and within each support tier (L1/L2/L3)?
-- Explanation: Uses CTEs with RANK() and ROW_NUMBER() partitioned by
--   support_tier (restricting to agents with >= 50 evaluated tickets).
-- Expected Output Columns: agent_id, agent_name, support_tier, primary_team,
--   evaluated_tickets, sla_compliance_pct, fcr_rate_pct, tier_rank_best,
--   overall_rank_best, perf_band
-- -----------------------------------------------------------------------------
WITH agent_metrics AS (
    SELECT
        a.agent_id,
        a.agent_name,
        a.support_tier,
        a.primary_team,
        COUNT(t.sla_resolution_met) AS evaluated_tickets,
        ROUND(
            SUM(CASE WHEN t.sla_resolution_met = 'Y' THEN 1 ELSE 0 END) * 100.0
            / NULLIF(COUNT(t.sla_resolution_met), 0),
            2
        ) AS sla_compliance_pct,
        ROUND(
            SUM(CASE WHEN t.first_contact_resolution = 'Y' THEN 1 ELSE 0 END) * 100.0
            / NULLIF(COUNT(t.first_contact_resolution), 0),
            2
        ) AS fcr_rate_pct
    FROM DIM_AGENT a
    JOIN FACT_TICKETS t ON a.agent_id = t.agent_id
    WHERE t.sla_resolution_met IS NOT NULL
    GROUP BY a.agent_id, a.agent_name, a.support_tier, a.primary_team
    HAVING COUNT(t.sla_resolution_met) >= 50
),
ranked_agents AS (
    SELECT
        am.*,
        RANK() OVER (PARTITION BY support_tier ORDER BY sla_compliance_pct DESC, evaluated_tickets DESC) AS tier_rank_best,
        ROW_NUMBER() OVER (ORDER BY sla_compliance_pct DESC, evaluated_tickets DESC) AS overall_rank_best,
        ROW_NUMBER() OVER (ORDER BY sla_compliance_pct ASC, evaluated_tickets DESC) AS overall_rank_worst
    FROM agent_metrics am
)
SELECT
    agent_id,
    agent_name,
    support_tier,
    primary_team,
    evaluated_tickets,
    sla_compliance_pct,
    fcr_rate_pct,
    tier_rank_best,
    overall_rank_best,
    CASE
        WHEN overall_rank_best <= 5 THEN 'Top 5 Overall'
        WHEN overall_rank_worst <= 5 THEN 'Bottom 5 Overall'
        ELSE 'Mid-Tier'
    END AS perf_band
FROM ranked_agents
WHERE overall_rank_best <= 5 OR overall_rank_worst <= 5
ORDER BY sla_compliance_pct DESC;


-- -----------------------------------------------------------------------------
-- QUERY 6: Regional Hub & Department Distribution (Pattern 6)
-- Business Question: How do ticket volume, breach rate, and per-employee ticket
--   intensity vary across cities and corporate departments?
-- Explanation: Joins FACT_TICKETS to DIM_DEPARTMENT and computes tickets per
--   100 employees to normalize for department headcount.
-- Expected Output Columns: location_city, department_name, criticality_tier,
--   headcount, total_tickets, tickets_per_100_employees, sla_breach_rate_pct
-- -----------------------------------------------------------------------------
SELECT
    dept.location_city,
    dept.department_name,
    dept.criticality_tier,
    dept.headcount,
    COUNT(t.ticket_id) AS total_tickets,
    ROUND(COUNT(t.ticket_id) * 100.0 / NULLIF(dept.headcount, 0), 1) AS tickets_per_100_employees,
    ROUND(
        SUM(CASE WHEN t.sla_breach_flag = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.sla_breach_flag), 0),
        2
    ) AS sla_breach_rate_pct
FROM FACT_TICKETS t
JOIN DIM_DEPARTMENT dept ON t.department_id = dept.department_id
GROUP BY dept.location_city, dept.department_name, dept.criticality_tier, dept.headcount
ORDER BY total_tickets DESC;


-- -----------------------------------------------------------------------------
-- QUERY 7: Active Backlog & Exception Status Breakdown (Pattern 7)
-- Business Question: How many tickets remain unresolved or cancelled by status,
--   and how many active tickets currently lack an assigned agent?
-- Explanation: Audits lifecycle status distribution, separating legitimate
--   unresolved backlog from closed/resolved history.
-- Expected Output Columns: status, ticket_count, unassigned_count, pct_of_total
-- -----------------------------------------------------------------------------
SELECT
    t.status,
    COUNT(t.ticket_id) AS ticket_count,
    SUM(CASE WHEN t.agent_id IS NULL THEN 1 ELSE 0 END) AS unassigned_count,
    ROUND(
        COUNT(t.ticket_id) * 100.0 / NULLIF(SUM(COUNT(t.ticket_id)) OVER (), 0),
        2
    ) AS pct_of_total
FROM FACT_TICKETS t
GROUP BY t.status
ORDER BY ticket_count DESC;


-- -----------------------------------------------------------------------------
-- QUERY 8: CSAT & Reopen Quality Score by Category & SLA Outcome (Pattern 8)
-- Business Question: How sharply does an SLA breach degrade Customer
--   Satisfaction (CSAT) and increase ticket reopen rates across categories?
-- Explanation: Compares mean CSAT and reopen rate for SLA-met vs. SLA-breached
--   tickets per IT service category.
-- Expected Output Columns: category_name, sla_breach_flag, surveyed_tickets,
--   avg_csat, reopen_rate_pct
-- -----------------------------------------------------------------------------
SELECT
    c.category_name,
    t.sla_breach_flag,
    COUNT(t.csat_score) AS surveyed_tickets,
    ROUND(AVG(t.csat_score), 2) AS avg_csat,
    ROUND(
        SUM(CASE WHEN t.reopened_flag = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.ticket_id), 0),
        2
    ) AS reopen_rate_pct
FROM FACT_TICKETS t
JOIN DIM_CATEGORY c ON t.category_id = c.category_id
WHERE t.sla_breach_flag IS NOT NULL
GROUP BY c.category_name, t.sla_breach_flag
ORDER BY c.category_name, t.sla_breach_flag;


-- -----------------------------------------------------------------------------
-- QUERY 9: Breach Concentration Across Top Subcategories (Pattern 9 - CTE)
-- Business Question: Which top subcategories account for the highest share of
--   all SLA breaches (Pareto / concentration analysis)?
-- Explanation: Uses a CTE to aggregate breaches per subcategory, then computes
--   each subcategory's percentage and cumulative share of total SLA breaches.
-- Expected Output Columns: category_name, subcategory_name, breached_tickets,
--   share_of_all_breaches_pct, cumulative_breach_share_pct
-- -----------------------------------------------------------------------------
WITH subcat_breaches AS (
    SELECT
        c.category_name,
        c.subcategory_name,
        SUM(CASE WHEN t.sla_breach_flag = 'Y' THEN 1 ELSE 0 END) AS breached_tickets
    FROM FACT_TICKETS t
    JOIN DIM_CATEGORY c ON t.category_id = c.category_id
    WHERE t.sla_breach_flag IS NOT NULL
    GROUP BY c.category_name, c.subcategory_name
)
SELECT
    category_name,
    subcategory_name,
    breached_tickets,
    ROUND(
        breached_tickets * 100.0 / NULLIF(SUM(breached_tickets) OVER (), 0),
        2
    ) AS share_of_all_breaches_pct,
    ROUND(
        SUM(breached_tickets) OVER (ORDER BY breached_tickets DESC ROWS UNBOUNDED PRECEDING) * 100.0
        / NULLIF(SUM(breached_tickets) OVER (), 0),
        2
    ) AS cumulative_breach_share_pct
FROM subcat_breaches
ORDER BY breached_tickets DESC;


-- -----------------------------------------------------------------------------
-- QUERY 10: Month-over-Month Ticket Volume Growth Using LAG() (Pattern 10)
-- Business Question: What is the month-over-month percentage change in ticket
--   volume across 2024 and 2025?
-- Explanation: Aggregates monthly ticket counts in a CTE and applies LAG() to
--   compute prior-month volume and MoM growth rate without division-by-zero.
-- Expected Output Columns: year_month, current_month_tickets,
--   prior_month_tickets, mom_growth_pct
-- -----------------------------------------------------------------------------
WITH monthly_vol AS (
    SELECT
        d.year_month,
        COUNT(t.ticket_id) AS current_month_tickets
    FROM FACT_TICKETS t
    JOIN DIM_DATE d ON t.created_date_key = d.date_key
    GROUP BY d.year_month
)
SELECT
    year_month,
    current_month_tickets,
    LAG(current_month_tickets, 1) OVER (ORDER BY year_month) AS prior_month_tickets,
    ROUND(
        (current_month_tickets - LAG(current_month_tickets, 1) OVER (ORDER BY year_month)) * 100.0
        / NULLIF(LAG(current_month_tickets, 1) OVER (ORDER BY year_month), 0),
        2
    ) AS mom_growth_pct
FROM monthly_vol
ORDER BY year_month;


-- -----------------------------------------------------------------------------
-- QUERY 11: Above-Average SLA Breach Subcategories (Pattern 11 - Subquery)
-- Business Question: Which IT subcategories exceed the enterprise-wide average
--   SLA breach rate?
-- Explanation: Compares each subcategory's breach rate against a scalar
--   subquery calculating the global SLA breach rate across all completed tickets.
-- Expected Output Columns: category_name, subcategory_name, complexity_weight,
--   evaluated_tickets, subcat_breach_rate_pct
-- -----------------------------------------------------------------------------
SELECT
    c.category_name,
    c.subcategory_name,
    c.complexity_weight,
    COUNT(t.sla_breach_flag) AS evaluated_tickets,
    ROUND(
        SUM(CASE WHEN t.sla_breach_flag = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.sla_breach_flag), 0),
        2
    ) AS subcat_breach_rate_pct
FROM FACT_TICKETS t
JOIN DIM_CATEGORY c ON t.category_id = c.category_id
WHERE t.sla_breach_flag IS NOT NULL
GROUP BY c.category_name, c.subcategory_name, c.complexity_weight
HAVING (
    SUM(CASE WHEN t.sla_breach_flag = 'Y' THEN 1 ELSE 0 END) * 100.0
    / NULLIF(COUNT(t.sla_breach_flag), 0)
) > (
    SELECT
        SUM(CASE WHEN sla_breach_flag = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(sla_breach_flag), 0)
    FROM FACT_TICKETS
    WHERE sla_breach_flag IS NOT NULL
)
ORDER BY subcat_breach_rate_pct DESC;


-- -----------------------------------------------------------------------------
-- QUERY 12: Escalation Friction & Reassignment Impact via LEFT JOIN (Pattern 12)
-- Business Question: How do escalation events and reassignment counts impact
--   ticket resolution duration, SLA breach rate, and handoff delay?
-- Explanation: Uses LEFT JOIN from FACT_TICKETS to aggregated FACT_ESCALATIONS
--   so non-escalated tickets remain included as the 0-escalation baseline.
-- Expected Output Columns: escalation_bucket, ticket_count, avg_resolution_hrs,
--   sla_breach_rate_pct, avg_handoff_delay_mins
-- -----------------------------------------------------------------------------
WITH esc_per_ticket AS (
    SELECT
        ticket_id,
        COUNT(escalation_id) AS escalation_hops,
        SUM(handoff_delay_mins) AS total_handoff_delay_mins
    FROM FACT_ESCALATIONS
    GROUP BY ticket_id
)
SELECT
    CASE
        WHEN NVL(e.escalation_hops, 0) = 0 THEN '0 Escalations (No Handoff)'
        WHEN e.escalation_hops = 1 THEN '1 Escalation (L1 -> L2)'
        ELSE '2+ Escalations (Multi-Tier)'
    END AS escalation_bucket,
    COUNT(t.ticket_id) AS ticket_count,
    ROUND(AVG(t.resolution_time_hrs), 2) AS avg_resolution_hrs,
    ROUND(
        SUM(CASE WHEN t.sla_breach_flag = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.sla_breach_flag), 0),
        2
    ) AS sla_breach_rate_pct,
    ROUND(AVG(e.total_handoff_delay_mins), 1) AS avg_handoff_delay_mins
FROM FACT_TICKETS t
LEFT JOIN esc_per_ticket e ON t.ticket_id = e.ticket_id
WHERE t.status IN ('Resolved', 'Closed')
GROUP BY
    CASE
        WHEN NVL(e.escalation_hops, 0) = 0 THEN '0 Escalations (No Handoff)'
        WHEN e.escalation_hops = 1 THEN '1 Escalation (L1 -> L2)'
        ELSE '2+ Escalations (Multi-Tier)'
    END
ORDER BY avg_resolution_hrs;
