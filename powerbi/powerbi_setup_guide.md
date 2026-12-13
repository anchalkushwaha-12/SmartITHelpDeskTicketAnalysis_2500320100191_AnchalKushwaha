# Power BI Dashboard Build & Layout Specification

> **Environment Note:** Microsoft Power BI Desktop is not installed in the automated build environment (`PBIDesktop.exe` not detected), so no binary `.pbix` file was generated. All cleaned CSV sources (`data/clean/*.csv`), verified DAX measures (`powerbi/measures.dax`), star-schema relationships, and exact 3-page build steps are provided below so you can assemble and save `Smart_IT_HelpDesk_SLA_Dashboard.pbix` in Power BI Desktop.

---

## 1. Data Model Setup (Star Schema)

### 1.1 Import Clean CSVs (`data/clean/`)
Open **Power BI Desktop** -> **Get Data** -> **Text/CSV** and load all 6 cleaned tables:
1. `tickets.csv` -> Rename query to **`FACT_TICKETS`**
2. `ticket_escalations.csv` -> Rename query to **`FACT_ESCALATIONS`**
3. `departments.csv` -> Rename query to **`DIM_DEPARTMENT`**
4. `categories.csv` -> Rename query to **`DIM_CATEGORY`**
5. `sla_policies.csv` -> Rename query to **`DIM_SLA_POLICY`**
6. `agents.csv` -> Rename query to **`DIM_AGENT`**

### 1.2 Power Query Transformations (Important)
- In **`FACT_TICKETS`**, add a Date-only column `created_date = DateTime.Date([created_at])` and `resolved_date = DateTime.Date([resolved_at])` so relationships connect cleanly to `DIM_DATE[Date]`.
- Ensure numeric types: `first_response_mins` (Decimal), `resolution_time_hrs` (Decimal), `reassignment_count` (Whole Number, keep `null`), `csat_score` (Whole Number, keep `null`).
- Create a calculated Calendar Table **`DIM_DATE`** via **Modeling -> New Table**:
```dax
DIM_DATE =
ADDCOLUMNS(
    CALENDAR(DATE(2024, 1, 1), DATE(2025, 12, 31)),
    "Year", YEAR([Date]),
    "Quarter", "Q" & FORMAT([Date], "Q"),
    "Year-Month", FORMAT([Date], "YYYY-MM"),
    "Month Name", FORMAT([Date], "MMM"),
    "Month Num", MONTH([Date]),
    "Day Name", FORMAT([Date], "ddd"),
    "Day Num", WEEKDAY([Date], 2),
    "Is Weekend", IF(WEEKDAY([Date], 2) >= 6, "Weekend", "Weekday")
)
```
Mark `DIM_DATE` as a **Date Table** (`Mark as date table` -> `Date`).

### 1.3 Model Relationships (Single Direction `1 -> *`)
| From (Dimension `1`) | To (Fact `*`) | Active? |
| :--- | :--- | :---: |
| `DIM_DATE[Date]` | `FACT_TICKETS[created_date]` | **Yes** |
| `DIM_DATE[Date]` | `FACT_TICKETS[resolved_date]` | No (Role-Playing) |
| `DIM_DEPARTMENT[department_id]` | `FACT_TICKETS[department_id]` | **Yes** |
| `DIM_CATEGORY[category_id]` | `FACT_TICKETS[category_id]` | **Yes** |
| `DIM_SLA_POLICY[sla_policy_id]` | `FACT_TICKETS[sla_policy_id]` | **Yes** |
| `DIM_AGENT[agent_id]` | `FACT_TICKETS[agent_id]` | **Yes** |
| `FACT_TICKETS[ticket_id]` | `FACT_ESCALATIONS[ticket_id]` | **Yes** |

Create a dedicated **`_Measures`** table (`Enter Data` -> empty table) and paste all DAX measures from [`powerbi/measures.dax`](measures.dax). Format percentages (`0.0%`) and decimals (`0.00`).

---

## 2. Theme & Global Slicers
- **Color Palette:** Primary Navy `#1B365D`, Accent Teal `#008080`, Alert Coral `#D95F43`, Neutral Slate `#4A6572`, Canvas `#F7F9FC`.
- **Top/Left Slicer Panel (Synced across all 3 pages):**
  1. `DIM_DATE[Date]` (Between / Year-Quarter-Month hierarchy)
  2. `DIM_SLA_POLICY[priority]`
  3. `DIM_CATEGORY[category_name]` (with drill-down to `subcategory_name`)
  4. `DIM_DEPARTMENT[location_city]` / `department_name`
  5. `FACT_TICKETS[channel]`
  6. `FACT_TICKETS[status]`

---

## 3. Three-Page Report Layout

### Page 1: Executive Overview
- **Top Row (4 KPI Cards):**
  1. `Total Tickets`
  2. `SLA Breach Rate %` (with `MoM Breach Rate Delta (pp)` callout)
  3. `SLA Resolution Compliance %`
  4. `Avg Resolution Time (Hrs)` (with `Median Resolution Time (Hrs)` secondary label)
- **Middle Row (Trend Chart — Full Width or 65% Width):**
  - Line and Clustered Column Chart: X-axis = `DIM_DATE[Year-Quarter]` -> `DIM_DATE[Year-Month]` (Drill-down enabled); Column Y-axis = `Total Tickets`; Line Y-axis = `SLA Breach Rate %`.
- **Bottom Row (3 Breakdown Charts):**
  1. Horizontal Bar Chart: `Total Tickets` & `Category Share %` by `DIM_CATEGORY[category_name]` (drill-down to `subcategory_name`).
  2. Clustered Column Chart: `SLA Breach Rate %` and `SLA First-Response Compliance %` by `DIM_SLA_POLICY[priority]`.
  3. Donut / Bar Chart: `Total Tickets` by `FACT_TICKETS[status]` (highlighting `Active Backlog Tickets`).

### Page 2: Performance and Drivers
- **Top/Left:**
  - Clustered Bar + Line Combo: `Avg Resolution Time (Hrs)` and `SLA Breach Rate %` by `FACT_TICKETS[reassignment_count]` (illustrating the "Ping-Pong" friction curve).
  - Clustered Column Chart: `SLA Breach Rate %` and `Avg First Response (Mins)` by `FACT_TICKETS[channel]`.
- **Bottom/Right:**
  - Matrix / Bar Ranking: Top & Bottom Agents (`DIM_AGENT[agent_name]`, `support_tier`) showing `Completed Tickets`, `SLA Resolution Compliance %`, `First Contact Resolution Rate %`, and `Avg CSAT Score` (filtered to agents with >= 50 evaluated tickets; add subtitle noting non-punitive capacity planning use).
  - Driver Comparison Table: `DIM_CATEGORY[category_name]` -> `subcategory_name` with `Escalation Rate %`, `First Contact Resolution Rate %`, and `SLA Breach Risk Band` conditional formatting.

### Page 3: Segments and Details
- **Top Left:** Regional Hub Map / Bar Chart (`DIM_DEPARTMENT[location_city]`) showing `Total Tickets` and `SLA Breach Rate %`.
- **Top Right:** Department & Criticality Matrix (`DIM_DEPARTMENT[department_name]`, `criticality_tier`) with `Total Tickets`, `Active Backlog Tickets`, `Reopen Rate %`, and `Avg CSAT Score`.
- **Middle:** Arrival & Shift Heatmap Matrix (`DIM_DATE[Day Name]` rows × `DIM_AGENT[shift_window]` columns, values = `SLA Breach Rate %` with Red-Yellow-Green background scale).
- **Bottom:** Detailed Ticket Explorer Table (`ticket_id`, `created_at`, `priority`, `category_name`, `subcategory_name`, `department_name`, `channel`, `status`, `resolution_time_hrs`, `sla_breach_flag`, `reassignment_count`, `csat_score`) with CSV export enabled.

---

## 4. Validation Checklist Before Saving `.pbix`
- [ ] Verify `Total Tickets` matches `reports/kpis.json` (`14,985`).
- [ ] Verify `SLA Breach Rate %` matches `reports/kpis.json` when no slicers are active.
- [ ] Test Year -> Quarter -> Month and Category -> Subcategory drill-downs.
- [ ] Save as `powerbi/Smart_IT_HelpDesk_SLA_Dashboard.pbix`.
