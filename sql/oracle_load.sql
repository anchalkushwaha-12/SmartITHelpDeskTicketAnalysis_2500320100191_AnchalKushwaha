-- =============================================================================
-- Oracle Data Loading Script: Smart IT Help-Desk Star Schema
-- Target RDBMS: Oracle Database 19c / 21c+
-- Note: Execute sql/oracle_schema.sql first before running this script.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Step 1: Populate DIM_DATE (2024-01-01 to 2026-12-31) using Oracle CONNECT BY
-- -----------------------------------------------------------------------------
INSERT INTO DIM_DATE (
    date_key, full_date, year_num, quarter_num, year_quarter,
    month_num, year_month, month_name, day_of_month,
    day_of_week_num, day_name, is_weekend
)
SELECT
    TO_NUMBER(TO_CHAR(dt, 'YYYYMMDD'))                      AS date_key,
    dt                                                      AS full_date,
    EXTRACT(YEAR FROM dt)                                   AS year_num,
    TO_NUMBER(TO_CHAR(dt, 'Q'))                             AS quarter_num,
    TO_CHAR(dt, 'YYYY') || '-Q' || TO_CHAR(dt, 'Q')         AS year_quarter,
    EXTRACT(MONTH FROM dt)                                  AS month_num,
    TO_CHAR(dt, 'YYYY-MM')                                  AS year_month,
    TRIM(TO_CHAR(dt, 'Month', 'NLS_DATE_LANGUAGE=ENGLISH')) AS month_name,
    EXTRACT(DAY FROM dt)                                    AS day_of_month,
    TO_NUMBER(TO_CHAR(dt, 'D'))                             AS day_of_week_num,
    TRIM(TO_CHAR(dt, 'Day', 'NLS_DATE_LANGUAGE=ENGLISH'))   AS day_name,
    CASE
        WHEN TRIM(TO_CHAR(dt, 'DY', 'NLS_DATE_LANGUAGE=ENGLISH')) IN ('SAT', 'SUN') THEN 'Y'
        ELSE 'N'
    END                                                     AS is_weekend
FROM (
    SELECT DATE '2024-01-01' + LEVEL - 1 AS dt
    FROM DUAL
    CONNECT BY LEVEL <= (DATE '2026-12-31' - DATE '2024-01-01' + 1)
);

COMMIT;

-- -----------------------------------------------------------------------------
-- Step 2: Load Cleaned CSVs via SQL*Loader (Recommended for Bulk CSV Import)
-- -----------------------------------------------------------------------------
-- Create a staging directory and run SQL*Loader (`sqlldr`) for each clean CSV
-- located in data/clean/. Example control file (tickets.ctl) for FACT_TICKETS:
--
--   OPTIONS (SKIP=1)
--   LOAD DATA
--   INFILE 'data/clean/tickets.csv'
--   INTO TABLE FACT_TICKETS
--   FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
--   TRAILING NULLCOLS
--   (
--       ticket_id,
--       created_at            TIMESTAMP "YYYY-MM-DD HH24:MI:SS",
--       first_response_at     TIMESTAMP "YYYY-MM-DD HH24:MI:SS",
--       resolved_at           TIMESTAMP "YYYY-MM-DD HH24:MI:SS",
--       closed_at             TIMESTAMP "YYYY-MM-DD HH24:MI:SS",
--       department_id,
--       category_id,
--       sla_policy_id,
--       agent_id,
--       priority,
--       channel,
--       status,
--       first_response_mins,
--       resolution_time_hrs,
--       sla_response_met,
--       sla_resolution_met,
--       sla_breach_flag,
--       first_contact_resolution,
--       reopened_flag,
--       reassignment_count,
--       csat_score,
--       created_date_key      "TO_NUMBER(TO_CHAR(TO_TIMESTAMP(:created_at, 'YYYY-MM-DD HH24:MI:SS'), 'YYYYMMDD'))",
--       resolved_date_key     "CASE WHEN :resolved_at IS NOT NULL THEN TO_NUMBER(TO_CHAR(TO_TIMESTAMP(:resolved_at, 'YYYY-MM-DD HH24:MI:SS'), 'YYYYMMDD')) ELSE NULL END"
--   )
--
-- Load order to satisfy Foreign Key constraints:
--   1. DIM_DATE          (populated above via SQL)
--   2. DIM_DEPARTMENT    (from data/clean/departments.csv)
--   3. DIM_CATEGORY      (from data/clean/categories.csv)
--   4. DIM_SLA_POLICY    (from data/clean/sla_policies.csv)
--   5. DIM_AGENT         (from data/clean/agents.csv)
--   6. FACT_TICKETS      (from data/clean/tickets.csv)
--   7. FACT_ESCALATIONS  (from data/clean/ticket_escalations.csv, deriving escalated_date_key from escalated_at)

-- -----------------------------------------------------------------------------
-- Step 3: Post-Load Verification Queries
-- -----------------------------------------------------------------------------
SELECT 'DIM_DATE'         AS table_name, COUNT(*) AS row_cnt FROM DIM_DATE
UNION ALL
SELECT 'DIM_DEPARTMENT'   AS table_name, COUNT(*) AS row_cnt FROM DIM_DEPARTMENT
UNION ALL
SELECT 'DIM_CATEGORY'     AS table_name, COUNT(*) AS row_cnt FROM DIM_CATEGORY
UNION ALL
SELECT 'DIM_SLA_POLICY'   AS table_name, COUNT(*) AS row_cnt FROM DIM_SLA_POLICY
UNION ALL
SELECT 'DIM_AGENT'        AS table_name, COUNT(*) AS row_cnt FROM DIM_AGENT
UNION ALL
SELECT 'FACT_TICKETS'     AS table_name, COUNT(*) AS row_cnt FROM FACT_TICKETS
UNION ALL
SELECT 'FACT_ESCALATIONS' AS table_name, COUNT(*) AS row_cnt FROM FACT_ESCALATIONS;
