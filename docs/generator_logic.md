# Synthetic Data Generator Logic (`scripts/generate_data.py`)

**Seed:** `RANDOM_SEED = 42`  
**Time Window:** `2024-01-01` to `2025-12-31` (24 months)  
**Target Clean Fact Volume:** `15,000` tickets + `~3,600–4,200` escalation events + 4 dimension tables

---

## 1. Architecture & Configuration
All generation hyperparameters (`RANDOM_SEED`, `N_TICKETS = 15000`, `START_DATE`, `END_DATE`, and defect injection counts) are defined in a single configuration block at the top of `scripts/generate_data.py`. Both NumPy (`np.random.default_rng(42)`) and Python `random.Random(42)` are seeded identically so every run produces bit-for-bit deterministic raw CSVs in `data/raw/`.

---

## 2. Dimension Table Design
- **`departments.csv` (8 rows):** Models 8 corporate departments across 6 Indian tech hubs (`Bengaluru`, `Hyderabad`, `Pune`, `Gurugram`, `Mumbai`, `Chennai`) with varying headcount (`160–1,200`) and criticality (`Tier 1`–`Tier 3`). Department arrival weights reflect realistic headcount and technical intensity (e.g., `Engineering` and `Customer Support` generate the highest ticket share).
- **`categories.csv` (12 rows):** Maps 5 top-level categories (`Hardware`, `Software`, `Network & VPN`, `Access & Identity`, `Cloud & Infrastructure`) to 12 subcategories, default owning teams, and `complexity_weight` (`0.85` to `2.45`).
- **`sla_policies.csv` (4 rows):** Fixes contractual response and resolution targets by priority:
  - `P1 - Critical`: `15 mins` response / `4.0 hrs` resolution (24×7)
  - `P2 - High`: `30 mins` response / `8.0 hrs` resolution (24×7)
  - `P3 - Medium`: `120 mins` response / `24.0 hrs` resolution (Business Hours)
  - `P4 - Low`: `240 mins` response / `72.0 hrs` resolution (Business Hours)
- **`agents.csv` (32 rows):** Synthetic service desk staff distributed across `L1` (14), `L2` (12), and `L3` (6), 4 shift windows, and `0.8–9.5` years of experience. Two agents are marked `is_active = 'N'` (inactive in late 2025) to represent normal workforce turnover.

---

## 3. Seasonality, Drivers & Stochastic Noise

### 3.1 Temporal Arrival Seasonality
1. **Monthly Multiplier:** Peak arrivals in **March** (`1.22x`, fiscal year-end), **July** (`1.20x`, campus/lateral onboarding), and **October–November** (`1.18x–1.24x`, major OS/security patch waves & festive shift handoffs). Mild `+6%` volume growth in 2025 over 2024.
2. **Day-of-Week Multiplier:** Strong Monday surge (`1.28x`), tapering Tuesday–Friday (`1.15x → 0.98x`), and lower weekend traffic (`0.32x` Sat / `0.22x` Sun).
3. **Intraday Curve:** Peak arrivals during `09:00–12:00` and `14:00–17:00` IST; lower baseline traffic during `Night (22-06)`.

### 3.2 Operational Outcome Drivers
1. **First-Response Latency (`first_response_mins`):**
   - Baseline driven by priority (`P1` fastest ~11m median, `P4` ~95m median).
   - Scaled by **channel** (`Phone: 0.55x`, `Walk-in: 0.65x`, `Teams/Slack Bot: 0.85x`, `Self-Service Portal: 1.00x`, `Email: 1.45x`).
   - Scaled by **congestion** (`1.22x` in Night shift / Weekend, `1.15x` in peak months) + log-normal noise (`sigma = 0.45`).
2. **Reassignments & Escalations:**
   - Reassignment probability rises with `complexity_weight`, `Email` intake, and junior initial agent experience.
   - Tickets with `reassignment_count >= 1` generate 1–2 rows in `ticket_escalations.csv` (`L1 → L2` and `L2 → L3`) with `handoff_delay_mins`.
3. **Resolution Duration (`resolution_time_hrs`):**
   - `Base_Hours(priority) * complexity_weight * congestion_factor * agent_experience_factor * lognormal_noise + reassignment_count * U(2.4, 4.4)`.
   - `agent_experience_factor = max(0.70, 1.15 - 0.04 * experience_years)`.
4. **SLA Flags & FCR:**
   - `sla_response_met = 'Y'` iff `first_response_mins <= response_target_mins`.
   - `sla_resolution_met = 'Y'` iff `resolution_time_hrs <= resolution_target_hrs`.
   - `sla_breach_flag = 'Y'` iff either response or resolution SLA was missed.
   - `first_contact_resolution = 'Y'` only when `reassignment_count == 0` and resolution is completed without escalation (higher for experienced agents & simpler categories).
5. **Lifecycle Status & Legitimate Nulls:**
   - `Closed` (`74.5%`), `Resolved` (`12.0%`), `In Progress` (`5.5%`), `Pending Vendor` (`3.5%`), `Open` (`2.5%`), `Cancelled` (`2.0%`).
   - Unresolved/cancelled statuses legitimately keep `resolved_at`, `sla_resolution_met`, `sla_breach_flag`, `first_contact_resolution`, and `resolution_time_hrs` as `NULL`.
   - `csat_score` (1–5) is collected for ~65% of `Closed`/`Resolved` tickets and shifts downward when SLA breaches, reassignments, or reopens occur.

---

## 4. Controlled Data-Quality Defect Injection
After generating the clean base tables, 9 active defect categories (plus a verified count of legitimate unresolved nulls) are injected into `data/raw/` and recorded in `reports/injected_issues_manifest.csv`:
1. Duplicate ticket rows (exact + conflicting duplicate IDs)
2. Missing non-key attributes (`channel`, `priority`, `reassignment_count`)
3. Inconsistent text labels (case, whitespace, typos in `priority`, `channel`, `category_name`)
4. Invalid categorical values (`channel` / `status` outside domain)
5. Mixed non-ISO date formats in `created_at`
6. Negative durations & inverted timestamps (`resolved_at < created_at`, negative `first_response_mins`)
7. Impossible numeric values (`csat_score` out of 1–5, negative/99 reassignments, extreme outlier durations)
8. Orphan foreign keys (`DEPT-99`, `AGT-999`, orphan `ticket_id` in `ticket_escalations`)
9. Inconsistent boolean/flag encodings (`Yes`, `No`, `1`, `0`, `True`, `False`, `y`, `n`)
10. Legitimately null fields on Open/In Progress/Pending Vendor/Cancelled tickets (must NOT be imputed or treated as errors)
