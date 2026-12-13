"""
Data Cleaning & Quality Assurance Pipeline for Smart IT Help-Desk Ticket Analysis.

Reads raw CSVs from data/raw/, audits and remediates all injected data-quality
defects without silent deletions, preserves legitimately null unresolved records,
enforces referential integrity, writes cleaned CSVs to data/clean/, and saves
audit logs to reports/data_quality_log.csv and reports/data_quality_summary.json.

Usage:
    python scripts/clean_data.py
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"

VALID_PRIORITIES = {"P1 - Critical", "P2 - High", "P3 - Medium", "P4 - Low"}
VALID_CHANNELS = {
    "Self-Service Portal", "Email", "Phone", "Teams/Slack Bot", "Walk-in"
}
VALID_STATUSES = {
    "Closed", "Resolved", "In Progress", "Pending Vendor", "Open", "Cancelled"
}
UNRESOLVED_STATUSES = {"Open", "In Progress", "Pending Vendor", "Cancelled"}


def parse_mixed_datetime(series):
    """Parse timestamps formatted in ISO or mixed regional formats into pandas Timestamp."""
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%m-%d-%Y %H:%M:%S",
        "%Y/%m/%d %H:%M:%S",
        "%Y-%m-%d",
    ]
    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    s_clean = series.astype("string").str.strip()
    non_empty = s_clean.notna() & (s_clean != "") & (s_clean.str.lower() != "nan")

    for fmt in formats:
        mask = non_empty & parsed.isna()
        if not mask.any():
            break
        parsed.loc[mask] = pd.to_datetime(s_clean.loc[mask], format=fmt, errors="coerce")

    # Fallback parser for any remaining valid date strings
    remaining = non_empty & parsed.isna()
    if remaining.any():
        parsed.loc[remaining] = pd.to_datetime(s_clean.loc[remaining], errors="coerce")
    return parsed


def standardize_flag(series):
    """Standardize boolean/flag encodings to 'Y'/'N' while preserving true NULLs."""
    mapping = {
        "Y": "Y", "YES": "Y", "1": "Y", "1.0": "Y", "TRUE": "Y", "T": "Y",
        "N": "N", "NO": "N", "0": "N", "0.0": "N", "FALSE": "N", "F": "N",
    }
    s = series.astype("string").str.strip().str.upper()
    cleaned = s.map(mapping)
    changed_mask = series.notna() & (series.astype("string").str.strip() != "") & (
        series.astype("string").str.strip() != cleaned.fillna("")
    )
    return cleaned, int(changed_mask.sum())


def standardize_priority(val):
    """Map noisy priority strings/typos to canonical P1-P4 labels."""
    if pd.isna(val):
        return np.nan
    s = str(val).strip().lower().replace("_", " ").replace("-", " ")
    s = " ".join(s.split())
    if "p1" in s or "crit" in s:
        return "P1 - Critical"
    if "p2" in s or "high" in s or "hgh" in s:
        return "P2 - High"
    if "p3" in s or "med" in s:
        return "P3 - Medium"
    if "p4" in s or "low" in s:
        return "P4 - Low"
    return np.nan


def standardize_channel(val):
    """Map noisy intake channel strings to canonical channel names or flag invalid ones."""
    if pd.isna(val):
        return np.nan
    s = str(val).strip().lower()
    if s in ("self-service portal", "self service portal", "portal"):
        return "Self-Service Portal"
    if s in ("email", "e-mail", "mail"):
        return "Email"
    if s in ("phone", "telephone", "call"):
        return "Phone"
    if s in ("teams/slack bot", "teams / slack", "teams", "slack", "teams/slack"):
        return "Teams/Slack Bot"
    if s in ("walk-in", "walk in", "walkin"):
        return "Walk-in"
    return "__INVALID__"


def main():
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # Load all raw tables
    departments = pd.read_csv(RAW_DIR / "departments.csv")
    categories = pd.read_csv(RAW_DIR / "categories.csv")
    sla_policies = pd.read_csv(RAW_DIR / "sla_policies.csv")
    agents = pd.read_csv(RAW_DIR / "agents.csv")
    tickets = pd.read_csv(RAW_DIR / "tickets.csv", dtype={"ticket_id": "string"})
    escalations = pd.read_csv(RAW_DIR / "ticket_escalations.csv")

    orig_ticket_rows = len(tickets)
    orig_esc_rows = len(escalations)
    quality_log = []

    # --------------------------------------------------------------------------
    # 1. Clean Dimension Tables
    # --------------------------------------------------------------------------
    cat_name_map = {
        "hardware": "Hardware",
        "software": "Software",
        "network & vpn": "Network & VPN",
        "access & identity": "Access & Identity",
        "cloud & infrastructure": "Cloud & Infrastructure",
    }
    raw_cat_names = categories["category_name"].copy()
    categories["category_name"] = (
        categories["category_name"].astype("string").str.strip().str.lower().map(cat_name_map)
    )
    cat_fixed = int((raw_cat_names != categories["category_name"]).sum())
    quality_log.append({
        "table_name": "categories",
        "issue": "inconsistent_category_labels",
        "rule_applied": "Trimmed whitespace and normalized category_name casing to canonical title case",
        "rows_affected": cat_fixed,
    })

    # --------------------------------------------------------------------------
    # 2. Deduplicate Tickets (Deterministic Completeness + Latest Timestamp Rule)
    # --------------------------------------------------------------------------
    exact_dups = int(tickets.duplicated().sum())
    tickets = tickets.drop_duplicates().copy()

    # Score remaining rows by non-null completeness and parsed resolved_at
    tickets["_non_null_score"] = tickets.notna().sum(axis=1)
    tickets["_resolved_sort"] = pd.to_datetime(tickets["resolved_at"], errors="coerce")
    tickets = tickets.sort_values(
        by=["ticket_id", "_non_null_score", "_resolved_sort"],
        ascending=[True, False, False],
    )
    id_dups = int(tickets.duplicated(subset=["ticket_id"], keep="first").sum())
    tickets = tickets.drop_duplicates(subset=["ticket_id"], keep="first").copy()
    tickets = tickets.drop(columns=["_non_null_score", "_resolved_sort"]).reset_index(drop=True)

    total_dups_removed = exact_dups + id_dups
    quality_log.append({
        "table_name": "tickets",
        "issue": "duplicate_ticket_records",
        "rule_applied": (
            f"Removed {exact_dups} exact duplicates, then deduplicated {id_dups} conflicting ticket_ids "
            "keeping highest non-null completeness and latest resolved_at"
        ),
        "rows_affected": total_dups_removed,
    })

    # --------------------------------------------------------------------------
    # 3. Standardize & Parse Dates (created_at, first_response_at, resolved_at, closed_at)
    # --------------------------------------------------------------------------
    iso_pattern = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$"
    raw_created_str = tickets["created_at"].astype("string").str.strip()
    non_iso_created = int((~raw_created_str.str.match(iso_pattern, na=False)).sum())

    for col in ["created_at", "first_response_at", "resolved_at", "closed_at"]:
        tickets[col] = parse_mixed_datetime(tickets[col])

    quality_log.append({
        "table_name": "tickets",
        "issue": "mixed_date_formats",
        "rule_applied": "Parsed mixed DD/MM/YYYY, MM-DD-YYYY, and YYYY/MM/DD strings into ISO-8601 timestamps",
        "rows_affected": non_iso_created,
    })

    # --------------------------------------------------------------------------
    # 4. Standardize Priority, Channel & Status Labels (+ Recover Missing Priority)
    # --------------------------------------------------------------------------
    raw_prio = tickets["priority"].copy()
    miss_prio_cnt = int(raw_prio.isna().sum())
    tickets["priority"] = tickets["priority"].apply(standardize_priority)
    prio_label_changed = int((raw_prio.notna() & (raw_prio != tickets["priority"])).sum())

    # Recover missing priority deterministically from sla_policy_id
    sla_to_prio = sla_policies.set_index("sla_policy_id")["priority"].to_dict()
    missing_prio_mask = tickets["priority"].isna()
    tickets.loc[missing_prio_mask, "priority"] = tickets.loc[missing_prio_mask, "sla_policy_id"].map(sla_to_prio)

    quality_log.append({
        "table_name": "tickets",
        "issue": "missing_and_inconsistent_priority",
        "rule_applied": "Normalized casing/typos and recovered missing priority from sla_policy_id lookup",
        "rows_affected": miss_prio_cnt + prio_label_changed,
    })

    raw_chan = tickets["channel"].copy()
    miss_chan_cnt = int(raw_chan.isna().sum())
    mapped_chan = tickets["channel"].apply(standardize_channel)
    invalid_chan_mask = mapped_chan == "__INVALID__"
    invalid_chan_cnt = int(invalid_chan_mask.sum())
    chan_label_changed = int(
        (raw_chan.notna() & (~invalid_chan_mask) & (raw_chan != mapped_chan)).sum()
    )
    tickets["channel"] = mapped_chan.replace("__INVALID__", "Unknown").fillna("Unknown")

    quality_log.append({
        "table_name": "tickets",
        "issue": "missing_inconsistent_or_invalid_channel",
        "rule_applied": (
            f"Standardized {chan_label_changed} noisy channel labels; mapped {miss_chan_cnt} missing "
            f"and {invalid_chan_cnt} invalid channels to 'Unknown' without deleting rows"
        ),
        "rows_affected": miss_chan_cnt + chan_label_changed + invalid_chan_cnt,
    })

    # Invalid statuses
    tickets["status"] = tickets["status"].astype("string").str.strip()
    invalid_status_mask = ~tickets["status"].isin(VALID_STATUSES)
    invalid_status_cnt = int(invalid_status_mask.sum())
    if invalid_status_cnt > 0:
        tickets.loc[invalid_status_mask, "status"] = "Unknown"
    quality_log.append({
        "table_name": "tickets",
        "issue": "invalid_status_values",
        "rule_applied": "Mapped non-domain status values to 'Unknown' and excluded them from SLA outcome calculations",
        "rows_affected": invalid_status_cnt,
    })

    # --------------------------------------------------------------------------
    # 5. Standardize Boolean / Flag Encodings ('Y'/'N', keeping true NULLs)
    # --------------------------------------------------------------------------
    flag_cols = [
        "sla_response_met", "sla_resolution_met",
        "sla_breach_flag", "first_contact_resolution", "reopened_flag"
    ]
    total_flags_standardized = 0
    for fcol in flag_cols:
        cleaned_col, cnt = standardize_flag(tickets[fcol])
        tickets[fcol] = cleaned_col
        total_flags_standardized += cnt

    quality_log.append({
        "table_name": "tickets",
        "issue": "inconsistent_flag_encodings",
        "rule_applied": "Normalized Yes/No/1/0/True/False/y/n encodings to canonical 'Y'/'N' while keeping NULLs",
        "rows_affected": total_flags_standardized,
    })

    # --------------------------------------------------------------------------
    # 6. Validate Numeric Ranges, Negative Durations & Inverted Timestamps
    # --------------------------------------------------------------------------
    # Missing reassignment_count preserved as nullable Int64 (not falsely replaced with 0)
    tickets["reassignment_count"] = pd.to_numeric(tickets["reassignment_count"], errors="coerce")
    miss_reassign_cnt = int(tickets["reassignment_count"].isna().sum())
    invalid_reassign_mask = tickets["reassignment_count"].notna() & (
        (tickets["reassignment_count"] < 0) | (tickets["reassignment_count"] > 20)
    )
    invalid_reassign_cnt = int(invalid_reassign_mask.sum())
    tickets.loc[invalid_reassign_mask, "reassignment_count"] = np.nan
    tickets["reassignment_count"] = tickets["reassignment_count"].round().astype("Int64")

    # CSAT out-of-range (must be 1..5 or NULL)
    tickets["csat_score"] = pd.to_numeric(tickets["csat_score"], errors="coerce")
    invalid_csat_mask = tickets["csat_score"].notna() & (~tickets["csat_score"].isin([1, 2, 3, 4, 5]))
    invalid_csat_cnt = int(invalid_csat_mask.sum())
    tickets.loc[invalid_csat_mask, "csat_score"] = np.nan
    tickets["csat_score"] = tickets["csat_score"].round().astype("Int64")

    # Negative first_response_mins or inverted first_response_at
    tickets["first_response_mins"] = pd.to_numeric(tickets["first_response_mins"], errors="coerce")
    neg_resp_mask = (tickets["first_response_mins"] < 0) | (
        tickets["first_response_at"].notna() & (tickets["first_response_at"] < tickets["created_at"])
    )
    neg_resp_cnt = int(neg_resp_mask.sum())
    tickets.loc[neg_resp_mask, ["first_response_at", "first_response_mins", "sla_response_met"]] = [
        pd.NaT, np.nan, np.nan
    ]

    # Negative resolution_time_hrs or inverted resolved_at < created_at
    tickets["resolution_time_hrs"] = pd.to_numeric(tickets["resolution_time_hrs"], errors="coerce")
    inv_res_mask = (tickets["resolution_time_hrs"] < 0) | (
        tickets["resolved_at"].notna() & (tickets["resolved_at"] < tickets["created_at"])
    )
    inv_res_cnt = int(inv_res_mask.sum())
    tickets.loc[
        inv_res_mask,
        ["resolved_at", "closed_at", "resolution_time_hrs", "sla_resolution_met", "sla_breach_flag", "first_contact_resolution"]
    ] = [pd.NaT, pd.NaT, np.nan, np.nan, np.nan, np.nan]

    # Extreme resolution_time_hrs outliers (> 2160 hours = 90 days)
    outlier_res_mask = tickets["resolution_time_hrs"].notna() & (tickets["resolution_time_hrs"] > 2160.0)
    outlier_res_cnt = int(outlier_res_mask.sum())
    tickets.loc[
        outlier_res_mask,
        ["resolution_time_hrs", "sla_resolution_met", "sla_breach_flag", "first_contact_resolution"]
    ] = [np.nan, np.nan, np.nan, np.nan]

    quality_log.append({
        "table_name": "tickets",
        "issue": "negative_durations_and_inverted_dates",
        "rule_applied": "Cleared corrupted negative response/resolution durations and inverted timestamps to NULL",
        "rows_affected": neg_resp_cnt + inv_res_cnt,
    })
    quality_log.append({
        "table_name": "tickets",
        "issue": "impossible_numeric_outliers",
        "rule_applied": (
            f"Set out-of-range CSAT ({invalid_csat_cnt}), invalid reassignment_count ({invalid_reassign_cnt}), "
            f"and extreme resolution_time_hrs >2160h ({outlier_res_cnt}) to NULL"
        ),
        "rows_affected": invalid_csat_cnt + invalid_reassign_cnt + outlier_res_cnt,
    })
    quality_log.append({
        "table_name": "tickets",
        "issue": "missing_reassignment_count_preserved",
        "rule_applied": "Retained missing reassignment_count as NULL (Int64) instead of imputing 0",
        "rows_affected": miss_reassign_cnt,
    })

    # --------------------------------------------------------------------------
    # 7. Enforce Referential Integrity (Foreign Keys)
    # --------------------------------------------------------------------------
    valid_depts = set(departments["department_id"])
    valid_cats = set(categories["category_id"])
    valid_slas = set(sla_policies["sla_policy_id"])
    valid_agents = set(agents["agent_id"])

    orphan_dept_mask = ~tickets["department_id"].isin(valid_depts)
    orphan_dept_cnt = int(orphan_dept_mask.sum())
    # Exclude orphan department rows cleanly with explicit audit reason
    tickets = tickets.loc[~orphan_dept_mask].copy()

    orphan_cat_cnt = int((~tickets["category_id"].isin(valid_cats)).sum())
    orphan_sla_cnt = int((~tickets["sla_policy_id"].isin(valid_slas)).sum())

    # Orphan agent_id (nullable FK): set invalid non-null agent_id to NULL so ticket history is preserved
    orphan_agt_mask = tickets["agent_id"].notna() & (tickets["agent_id"].astype("string").str.strip() != "") & (
        ~tickets["agent_id"].isin(valid_agents)
    )
    orphan_agt_cnt = int(orphan_agt_mask.sum())
    tickets.loc[orphan_agt_mask, "agent_id"] = np.nan

    # Escalations FK integrity against cleaned tickets and agents
    valid_ticket_ids = set(tickets["ticket_id"])
    orphan_esc_tkt_mask = ~escalations["ticket_id"].isin(valid_ticket_ids)
    orphan_esc_agt_mask = ~escalations["escalated_by_agent_id"].isin(valid_agents)
    orphan_esc_cnt = int((orphan_esc_tkt_mask | orphan_esc_agt_mask).sum())
    escalations = escalations.loc[~(orphan_esc_tkt_mask | orphan_esc_agt_mask)].copy()
    escalations["escalated_at"] = parse_mixed_datetime(escalations["escalated_at"])

    quality_log.append({
        "table_name": "tickets, ticket_escalations",
        "issue": "orphan_foreign_keys",
        "rule_applied": (
            f"Excluded {orphan_dept_cnt} tickets with invalid department_id and {orphan_esc_cnt} orphan "
            f"escalations; nulled {orphan_agt_cnt} invalid nullable agent_ids"
        ),
        "rows_affected": orphan_dept_cnt + orphan_agt_cnt + orphan_esc_cnt,
    })

    # --------------------------------------------------------------------------
    # 8. Verify Legitimate Unresolved / Unknown-Status Nulls Are Preserved
    # --------------------------------------------------------------------------
    non_completed_mask = tickets["status"].isin(UNRESOLVED_STATUSES | {"Unknown"})
    tickets.loc[
        non_completed_mask,
        ["resolved_at", "closed_at", "resolution_time_hrs", "sla_resolution_met", "sla_breach_flag", "first_contact_resolution"]
    ] = [pd.NaT, pd.NaT, np.nan, np.nan, np.nan, np.nan]

    legit_unresolved_cnt = int(tickets["status"].isin(UNRESOLVED_STATUSES).sum())
    quality_log.append({
        "table_name": "tickets",
        "issue": "legitimate_unresolved_nulls_preserved",
        "rule_applied": "Verified Open/In Progress/Pending Vendor/Cancelled rows retain NULL outcomes and are not imputed as 0",
        "rows_affected": legit_unresolved_cnt,
    })

    # Format timestamps cleanly as ISO strings for portable CSV storage
    for col in ["created_at", "first_response_at", "resolved_at", "closed_at"]:
        tickets[col] = tickets[col].dt.strftime("%Y-%m-%d %H:%M:%S")
    escalations["escalated_at"] = escalations["escalated_at"].dt.strftime("%Y-%m-%d %H:%M:%S")

    # Sort cleanly
    tickets = tickets.sort_values(["created_at", "ticket_id"]).reset_index(drop=True)
    escalations = escalations.sort_values(["escalated_at", "escalation_id"]).reset_index(drop=True)

    # Save cleaned tables
    departments.to_csv(CLEAN_DIR / "departments.csv", index=False)
    categories.to_csv(CLEAN_DIR / "categories.csv", index=False)
    sla_policies.to_csv(CLEAN_DIR / "sla_policies.csv", index=False)
    agents.to_csv(CLEAN_DIR / "agents.csv", index=False)
    tickets.to_csv(CLEAN_DIR / "tickets.csv", index=False)
    escalations.to_csv(CLEAN_DIR / "ticket_escalations.csv", index=False)

    log_df = pd.DataFrame(quality_log)
    log_df.to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)

    # Build Data Quality Summary
    summary = {
        "tickets": {
            "original_row_count": orig_ticket_rows,
            "cleaned_row_count": int(len(tickets)),
            "duplicates_removed": total_dups_removed,
            "missing_values_remediated_or_preserved": miss_prio_cnt + miss_chan_cnt + miss_reassign_cnt,
            "invalid_values_corrected_or_nulled": (
                prio_label_changed + chan_label_changed + invalid_chan_cnt + invalid_status_cnt +
                total_flags_standardized + neg_resp_cnt + inv_res_cnt + invalid_csat_cnt +
                invalid_reassign_cnt + outlier_res_cnt + non_iso_created + orphan_agt_cnt
            ),
            "records_retained_legitimate_nulls": legit_unresolved_cnt,
            "records_excluded": total_dups_removed + orphan_dept_cnt,
            "exclusion_reasons": {
                "duplicate_ticket_records": total_dups_removed,
                "orphan_department_id": orphan_dept_cnt,
            },
        },
        "ticket_escalations": {
            "original_row_count": orig_esc_rows,
            "cleaned_row_count": int(len(escalations)),
            "records_excluded": orphan_esc_cnt,
            "exclusion_reasons": {"orphan_ticket_or_agent_fk": orphan_esc_cnt},
        },
        "categories": {
            "original_row_count": int(len(categories)),
            "cleaned_row_count": int(len(categories)),
            "labels_standardized": cat_fixed,
        },
        "referential_integrity_check": {
            "orphan_departments_remaining": int((~tickets["department_id"].isin(valid_depts)).sum()),
            "orphan_categories_remaining": orphan_cat_cnt,
            "orphan_sla_policies_remaining": orphan_sla_cnt,
            "orphan_non_null_agents_remaining": int(
                (tickets["agent_id"].notna() & (~tickets["agent_id"].isin(valid_agents))).sum()
            ),
            "orphan_escalation_tickets_remaining": int((~escalations["ticket_id"].isin(set(tickets["ticket_id"]))).sum()),
        },
    }

    with open(REPORTS_DIR / "data_quality_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("=== DATA CLEANING & QUALITY SUMMARY ===")
    print(f"Tickets: raw={orig_ticket_rows:,} -> clean={len(tickets):,} "
          f"(removed {total_dups_removed} duplicates, {orphan_dept_cnt} orphan dept rows)")
    print(f"Escalations: raw={orig_esc_rows:,} -> clean={len(escalations):,} "
          f"(removed {orphan_esc_cnt} orphan FK rows)")
    print(f"Legitimate unresolved ticket nulls preserved: {legit_unresolved_cnt:,}")
    print(f"Referential integrity check: {summary['referential_integrity_check']}")
    print(f"Saved audit log to: {REPORTS_DIR / 'data_quality_log.csv'}")


if __name__ == "__main__":
    main()
