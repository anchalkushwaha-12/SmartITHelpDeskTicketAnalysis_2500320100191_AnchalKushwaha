# Smart IT Help-Desk Ticket Analysis and SLA Monitoring Dashboard

**Domain:** Operations, IT and Supply Chain  
**Author:** Anchal Kushwaha (Roll No. `2500320100191`) — B.Tech 2nd Year (Data Analytics)  
**Repository / Project Slug:** `SmartITHelpDeskTicketAnalysis_2500320100191_AnchalKushwaha`

---

## 1. Overview
This project implements a complete, reproducible, industry-oriented data analytics pipeline for enterprise IT Service Desk operations and Service Level Agreement (SLA) monitoring. Modeling fictional **NexaCore Technologies Pvt. Ltd.** across 24 months (`2024-01-01` to `2025-12-31`), it spans synthetic multi-table data engineering, controlled data-quality defect injection and remediation, Oracle star-schema modeling and SQL analytics, Python statistical visualization, an executed Jupyter Notebook, a Power BI DAX specification, and a live interactive Streamlit web dashboard.

---

## 2. Problem Statement
NexaCore Technologies processes thousands of internal IT support tickets across multiple regional offices, yet recurring SLA breaches, uneven tier workloads, and frequent ticket reassignments disrupt employee productivity and inflate operational costs. Without a unified, quality-assured analytical pipeline connecting raw ticket logs, SLA targets, escalation events, and agent shifts, IT Operations lacks visibility into which categories, priorities, intake channels, and time windows drive resolution delays. This project builds an end-to-end data analytics and SLA monitoring solution—spanning automated data cleaning, Oracle star-schema modeling, SQL querying, Python visualization, Power BI reporting, and an interactive Streamlit dashboard—to quantify SLA compliance drivers and support evidence-based capacity planning.

---

## 3. Objectives
1. **Reproducible Data Quality Pipeline:** Generate 6 relational CSV tables (`15,000` base tickets) with `RANDOM_SEED = 42`, inject 9 controlled data-quality defects, and remediate them transparently in `scripts/clean_data.py` with full audit logging (`reports/data_quality_log.csv`).
2. **Enterprise Star Schema & Oracle SQL:** Design a dual-fact Oracle star schema (`FACT_TICKETS`, `FACT_ESCALATIONS`, `DIM_DATE`, `DIM_DEPARTMENT`, `DIM_CATEGORY`, `DIM_SLA_POLICY`, `DIM_AGENT`) and author 12 analytical queries + 4 reporting views.
3. **KPI & Visual Analytics:** Compute 12+ zero-division-safe KPIs (`reports/kpis.json`), produce 7 core charts + 1 clearly labeled stretch ML SLA-breach baseline chart (`reports/charts/`), and execute an end-to-end Jupyter Notebook.
4. **Interactive BI & Web Delivery:** Deliver a 5-section interactive Streamlit dashboard (`app/streamlit_app.py`) with dynamic filtering and CSV export, alongside a 3-page Power BI specification and 20+ DAX measures (`powerbi/`).

---

## 4. Technologies Used
- **Data Engineering & Analytics:** Python 3.11, Pandas, NumPy, Scikit-learn
- **Visualization & Reporting:** Matplotlib, Seaborn, Plotly, Jupyter Notebook (`nbconvert`)
- **Database & Warehousing:** Oracle SQL (`19c/21c+` DDL, SQL*Loader, Views, CTEs, Window Functions)
- **Web Dashboard & BI:** Streamlit (`1.40+`), Microsoft Power BI (DAX & Star Schema design)
- **Documentation & Version Control:** Markdown, Mermaid ER Diagrams, Git/GitHub

---

## 5. Dataset Description & Source Decision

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

## 6. Project Architecture
```text
SmartITHelpDeskTicketAnalysis_2500320100191_AnchalKushwaha/
├── .streamlit/
│   └── config.toml
├── app/
│   └── streamlit_app.py
├── data/
│   ├── raw/                  # Raw CSVs with 9 controlled data-quality defects
│   └── clean/                # Cleaned, referentially intact CSVs
├── docs/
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
├── powerbi/
│   ├── measures.dax
│   └── powerbi_setup_guide.md
├── reports/
│   ├── charts/               # 8 analytical PNG visualizations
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

## 7. Installation & Setup
```bash
git clone <your-repo-url>
cd SmartITHelpDeskTicketAnalysis_2500320100191_AnchalKushwaha
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## 8. Pipeline Execution

### Step 1–3: Generate, Clean & Analyze Data (Python)
Run from the project root:
```bash
python scripts/generate_data.py
python scripts/clean_data.py
python scripts/analyze_data.py
```
- `generate_data.py` writes raw CSVs to `data/raw/` and `reports/injected_issues_manifest.csv`.
- `clean_data.py` writes cleaned CSVs to `data/clean/`, `reports/data_quality_log.csv`, and `reports/data_quality_summary.json`.
- `analyze_data.py` writes `reports/kpis.json` and 8 charts to `reports/charts/`.

### Oracle SQL Execution
1. Connect to an Oracle Database (`19c`/`21c+`) schema (e.g., via SQL*Plus or Oracle SQL Developer).
2. Execute `sql/oracle_schema.sql` to create the 5 dimension tables, 2 fact tables, constraints, and indexes.
3. Execute `sql/oracle_load.sql` to populate `DIM_DATE` and load `data/clean/*.csv` via SQL*Loader (`sqlldr`).
4. Run `sql/oracle_views.sql` to create analytical views and `sql/oracle_queries.sql` to execute the 12 business queries.

### Jupyter Notebook Execution
```bash
python -m nbconvert --to notebook --execute --inplace notebooks/Smart_IT_HelpDesk_Ticket_Analysis_Analysis.ipynb
```
Or open `notebooks/Smart_IT_HelpDesk_Ticket_Analysis_Analysis.ipynb` in JupyterLab / VS Code.

---

## 9. Streamlit Dashboard (Local Run & Cloud Deployment)

### Run Locally
```bash
streamlit run app/streamlit_app.py
```

### Deploy to Streamlit Community Cloud
*(Note: The app is validated locally and is not currently hosted on a public URL.)*
1. Push this repository to GitHub **making sure `data/clean/*.csv` are committed** (verify `.gitignore` does NOT ignore `data/clean/`). Because `app/streamlit_app.py` loads `data/clean/*.csv` via relative paths (`Path(__file__).resolve().parent.parent / "data" / "clean"`), Streamlit Community Cloud reads them directly from the cloned repo without external storage.
2. Sign in to [share.streamlit.io](https://share.streamlit.io/), click **New app**, select your repository and branch, set **Main file path** to `app/streamlit_app.py`, and ensure `requirements.txt` is at the repository root.
3. Click **Deploy**.

---

## 10. Power BI Dashboard Instructions
Power BI Desktop was not installed in the build environment, so a `.pbix` binary is not pre-packaged. Instead, everything required to assemble the 3-page dashboard is provided:
- **Clean Sources:** `data/clean/*.csv`
- **DAX Measures:** [`powerbi/measures.dax`](powerbi/measures.dax) (20+ zero-division-safe measures)
- **Step-by-Step Build Guide:** [`powerbi/powerbi_setup_guide.md`](powerbi/powerbi_setup_guide.md) (Power Query date setup, star-schema relationships, 3-page visual layout, slicers, and drill-downs).

---

## 11. Analytical Charts Gallery
| Monthly Trend & Seasonality | Category Volume vs. Breach Rate |
| :---: | :---: |
| ![Monthly Trend](reports/charts/01_monthly_volume_and_sla_breach_trend.png) | ![Category Breakdown](reports/charts/02_category_distribution_and_breach_rate.png) |

| Priority & Channel SLA | Reassignment "Ping-Pong" Friction |
| :---: | :---: |
| ![Priority & Channel](reports/charts/03_sla_breach_rate_by_priority_and_channel.png) | ![Reassignment Friction](reports/charts/07_reassignment_escalation_friction.png) |

Additional charts in `reports/charts/`: `04_resolution_time_distribution_by_sla_outcome.png`, `05_top_bottom_agents_sla_ranking.png`, `06_priority_category_and_shift_heatmaps.png`, and `08_ml_sla_breach_baseline_stretch.png`.

---

## 12. Key Findings Summary
*(All values computed from `data/clean/` synthetic data; see [`docs/insights.md`](docs/insights.md) for full details.)*
- **Overall SLA Health:** Across `14,985` clean tickets (`12,923` SLA-evaluated), overall **SLA Breach Rate is `36.27%`**, with **First-Response Compliance at `84.31%`** (`76.60 mins` mean) vs. **Resolution Compliance at `73.96%`** (`20.88 hrs` mean, `16.20 hrs` median).
- **Priority Pressure:** `P1 - Critical` (`69.28%` breach) and `P2 - High` (`64.04%` breach) fail tight `4h`/`8h` resolution targets far more often than `P3` (`31.51%`) and `P4` (`15.50%`).
- **Category Hotspots:** `Software` leads volume (`38.78%` share), while `Cloud & Infrastructure` (`76.45%` breach) and `Network & VPN` (`57.55%` breach) drive severe SLA misses.
- **Reassignment Penalty:** Moving from `0` to `3` reassignments raises mean resolution from `18.88 hrs` to `31.46 hrs`, doubles breach rate (`29.40%` -> `61.45%`), and drops CSAT (`4.31` -> `3.25`).
- **Email & Off-Hours Lag:** `Email` intake (`51.87%` breach, `111.35 mins` response) and Night (`51.11%` breach) / Weekend (`47.34%` breach) arrivals substantially underperform daytime synchronous channels.

---

## 13. Limitations & Future Improvements
- **Limitations:** Synthetic dataset (`seed=42`); continuous wall-clock SLA duration calculation; ~35% CSAT survey non-response; right-censored active backlog (`1,666` tickets).
- **Future Improvements:** Add business-hours calendar SLA clock arithmetic for `P3`/`P4`, integrate live ITSM REST API ingestion, automate scheduled Power BI refreshes, and deploy NLP classification on ticket subject/description text.
