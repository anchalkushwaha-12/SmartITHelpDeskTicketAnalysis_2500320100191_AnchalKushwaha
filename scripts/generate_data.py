"""
Synthetic Data Generator for Smart IT Help-Desk Ticket Analysis and SLA Monitoring.

Generates 6 interconnected relational CSV tables in data/raw/ spanning 24 months
(2024-01-01 to 2025-12-31), incorporates realistic operational drivers, seasonality,
and stochastic noise, and injects 9 controlled data-quality defect types tracked in
reports/injected_issues_manifest.csv.

Usage:
    python scripts/generate_data.py
"""

from pathlib import Path
import random
import numpy as np
import pandas as pd

# ==============================================================================
# CONFIGURATION (Reproducible Fixed Seed & Hyperparameters)
# ==============================================================================
RANDOM_SEED = 42
N_TICKETS = 15000
START_DATE = "2024-01-01"
END_DATE = "2025-12-31"

# Controlled data-quality defect counts to inject into raw tables
INJECTION_CONFIG = {
    "duplicate_exact_rows": 60,
    "duplicate_conflict_id_rows": 60,
    "missing_channel": 95,
    "missing_priority": 75,
    "missing_reassignment_count": 70,
    "inconsistent_text_labels": 310,
    "invalid_categorical_values": 45,
    "mixed_date_formats": 260,
    "negative_durations_inverted_dates": 65,
    "impossible_numeric_outliers": 55,
    "orphan_fk_tickets_dept": 15,
    "orphan_fk_tickets_agent": 15,
    "orphan_fk_escalations_ticket": 10,
    "inconsistent_flag_encodings": 420,
}

# Resolve project root relative to this script (scripts/generate_data.py -> root)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
REPORTS_DIR = PROJECT_ROOT / "reports"


def build_dimensions():
    """Create the four core dimension/lookup tables."""
    departments = pd.DataFrame([
        ("DEPT-01", "Engineering", "Core Tech", "Bengaluru", "Tier 1", 1200),
        ("DEPT-02", "Customer Support", "Operations", "Hyderabad", "Tier 1", 850),
        ("DEPT-03", "Operations", "Operations", "Pune", "Tier 1", 680),
        ("DEPT-04", "Supply Chain", "Operations", "Chennai", "Tier 2", 520),
        ("DEPT-05", "Sales & Marketing", "Commercial", "Gurugram", "Tier 2", 490),
        ("DEPT-06", "Finance", "Corporate", "Mumbai", "Tier 1", 340),
        ("DEPT-07", "Human Resources", "Corporate", "Bengaluru", "Tier 3", 210),
        ("DEPT-08", "Legal & Compliance", "Corporate", "Mumbai", "Tier 2", 160),
    ], columns=[
        "department_id", "department_name", "business_unit",
        "location_city", "criticality_tier", "headcount"
    ])

    categories = pd.DataFrame([
        ("CAT-01", "Hardware", "Laptop/Desktop Issue", "L2 Desktop Ops", 1.30),
        ("CAT-02", "Hardware", "Peripheral/Printer", "L1 Service Desk", 1.00),
        ("CAT-03", "Software", "OS & Patch Failure", "L2 Desktop Ops", 1.45),
        ("CAT-04", "Software", "Enterprise App Bug", "L2 Desktop Ops", 1.60),
        ("CAT-05", "Software", "License & Provisioning", "L1 Service Desk", 0.90),
        ("CAT-06", "Network & VPN", "VPN Connectivity", "L2 Network Ops", 1.75),
        ("CAT-07", "Network & VPN", "Wi-Fi / LAN Outage", "L2 Network Ops", 1.95),
        ("CAT-08", "Access & Identity", "SSO / MFA Lockout", "L2 IAM Team", 0.85),
        ("CAT-09", "Access & Identity", "Role & Permission Request", "L2 IAM Team", 0.95),
        ("CAT-10", "Cloud & Infrastructure", "VM / Server Down", "L3 Cloud SRE", 2.45),
        ("CAT-11", "Cloud & Infrastructure", "Database Slowdown", "L3 Cloud SRE", 2.30),
        ("CAT-12", "Software", "Email & Collaboration", "L1 Service Desk", 1.05),
    ], columns=[
        "category_id", "category_name", "subcategory_name",
        "default_team", "complexity_weight"
    ])

    sla_policies = pd.DataFrame([
        ("SLA-P1", "P1 - Critical", 15, 4.0, "N", 75),
        ("SLA-P2", "P2 - High", 30, 8.0, "N", 80),
        ("SLA-P3", "P3 - Medium", 120, 24.0, "Y", 85),
        ("SLA-P4", "P4 - Low", 240, 72.0, "Y", 90),
    ], columns=[
        "sla_policy_id", "priority", "response_target_mins",
        "resolution_target_hrs", "business_hours_only", "escalation_threshold_pct"
    ])

    agent_specs = [
        ("AGT-001", "Aarav Sharma", "L1", "L1 Service Desk", "Morning (06-14)", 2.1, "Foundational", "Y"),
        ("AGT-002", "Diya Nair", "L1", "L1 Service Desk", "General (09-17)", 3.4, "Intermediate", "Y"),
        ("AGT-003", "Rohan Verma", "L1", "L1 Service Desk", "General (09-17)", 1.2, "Foundational", "Y"),
        ("AGT-004", "Sneha Iyer", "L1", "L1 Service Desk", "Evening (14-22)", 2.8, "Intermediate", "Y"),
        ("AGT-005", "Kabir Mehta", "L1", "L1 Service Desk", "Night (22-06)", 1.5, "Foundational", "Y"),
        ("AGT-006", "Pooja Joshi", "L1", "L1 Service Desk", "Morning (06-14)", 4.0, "Intermediate", "Y"),
        ("AGT-007", "Vikram Rao", "L1", "L1 Service Desk", "General (09-17)", 0.9, "Foundational", "Y"),
        ("AGT-008", "Meera Kulkarni", "L1", "L1 Service Desk", "Evening (14-22)", 2.3, "Foundational", "Y"),
        ("AGT-009", "Arjun Das", "L1", "L1 Service Desk", "Night (22-06)", 1.8, "Foundational", "Y"),
        ("AGT-010", "Neha Bansal", "L1", "L1 Service Desk", "General (09-17)", 3.1, "Intermediate", "Y"),
        ("AGT-011", "Siddharth Pillai", "L1", "L1 Service Desk", "Morning (06-14)", 1.4, "Foundational", "Y"),
        ("AGT-012", "Tanya Kapoor", "L1", "L1 Service Desk", "Evening (14-22)", 2.6, "Intermediate", "Y"),
        ("AGT-013", "Karan Malhotra", "L1", "L1 Service Desk", "General (09-17)", 0.8, "Foundational", "N"),
        ("AGT-014", "Riya Chatterjee", "L1", "L1 Service Desk", "Night (22-06)", 2.2, "Foundational", "Y"),
        ("AGT-015", "Aditya Menon", "L2", "L2 Desktop Ops", "General (09-17)", 5.6, "Intermediate", "Y"),
        ("AGT-016", "Priya Deshmukh", "L2", "L2 Desktop Ops", "Morning (06-14)", 4.8, "Intermediate", "Y"),
        ("AGT-017", "Nikhil Saxena", "L2", "L2 Desktop Ops", "Evening (14-22)", 3.9, "Intermediate", "Y"),
        ("AGT-018", "Ananya Bose", "L2", "L2 Desktop Ops", "General (09-17)", 6.2, "Expert", "Y"),
        ("AGT-019", "Rahul Khanna", "L2", "L2 Network Ops", "General (09-17)", 6.5, "Expert", "Y"),
        ("AGT-020", "Kavya Krishnan", "L2", "L2 Network Ops", "Morning (06-14)", 4.3, "Intermediate", "Y"),
        ("AGT-021", "Devansh Tiwari", "L2", "L2 Network Ops", "Night (22-06)", 3.5, "Intermediate", "Y"),
        ("AGT-022", "Ishita Roy", "L2", "L2 Network Ops", "Evening (14-22)", 5.1, "Intermediate", "N"),
        ("AGT-023", "Manish Agarwal", "L2", "L2 IAM Team", "General (09-17)", 5.8, "Expert", "Y"),
        ("AGT-024", "Swati Mishra", "L2", "L2 IAM Team", "Morning (06-14)", 4.2, "Intermediate", "Y"),
        ("AGT-025", "Harsh Vardhan", "L2", "L2 IAM Team", "Evening (14-22)", 3.0, "Intermediate", "Y"),
        ("AGT-026", "Shruti Hegde", "L2", "L2 IAM Team", "General (09-17)", 4.7, "Intermediate", "Y"),
        ("AGT-027", "Pranav Kulkarni", "L3", "L3 Cloud SRE", "General (09-17)", 8.4, "Expert", "Y"),
        ("AGT-028", "Nandini Reddy", "L3", "L3 Cloud SRE", "Morning (06-14)", 9.1, "Expert", "Y"),
        ("AGT-029", "Yashwant Sinha", "L3", "L3 Cloud SRE", "Evening (14-22)", 7.3, "Expert", "Y"),
        ("AGT-030", "Aditi Sen", "L3", "L3 Cloud SRE", "Night (22-06)", 6.8, "Expert", "Y"),
        ("AGT-031", "Varun Bhatt", "L3", "L3 Cloud SRE", "General (09-17)", 7.9, "Expert", "Y"),
        ("AGT-032", "Ritika Ghosh", "L3", "L3 Cloud SRE", "Evening (14-22)", 6.1, "Intermediate", "Y"),
    ]
    agents = pd.DataFrame(agent_specs, columns=[
        "agent_id", "agent_name", "support_tier", "primary_team",
        "shift_window", "experience_years", "certification_level", "is_active"
    ])
    return departments, categories, sla_policies, agents


def generate_arrival_timestamps(rng, n_tickets):
    """Generate 24 months of realistic arrival timestamps with seasonality and workday peaks."""
    all_days = pd.date_range(START_DATE, END_DATE, freq="D")
    month_weights = {
        1: 0.98, 2: 0.90, 3: 1.22, 4: 0.96, 5: 1.00, 6: 1.04,
        7: 1.20, 8: 1.02, 9: 1.05, 10: 1.18, 11: 1.24, 12: 0.92,
    }
    dow_weights = {0: 1.28, 1: 1.15, 2: 1.10, 3: 1.05, 4: 0.98, 5: 0.32, 6: 0.22}

    day_probs = np.array([
        month_weights[d.month] * dow_weights[d.dayofweek] * (1.06 if d.year == 2025 else 1.0)
        for d in all_days
    ])
    day_probs = day_probs / day_probs.sum()

    chosen_days = rng.choice(all_days, size=n_tickets, p=day_probs)
    # Hourly arrival profile (peak 09-12 and 14-17 IST)
    hour_weights = np.array([
        0.8, 0.6, 0.5, 0.5, 0.7, 1.2, 2.2, 3.8, 6.2, 9.5, 10.2, 9.0,
        6.8, 7.2, 8.8, 9.2, 8.5, 6.5, 4.2, 3.0, 2.4, 1.8, 1.3, 1.0
    ])
    hour_probs = hour_weights / hour_weights.sum()
    hours = rng.choice(np.arange(24), size=n_tickets, p=hour_probs)
    minutes = rng.integers(0, 60, size=n_tickets)
    seconds = rng.integers(0, 60, size=n_tickets)

    timestamps = pd.to_datetime(chosen_days) + pd.to_timedelta(hours, unit="h") + \
        pd.to_timedelta(minutes, unit="m") + pd.to_timedelta(seconds, unit="s")
    timestamps = pd.Series(timestamps).sort_values().reset_index(drop=True)
    return timestamps


def generate_clean_facts(rng, departments, categories, sla_policies, agents):
    """Generate clean tickets and ticket_escalations tables driven by realistic operational logic."""
    created_ts = generate_arrival_timestamps(rng, N_TICKETS)

    # Department weights driven by headcount & operational ticket intensity
    dept_weights = np.array([0.28, 0.20, 0.15, 0.10, 0.10, 0.08, 0.05, 0.04])
    dept_idx = rng.choice(len(departments), size=N_TICKETS, p=dept_weights)
    dept_ids = departments["department_id"].values[dept_idx]

    # Category weights (Software & Access highest frequency; Cloud Infrastructure rarer but complex)
    cat_weights = np.array([0.11, 0.06, 0.09, 0.10, 0.11, 0.10, 0.05, 0.12, 0.09, 0.04, 0.04, 0.09])
    cat_idx = rng.choice(len(categories), size=N_TICKETS, p=cat_weights)
    cat_rows = categories.iloc[cat_idx].reset_index(drop=True)

    channels = ["Self-Service Portal", "Email", "Phone", "Teams/Slack Bot", "Walk-in"]
    channel_probs = [0.36, 0.25, 0.17, 0.16, 0.06]
    chosen_channels = rng.choice(channels, size=N_TICKETS, p=channel_probs)

    # Priority depends slightly on category complexity (Cloud outages more likely P1/P2)
    sla_map = sla_policies.set_index("priority")
    priorities_list = ["P1 - Critical", "P2 - High", "P3 - Medium", "P4 - Low"]
    chosen_priorities = []
    for cid in cat_rows["category_id"].values:
        if cid in ("CAT-10", "CAT-11"):
            p = rng.choice(priorities_list, p=[0.18, 0.34, 0.36, 0.12])
        elif cid in ("CAT-06", "CAT-07"):
            p = rng.choice(priorities_list, p=[0.10, 0.28, 0.44, 0.18])
        elif cid in ("CAT-05", "CAT-08", "CAT-09", "CAT-12"):
            p = rng.choice(priorities_list, p=[0.03, 0.14, 0.50, 0.33])
        else:
            p = rng.choice(priorities_list, p=[0.06, 0.22, 0.48, 0.24])
        chosen_priorities.append(p)
    chosen_priorities = np.array(chosen_priorities)
    sla_ids = np.array([sla_map.loc[p, "sla_policy_id"] for p in chosen_priorities])

    # Status probabilities (realistic backlog & cancellation mix)
    statuses = ["Closed", "Resolved", "In Progress", "Pending Vendor", "Open", "Cancelled"]
    status_probs = [0.745, 0.120, 0.055, 0.035, 0.025, 0.020]
    chosen_statuses = rng.choice(statuses, size=N_TICKETS, p=status_probs)

    # Agent assignment matching category default team or L1 intake (inactive agents only in 2024)
    agents_by_team = {
        team: grp.reset_index(drop=True) for team, grp in agents.groupby("primary_team")
    }
    l1_agents = agents_by_team["L1 Service Desk"]

    channel_resp_mult = {
        "Phone": 0.55, "Walk-in": 0.65, "Teams/Slack Bot": 0.85,
        "Self-Service Portal": 1.00, "Email": 1.45,
    }
    prio_base_resp = {
        "P1 - Critical": 10.5, "P2 - High": 20.0, "P3 - Medium": 62.0, "P4 - Low": 115.0
    }
    prio_base_res = {
        "P1 - Critical": 2.1, "P2 - High": 4.3, "P3 - Medium": 10.8, "P4 - Low": 24.5
    }
    peak_months = {3, 7, 10, 11}

    ticket_records = []
    escalation_records = []
    esc_counter = 1

    year_counters = {2024: 0, 2025: 0}

    for i in range(N_TICKETS):
        c_ts = created_ts.iloc[i]
        year_counters[c_ts.year] += 1
        tkt_id = f"TKT-{c_ts.year}-{year_counters[c_ts.year]:05d}"

        prio = chosen_priorities[i]
        sla_id = sla_ids[i]
        resp_target = float(sla_map.loc[prio, "response_target_mins"])
        res_target = float(sla_map.loc[prio, "resolution_target_hrs"])
        chan = chosen_channels[i]
        status = chosen_statuses[i]
        cat_id = cat_rows.loc[i, "category_id"]
        def_team = cat_rows.loc[i, "default_team"]
        comp_w = float(cat_rows.loc[i, "complexity_weight"])

        # Choose handling agent (some Open tickets remain unassigned)
        unassigned_open = (status == "Open" and rng.random() < 0.40)
        if unassigned_open:
            agent_row = None
            agent_id = None
            exp_years = 2.0
        else:
            # 60% routed through L1 first or directly to default team
            pool = agents_by_team[def_team] if rng.random() < 0.65 else l1_agents
            if c_ts.year == 2025:
                active_pool = pool[pool["is_active"] == "Y"]
                if len(active_pool) > 0:
                    pool = active_pool
            agent_row = pool.iloc[int(rng.integers(0, len(pool)))]
            agent_id = agent_row["agent_id"]
            exp_years = float(agent_row["experience_years"])

        # Congestion factor from seasonality, weekend, and night hours
        congestion = 1.0
        if c_ts.month in peak_months:
            congestion *= 1.16
        if c_ts.dayofweek >= 5:
            congestion *= 1.24
        if c_ts.hour >= 22 or c_ts.hour < 6:
            congestion *= 1.22

        # Reassignment count driven by complexity, channel=Email, and lower experience
        re_prob_boost = 0.0
        if comp_w >= 1.6:
            re_prob_boost += 0.14
        if chan == "Email":
            re_prob_boost += 0.08
        if exp_years < 2.5:
            re_prob_boost += 0.06

        p_re0 = max(0.42, 0.76 - re_prob_boost)
        p_re1 = min(0.32, 0.16 + re_prob_boost * 0.55)
        p_re2 = min(0.18, 0.06 + re_prob_boost * 0.30)
        p_re3 = max(0.01, 1.0 - (p_re0 + p_re1 + p_re2))
        re_probs = np.array([p_re0, p_re1, p_re2, p_re3])
        re_probs /= re_probs.sum()
        reassignments = int(rng.choice([0, 1, 2, 3], p=re_probs))

        # Open & unassigned tickets rarely have first response
        has_first_response = not (status == "Open" and (agent_id is None or rng.random() < 0.55))

        if has_first_response:
            resp_noise = float(np.exp(rng.normal(0.0, 0.45)))
            resp_mins = round(
                max(1.5, prio_base_resp[prio] * channel_resp_mult[chan] * congestion * resp_noise),
                2
            )
            first_resp_ts = c_ts + pd.to_timedelta(resp_mins, unit="m")
            sla_resp_met = "Y" if resp_mins <= resp_target else "N"
        else:
            resp_mins = np.nan
            first_resp_ts = pd.NaT
            sla_resp_met = None

        # Only Resolved or Closed tickets have resolution durations & outcomes
        if status in ("Resolved", "Closed"):
            exp_factor = max(0.70, 1.15 - 0.04 * exp_years)
            res_noise = float(np.exp(rng.normal(0.0, 0.42)))
            re_delay = sum(rng.uniform(2.3, 4.3) for _ in range(reassignments))
            res_hrs = round(
                max(0.25, prio_base_res[prio] * comp_w * congestion * exp_factor * res_noise + re_delay),
                2
            )
            # Ensure resolved_at >= first_response_at
            min_res_hrs = (resp_mins / 60.0) + 0.08 if not np.isnan(resp_mins) else 0.15
            if res_hrs < min_res_hrs:
                res_hrs = round(min_res_hrs + rng.uniform(0.1, 0.8), 2)

            resolved_ts = c_ts + pd.to_timedelta(res_hrs, unit="h")
            sla_res_met = "Y" if res_hrs <= res_target else "N"
            breach_flag = "Y" if (sla_resp_met == "N" or sla_res_met == "N") else "N"

            # FCR possible only when 0 reassignments and L1/single-touch resolution
            fcr_prob = max(0.12, min(0.90, 0.78 - 0.18 * (comp_w - 1.0) + 0.03 * exp_years))
            fcr_flag = "Y" if (reassignments == 0 and rng.random() < fcr_prob) else "N"

            reopen_prob = 0.03 + (0.04 if breach_flag == "Y" else 0.0) + (0.03 if reassignments >= 2 else 0.0)
            reopened_flag = "Y" if rng.random() < reopen_prob else "N"

            if status == "Closed":
                close_delay_hrs = float(rng.uniform(0.5, 16.0))
                closed_ts = resolved_ts + pd.to_timedelta(close_delay_hrs, unit="h")
            else:
                closed_ts = pd.NaT

            # CSAT survey response (~65% response rate among completed tickets)
            if rng.random() < 0.65:
                base_csat = 4.55
                if breach_flag == "Y":
                    base_csat -= 1.25
                if reassignments >= 2:
                    base_csat -= 0.55
                elif reassignments == 1:
                    base_csat -= 0.20
                if reopened_flag == "Y":
                    base_csat -= 0.50
                if fcr_flag == "Y":
                    base_csat += 0.25
                raw_score = base_csat + rng.normal(0.0, 0.55)
                csat_score = int(np.clip(np.round(raw_score), 1, 5))
            else:
                csat_score = np.nan
        else:
            # Legitimately unresolved / active / pending / cancelled tickets
            res_hrs = np.nan
            resolved_ts = pd.NaT
            closed_ts = pd.NaT
            sla_res_met = None
            breach_flag = None
            fcr_flag = None
            reopened_flag = "N"
            csat_score = np.nan

        ticket_records.append({
            "ticket_id": tkt_id,
            "created_at": c_ts.strftime("%Y-%m-%d %H:%M:%S"),
            "first_response_at": first_resp_ts.strftime("%Y-%m-%d %H:%M:%S") if pd.notna(first_resp_ts) else "",
            "resolved_at": resolved_ts.strftime("%Y-%m-%d %H:%M:%S") if pd.notna(resolved_ts) else "",
            "closed_at": closed_ts.strftime("%Y-%m-%d %H:%M:%S") if pd.notna(closed_ts) else "",
            "department_id": dept_ids[i],
            "category_id": cat_id,
            "sla_policy_id": sla_id,
            "agent_id": agent_id if agent_id is not None else "",
            "priority": prio,
            "channel": chan,
            "status": status,
            "first_response_mins": resp_mins if not np.isnan(resp_mins) else np.nan,
            "resolution_time_hrs": res_hrs if not np.isnan(res_hrs) else np.nan,
            "sla_response_met": sla_resp_met if sla_resp_met is not None else "",
            "sla_resolution_met": sla_res_met if sla_res_met is not None else "",
            "sla_breach_flag": breach_flag if breach_flag is not None else "",
            "first_contact_resolution": fcr_flag if fcr_flag is not None else "",
            "reopened_flag": reopened_flag,
            "reassignment_count": reassignments,
            "csat_score": csat_score if not np.isnan(csat_score) else np.nan,
        })

        # Create escalation events when ticket had reassignments (and has an agent & response)
        if reassignments >= 1 and status != "Cancelled" and agent_id is not None:
            n_esc = 1 if reassignments == 1 else (2 if (comp_w >= 1.6 or prio in ("P1 - Critical", "P2 - High")) and rng.random() < 0.60 else 1)
            reasons = ["Technical Complexity", "Missing Permissions", "SLA Risk", "Vendor Dependency", "Major Incident"]
            reason_probs = [0.36, 0.22, 0.24, 0.11, 0.07]

            max_window_mins = max(30.0, (res_hrs * 60.0 * 0.7) if not np.isnan(res_hrs) else 180.0)
            start_offset = (resp_mins + 5.0) if not np.isnan(resp_mins) else 15.0

            for step in range(n_esc):
                from_tier = "L1" if step == 0 else "L2"
                to_tier = "L2" if step == 0 else "L3"
                step_frac = 0.30 if step == 0 else 0.65
                esc_offset_mins = start_offset + max(10.0, max_window_mins * step_frac * rng.uniform(0.5, 1.0))
                esc_ts = c_ts + pd.to_timedelta(esc_offset_mins, unit="m")

                esc_pool = agents[agents["support_tier"] == from_tier]
                esc_by = esc_pool.iloc[int(rng.integers(0, len(esc_pool)))]["agent_id"]

                escalation_records.append({
                    "escalation_id": f"ESC-{esc_counter:05d}",
                    "ticket_id": tkt_id,
                    "from_tier": from_tier,
                    "to_tier": to_tier,
                    "escalated_at": esc_ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "escalation_reason": rng.choice(reasons, p=reason_probs),
                    "escalated_by_agent_id": esc_by,
                    "handoff_delay_mins": round(float(rng.uniform(12.0, 95.0)), 1),
                })
                esc_counter += 1

    tickets_df = pd.DataFrame(ticket_records)
    escalations_df = pd.DataFrame(escalation_records)
    return tickets_df, escalations_df


def inject_quality_issues(rng, py_rng, categories, tickets, escalations):
    """
    Inject controlled, documented data-quality anomalies into raw DataFrames
    while tracking exact injected counts in a manifest.
    """
    manifest = []
    t = tickets.copy()
    c = categories.copy()
    e = escalations.copy()

    n_base = len(t)
    # Identify indices of completed tickets for clean anomaly placement without colliding with Open/Cancelled
    completed_idx = t.index[t["status"].isin(["Closed", "Resolved"])].to_numpy()
    all_idx = np.arange(n_base)

    # 1. Legitimate unresolved nulls baseline (for manifest verification)
    legit_unresolved = int(t["status"].isin(["Open", "In Progress", "Pending Vendor", "Cancelled"]).sum())
    manifest.append({
        "issue_type": "legitimate_unresolved_nulls",
        "table_name": "tickets",
        "rows_injected": legit_unresolved,
        "notes": "Open/In Progress/Pending Vendor/Cancelled rows legitimately missing resolved_at and SLA resolution flags; must be retained as NULL.",
    })

    # Track reserved rows so duration/numeric/format defects stay cleanly traceable
    used_rows = set()

    def pick_rows(pool, k):
        avail = [idx for idx in pool if idx not in used_rows]
        chosen = py_rng.sample(avail, min(k, len(avail)))
        used_rows.update(chosen)
        return chosen

    # 2. Missing non-key attributes
    miss_chan = pick_rows(all_idx, INJECTION_CONFIG["missing_channel"])
    t.loc[miss_chan, "channel"] = np.nan

    miss_prio = pick_rows(all_idx, INJECTION_CONFIG["missing_priority"])
    t.loc[miss_prio, "priority"] = np.nan

    miss_reassign = pick_rows(all_idx, INJECTION_CONFIG["missing_reassignment_count"])
    t.loc[miss_reassign, "reassignment_count"] = np.nan

    manifest.append({
        "issue_type": "missing_non_key_fields",
        "table_name": "tickets",
        "rows_injected": len(miss_chan) + len(miss_prio) + len(miss_reassign),
        "notes": f"channel={len(miss_chan)}, priority={len(miss_prio)}, reassignment_count={len(miss_reassign)}",
    })

    # 3. Inconsistent text labels (case, spaces, typos)
    text_rows = pick_rows(all_idx, INJECTION_CONFIG["inconsistent_text_labels"])
    dirty_prio_map = {
        "P1 - Critical": ["p1 - critical", " P1 - Critical ", "P1-Critcal"],
        "P2 - High": ["P2-High", "p2 - high ", "P2 - Hgh"],
        "P3 - Medium": ["P3 - Meduim", "p3-medium", " P3 - Medium"],
        "P4 - Low": ["low", "p4 - low ", "P4-Low"],
    }
    dirty_chan_map = {
        "Self-Service Portal": ["self-service portal", " Portal ", "Self Service Portal"],
        "Email": ["email", "E-mail", " Email "],
        "Phone": ["phone", " Phone "],
        "Teams/Slack Bot": ["Teams / Slack", "teams/slack bot"],
        "Walk-in": ["Walk In", "walk-in "],
    }
    for j, r_idx in enumerate(text_rows):
        if j % 2 == 0:
            cur = t.loc[r_idx, "priority"]
            if cur in dirty_prio_map:
                t.loc[r_idx, "priority"] = py_rng.choice(dirty_prio_map[cur])
        else:
            cur = t.loc[r_idx, "channel"]
            if cur in dirty_chan_map:
                t.loc[r_idx, "channel"] = py_rng.choice(dirty_chan_map[cur])

    # Also dirty 2 category names in categories.csv
    c.loc[0, "category_name"] = " Hardware "
    c.loc[5, "category_name"] = "Network & vpn"

    manifest.append({
        "issue_type": "inconsistent_text_labels",
        "table_name": "tickets, categories",
        "rows_injected": len(text_rows) + 2,
        "notes": f"{len(text_rows)} ticket priority/channel casing/typo/space variations + 2 category_name variations",
    })

    # 4. Invalid categorical values
    invalid_cat_rows = pick_rows(all_idx, INJECTION_CONFIG["invalid_categorical_values"])
    for j, r_idx in enumerate(invalid_cat_rows):
        if j % 2 == 0:
            t.loc[r_idx, "channel"] = py_rng.choice(["Fax", "Carrier_Legacy", "Unknown_Portal"])
        else:
            t.loc[r_idx, "status"] = py_rng.choice(["Stuck_Queue", "Legacy_Unknown"])
    manifest.append({
        "issue_type": "invalid_categorical_values",
        "table_name": "tickets",
        "rows_injected": len(invalid_cat_rows),
        "notes": "Non-domain channel or status labels injected",
    })

    # 5. Mixed date formats in created_at
    date_rows = pick_rows(all_idx, INJECTION_CONFIG["mixed_date_formats"])
    for j, r_idx in enumerate(date_rows):
        dt = pd.to_datetime(t.loc[r_idx, "created_at"])
        if j % 3 == 0:
            t.loc[r_idx, "created_at"] = dt.strftime("%d/%m/%Y %H:%M")
        elif j % 3 == 1:
            t.loc[r_idx, "created_at"] = dt.strftime("%m-%d-%Y %H:%M:%S")
        else:
            t.loc[r_idx, "created_at"] = dt.strftime("%Y/%m/%d %H:%M:%S")
    manifest.append({
        "issue_type": "mixed_date_formats",
        "table_name": "tickets",
        "rows_injected": len(date_rows),
        "notes": "created_at formatted as DD/MM/YYYY, MM-DD-YYYY, or YYYY/MM/DD instead of ISO",
    })

    # 6. Negative durations and inverted timestamps (resolved_at < created_at)
    neg_rows = pick_rows(completed_idx, INJECTION_CONFIG["negative_durations_inverted_dates"])
    for j, r_idx in enumerate(neg_rows):
        if j % 2 == 0:
            c_dt = pd.to_datetime(t.loc[r_idx, "created_at"])
            bad_res = c_dt - pd.Timedelta(hours=py_rng.uniform(1.0, 12.0))
            t.loc[r_idx, "resolved_at"] = bad_res.strftime("%Y-%m-%d %H:%M:%S")
            t.loc[r_idx, "resolution_time_hrs"] = -round(py_rng.uniform(1.0, 12.0), 2)
        else:
            t.loc[r_idx, "first_response_mins"] = -round(py_rng.uniform(2.0, 45.0), 2)
    manifest.append({
        "issue_type": "negative_durations_and_inverted_dates",
        "table_name": "tickets",
        "rows_injected": len(neg_rows),
        "notes": "Inverted resolved_at < created_at or negative first_response_mins",
    })

    # 7. Impossible numeric values & extreme outliers
    outlier_rows = pick_rows(completed_idx, INJECTION_CONFIG["impossible_numeric_outliers"])
    for j, r_idx in enumerate(outlier_rows):
        mod = j % 3
        if mod == 0:
            t.loc[r_idx, "csat_score"] = py_rng.choice([0, 9, -1])
        elif mod == 1:
            t.loc[r_idx, "reassignment_count"] = py_rng.choice([-2, 99])
        else:
            t.loc[r_idx, "resolution_time_hrs"] = round(py_rng.uniform(5000.0, 9999.0), 1)
    manifest.append({
        "issue_type": "impossible_numeric_outliers",
        "table_name": "tickets",
        "rows_injected": len(outlier_rows),
        "notes": "Out-of-range CSAT (0,9,-1), reassignment_count (-2,99), or extreme resolution_time_hrs (>=5000h)",
    })

    # 8. Orphan foreign keys
    orphan_dept = pick_rows(all_idx, INJECTION_CONFIG["orphan_fk_tickets_dept"])
    t.loc[orphan_dept, "department_id"] = "DEPT-99"

    orphan_agt = pick_rows(all_idx, INJECTION_CONFIG["orphan_fk_tickets_agent"])
    t.loc[orphan_agt, "agent_id"] = "AGT-999"

    esc_orphan_rows = []
    for k in range(1, INJECTION_CONFIG["orphan_fk_escalations_ticket"] + 1):
        esc_orphan_rows.append({
            "escalation_id": f"ESC-ORPHAN-{k:03d}",
            "ticket_id": f"TKT-ORPHAN-{k:05d}",
            "from_tier": "L1",
            "to_tier": "L2",
            "escalated_at": "2025-06-15 11:30:00",
            "escalation_reason": "Technical Complexity",
            "escalated_by_agent_id": "AGT-001",
            "handoff_delay_mins": 25.0,
        })
    e = pd.concat([e, pd.DataFrame(esc_orphan_rows)], ignore_index=True)

    manifest.append({
        "issue_type": "orphan_foreign_keys",
        "table_name": "tickets, ticket_escalations",
        "rows_injected": len(orphan_dept) + len(orphan_agt) + len(esc_orphan_rows),
        "notes": f"DEPT-99={len(orphan_dept)}, AGT-999={len(orphan_agt)}, orphan escalations={len(esc_orphan_rows)}",
    })

    # 9. Inconsistent boolean/flag encodings
    flag_cols = [
        "sla_response_met", "sla_resolution_met",
        "sla_breach_flag", "first_contact_resolution", "reopened_flag"
    ]
    flag_rows = pick_rows(completed_idx, INJECTION_CONFIG["inconsistent_flag_encodings"])
    y_variants = ["Yes", "1", "True", "y"]
    n_variants = ["No", "0", "False", "n"]
    for j, r_idx in enumerate(flag_rows):
        col = flag_cols[j % len(flag_cols)]
        val = t.loc[r_idx, col]
        if val == "Y":
            t.loc[r_idx, col] = py_rng.choice(y_variants)
        elif val == "N":
            t.loc[r_idx, col] = py_rng.choice(n_variants)
    manifest.append({
        "issue_type": "inconsistent_flag_encodings",
        "table_name": "tickets",
        "rows_injected": len(flag_rows),
        "notes": "Mixed Yes/No/1/0/True/False/y/n encodings across SLA, FCR, and reopened flags",
    })

    # 10. Duplicate ticket records (append at the end so base row indices remain undisturbed)
    exact_dup_idx = py_rng.sample(list(all_idx), INJECTION_CONFIG["duplicate_exact_rows"])
    exact_dups = t.loc[exact_dup_idx].copy()

    conflict_pool = [idx for idx in completed_idx if idx not in exact_dup_idx]
    conflict_dup_idx = py_rng.sample(conflict_pool, INJECTION_CONFIG["duplicate_conflict_id_rows"])
    conflict_dups = t.loc[conflict_dup_idx].copy()
    # Slightly alter channel spacing or increment CSAT/reassignment to test deduplication tie-breaker
    for r_idx in conflict_dups.index:
        if pd.notna(conflict_dups.loc[r_idx, "resolved_at"]) and str(conflict_dups.loc[r_idx, "resolved_at"]) != "":
            dt = pd.to_datetime(conflict_dups.loc[r_idx, "resolved_at"], errors="coerce")
            if pd.notna(dt):
                conflict_dups.loc[r_idx, "resolved_at"] = (dt + pd.Timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M:%S")

    t = pd.concat([t, exact_dups, conflict_dups], ignore_index=True)

    manifest.append({
        "issue_type": "duplicate_ticket_records",
        "table_name": "tickets",
        "rows_injected": len(exact_dups) + len(conflict_dups),
        "notes": f"exact_duplicates={len(exact_dups)}, conflicting_id_duplicates={len(conflict_dups)}",
    })

    return c, t, e, pd.DataFrame(manifest)


def main():
    rng = np.random.default_rng(RANDOM_SEED)
    py_rng = random.Random(RANDOM_SEED)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    departments, categories, sla_policies, agents = build_dimensions()
    tickets_clean, escalations_clean = generate_clean_facts(
        rng, departments, categories, sla_policies, agents
    )
    categories_raw, tickets_raw, escalations_raw, manifest_df = inject_quality_issues(
        rng, py_rng, categories, tickets_clean, escalations_clean
    )

    departments.to_csv(RAW_DIR / "departments.csv", index=False)
    categories_raw.to_csv(RAW_DIR / "categories.csv", index=False)
    sla_policies.to_csv(RAW_DIR / "sla_policies.csv", index=False)
    agents.to_csv(RAW_DIR / "agents.csv", index=False)
    tickets_raw.to_csv(RAW_DIR / "tickets.csv", index=False)
    escalations_raw.to_csv(RAW_DIR / "ticket_escalations.csv", index=False)
    manifest_df.to_csv(REPORTS_DIR / "injected_issues_manifest.csv", index=False)

    print(f"Generated raw tables in: {RAW_DIR}")
    print(f"  departments.csv       : {len(departments):,} rows")
    print(f"  categories.csv        : {len(categories_raw):,} rows")
    print(f"  sla_policies.csv      : {len(sla_policies):,} rows")
    print(f"  agents.csv            : {len(agents):,} rows")
    print(f"  tickets.csv           : {len(tickets_raw):,} rows (base {N_TICKETS:,} + {len(tickets_raw) - N_TICKETS} duplicates)")
    print(f"  ticket_escalations.csv: {len(escalations_raw):,} rows")
    print(f"Saved manifest to       : {REPORTS_DIR / 'injected_issues_manifest.csv'}")


if __name__ == "__main__":
    main()
