# Final Project Presentation
## Smart IT Help-Desk Ticket Analysis and SLA Monitoring Dashboard

**Presenter:** Anchal Kushwaha (Roll No. `2500320100191`)  
**Program:** B.Tech 2nd Year — Data Analytics  
**Domain:** Operations, IT and Supply Chain  
**Project Slug:** `SmartITHelpDeskTicketAnalysis_2500320100191_AnchalKushwaha`

---

### Slide 1: Title & Executive Context
- **Title:** Smart IT Help-Desk Ticket Analysis and SLA Monitoring Dashboard
- **Context:** Fictional enterprise **NexaCore Technologies** (~4,500 employees across 6 Indian hubs) operating a 3-Tier IT Service Desk (`L1`, `L2`, `L3`) over 24 months (`2024–2025`).
- **Objective:** Deliver an end-to-end, reproducible analytics system covering synthetic data engineering, data quality remediation, Oracle star-schema warehousing, Python EDA, Power BI specification, and an interactive Streamlit dashboard.
- *Speaker Note:* Emphasize that this goes beyond a standalone chart—it integrates raw log auditing, relational data modeling, SQL, Python, BI, and web deployment.

---

### Slide 2: Problem Statement & Business Questions
- **Problem:** Recurring SLA breaches, uneven tier workloads, and ticket "ping-pong" (reassignments) disrupt operations while raw ticket logs suffer from formatting, missing, and orphan-key defects.
- **5 Core Business Questions:**
  1. How is ticket volume distributed across IT categories and intake channels?
  2. What are the SLA breach and compliance rates across `P1`–`P4` priorities and hubs?
  3. How do arrivals and breach rates trend across 24 months, days, and shift windows?
  4. How strongly do reassignments, escalations, and channels drive delays and CSAT drops?
  5. How do teams and agents compare once normalized for queue complexity?

---

### Slide 3: End-to-End Architecture & Tech Stack
- **Pipeline Flow:**
  1. `scripts/generate_data.py` (`seed=42`) -> 6 raw CSVs in `data/raw/` + `reports/injected_issues_manifest.csv`
  2. `scripts/clean_data.py` -> 6 clean CSVs in `data/clean/` + `reports/data_quality_log.csv`
  3. `sql/` -> Oracle Star Schema (`FACT_TICKETS`, `FACT_ESCALATIONS`, 5 `DIM_*` tables, 12 queries, 4 views)
  4. `scripts/analyze_data.py` -> `reports/kpis.json`, 8 PNG charts, stretch ML baseline
  5. `notebooks/` -> Executed 16-section Jupyter Notebook
  6. `powerbi/` & `app/streamlit_app.py` -> 3-page BI spec (DAX) + live interactive web dashboard

---

### Slide 4: Data Generation & Controlled Quality Audit
- **Scale:** `15,120` raw tickets -> **`14,985` cleaned tickets** (`120` duplicates removed, `15` orphan `DEPT-99` rows excluded); `5,296` raw escalations -> **`5,282` cleaned escalations**.
- **9 Defect Categories Remediated:** Mixed date formats (`260`), flag encodings (`420`), noisy priority/channel/category labels (`312` + `75` recovered priorities), invalid status/channel (`45`), negative/inverted durations (`65`), impossible numeric outliers (`55`), missing channels (`95`), orphan FKs (`44`), and duplicates (`120`).
- **Integrity Preserved:** `1,989` legitimately unresolved/cancelled rows kept `NULL` outcomes (never imputed as `0`); `0` orphan FKs remain.

---

### Slide 5: Oracle Star Schema & SQL Analytics
- **Dual-Fact Star Schema:** `FACT_TICKETS` (ticket grain) + `FACT_ESCALATIONS` (escalation event grain) joined to `DIM_DATE` (role-playing), `DIM_DEPARTMENT`, `DIM_CATEGORY`, `DIM_SLA_POLICY`, and `DIM_AGENT`.
- **12 Oracle SQL Queries & 4 Views:** Demonstrates `JOIN`, `LEFT JOIN`, `CASE WHEN`, `GROUP BY`/`HAVING`, `MEDIAN()`, CTEs, scalar subqueries, `RANK()`, `ROW_NUMBER()`, `LAG()`, and `NULLIF()` zero-division guards.

---

### Slide 6: Executive KPI Snapshot (24 Months)
| Metric | Value | Notes |
| :--- | :---: | :--- |
| **Total Tickets (Clean)** | `14,985` | `12,974` completed / `1,666` active backlog |
| **SLA Overall Breach Rate** | `36.27%` | `4,687` breached out of `12,923` evaluated |
| **First-Response SLA Compliance** | `84.31%` | Mean `76.60 mins` (Median `59.12 mins`) |
| **Resolution SLA Compliance** | `73.96%` | Mean `20.88 hrs` (Median `16.20 hrs`) |
| **First Contact Resolution (FCR)** | `55.79%` | Escalation Rate: `31.42%` (`5,282` events) |
| **Average CSAT Score** | `4.06 / 5.0` | `8,389` post-resolution survey responses |

---

### Slide 7: Trend & Seasonality Insights
- **Chart Reference:** `reports/charts/01_monthly_volume_and_sla_breach_trend.png` & `06_priority_category_and_shift_heatmaps.png`
- **Key Findings:**
  - **Peak Month:** **July 2025** reached `748` tickets and pushed SLA breach rate to **`42.35%`**.
  - **Shift & Weekend Gap:** Night arrivals (`22:00–05:59`) suffer **`51.11%`** breach rate (vs. `35.21%` daytime); weekend tickets hit **`47.34%`** breach rate (vs. `35.21%` weekdays).

---

### Slide 8: Priority, Category & Channel Bottlenecks
- **Chart Reference:** `reports/charts/02_category_distribution_and_breach_rate.png` & `03_sla_breach_rate_by_priority_and_channel.png`
- **Key Findings:**
  - `P1 - Critical` (`69.28%` breach) and `P2 - High` (`64.04%` breach) miss tight `4h`/`8h` targets despite rapid `12.59m`/`24.23m` initial responses.
  - `Cloud & Infrastructure` (`76.45%` breach) and `Network & VPN` (`57.55%` breach) drive disproportionate delays despite representing only `23.25%` of total tickets.
  - `Email` intake (`51.87%` breach, `111.35m` avg response) breaches more than twice as often as `Phone` (`25.68%`).

---

### Slide 9: The Reassignment "Ping-Pong" Effect & Stretch ML Baseline
- **Chart Reference:** `reports/charts/07_reassignment_escalation_friction.png` & `08_ml_sla_breach_baseline_stretch.png`
- **Ping-Pong Impact:**
  - `0` reassignments -> `29.40%` breach, `18.88 hrs`, `4.31` CSAT
  - `2` reassignments -> `57.53%` breach, `26.87 hrs`, `3.28` CSAT
  - `3` reassignments -> `61.45%` breach, `31.46 hrs`, `3.25` CSAT
- **Stretch ML Baseline (Synthetic Associations Only):** Class-weighted `RandomForestClassifier` on `3,201` test rows achieves **Precision `0.795`**, **Recall `0.822`**, **F1 `0.808`**, and **ROC-AUC `0.927`**—used strictly for queue routing insights, never individual scoring.

---

### Slide 10: Interactive Streamlit & Power BI Dashboards
- **Streamlit Web App (`app/streamlit_app.py`):** 5 navigation views, 6 live sidebar filters (date + 5 dimensions), dynamic KPI cards, Plotly combo/bar/box/heatmap charts, live-computed insight narrative, empty-filter safety, and CSV export.
- **Power BI Specification (`powerbi/`):** 3-page executive layout (*Executive Overview*, *Performance & Drivers*, *Segments & Details*) with `20+` DAX measures in `powerbi/measures.dax` and full build instructions.

---

### Slide 11: Recommendations & Operational Improvements
1. **Shift-Left Email Intake:** Migrate unstructured `Email` tickets to structured `Self-Service Portal` / `Teams/Slack Bot` forms.
2. **Automated P1/P2 Swarming:** Trigger L2/L3 joint swarming at 50% SLA elapsed on Cloud & Network queues.
3. **L1 Runbooks & Permission Expansion:** Address the `1,127` `Missing Permissions` escalations with audited L1 diagnostic runbooks.
4. **Seasonal & Night Staffing Buffers:** Pre-schedule surge coverage for March, July, Oct–Nov, and Night/Weekend shifts.
5. **Backlog Triage & Data Quality Gate:** Daily alerts on `1,666` active backlog tickets + strict form-level validation.

---

### Slide 12: Limitations, Ethics & Conclusion
- **Limitations:** Synthetic dataset (`seed=42`); wall-clock durations instead of business-hours pausing; ~35% CSAT survey non-response; right-censored active backlog.
- **Ethics:** Zero real PII; non-punitive fairness framing for all agent and ML analytics.
- **Conclusion:** Demonstrated an industry-structured analytics lifecycle uniting Python ETL, Oracle star-schema SQL, statistical visualization, BI modeling, and interactive web delivery.
