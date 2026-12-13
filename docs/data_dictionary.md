# Data Dictionary: Smart IT Help-Desk Ticket Analysis & SLA Monitoring

Machine-readable version available at [`docs/data_dictionary.csv`](data_dictionary.csv).

---

## Global Business & Nullability Rules
1. **Legitimate Nulls vs. Missing Data:** Tickets in `Open`, `In Progress`, `Pending Vendor`, or `Cancelled` states **legitimately lack** `resolved_at`, `closed_at`, `resolution_time_hrs`, `sla_resolution_met`, `sla_breach_flag`, and `first_contact_resolution`. These `NULL`s must **never** be imputed as `0` or `'N'`.
2. **CSAT Survey Sparsity:** `csat_score` is collected from ~65% of completed (`Resolved`/`Closed`) tickets; non-responded surveys remain `NULL`.
3. **Referential Integrity:** Every foreign key in `tickets` and `ticket_escalations` must match its parent primary key in `data/clean/` (or be explicitly handled/quarantined in the data quality audit log).
4. **Deduplication Rule:** Duplicate `ticket_id` records are resolved deterministically by retaining the row with the highest non-null completeness score and latest valid `resolved_at`/`closed_at` timestamp.

---

## 1. `departments.csv` (Dimension Table — 8 Rows)
| Column Name | Data Type | Key / Nullability | Description | Example Value | Validation Rule |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `department_id` | VARCHAR(10) | **PK**, NOT NULL | Unique department identifier | `DEPT-01` | Pattern `DEPT-XX`, unique |
| `department_name` | VARCHAR(50) | NOT NULL | Corporate department name | `Engineering` | Non-empty standardized text |
| `business_unit` | VARCHAR(30) | NOT NULL | Organizational grouping | `Core Tech` | `{Core Tech, Operations, Commercial, Corporate}` |
| `location_city` | VARCHAR(30) | NOT NULL | Indian hub city | `Bengaluru` | `{Bengaluru, Hyderabad, Pune, Gurugram, Mumbai, Chennai}` |
| `criticality_tier` | VARCHAR(10) | NOT NULL | Business impact tier | `Tier 1` | `{Tier 1, Tier 2, Tier 3}` |
| `headcount` | INTEGER | NOT NULL | Department employee count | `1200` | `> 0` |

---

## 2. `categories.csv` (Dimension Table — 12 Rows)
| Column Name | Data Type | Key / Nullability | Description | Example Value | Validation Rule |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `category_id` | VARCHAR(10) | **PK**, NOT NULL | Unique category identifier | `CAT-01` | Pattern `CAT-XX`, unique |
| `category_name` | VARCHAR(40) | NOT NULL | Top-level IT category | `Hardware` | `{Hardware, Software, Network & VPN, Access & Identity, Cloud & Infrastructure}` |
| `subcategory_name` | VARCHAR(50) | NOT NULL | Detailed issue subcategory | `Laptop/Desktop Issue` | Non-empty standardized text |
| `default_team` | VARCHAR(30) | NOT NULL | Default owning team | `L2 Desktop Ops` | Valid support queue name |
| `complexity_weight` | DECIMAL(4,2) | NOT NULL | Technical complexity multiplier | `1.30` | `0.50 <= val <= 3.00` |

---

## 3. `sla_policies.csv` (Dimension Table — 4 Rows)
| Column Name | Data Type | Key / Nullability | Description | Example Value | Validation Rule |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `sla_policy_id` | VARCHAR(10) | **PK**, NOT NULL | Unique SLA policy identifier | `SLA-P1` | Pattern `SLA-PX`, unique |
| `priority` | VARCHAR(20) | NOT NULL | Priority label | `P1 - Critical` | `{P1 - Critical, P2 - High, P3 - Medium, P4 - Low}` |
| `response_target_mins` | INTEGER | NOT NULL | Max first-response target (mins) | `15` | `> 0` |
| `resolution_target_hrs` | DECIMAL(5,1) | NOT NULL | Max resolution target (hours) | `4.0` | `> 0` |
| `business_hours_only` | CHAR(1) | NOT NULL | Business-hours clock flag | `N` | `{Y, N}` |
| `escalation_threshold_pct` | INTEGER | NOT NULL | Alert threshold % of SLA | `75` | `50 <= val <= 100` |

---

## 4. `agents.csv` (Dimension Table — 32 Rows)
| Column Name | Data Type | Key / Nullability | Description | Example Value | Validation Rule |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `agent_id` | VARCHAR(10) | **PK**, NOT NULL | Unique synthetic agent ID | `AGT-001` | Pattern `AGT-XXX`, unique |
| `agent_name` | VARCHAR(60) | NOT NULL | Synthetic analyst name | `Aarav Sharma` | Non-empty string |
| `support_tier` | VARCHAR(5) | NOT NULL | Support tier | `L1` | `{L1, L2, L3}` |
| `primary_team` | VARCHAR(30) | NOT NULL | Assigned specialist team | `L1 Service Desk` | Valid team name |
| `shift_window` | VARCHAR(25) | NOT NULL | 8-hour shift window | `General (09-17)` | `{Morning (06-14), General (09-17), Evening (14-22), Night (22-06)}` |
| `experience_years` | DECIMAL(4,1) | NOT NULL | Years of IT support experience | `2.1` | `0.0 <= val <= 30.0` |
| `certification_level` | VARCHAR(20) | NOT NULL | Certification tier | `Foundational` | `{Foundational, Intermediate, Expert}` |
| `is_active` | CHAR(1) | NOT NULL | Active employment flag | `Y` | `{Y, N}` |

---

## 5. `tickets.csv` (Main Fact Table — ~15,000 Clean Rows)
| Column Name | Data Type | Key / Nullability | Description | Example Value | Validation Rule |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ticket_id` | VARCHAR(20) | **PK**, NOT NULL | Unique ticket identifier | `TKT-2024-00001` | Unique after deduplication |
| `created_at` | TIMESTAMP | NOT NULL | Ticket submission timestamp | `2024-01-01 09:14:22` | Valid ISO timestamp in `2024-01-01..2025-12-31` |
| `first_response_at` | TIMESTAMP | NULLABLE | First agent response timestamp | `2024-01-01 09:28:10` | `>= created_at` or `NULL` (unresponded Open) |
| `resolved_at` | TIMESTAMP | NULLABLE | Technical resolution timestamp | `2024-01-01 12:40:00` | `>= created_at` for Resolved/Closed; else `NULL` |
| `closed_at` | TIMESTAMP | NULLABLE | Formal closure timestamp | `2024-01-01 18:10:00` | `>= resolved_at` when Closed; else `NULL` |
| `department_id` | VARCHAR(10) | **FK**, NOT NULL (clean) | Submitting department | `DEPT-01` | Exists in `departments` |
| `category_id` | VARCHAR(10) | **FK**, NOT NULL | Issue category | `CAT-01` | Exists in `categories` |
| `sla_policy_id` | VARCHAR(10) | **FK**, NOT NULL | Governing SLA policy | `SLA-P2` | Exists in `sla_policies` |
| `agent_id` | VARCHAR(10) | **FK**, NULLABLE | Assigned agent | `AGT-015` | Exists in `agents` or `NULL` (unassigned Open) |
| `priority` | VARCHAR(20) | NOT NULL | Ticket priority | `P2 - High` | `{P1 - Critical, P2 - High, P3 - Medium, P4 - Low}` |
| `channel` | VARCHAR(25) | NOT NULL | Submission channel | `Self-Service Portal` | `{Self-Service Portal, Email, Phone, Teams/Slack Bot, Walk-in, Unknown}` |
| `status` | VARCHAR(20) | NOT NULL | Lifecycle status | `Closed` | `{Closed, Resolved, In Progress, Pending Vendor, Open, Cancelled}` |
| `first_response_mins` | DECIMAL(8,2) | NULLABLE | First response latency (mins) | `13.80` | `0 <= val <= 10080` or `NULL` |
| `resolution_time_hrs` | DECIMAL(8,2) | NULLABLE | Resolution duration (hours) | `3.43` | `0 < val <= 2160` or `NULL` |
| `sla_response_met` | CHAR(1) | NULLABLE | Response SLA met flag | `Y` | `{Y, N}` or `NULL` |
| `sla_resolution_met` | CHAR(1) | NULLABLE | Resolution SLA met flag | `Y` | `{Y, N}` or `NULL` |
| `sla_breach_flag` | CHAR(1) | NULLABLE | Overall SLA breach flag | `N` | `{Y, N}` or `NULL` |
| `first_contact_resolution` | CHAR(1) | NULLABLE | Resolved without reassignment | `Y` | `{Y, N}` or `NULL` |
| `reopened_flag` | CHAR(1) | NOT NULL | Reopened after resolution | `N` | `{Y, N}` |
| `reassignment_count` | INTEGER | NOT NULL | Number of reassignments | `0` | `0 <= val <= 20` |
| `csat_score` | INTEGER | NULLABLE | Customer satisfaction (1–5) | `5` | `{1, 2, 3, 4, 5}` or `NULL` |

---

## 6. `ticket_escalations.csv` (Secondary Event Table)
| Column Name | Data Type | Key / Nullability | Description | Example Value | Validation Rule |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `escalation_id` | VARCHAR(20) | **PK**, NOT NULL | Unique escalation event ID | `ESC-00001` | Unique non-null |
| `ticket_id` | VARCHAR(20) | **FK**, NOT NULL | Escalated ticket ID | `TKT-2024-00014` | Exists in cleaned `tickets` |
| `from_tier` | VARCHAR(5) | NOT NULL | Originating tier | `L1` | `{L1, L2}` |
| `to_tier` | VARCHAR(5) | NOT NULL | Destination tier | `L2` | `{L2, L3}` |
| `escalated_at` | TIMESTAMP | NOT NULL | Escalation timestamp | `2024-01-01 11:05:12` | Valid ISO timestamp |
| `escalation_reason` | VARCHAR(40) | NOT NULL | Reason code | `Technical Complexity` | Valid reason enum |
| `escalated_by_agent_id` | VARCHAR(10) | **FK**, NOT NULL | Escalating agent | `AGT-003` | Exists in `agents` |
| `handoff_delay_mins` | DECIMAL(6,1) | NOT NULL | Handoff queue delay (mins) | `34.5` | `>= 0.0` |
