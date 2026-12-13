# Star Schema & Relational Design (`docs/star_schema.md`)

**Mermaid ER Diagram:** [`docs/er_diagram.mmd`](er_diagram.mmd)  
**Oracle DDL:** [`sql/oracle_schema.sql`](../sql/oracle_schema.sql)

---

## 1. Star Schema Architecture & Fact Grains
This analytical warehouse adopts a **Dual-Fact Star Schema** centered on IT service desk operations:

1. **Primary Fact Table — `FACT_TICKETS`**
   - **Grain:** **One row per unique IT help-desk ticket** (`ticket_id`).
   - **Measures:** `first_response_mins`, `resolution_time_hrs`, `reassignment_count`, `csat_score`, plus binary SLA/quality indicators (`sla_response_met`, `sla_resolution_met`, `sla_breach_flag`, `first_contact_resolution`, `reopened_flag`).
   - **Degenerate / Ticket Attributes:** `priority`, `channel`, `status`.

2. **Secondary Event Fact Table — `FACT_ESCALATIONS`**
   - **Grain:** **One row per tier-to-tier escalation event** (`escalation_id`) linked back to `FACT_TICKETS` via `ticket_id`.
   - **Measures:** `handoff_delay_mins`.
   - **Attributes:** `from_tier`, `to_tier`, `escalation_reason`.

---

## 2. Conformed & Role-Playing Dimensions

| Dimension Table | Key | Relationship to Fact | Role / Purpose |
| :--- | :--- | :--- | :--- |
| **`DIM_DATE`** | `date_key` (`YYYYMMDD`) | **1:N (Role-Playing)** | Joined on `created_date_key` (arrival cohort), `resolved_date_key` (resolution date), and `escalated_date_key`. |
| **`DIM_DEPARTMENT`** | `department_id` | **1:N** | Corporate department, business unit, Indian hub city, criticality tier, and headcount. |
| **`DIM_CATEGORY`** | `category_id` | **1:N** | 2-level hierarchy (`category_name` > `subcategory_name`), default team, and technical `complexity_weight`. |
| **`DIM_SLA_POLICY`** | `sla_policy_id` | **1:N** | Contractual `response_target_mins`, `resolution_target_hrs`, and business-hours flags per priority. |
| **`DIM_AGENT`** | `agent_id` | **1:N (Nullable on `FACT_TICKETS`)** | Support tier (`L1`/`L2`/`L3`), primary team, shift window, experience, certification, and active status. |

---

## 3. Draw.io Diagram Creation Instructions
To render a publication-ready Star Schema diagram in **draw.io (diagrams.net)** for your project report or slides:
1. Open [app.diagrams.net](https://app.diagrams.net/) and create a **Blank Diagram**.
2. Enable **Entity Relation** shapes in the left sidebar (`+ More Shapes` -> check **Entity Relation**).
3. Place **`FACT_TICKETS`** in the center using a dark navy header (`#1B365D`) and list PK `ticket_id`, FKs (`created_date_key`, `resolved_date_key`, `department_id`, `category_id`, `sla_policy_id`, `agent_id`), and key measures.
4. Arrange the five dimensions around `FACT_TICKETS` in a star layout (`DIM_DATE` top-left, `DIM_DEPARTMENT` top-right, `DIM_CATEGORY` bottom-left, `DIM_SLA_POLICY` bottom-center, `DIM_AGENT` bottom-right) with slate-blue headers (`#2B5B84`).
5. Place **`FACT_ESCALATIONS`** to the right of `FACT_TICKETS` and connect `FACT_TICKETS.ticket_id` -> `FACT_ESCALATIONS.ticket_id` (`1:0..N` crow's-foot connector), plus links to `DIM_DATE` and `DIM_AGENT`.
6. Draw **two dashed/labeled connectors** between `DIM_DATE` and `FACT_TICKETS` labeled `created_date_key (Active)` and `resolved_date_key (Inactive/Role-Playing)` to illustrate the role-playing date relationship.
7. Export as high-resolution PNG (`300 DPI`) and SVG for inclusion in documentation and slides.
