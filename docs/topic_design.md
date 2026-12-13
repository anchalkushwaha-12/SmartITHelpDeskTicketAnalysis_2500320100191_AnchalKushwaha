# Topic Design: Smart IT Help-Desk Ticket Analysis and SLA Monitoring Dashboard

**Domain:** Operations, IT and Supply Chain  
**Project Slug:** `SmartITHelpDeskTicketAnalysis_2500320100191_AnchalKushwaha`  
**Topic Slug:** `Smart_IT_HelpDesk_Ticket_Analysis`  
**Author:** Anchal Kushwaha (Roll No. 2500320100191) — B.Tech 2nd Year (Data Analytics)

---

## 1. Organization & Operational Context
This project models **NexaCore Technologies Pvt. Ltd.**, a mid-to-large multi-city Indian enterprise (~4,500 employees across 6 regional offices: Bengaluru, Hyderabad, Pune, Gurugram, Mumbai, and Chennai). NexaCore operates an internal **3-Tier IT Service Desk (L1 Service Desk, L2 Specialist Ops, L3 Cloud SRE)** handling employee incidents and service requests across hardware, enterprise software, network/VPN, identity/access management, and cloud infrastructure.

Management faces recurring escalations over missed Service Level Agreements (SLAs) during peak business cycles (fiscal year-end, onboarding waves, and major patch rollouts), uneven agent workloads, and ticket "ping-pong" (multiple reassignments). The analytics platform establishes an end-to-end pipeline—from synthetic operational log generation and data quality remediation to an Oracle star schema, Python statistical analysis, Power BI executive reporting, and an interactive Streamlit SLA monitoring web app.

*(Appendix A Assumption Note: Because the prompt references Appendix A for domain-specific techniques without attaching the appendix text, this design applies standard Operations & IT Service Management (ITSM) analytics techniques: SLA breach/compliance decomposition, response vs. resolution bottleneck analysis, P1–P4 priority mix, First Contact Resolution (FCR), escalation & reassignment friction analysis, agent workload & tier utilization, arrival seasonality, and a clearly labeled stretch ML SLA-breach risk baseline.)*

---

## 2. Primary Entity & Fact Grain
- **Primary Entity:** IT Help-Desk Support Ticket (`tickets`)
- **Main Fact Grain:** **One row per unique IT help-desk ticket** submitted by an employee through any intake channel during the 24-month period (`2024-01-01` to `2025-12-31`).
- **Secondary Event Grain:** **One row per tier-to-tier escalation event** (`ticket_escalations`) linked via `ticket_id` to capture L1→L2 and L2→L3 handoffs.

---

## 3. Outcomes to Analyze
1. **Primary Binary Outcome — `sla_breach_flag` (`Y`/`N`/NULL):** Indicates whether either the first-response target or the resolution target defined by the ticket's SLA policy was violated. Legitimately `NULL` for unresolved active/pending/cancelled tickets (`Open`, `In Progress`, `Pending Vendor`, `Cancelled`).
2. **Component SLA Outcomes:** `sla_response_met` (`Y`/`N`/NULL) and `sla_resolution_met` (`Y`/`N`/NULL).
3. **Continuous Operational Outcomes:** `first_response_mins` (response latency in minutes) and `resolution_time_hrs` (end-to-end resolution duration in hours).
4. **Quality & Efficiency Outcomes:** `first_contact_resolution` (`Y`/`N`/NULL), `reopened_flag` (`Y`/`N`), and `csat_score` (1–5 post-resolution survey rating).

---

## 4. Relational Table Design (6 Interconnected Tables)

| Table Name | Role | Approx. Clean Rows | Primary Key | Foreign Keys & Relationships |
| :--- | :--- | :---: | :--- | :--- |
| `departments` | Dimension | 8 | `department_id` | Referenced by `tickets.department_id` (1:N) |
| `categories` | Dimension | 12 | `category_id` | Referenced by `tickets.category_id` (1:N) |
| `sla_policies` | Dimension | 4 | `sla_policy_id` | Referenced by `tickets.sla_policy_id` (1:N) |
| `agents` | Dimension | 32 | `agent_id` | Referenced by `tickets.agent_id` & `ticket_escalations.escalated_by_agent_id` (1:N) |
| `tickets` | Main Fact | 15,000 | `ticket_id` | FKs to `departments`, `categories`, `sla_policies`, `agents` |
| `ticket_escalations` | Secondary Event | ~3,800 | `escalation_id` | FK `ticket_id` -> `tickets(ticket_id)`, `escalated_by_agent_id` -> `agents(agent_id)` |

*(In the Oracle Star Schema, `DIM_DATE` is added as a role-playing calendar dimension joined to `created_at`, `first_response_at`, and `resolved_at`.)*

---

## 5. Slicing Dimensions
1. **Time:** `created_at` spanning 24 months (`2024-01-01` to `2025-12-31`), sliced by Year, Quarter, Month (`YYYY-MM`), Day of Week, Hour of Day, and Weekend vs. Weekday.
2. **Category:** 5 top-level IT categories (`Hardware`, `Software`, `Network & VPN`, `Access & Identity`, `Cloud & Infrastructure`) and 12 subcategories.
3. **Geography & Channel:** 6 regional office hubs (`Bengaluru`, `Hyderabad`, `Pune`, `Gurugram`, `Mumbai`, `Chennai` via `departments.location_city`) and 5 intake channels (`Self-Service Portal`, `Email`, `Phone`, `Teams/Slack Bot`, `Walk-in`).
4. **Segment:** Priority tier (`P1 - Critical`, `P2 - High`, `P3 - Medium`, `P4 - Low`), department criticality (`Tier 1`, `Tier 2`, `Tier 3`), and ticket lifecycle `status`.
5. **People & Organization:** 8 business departments, 32 support agents across 3 support tiers (`L1`, `L2`, `L3`), 4 shift windows, and agent experience/certification levels.

---

## 6. Realistic Outcome Drivers, Seasonality & Noise
1. **Priority & SLA Stringency:** P1 (15m response / 4h resolution) and P2 (30m / 8h) receive prioritized triage but face far stricter deadlines, yielding higher breach rates (~28–34% for P1, ~20–24% for P2) than P3/P4 (~10–15%).
2. **Category Technical Complexity:** `Cloud & Infrastructure` and `Network & VPN` carry higher complexity weights (1.7–2.5), driving longer resolution durations, more L2/L3 escalations, and elevated breach risk compared to `Access & Identity`.
3. **Reassignment & Escalation Friction ("Ping-Pong"):** Each additional `reassignment_count` adds queuing and handoff delay (+2.5 to +5.0 hours), sharply degrading SLA compliance and lowering CSAT.
4. **Agent Experience & Tier Capability:** Experienced agents (`experience_years >= 5`, `Expert`) resolve tickets ~25–30% faster with higher FCR and fewer reopens than junior analysts (`< 2 years`).
5. **Intake Channel Latency:** `Phone` and `Walk-in` yield faster first responses, whereas `Email` incurs higher triage delay and higher reassignment probability.
6. **Seasonality, Shift Windows & Stochastic Noise:**
   - **Monthly Peaks:** March (FY-end close), July (campus/lateral onboarding surge), and October–November (major patch cycles & festive leave) increase ticket arrivals by ~18–25% and push SLA breaches up via queue congestion.
   - **Weekly & Shift Patterns:** Monday peaks (`09:00–12:00`) and `Night (22-06)` / weekend arrivals experience thinner coverage and slower response/resolution times.
   - **Random Noise:** Log-normal duration noise and stochastic survey non-response (~35% non-response on CSAT) prevent deterministic separation.

---

## 7. Measurable KPIs (10 Core KPIs)

| # | KPI Name | Formula | Numerator | Denominator | Period |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | **Total Tickets** | `COUNT(ticket_id)` | All valid unique tickets created | N/A (count) | Selected date range / monthly |
| 2 | **Resolved & Closed Volume** | `COUNT(ticket_id)` where status in (`Resolved`, `Closed`) | Tickets reaching completion | N/A (count) | Selected date range |
| 3 | **SLA Resolution Compliance Rate (%)** | `(Num / NULLIF(Den, 0)) * 100` | Tickets with `sla_resolution_met = 'Y'` | Tickets with non-null `sla_resolution_met` | Selected date range / monthly |
| 4 | **SLA Overall Breach Rate (%)** | `(Num / NULLIF(Den, 0)) * 100` | Tickets with `sla_breach_flag = 'Y'` | Tickets with non-null `sla_breach_flag` | Selected date range / monthly |
| 5 | **SLA First-Response Compliance Rate (%)** | `(Num / NULLIF(Den, 0)) * 100` | Tickets with `sla_response_met = 'Y'` | Tickets with non-null `sla_response_met` | Selected date range |
| 6 | **Mean & Median Resolution Time (hrs)** | `AVG(resolution_time_hrs)` / `MEDIAN(...)` | Sum of `resolution_time_hrs` (non-null) | Count of tickets with non-null `resolution_time_hrs` | Selected date range |
| 7 | **Average First-Response Time (mins)** | `AVG(first_response_mins)` | Sum of `first_response_mins` (non-null) | Count of tickets with non-null `first_response_mins` | Selected date range |
| 8 | **First Contact Resolution (FCR) Rate (%)** | `(Num / NULLIF(Den, 0)) * 100` | Tickets with `first_contact_resolution = 'Y'` | Tickets with non-null `first_contact_resolution` | Selected date range |
| 9 | **Escalation Rate (%)** | `(Num / NULLIF(Den, 0)) * 100` | Distinct `ticket_id` in `ticket_escalations` | Total valid tickets | Selected date range |
| 10 | **Avg CSAT Score & MoM Growth (%)** | `AVG(csat_score)` & `((Curr - Prev)/NULLIF(Prev,0))*100` | Sum of ratings / Month-over-month delta | Surveyed tickets / Prior month tickets | Monthly / Selected range |

*(Also tracked: Reopen Rate %, Backlog / Open Ticket Rate %, and Category Share %.)*

---

## 8. Topic-Specific Analytical Techniques
1. **SLA Compliance & Breach Decomposition:** Separate First-Response breaches vs. Resolution breaches across P1–P4 priorities.
2. **Bottleneck & Reassignment Friction Analysis:** Quantify resolution time and breach rate escalation across `reassignment_count` (0, 1, 2, 3+) and L1→L2→L3 handoffs.
3. **Arrival Seasonality & Shift Heatmap:** Hour-of-day × Day-of-week arrival and breach-rate matrix to support shift staffing optimization.
4. **Agent Workload & Performance Benchmarking:** Ticket volume vs. SLA compliance and CSAT across support tiers and experience bands.
5. **Stretch ML Baseline (Clearly Labeled Synthetic Association Model):** Class-weighted Logistic Regression / Random Forest predicting `sla_breach_flag` using scikit-learn, reporting Precision, Recall, F1, PR-AUC, and feature importance—explicitly framed as synthetic pattern analysis, never for individual employee evaluation.

---

## 9. Data-Source Decision (Section 3 Summary)
After evaluating three public datasets (UCI *Incident Management Process Enriched Event Log* [CC BY 4.0, 141,712 events / 24,918 incidents], Hugging Face `mindweave/help-desk-tickets` [CC-BY-NC-4.0, 10,000 tickets], and Hugging Face `Console-AI/IT-helpdesk-synthetic-tickets` [MIT, 500 rows]), we selected a **custom reproducible synthetic dataset** (`RANDOM_SEED = 42`, 15,000 base tickets + injected quality anomalies across 6 relational tables). Public datasets either lack explicit multi-tier SLA policy definitions and agent shift attributes, are non-commercial/pre-cleaned, or are too small (500 rows). Synthetic generation guarantees reproducibility, controlled injection of 9 realistic data quality defects, and schema alignment across Python, Oracle SQL, Power BI, and Streamlit.

---

## 10. Ethics & Privacy Notes
- **Zero PII / Real Employee Data:** All employee departments, ticket events, and 32 agent names are 100% synthetic. No real names, personal emails, phone numbers, IP addresses, or sensitive corporate logs exist in the repository.
- **Fairness & Non-Punitive Analytics:** Agent performance metrics (SLA compliance, FCR, CSAT) and any stretch ML breach-risk models are designed exclusively for **capacity planning, training identification, and queue routing improvements**—never for automated disciplinary action or individual performance scoring.
- **Transparent Synthetic Framing:** Every report, notebook, dashboard, and presentation explicitly states that insights reflect relationships engineered into the synthetic dataset rather than real-world empirical claims.
