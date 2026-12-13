# Smart IT Help-Desk Ticket Analysis and SLA Monitoring Dashboard

**Domain:** Operations, IT and Supply Chain  
**Author:** Anchal Kushwaha (Roll No. `2500320100191`) — B.Tech 2nd Year (Data Analytics)  
**GitHub Repository:** https://github.com/anchalkushwaha-12/SmartITHelpDeskTicketAnalysis_2500320100191_AnchalKushwaha  
**Live Streamlit Dashboard:** https://smartitappdeskticketanalysis2500320100191anchalkushwaha-hkfsl4.streamlit.app/

---

## 1. Overview
This project implements a complete, reproducible, industry-oriented data analytics pipeline for enterprise IT Service Desk operations and Service Level Agreement (SLA) monitoring. Modeling fictional **NexaCore Technologies Pvt. Ltd.** across 24 months (`2024-01-01` to `2025-12-31`), it spans synthetic multi-table data generation, controlled data-quality defect injection and remediation, pure-Python manual KPI verification, Oracle star-schema modeling and SQL analytics, Python statistical visualization, an executed Jupyter Notebook, a Power BI DAX specification + PDF dashboard export, and a live deployed Streamlit web application.

---

## 2. Problem Statement
NexaCore Technologies processes thousands of internal IT support tickets across multiple regional offices, yet recurring SLA breaches, uneven tier workloads, and frequent ticket reassignments disrupt employee productivity and inflate operational costs. Without a unified, quality-assured analytical pipeline connecting raw ticket logs, SLA targets, escalation events, and agent shifts, IT Operations lacks visibility into which categories, priorities, intake channels, and time windows drive resolution delays. This project builds an end-to-end data analytics and SLA monitoring solution—spanning automated data cleaning, Oracle star-schema modeling, SQL querying, Python visualization, Power BI reporting, and an interactive Streamlit dashboard—to quantify SLA compliance drivers and support evidence-based capacity planning.

---

## 3. Objectives
1. **Reproducible Data Quality Pipeline:** Generate 6 relational CSV tables (`15,000` base tickets) with `RANDOM_SEED = 42`, inject 9 controlled data-quality defects, and remediate them transparently with full audit logging (`reports/data_quality_log.csv` & `output/data_quality_report.txt`).
2. **Independent Manual & Automated Verification:** Isolate orphan foreign keys (`output/orphan_records.csv`), generate ready-to-run Oracle `INSERT` scripts (`output/insert_data.sql`), and cross-check Pandas KPI calculations against an independent pure-Python `csv.DictReader` loop (`output/manual_verification.csv`).
3. **Enterprise Star Schema & Oracle SQL:** Design a dual-fact Oracle star schema (`FACT_TICKETS`, `FACT_ESCALATIONS`, `DIM_DATE`, `DIM_DEPARTMENT`, `DIM_CATEGORY`, `DIM_SLA_POLICY`, `DIM_AGENT`) with 12 analytical queries and 4 reporting views.
4. **Interactive BI & Web Delivery:** Deliver a live deployed 5-section Streamlit dashboard (`app/streamlit_app.py`), an executive 3-page PDF export (`dashboard/SLA_Monitoring_Dashboard.pdf`), a 3-page Power BI specification (`powerbi/`), and a formal academic project report (`docs/Anchal_Kushwaha_2500320100191_Project_Report.pdf`).

---

## 4. ER Diagram & Star Schema
```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_TICKETS : "created_date_key / resolved_date_key"
    DIM_DEPARTMENT ||--o{ FACT_TICKETS : "department_id"
    DIM_CATEGORY ||--o{ FACT_TICKETS : "category_id"
    DIM_SLA_POLICY ||--o{ FACT_TICKETS : "sla_policy_id"
    DIM_AGENT ||--o{ FACT_TICKETS : "agent_id (nullable)"
    FACT_TICKETS ||--o{ FACT_ESCALATIONS : "ticket_id"
    DIM_DATE ||--o{ FACT_ESCALATIONS : "escalated_date_key"
    DIM_AGENT ||--o{ FACT_ESCALATIONS : "escalated_by_agent_id"
```
Full table definitions and draw.io diagram instructions are in [`docs/er_diagram.mmd`](docs/er_diagram.mmd) and [`docs/star_schema.md`](docs/star_schema.md).

---

## 5. Technologies Used
- **Data Engineering & Analytics:** Python 3.11, Pandas, NumPy, Scikit-learn
- **Visualization & Reporting:** Matplotlib, Seaborn, Plotly, Jupyter Notebook (`nbconvert`), PDF Reporting (`PdfPages`)
- **Database & Warehousing:** Oracle SQL (`19c/21c+` DDL, SQL*Loader, `INSERT` export, Views, CTEs, Window Functions)
- **Web Dashboard & BI:** Streamlit Community Cloud (`1.40+`), Microsoft Power BI (DAX & Star Schema design)
- **Documentation & Version Control:** Markdown, Mermaid ER Diagrams, Git/GitHub

---

## 6. Dataset Description & Source Decision

### Public Dataset Evaluation
Three public ITSM / help-desk datasets were evaluated before dataset generation:
1. **Incident Management Process Enriched Event Log** — UCI ML Repository ([link](https://archive.ics.uci.edu/dataset/498/incident+management+process+enriched+event+log)) | License: **CC BY 4.0** | Verified count: `141,712` event rows (`24,918` incidents), `36` attributes | *Limitation:* Event-log grain lacks explicit multi-tier agent shift/certification dimensions and contractual response vs. resolution SLA target tables.
2. **`mindweave/help-desk-tickets`** — Hugging Face ([link](https://huggingface.co/datasets/mindweave/help-desk-tickets)) | License: **CC-BY-NC-4.0** | Verified counts: `tickets` (`10,000`), `sla_breaches` (`1,249`), `comments` (`22,986`), `agents` (`10`), `categories` (`8`) *(exact column types not verified via local download)* | *Limitation:* Non-commercial license and pre-cleaned structure without controlled defect injection.
3. **`Console-AI/IT-helpdesk-synthetic-tickets`** — Hugging Face ([link](https://huggingface.co/datasets/Console-AI/IT-helpdesk-synthetic-tickets)) | License: **MIT** | Verified count: `500` rows | *Limitation:* Too small for 10,000–20,000 row analytical scale.

### Selected Strategy: Reproducible Synthetic Relational Dataset
We generated a **6-table synthetic dataset** (`RANDOM_SEED = 42`, `2024-01-01` to `2025-12-31`) documented in [`docs/topic_design.md`](docs/topic_design.md), [`docs/generator_logic.md`](docs/generator_logic.md), and [`docs/data_dictionary.md`](docs/data_dictionary.md):
- `departments.csv` (`8` rows across 6 Indian hub cities)
- `categories.csv` (`12` subcategories across 5 IT categories)
- `sla_policies.csv` (`4` priority SLA tiers `P1`–`P4`)
- `agents.csv` (`32` synthetic support analysts across `L1`/`L2`/`L3` and 4 shifts)
- `tickets.csv` (`15,120` raw -> `14,985` cleaned rows)
- `ticket_escalations.csv` (`5,296` raw -> `5,282` cleaned rows)

---

## 7. Project Architecture
```text
SmartITHelpDeskTicketAnalysis_2500320100191_AnchalKushwaha/
├── .streamlit/
│   └── config.toml
├── app/
│   └── streamlit_app.py              # Live deployed Streamlit dashboard
├── dashboard/
│   └── SLA_Monitoring_Dashboard.pdf  # 3-page visual dashboard PDF export
├── data/
│   ├── raw/                          # Raw CSVs with 9 controlled data-quality defects
│   └── clean/                        # Cleaned, referentially intact CSVs
├── docs/
│   ├── Anchal_Kushwaha_2500320100191_Project_Report.pdf
│   ├── topic_design.md
│   ├── problem_statement.md
│   ├── SRS.md
│   ├── generator_logic.md
│   ├── data_dictionary.md
│   ├── data_dictionary.csv
│   ├── er_diagram.mmd
│   ├── star_schema.md
│   ├── insights.md
│   └── presentation.md
├── notebooks/
│   └── Smart_IT_HelpDesk_Ticket_Analysis_Analysis.ipynb
├── output/
│   ├── data_quality_report.txt
│   ├── insert_data.sql               # Oracle INSERT statements for all 6 tables
│   ├── manual_verification.csv       # Pure-Python vs. Pandas cross-check
│   ├── orphan_records.csv            # Quarantined orphan FK records
│   ├── sla_by_category.csv
│   ├── sla_by_priority.csv
│   ├── tickets_clean.csv
│   ├── tickets_fact.csv
│   └── top_5_escalation_reasons.csv
├── powerbi/
│   ├── measures.dax
│   └── powerbi_setup_guide.md
├── python/
│   ├── generate_data.py              # Data generator entry point
│   └── clean_merge.py                # Cleaning, merging, SQL export & manual verification
├── reports/
│   ├── charts/                       # 8 analytical PNG visualizations
│   ├── injected_issues_manifest.csv
│   ├── data_quality_log.csv
│   ├── data_quality_summary.json
│   └── kpis.json
├── scripts/
│   ├── generate_data.py
│   ├── clean_data.py
│   └── analyze_data.py
├── sql/
│   ├── oracle_schema.sql
│   ├── oracle_load.sql
│   ├── oracle_queries.sql
│   └── oracle_views.sql
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 8. Installation & Pipeline Execution
```bash
git clone https://github.com/anchalkushwaha-12/SmartITHelpDeskTicketAnalysis_2500320100191_AnchalKushwaha.git
cd SmartITHelpDeskTicketAnalysis_2500320100191_AnchalKushwaha
pip install -r requirements.txt
```

### Run Full Python Pipeline (`python/` & `scripts/`)
```bash
python python/generate_data.py
python python/clean_merge.py
python scripts/analyze_data.py
```
- `python/generate_data.py` writes raw CSVs to `data/raw/` and `reports/injected_issues_manifest.csv`.
- `python/clean_merge.py` cleans and merges tables into `data/clean/` & `output/`, isolates orphan FKs to `output/orphan_records.csv`, verifies 5 categories via a pure-Python loop (`output/manual_verification.csv`), and exports `output/insert_data.sql` + `output/data_quality_report.txt`.
- `scripts/analyze_data.py` computes `reports/kpis.json` and saves 8 charts in `reports/charts/`.

### Oracle SQL Execution
1. Run [`sql/oracle_schema.sql`](sql/oracle_schema.sql) in Oracle SQL Developer / SQL*Plus to create the star-schema tables, constraints, and indexes.
2. Run Step 1 of [`sql/oracle_load.sql`](sql/oracle_load.sql) to populate `DIM_DATE`, then execute [`output/insert_data.sql`](output/insert_data.sql) (or load via SQL*Loader).
3. Execute [`sql/oracle_views.sql`](sql/oracle_views.sql) and [`sql/oracle_queries.sql`](sql/oracle_queries.sql) for the 4 reporting views and 12 analytical queries.

### Jupyter Notebook & Streamlit Local Run
```bash
python -m nbconvert --to notebook --execute --inplace notebooks/Smart_IT_HelpDesk_Ticket_Analysis_Analysis.ipynb
streamlit run app/streamlit_app.py
```

---

## 9. Exception Handling, Test Cases & Manual Verification

### Exception Handling
| Exception / Defect | How It Is Handled |
| :--- | :--- |
| Duplicate `ticket_id` records | Exact duplicates dropped; conflicting IDs deduplicated keeping highest completeness and latest `resolved_at` (`120` removed). |
| Orphan foreign keys (`DEPT-99`, `AGT-999`, orphan escalations) | Quarantined in [`output/orphan_records.csv`](output/orphan_records.csv) (`15` tickets + `14` escalations excluded; `15` nullable `agent_id`s nulled). |
| Negative durations / inverted dates (`resolved_at < created_at`) | Cleared corrupted timestamps/durations to `NULL` (`65` rows) rather than fabricating `0`. |
| Impossible numeric outliers (`csat` outside 1–5, `resolution_time_hrs > 2160`) | Set invalid numeric values to `NULL` (`55` rows). |
| Legitimate unresolved / cancelled tickets | Preserved with `NULL` outcomes (`1,989` rows) and excluded from SLA compliance denominators. |

### Test Cases
| Case | Handling | Result |
| :--- | :--- | :--- |
| Duplicate ticket IDs | Deterministic deduplication | `120` rows removed |
| Mixed date formats & flag encodings | Regex/multi-format parsing + `Y`/`N` mapping | `260` dates + `420` flags normalized |
| Orphan foreign keys | Isolated to `output/orphan_records.csv` | `29` rows excluded, `15` nullable agents nulled, `0` remaining orphans |
| Streamlit empty-filter & Open-only edge cases | `streamlit.testing.v1.AppTest` across all 5 views | `0` exceptions; graceful warning & `N/A` metrics |
| Manual check of 5 IT categories | Independent `csv.DictReader` loop vs. Pandas | **5 of 5 PASS** (`output/manual_verification.csv`) |

### Manual Verification (`output/manual_verification.csv`)
| Category | Evaluated Tickets | Breached Tickets | Manual Rate % | Pandas Rate % | Result |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Access & Identity | 2,741 | 516 | 18.83 | 18.83 | **PASS** |
| Cloud & Infrastructure | 1,036 | 792 | 76.45 | 76.45 | **PASS** |
| Hardware | 2,156 | 642 | 29.78 | 29.78 | **PASS** |
| Network & VPN | 1,993 | 1,147 | 57.55 | 57.55 | **PASS** |
| Software | 4,997 | 1,590 | 31.82 | 31.82 | **PASS** |

---

## 10. Results & Key Findings Summary
- **Tickets:** `15,120` raw -> **`14,985`** cleaned (`12,974` completed, `1,666` active backlog, `323` cancelled, `22` unknown status)
- **Overall SLA Breach Rate:** **`36.27%`** (`4,687` breaches across `12,923` evaluated tickets)
- **First-Response vs. Resolution SLA:** **`84.31%`** response compliance (`76.60 mins` mean) vs. **`73.96%`** resolution compliance (`20.88 hrs` mean, `16.20 hrs` median)
- **Quality & Friction:** FCR **`55.79%`** | Escalation Rate **`31.42%`** (`5,282` events) | Reopen Rate **`4.70%`** | Avg CSAT **`4.06 / 5.0`**

| Priority | Evaluated Tickets | Breached Tickets | Avg Response (mins) | Avg Resolution (hrs) | SLA Breach Rate % |
| :--- | :---: | :---: | :---: | :---: | :---: |
| P1 - Critical | 817 | 566 | 12.59 | 5.76 | **69.28%** |
| P2 - High | 2,603 | 1,667 | 24.23 | 9.30 | **64.04%** |
| P3 - Medium | 6,128 | 1,931 | 74.34 | 18.44 | **31.51%** |
| P4 - Low | 3,375 | 523 | 136.51 | 37.89 | **15.50%** |

| Rank | Top Escalation Reason | Escalation Events |
| :---: | :--- | :---: |
| 1 | Technical Complexity | 1,932 |
| 2 | SLA Risk | 1,255 |
| 3 | Missing Permissions | 1,127 |
| 4 | Vendor Dependency | 571 |
| 5 | Major Incident | 397 |

---

## 11. Analytical Charts Gallery & Power BI
| Monthly Trend & Seasonality | Category Volume vs. Breach Rate |
| :---: | :---: |
| ![Monthly Trend](reports/charts/01_monthly_volume_and_sla_breach_trend.png) | ![Category Breakdown](reports/charts/02_category_distribution_and_breach_rate.png) |

| Priority & Channel SLA | Reassignment "Ping-Pong" Friction |
| :---: | :---: |
| ![Priority & Channel](reports/charts/03_sla_breach_rate_by_priority_and_channel.png) | ![Reassignment Friction](reports/charts/07_reassignment_escalation_friction.png) |

- **Power BI Dashboard:** Power BI Desktop was unavailable locally, so [`powerbi/measures.dax`](powerbi/measures.dax) and [`powerbi/powerbi_setup_guide.md`](powerbi/powerbi_setup_guide.md) provide full build steps, alongside a 3-page executive PDF export at [`dashboard/SLA_Monitoring_Dashboard.pdf`](dashboard/SLA_Monitoring_Dashboard.pdf).

---

## 12. Deliverables Checklist
| Deliverable | File / Link | Status |
| :--- | :--- | :---: |
| Topic design, problem statement, SRS & data dictionary | [`docs/`](docs/topic_design.md) | Done |
| Academic project report PDF | [`docs/Anchal_Kushwaha_2500320100191_Project_Report.pdf`](docs/Anchal_Kushwaha_2500320100191_Project_Report.pdf) | Done |
| Python data generator, cleaner & verification pipeline | [`python/generate_data.py`](python/generate_data.py), [`python/clean_merge.py`](python/clean_merge.py), [`scripts/`](scripts/analyze_data.py) | Done |
| Oracle SQL scripts (schema, load, views, 12 queries, inserts) | [`sql/`](sql/oracle_schema.sql), [`output/insert_data.sql`](output/insert_data.sql) | Done |
| Executed Jupyter Notebook | [`notebooks/Smart_IT_HelpDesk_Ticket_Analysis_Analysis.ipynb`](notebooks/Smart_IT_HelpDesk_Ticket_Analysis_Analysis.ipynb) | Done |
| Power BI DAX specification & PDF dashboard export | [`powerbi/measures.dax`](powerbi/measures.dax), [`dashboard/SLA_Monitoring_Dashboard.pdf`](dashboard/SLA_Monitoring_Dashboard.pdf) | Done |
| Live Deployed Streamlit Web App | https://smartitappdeskticketanalysis2500320100191anchalkushwaha-hkfsl4.streamlit.app/ | Done |
| GitHub Repository | https://github.com/anchalkushwaha-12/SmartITHelpDeskTicketAnalysis_2500320100191_AnchalKushwaha | Done |

---

## 13. Limitations & Future Improvements
- **Limitations:** Synthetic dataset (`seed=42`); continuous wall-clock SLA duration calculation; ~35% CSAT survey non-response; right-censored active backlog (`1,666` tickets).
- **Future Improvements:** Add business-hours calendar SLA clock arithmetic for `P3`/`P4`, integrate live ITSM REST API ingestion, automate scheduled Power BI refreshes, and deploy NLP ticket auto-routing.
