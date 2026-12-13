-- =============================================================================
-- Oracle Reporting Views: Smart IT Help-Desk SLA Monitoring
-- Target RDBMS: Oracle Database 19c / 21c+
-- =============================================================================

-- 1. Monthly Executive SLA Summary View
CREATE OR REPLACE VIEW VW_SLA_MONTHLY_TREND AS
SELECT
    d.year_num,
    d.year_quarter,
    d.year_month,
    COUNT(t.ticket_id) AS total_tickets,
    SUM(CASE WHEN t.status IN ('Resolved', 'Closed') THEN 1 ELSE 0 END) AS completed_tickets,
    SUM(CASE WHEN t.status IN ('Open', 'In Progress', 'Pending Vendor') THEN 1 ELSE 0 END) AS active_backlog,
    SUM(CASE WHEN t.sla_breach_flag = 'Y' THEN 1 ELSE 0 END) AS sla_breached_tickets,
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
    ROUND(AVG(t.resolution_time_hrs), 2) AS avg_resolution_hrs,
    ROUND(MEDIAN(t.resolution_time_hrs), 2) AS median_resolution_hrs,
    ROUND(AVG(t.csat_score), 2) AS avg_csat
FROM FACT_TICKETS t
JOIN DIM_DATE d ON t.created_date_key = d.date_key
GROUP BY d.year_num, d.year_quarter, d.year_month;

-- 2. Category & Priority SLA Matrix View
CREATE OR REPLACE VIEW VW_SLA_BY_CATEGORY_PRIORITY AS
SELECT
    c.category_name,
    c.subcategory_name,
    c.default_team,
    t.priority,
    COUNT(t.ticket_id) AS total_tickets,
    ROUND(AVG(t.first_response_mins), 2) AS avg_first_response_mins,
    ROUND(AVG(t.resolution_time_hrs), 2) AS avg_resolution_hrs,
    ROUND(
        SUM(CASE WHEN t.sla_breach_flag = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.sla_breach_flag), 0),
        2
    ) AS sla_breach_rate_pct,
    ROUND(
        SUM(CASE WHEN t.first_contact_resolution = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.first_contact_resolution), 0),
        2
    ) AS fcr_rate_pct
FROM FACT_TICKETS t
JOIN DIM_CATEGORY c ON t.category_id = c.category_id
GROUP BY c.category_name, c.subcategory_name, c.default_team, t.priority;

-- 3. Agent Performance & Capacity View (Analytics Only - Non-Punitive)
CREATE OR REPLACE VIEW VW_AGENT_PERFORMANCE_SUMMARY AS
SELECT
    a.agent_id,
    a.agent_name,
    a.support_tier,
    a.primary_team,
    a.shift_window,
    a.experience_years,
    a.certification_level,
    COUNT(t.ticket_id) AS assigned_tickets,
    COUNT(t.sla_resolution_met) AS evaluated_tickets,
    ROUND(
        SUM(CASE WHEN t.sla_resolution_met = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.sla_resolution_met), 0),
        2
    ) AS sla_resolution_compliance_pct,
    ROUND(
        SUM(CASE WHEN t.first_contact_resolution = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.first_contact_resolution), 0),
        2
    ) AS fcr_rate_pct,
    ROUND(AVG(t.resolution_time_hrs), 2) AS avg_resolution_hrs,
    ROUND(AVG(t.csat_score), 2) AS avg_csat
FROM DIM_AGENT a
LEFT JOIN FACT_TICKETS t ON a.agent_id = t.agent_id
GROUP BY
    a.agent_id, a.agent_name, a.support_tier, a.primary_team,
    a.shift_window, a.experience_years, a.certification_level;

-- 4. Escalation Bottleneck Summary View
CREATE OR REPLACE VIEW VW_ESCALATION_BOTTLENECKS AS
SELECT
    e.from_tier,
    e.to_tier,
    e.escalation_reason,
    c.category_name,
    COUNT(e.escalation_id) AS escalation_events,
    COUNT(DISTINCT e.ticket_id) AS distinct_tickets_escalated,
    ROUND(AVG(e.handoff_delay_mins), 2) AS avg_handoff_delay_mins,
    ROUND(
        SUM(CASE WHEN t.sla_breach_flag = 'Y' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(t.sla_breach_flag), 0),
        2
    ) AS resulting_sla_breach_pct
FROM FACT_ESCALATIONS e
JOIN FACT_TICKETS t ON e.ticket_id = t.ticket_id
JOIN DIM_CATEGORY c ON t.category_id = c.category_id
GROUP BY e.from_tier, e.to_tier, e.escalation_reason, c.category_name;
