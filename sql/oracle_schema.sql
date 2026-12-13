-- =============================================================================
-- Oracle Star Schema DDL: Smart IT Help-Desk Ticket Analysis & SLA Monitoring
-- Target RDBMS: Oracle Database 19c / 21c+
-- Naming Convention: DIM_<ENTITY> and FACT_<ENTITY>
-- =============================================================================

-- Drop existing tables safely (run in dependency order if re-creating)
-- DROP TABLE FACT_ESCALATIONS CASCADE CONSTRAINTS;
-- DROP TABLE FACT_TICKETS CASCADE CONSTRAINTS;
-- DROP TABLE DIM_DATE CASCADE CONSTRAINTS;
-- DROP TABLE DIM_AGENT CASCADE CONSTRAINTS;
-- DROP TABLE DIM_SLA_POLICY CASCADE CONSTRAINTS;
-- DROP TABLE DIM_CATEGORY CASCADE CONSTRAINTS;
-- DROP TABLE DIM_DEPARTMENT CASCADE CONSTRAINTS;

-- -----------------------------------------------------------------------------
-- 1. DIM_DATE (Role-Playing Calendar Dimension: 2024-01-01 to 2025-12-31)
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_DATE (
    date_key         NUMBER(8)     PRIMARY KEY, -- YYYYMMDD surrogate key
    full_date        DATE          NOT NULL UNIQUE,
    year_num         NUMBER(4)     NOT NULL,
    quarter_num      NUMBER(1)     NOT NULL CHECK (quarter_num BETWEEN 1 AND 4),
    year_quarter     VARCHAR2(7)   NOT NULL,    -- e.g., '2024-Q1'
    month_num        NUMBER(2)     NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    year_month       VARCHAR2(7)   NOT NULL,    -- e.g., '2024-01'
    month_name       VARCHAR2(15)  NOT NULL,
    day_of_month     NUMBER(2)     NOT NULL CHECK (day_of_month BETWEEN 1 AND 31),
    day_of_week_num  NUMBER(1)     NOT NULL CHECK (day_of_week_num BETWEEN 1 AND 7),
    day_name         VARCHAR2(12)  NOT NULL,
    is_weekend       CHAR(1)       NOT NULL CHECK (is_weekend IN ('Y', 'N'))
);

-- -----------------------------------------------------------------------------
-- 2. DIM_DEPARTMENT
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_DEPARTMENT (
    department_id    VARCHAR2(10)  PRIMARY KEY,
    department_name  VARCHAR2(50)  NOT NULL,
    business_unit    VARCHAR2(30)  NOT NULL,
    location_city    VARCHAR2(30)  NOT NULL,
    criticality_tier VARCHAR2(10)  NOT NULL CHECK (criticality_tier IN ('Tier 1', 'Tier 2', 'Tier 3')),
    headcount        NUMBER(6)     NOT NULL CHECK (headcount > 0)
);

-- -----------------------------------------------------------------------------
-- 3. DIM_CATEGORY
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_CATEGORY (
    category_id       VARCHAR2(10)  PRIMARY KEY,
    category_name     VARCHAR2(40)  NOT NULL,
    subcategory_name  VARCHAR2(50)  NOT NULL,
    default_team      VARCHAR2(30)  NOT NULL,
    complexity_weight NUMBER(4,2)   NOT NULL CHECK (complexity_weight BETWEEN 0.50 AND 3.00)
);

-- -----------------------------------------------------------------------------
-- 4. DIM_SLA_POLICY
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_SLA_POLICY (
    sla_policy_id            VARCHAR2(10) PRIMARY KEY,
    priority                 VARCHAR2(20) NOT NULL CHECK (priority IN ('P1 - Critical', 'P2 - High', 'P3 - Medium', 'P4 - Low')),
    response_target_mins     NUMBER(6)    NOT NULL CHECK (response_target_mins > 0),
    resolution_target_hrs    NUMBER(6,1)  NOT NULL CHECK (resolution_target_hrs > 0),
    business_hours_only      CHAR(1)      NOT NULL CHECK (business_hours_only IN ('Y', 'N')),
    escalation_threshold_pct NUMBER(3)    NOT NULL CHECK (escalation_threshold_pct BETWEEN 50 AND 100)
);

-- -----------------------------------------------------------------------------
-- 5. DIM_AGENT
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_AGENT (
    agent_id            VARCHAR2(10)  PRIMARY KEY,
    agent_name          VARCHAR2(60)  NOT NULL,
    support_tier        VARCHAR2(5)   NOT NULL CHECK (support_tier IN ('L1', 'L2', 'L3')),
    primary_team        VARCHAR2(30)  NOT NULL,
    shift_window        VARCHAR2(25)  NOT NULL,
    experience_years    NUMBER(4,1)   NOT NULL CHECK (experience_years >= 0),
    certification_level VARCHAR2(20)  NOT NULL CHECK (certification_level IN ('Foundational', 'Intermediate', 'Expert')),
    is_active           CHAR(1)       NOT NULL CHECK (is_active IN ('Y', 'N'))
);

-- -----------------------------------------------------------------------------
-- 6. FACT_TICKETS (Primary Fact Table - Grain: 1 row per unique ticket)
--    Role-playing FKs to DIM_DATE: created_date_key, resolved_date_key
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_TICKETS (
    ticket_id                VARCHAR2(20)  PRIMARY KEY,
    created_at               TIMESTAMP     NOT NULL,
    first_response_at        TIMESTAMP     NULL,
    resolved_at              TIMESTAMP     NULL,
    closed_at                TIMESTAMP     NULL,
    created_date_key         NUMBER(8)     NOT NULL,
    resolved_date_key        NUMBER(8)     NULL,
    department_id            VARCHAR2(10)  NOT NULL,
    category_id              VARCHAR2(10)  NOT NULL,
    sla_policy_id            VARCHAR2(10)  NOT NULL,
    agent_id                 VARCHAR2(10)  NULL,
    priority                 VARCHAR2(20)  NOT NULL CHECK (priority IN ('P1 - Critical', 'P2 - High', 'P3 - Medium', 'P4 - Low')),
    channel                  VARCHAR2(25)  NOT NULL CHECK (channel IN ('Self-Service Portal', 'Email', 'Phone', 'Teams/Slack Bot', 'Walk-in', 'Unknown')),
    status                   VARCHAR2(20)  NOT NULL CHECK (status IN ('Closed', 'Resolved', 'In Progress', 'Pending Vendor', 'Open', 'Cancelled', 'Unknown')),
    first_response_mins      NUMBER(8,2)   NULL CHECK (first_response_mins >= 0),
    resolution_time_hrs      NUMBER(8,2)   NULL CHECK (resolution_time_hrs > 0),
    sla_response_met         CHAR(1)       NULL CHECK (sla_response_met IN ('Y', 'N')),
    sla_resolution_met       CHAR(1)       NULL CHECK (sla_resolution_met IN ('Y', 'N')),
    sla_breach_flag          CHAR(1)       NULL CHECK (sla_breach_flag IN ('Y', 'N')),
    first_contact_resolution CHAR(1)       NULL CHECK (first_contact_resolution IN ('Y', 'N')),
    reopened_flag            CHAR(1)       NOT NULL CHECK (reopened_flag IN ('Y', 'N')),
    reassignment_count       NUMBER(3)     NULL CHECK (reassignment_count >= 0),
    csat_score               NUMBER(1)     NULL CHECK (csat_score BETWEEN 1 AND 5),
    CONSTRAINT fk_tkt_created_dt  FOREIGN KEY (created_date_key)  REFERENCES DIM_DATE(date_key),
    CONSTRAINT fk_tkt_resolved_dt FOREIGN KEY (resolved_date_key) REFERENCES DIM_DATE(date_key),
    CONSTRAINT fk_tkt_dept        FOREIGN KEY (department_id)     REFERENCES DIM_DEPARTMENT(department_id),
    CONSTRAINT fk_tkt_cat         FOREIGN KEY (category_id)       REFERENCES DIM_CATEGORY(category_id),
    CONSTRAINT fk_tkt_sla         FOREIGN KEY (sla_policy_id)     REFERENCES DIM_SLA_POLICY(sla_policy_id),
    CONSTRAINT fk_tkt_agent       FOREIGN KEY (agent_id)          REFERENCES DIM_AGENT(agent_id)
);

-- -----------------------------------------------------------------------------
-- 7. FACT_ESCALATIONS (Secondary Fact Table - Grain: 1 row per escalation)
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_ESCALATIONS (
    escalation_id         VARCHAR2(20) PRIMARY KEY,
    ticket_id             VARCHAR2(20) NOT NULL,
    from_tier             VARCHAR2(5)  NOT NULL CHECK (from_tier IN ('L1', 'L2')),
    to_tier               VARCHAR2(5)  NOT NULL CHECK (to_tier IN ('L2', 'L3')),
    escalated_at          TIMESTAMP    NOT NULL,
    escalated_date_key    NUMBER(8)    NOT NULL,
    escalation_reason     VARCHAR2(40) NOT NULL,
    escalated_by_agent_id VARCHAR2(10) NOT NULL,
    handoff_delay_mins    NUMBER(6,1)  NOT NULL CHECK (handoff_delay_mins >= 0),
    CONSTRAINT fk_esc_ticket   FOREIGN KEY (ticket_id)             REFERENCES FACT_TICKETS(ticket_id),
    CONSTRAINT fk_esc_date     FOREIGN KEY (escalated_date_key)    REFERENCES DIM_DATE(date_key),
    CONSTRAINT fk_esc_agent    FOREIGN KEY (escalated_by_agent_id) REFERENCES DIM_AGENT(agent_id)
);

-- -----------------------------------------------------------------------------
-- Indexes for Analytical Query & Star-Join Performance
-- -----------------------------------------------------------------------------
CREATE INDEX idx_tkt_created_dt   ON FACT_TICKETS(created_date_key);
CREATE INDEX idx_tkt_resolved_dt  ON FACT_TICKETS(resolved_date_key);
CREATE INDEX idx_tkt_dept         ON FACT_TICKETS(department_id);
CREATE INDEX idx_tkt_cat          ON FACT_TICKETS(category_id);
CREATE INDEX idx_tkt_sla          ON FACT_TICKETS(sla_policy_id);
CREATE INDEX idx_tkt_agent        ON FACT_TICKETS(agent_id);
CREATE INDEX idx_tkt_status_breach ON FACT_TICKETS(status, sla_breach_flag);
CREATE INDEX idx_esc_ticket       ON FACT_ESCALATIONS(ticket_id);
CREATE INDEX idx_esc_date         ON FACT_ESCALATIONS(escalated_date_key);
