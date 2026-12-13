# Problem Definition: Smart IT Help-Desk Ticket Analysis and SLA Monitoring Dashboard

**Domain:** Operations, IT and Supply Chain  
**Project Slug:** `SmartITHelpDeskTicketAnalysis_2500320100008_AnchalKushwaha`

---

## 1. Problem Statement
NexaCore Technologies processes thousands of internal IT support tickets across multiple regional offices, yet recurring SLA breaches, uneven tier workloads, and frequent ticket reassignments disrupt employee productivity and inflate operational costs. Without a unified, quality-assured analytical pipeline connecting raw ticket logs, SLA targets, escalation events, and agent shifts, IT Operations lacks visibility into which categories, priorities, intake channels, and time windows drive resolution delays. This project builds an end-to-end data analytics and SLA monitoring solution—spanning automated data cleaning, Oracle star-schema modeling, SQL querying, Python visualization, Power BI reporting, and an interactive Streamlit dashboard—to quantify SLA compliance drivers and support evidence-based capacity planning.

---

## 2. Measurable Project Objectives
1. **Build a Reproducible Data Quality Pipeline:** Generate a 24-month synthetic multi-table IT help-desk dataset (15,000+ base tickets across 6 relational tables) with 9 controlled data-quality defects, and implement a Python cleaning pipeline (`scripts/clean_data.py`) that logs 100% of detected anomalies, maintains referential integrity, and preserves legitimately open/unresolved tickets without fabricating durations.
2. **Design and Query an Enterprise Star Schema:** Model an Oracle-compatible relational star schema (`FACT_TICKETS`, `FACT_ESCALATIONS`, `DIM_DATE`, `DIM_DEPARTMENT`, `DIM_CATEGORY`, `DIM_SLA_POLICY`, `DIM_AGENT`) with primary/foreign keys, `CHECK` constraints, and at least 10 analytical SQL queries covering trends, rankings, CTEs, and window functions.
3. **Quantify SLA Compliance and Operational Drivers:** Compute 10+ standardized KPIs (including SLA Breach Rate, First-Response Compliance, Mean/Median Resolution Hours, FCR Rate, Escalation Rate, and Avg CSAT) in `reports/kpis.json` and produce at least 6 publication-grade charts plus a clearly labeled synthetic SLA-breach risk baseline model.
4. **Deliver Decision-Ready Interactive Dashboards:** Deploy a multi-page interactive Streamlit web dashboard (`app/streamlit_app.py`) with dynamic filtering and empty-state safety, alongside a 3-page Power BI specification, complete documentation, and reproducible Jupyter analysis.

---

## 3. Key Business Questions
1. **Volume & Category Distribution:** What is the overall ticket volume across the 24-month window, and how is workload distributed across the 5 IT categories, 12 subcategories, and 5 intake channels?
2. **Primary Rate & Segment Comparison:** What are the overall SLA Breach Rate (%) and First-Response vs. Resolution Compliance Rates (%), and how do they vary across priority tiers (`P1`–`P4`), regional hubs, and departments?
3. **Temporal Trend & Seasonality:** How do monthly ticket arrivals, resolution durations, and SLA breach rates evolve over the 24 months (2024–2025), and which months, days of the week, and shift windows exhibit peak congestion?
4. **Operational Drivers & Relationships:** To what extent do ticket reassignments (`reassignment_count`), tier escalations (`L1→L2→L3`), category complexity, and night/weekend coverage drive longer resolution times, higher SLA breaches, and lower CSAT scores?
5. **Top & Bottom Performers:** Which support agents, primary teams, and support tiers rank at the top and bottom in SLA Resolution Compliance, First Contact Resolution (FCR), and CSAT—controlling for ticket volume and complexity?

---

## 4. Project Scope and Limitations
### Scope
- **Time Horizon:** 24 consecutive months (`2024-01-01` to `2025-12-31`).
- **Entities Covered:** 15,000 unique IT help-desk tickets, ~3,800 escalation events, 8 corporate departments across 6 Indian cities, 12 IT subcategories, 4 SLA policy tiers, and 32 L1/L2/L3 support agents.
- **Technical Stack:** Python (Pandas, NumPy, Matplotlib, Seaborn, Plotly, Scikit-learn), Jupyter Notebook, Oracle SQL, Power BI (DAX + data model), Streamlit, and Git/GitHub documentation.

### Limitations
- **Synthetic Data Boundary:** All records are synthetically generated using a fixed seed (`42`) to model realistic enterprise patterns and controlled data-quality defects; insights reflect engineered relationships rather than empirical corporate data.
- **No Real-Time ITSM Connector:** The pipeline processes batch CSV exports rather than live ServiceNow/Jira webhooks.
- **Power BI Environment:** If Power BI Desktop is unavailable in the Linux/Windows execution sandbox, the `.pbix` binary cannot be compiled headlessly; instead, Power BI-ready clean CSVs, full DAX measure scripts, and exact build instructions are delivered.
- **Oracle Execution:** Oracle SQL scripts adhere strictly to Oracle Database syntax (`NUMBER`, `VARCHAR2`, `DATE`, `CHECK`, `MEDIAN`, `LAG`, `RANK`) and are verified statically unless a live Oracle instance is configured locally.

---

## 5. Measurable KPIs (Counts Separated from Rates; Zero-Division Safe)

| KPI ID | KPI Name | Type | Formula | Numerator | Denominator | Period | Zero-Division / Null Handling |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **KPI-01** | Total Tickets | Count | `COUNT(ticket_id)` | Valid unique tickets created | N/A | Full 24m / Filtered | Returns `0` if empty filter |
| **KPI-02** | Completed Tickets (Resolved/Closed) | Count | `COUNT(ticket_id)` where `status IN ('Resolved','Closed')` | Completed tickets | N/A | Full 24m / Filtered | Returns `0` if empty |
| **KPI-03** | Active / Unresolved Backlog | Count | `COUNT(ticket_id)` where `status IN ('Open','In Progress','Pending Vendor')` | Unresolved non-cancelled tickets | N/A | Point-in-time / Filtered | Returns `0` if empty |
| **KPI-04** | SLA Resolution Compliance Rate (%) | Rate | `(Num / Den) * 100` | Tickets with `sla_resolution_met = 'Y'` | Tickets where `sla_resolution_met IS NOT NULL` | Full 24m / Monthly | Returns `NULL`/`None` if `Den = 0`; excludes Open/Pending/Cancelled |
| **KPI-05** | SLA Overall Breach Rate (%) | Rate | `(Num / Den) * 100` | Tickets with `sla_breach_flag = 'Y'` | Tickets where `sla_breach_flag IS NOT NULL` | Full 24m / Monthly | Returns `NULL`/`None` if `Den = 0`; breach if response OR resolution missed |
| **KPI-06** | SLA First-Response Compliance Rate (%) | Rate | `(Num / Den) * 100` | Tickets with `sla_response_met = 'Y'` | Tickets where `sla_response_met IS NOT NULL` | Full 24m / Monthly | Returns `NULL`/`None` if `Den = 0` |
| **KPI-07** | Mean & Median Resolution Time (hrs) | Duration | `AVG(resolution_time_hrs)`, `MEDIAN(resolution_time_hrs)` | Sum of valid resolution hours | Count of non-null `resolution_time_hrs` | Full 24m / Segment | Excludes `NULL` durations (never replaces missing with `0`) |
| **KPI-08** | Mean First-Response Time (mins) | Duration | `AVG(first_response_mins)` | Sum of valid response minutes | Count of non-null `first_response_mins` | Full 24m / Segment | Excludes `NULL` unresponded tickets |
| **KPI-09** | First Contact Resolution (FCR) Rate (%) | Rate | `(Num / Den) * 100` | Tickets with `first_contact_resolution = 'Y'` | Tickets where `first_contact_resolution IS NOT NULL` | Full 24m / Segment | Returns `NULL`/`None` if `Den = 0` |
| **KPI-10** | Escalation Rate (%) & Reopen Rate (%) | Rate | `Escalation = (Esc_Tickets / Total_Tickets) * 100`; `Reopen = (Reopened / Completed) * 100` | Distinct escalated tickets / Reopened completed tickets | Total tickets / Completed tickets | Full 24m / Segment | `NULLIF(Den, 0)` in SQL and conditional check in Python/DAX |
| **KPI-11** | Average CSAT Score (1–5) | Rating | `AVG(csat_score)` | Sum of non-null CSAT ratings | Count of surveyed tickets (`csat_score IS NOT NULL`) | Full 24m / Segment | Excludes non-responded tickets (`NULL != 0`) |
| **KPI-12** | Month-over-Month Volume Growth (%) | Growth Rate | `((Vol_t - Vol_{t-1}) / Vol_{t-1}) * 100` | `Vol_t - Vol_{t-1}` | `Vol_{t-1}` (`NULLIF(Vol_{t-1}, 0)`) | Monthly | `NULL` for first month or zero prior volume |
