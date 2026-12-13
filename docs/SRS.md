# Software Requirements Specification (SRS)
## Smart IT Help-Desk Ticket Analysis and SLA Monitoring Dashboard

**Version:** 1.0  
**Project Slug:** `SmartITHelpDeskTicketAnalysis_2500320100191_AnchalKushwaha`  
**Domain:** Operations, IT and Supply Chain

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, non-functional, data, and acceptance requirements for the **Smart IT Help-Desk Ticket Analysis and SLA Monitoring Dashboard**. It serves as the engineering blueprint ensuring consistency across synthetic data generation, Python ETL cleaning, Oracle database modeling, exploratory notebooks, Power BI reporting, and the Streamlit interactive web dashboard.

### 1.2 Scope
The system covers end-to-end batch analytics for 24 months of IT service desk operations (`2024-01-01` to `2025-12-31`), encompassing 6 relational tables (`tickets`, `ticket_escalations`, `departments`, `categories`, `sla_policies`, `agents`), controlled data-quality anomaly injection and audit logging, star-schema SQL warehousing, statistical/visual analysis, and multi-channel dashboarding.

### 1.3 Objectives
- Standardize data ingestion and cleaning with transparent audit trails (`data_quality_log.csv` matched against `injected_issues_manifest.csv`).
- Enforce consistent KPI definitions and zero-division-safe calculations across SQL, Python, DAX, and Streamlit.
- Deliver actionable operational insights on SLA bottlenecks, reassignment friction, shift congestion, and category complexity.

### 1.4 Intended Audience
- **Data Analytics Students & Evaluators:** Reviewing methodology, SQL proficiency, Python rigor, and reproducibility.
- **IT Operations & Service Desk Managers:** Monitoring SLA compliance, agent tier loads, and escalation hotspots.
- **BI & Data Engineers:** Inspecting the star schema, ETL scripts, and Power BI/Streamlit deployment architecture.

---

## 2. Overall Description

### 2.1 User Roles

| Role | Description | Primary Interactions |
| :--- | :--- | :--- |
| **Data Analyst** | Executes data generation, cleaning, EDA notebook, SQL queries, and KPI validation. | Runs `scripts/*.py`, inspects `reports/data_quality_log.csv`, maintains `notebooks/`. |
| **IT Operations Decision-Maker** | Service Desk Lead / IT Director evaluating SLA health, peak load windows, and team bottlenecks. | Interacts with Streamlit filters (`app/streamlit_app.py`) and Power BI 3-page report. |
| **Academic / Technical Evaluator** | Audits reproducibility, code structure, SQL correctness, documentation, and ethical compliance. | Reviews `docs/`, executes scripts end-to-end, verifies KPI consistency. |

### 2.2 System Environment
- **OS:** Windows 10/11 (compatible with macOS/Linux via relative paths).
- **Runtime:** Python 3.11+ (`pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `streamlit`, `scikit-learn`, `jupyter`).
- **Database Target:** Oracle Database 19c/21c+ compatible SQL (`NUMBER`, `VARCHAR2`, `DATE`, `TIMESTAMP`).
- **BI & Web Tools:** Microsoft Power BI Desktop (DAX & Star Schema model) and Streamlit (`1.40+`).

### 2.3 Assumptions, Dependencies, and Constraints
- **Assumptions:** Data represents internal corporate IT support at a fictional enterprise (NexaCore Technologies); SLA targets are fixed per priority tier in `sla_policies.csv`.
- **Dependencies:** Relative file paths require executing scripts/apps from the repository root (`SmartITHelpDeskTicketAnalysis_2500320100191_AnchalKushwaha/`).
- **Constraints:** Live Oracle Database and Power BI Desktop may not be installed on every evaluation machine; therefore, Oracle SQL scripts must be self-contained and cleanly documented, and Power BI deliverables must include clean CSV exports, `.dax` measures, and exact step-by-step build instructions.

---

## 3. Functional Requirements

| ID | Category | Description | Priority |
| :--- | :--- | :--- | :--- |
| **FR1** | Data Generation | The system shall generate 6 interconnected CSV tables in `data/raw/` spanning 24 months (`>= 15,000` base tickets) using a fixed random seed (`42`) and configurable parameters at the top of `scripts/generate_data.py`. | High |
| **FR2** | Anomaly Injection | The generator shall inject at least 8 controlled data-quality defects (duplicates, missing values, inconsistent labels, invalid categories, mixed date formats, negative durations, impossible numeric values, orphan FKs, inconsistent flags) while preserving legitimately null unresolved records, and log totals to `reports/injected_issues_manifest.csv`. | High |
| **FR3** | Data Ingestion & Cleaning | `scripts/clean_data.py` shall ingest all raw CSVs, audit and remediate each injected defect without silent deletions, preserve legitimately open/cancelled nulls, enforce referential integrity, and output clean CSVs to `data/clean/` and an audit log to `reports/data_quality_log.csv`. | High |
| **FR4** | Database Storage | `sql/oracle_schema.sql` and `sql/oracle_load.sql` shall define an Oracle star schema (`FACT_TICKETS`, `FACT_ESCALATIONS`, `DIM_DATE`, `DIM_DEPARTMENT`, `DIM_CATEGORY`, `DIM_SLA_POLICY`, `DIM_AGENT`) with PKs, FKs, `CHECK` constraints, and indexes. | High |
| **FR5** | SQL Analysis | `sql/oracle_queries.sql` and `sql/oracle_views.sql` shall provide at least 10 Oracle-compatible analytical queries using `JOIN`, `LEFT JOIN`, `CASE WHEN`, `GROUP BY`, `HAVING`, subqueries, CTEs, `RANK()`, `ROW_NUMBER()`, and `LAG()`. | High |
| **FR6** | KPI Calculation | `scripts/analyze_data.py` shall compute at least 10 well-defined KPIs from `data/clean/` with zero-division guards and save structured metrics to `reports/kpis.json`. | High |
| **FR7** | Visualization | `scripts/analyze_data.py` shall export at least 6 readable, titled, labeled analytical charts to `reports/charts/` plus an optional clearly labeled ML SLA-breach baseline evaluation chart. | High |
| **FR8** | Notebook Analysis | `notebooks/Smart_IT_HelpDesk_Ticket_Analysis_Analysis.ipynb` shall execute end-to-end with markdown explanations before every code cell, covering inspection, cleaning verification, EDA, KPIs, visuals, and insights. | Medium |
| **FR9** | Interactive Dashboard Filtering | `app/streamlit_app.py` shall provide sidebar filters (date range, priority, category, department/city, channel, status) that dynamically recompute all KPI cards, Plotly charts, computed insight narratives, and downloadable CSV tables, handling empty filter selections gracefully. | High |
| **FR10** | Report & BI Export | The project shall include DAX measures (`powerbi/measures.dax`), Power BI setup instructions (`powerbi/powerbi_setup_guide.md`), business insights (`docs/insights.md`), and a final presentation (`docs/presentation.md`). | Medium |

---

## 4. Non-Functional Requirements

| ID | Attribute | Requirement | Measurement Method | Expected Standard |
| :--- | :--- | :--- | :--- | :--- |
| **NFR1** | Performance | Data generation, cleaning, and KPI/chart generation must execute promptly on standard student hardware. | Wall-clock timing of `generate_data.py`, `clean_data.py`, `analyze_data.py`. | `< 30 seconds` per script (`< 2 minutes` total pipeline). |
| **NFR2** | Reproducibility | Re-running the pipeline from scratch must yield identical datasets, KPIs, and logs. | Diff output of two consecutive runs with `RANDOM_SEED = 42`. | `100%` deterministic row counts and KPI values. |
| **NFR3** | Data Accuracy | Cleaning must catch and log all injected quality anomalies without corrupting valid records or treating `NULL` as `0`. | Cross-check `reports/data_quality_log.csv` vs. `reports/injected_issues_manifest.csv`. | `100%` of injected issue types accounted for; `0` orphan FKs in `data/clean/`. |
| **NFR4** | Reliability / Fault Tolerance | Streamlit dashboard must not crash on empty filter combinations or zero-denominator slices. | Manual test selecting impossible filter combinations (e.g., cancelled + SLA met). | Clean warning message displayed; zero tracebacks. |
| **NFR5** | Maintainability | Code must use modular functions, clear variable names, relative paths, and inline comments. | Code review & directory compliance check. | PEP 8 readable style; zero hardcoded absolute paths. |
| **NFR6** | Usability | Charts and dashboards must use accessible color palettes, clear legends, units, and concise labels. | Visual inspection of `reports/charts/*.png` and Streamlit UI. | No overlapping labels; coherent `.streamlit/config.toml` theme. |
| **NFR7** | Data Privacy & Ethics | Dataset must contain zero real PII, and agent analytics must carry non-punitive fairness disclaimers. | Audit of `agents.csv`, `tickets.csv`, `docs/insights.md`. | `0` real personal records; explicit synthetic & fairness notice present. |

---

## 5. Data Requirements
The system manages 6 relational CSV tables stored in `data/raw/` (with controlled defects) and `data/clean/` (validated and standardized):
1. `departments.csv` (`department_id`, `department_name`, `business_unit`, `location_city`, `criticality_tier`, `headcount`)
2. `categories.csv` (`category_id`, `category_name`, `subcategory_name`, `default_team`, `complexity_weight`)
3. `sla_policies.csv` (`sla_policy_id`, `priority`, `response_target_mins`, `resolution_target_hrs`, `business_hours_only`, `escalation_threshold_pct`)
4. `agents.csv` (`agent_id`, `agent_name`, `support_tier`, `primary_team`, `shift_window`, `experience_years`, `certification_level`, `is_active`)
5. `tickets.csv` (`ticket_id`, `created_at`, `first_response_at`, `resolved_at`, `closed_at`, `department_id`, `category_id`, `sla_policy_id`, `agent_id`, `priority`, `channel`, `status`, `first_response_mins`, `resolution_time_hrs`, `sla_response_met`, `sla_resolution_met`, `sla_breach_flag`, `first_contact_resolution`, `reopened_flag`, `reassignment_count`, `csat_score`)
6. `ticket_escalations.csv` (`escalation_id`, `ticket_id`, `from_tier`, `to_tier`, `escalated_at`, `escalation_reason`, `escalated_by_agent_id`, `handoff_delay_mins`)

---

## 6. Acceptance Criteria
1. All 6 raw CSVs exist in `data/raw/`, and `reports/injected_issues_manifest.csv` lists >= 8 distinct injected defect types.
2. `scripts/clean_data.py` runs with exit code `0`, writes 6 clean CSVs to `data/clean/`, and produces `reports/data_quality_log.csv` reconciling all injected defects.
3. `docs/data_dictionary.md` and `docs/data_dictionary.csv` document every column across all 6 tables.
4. `sql/` scripts (`oracle_schema.sql`, `oracle_load.sql`, `oracle_queries.sql`, `oracle_views.sql`) contain valid Oracle syntax and >= 10 analytical queries.
5. `scripts/analyze_data.py` outputs `reports/kpis.json` (>= 10 KPIs) and >= 6 charts in `reports/charts/`.
6. `notebooks/Smart_IT_HelpDesk_Ticket_Analysis_Analysis.ipynb` executes cleanly from top to bottom with populated outputs.
7. `app/streamlit_app.py` launches cleanly, dynamically updates KPIs/charts/insights on filter changes, handles empty filters safely, and includes a CSV download button.
8. `README.md`, `requirements.txt`, `.gitignore`, `docs/insights.md`, `docs/presentation.md`, and `powerbi/` deliverables are complete and verified against actual computed outputs.
