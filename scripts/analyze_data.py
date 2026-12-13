"""
Python Exploratory Analysis, KPI Computation & Visualization Pipeline.

Reads ONLY cleaned CSVs from data/clean/, computes 12+ standardized KPIs with
explicit denominators and zero-division guards, saves metrics to reports/kpis.json,
generates 7 core analytical charts + 1 clearly labeled stretch ML baseline chart
in reports/charts/.

Usage:
    python scripts/analyze_data.py
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"

sns.set_theme(style="whitegrid", context="notebook")
PALETTE_NAVY = "#1B365D"
PALETTE_TEAL = "#008080"
PALETTE_CORAL = "#D95F43"
PALETTE_AMBER = "#E69F00"
PALETTE_SLATE = "#4A6572"


def safe_rate(numerator, denominator):
    """Compute percentage safely; return None when denominator is zero."""
    if denominator is None or denominator == 0:
        return None
    return round(float(numerator) * 100.0 / float(denominator), 2)


def load_clean_data():
    """Load all 6 cleaned CSV tables and enrich tickets with dimension attributes."""
    departments = pd.read_csv(CLEAN_DIR / "departments.csv")
    categories = pd.read_csv(CLEAN_DIR / "categories.csv")
    sla_policies = pd.read_csv(CLEAN_DIR / "sla_policies.csv")
    agents = pd.read_csv(CLEAN_DIR / "agents.csv")
    tickets = pd.read_csv(CLEAN_DIR / "tickets.csv")
    escalations = pd.read_csv(CLEAN_DIR / "ticket_escalations.csv")

    for col in ["created_at", "first_response_at", "resolved_at", "closed_at"]:
        tickets[col] = pd.to_datetime(tickets[col], errors="coerce")
    escalations["escalated_at"] = pd.to_datetime(escalations["escalated_at"], errors="coerce")

    df = tickets.merge(departments, on="department_id", how="left")
    df = df.merge(categories, on="category_id", how="left")
    df = df.merge(
        sla_policies[["sla_policy_id", "response_target_mins", "resolution_target_hrs", "business_hours_only"]],
        on="sla_policy_id",
        how="left",
    )
    df = df.merge(
        agents[["agent_id", "agent_name", "support_tier", "primary_team", "shift_window", "experience_years", "certification_level"]],
        on="agent_id",
        how="left",
    )

    df["year_month"] = df["created_at"].dt.to_period("M").astype(str)
    df["day_of_week"] = df["created_at"].dt.day_name()
    df["hour"] = df["created_at"].dt.hour
    df["is_weekend"] = df["created_at"].dt.dayofweek >= 5
    return df, departments, categories, sla_policies, agents, escalations


def compute_kpis(df, escalations):
    """Compute standardized KPIs and breakdown summaries for reports/kpis.json."""
    total_tickets = int(len(df))
    completed_df = df[df["status"].isin(["Resolved", "Closed"])]
    completed_tickets = int(len(completed_df))
    active_backlog = int(df["status"].isin(["Open", "In Progress", "Pending Vendor"]).sum())
    cancelled_tickets = int((df["status"] == "Cancelled").sum())

    eval_breach = df[df["sla_breach_flag"].isin(["Y", "N"])]
    breached_count = int((eval_breach["sla_breach_flag"] == "Y").sum())
    breach_den = int(len(eval_breach))

    eval_res = df[df["sla_resolution_met"].isin(["Y", "N"])]
    res_met_count = int((eval_res["sla_resolution_met"] == "Y").sum())
    res_den = int(len(eval_res))

    eval_resp = df[df["sla_response_met"].isin(["Y", "N"])]
    resp_met_count = int((eval_resp["sla_response_met"] == "Y").sum())
    resp_den = int(len(eval_resp))

    eval_fcr = df[df["first_contact_resolution"].isin(["Y", "N"])]
    fcr_count = int((eval_fcr["first_contact_resolution"] == "Y").sum())
    fcr_den = int(len(eval_fcr))

    reopened_count = int((completed_df["reopened_flag"] == "Y").sum())
    esc_distinct_tickets = int(escalations["ticket_id"].nunique())

    valid_res_hrs = df["resolution_time_hrs"].dropna()
    valid_resp_mins = df["first_response_mins"].dropna()
    valid_csat = df["csat_score"].dropna()

    # Category share
    cat_counts = df["category_name"].value_counts()
    top_cat_name = str(cat_counts.index[0])
    top_cat_count = int(cat_counts.iloc[0])

    # Monthly trend & MoM growth
    monthly = (
        df.groupby("year_month")
        .agg(
            tickets=("ticket_id", "count"),
            breached=("sla_breach_flag", lambda s: int((s == "Y").sum())),
            evaluated=("sla_breach_flag", lambda s: int(s.isin(["Y", "N"]).sum())),
            avg_res_hrs=("resolution_time_hrs", "mean"),
        )
        .reset_index()
        .sort_values("year_month")
    )
    monthly["mom_change_pct"] = monthly["tickets"].pct_change() * 100.0
    monthly["breach_rate_pct"] = (monthly["breached"] / monthly["evaluated"].replace(0, np.nan)) * 100.0

    latest_row = monthly.iloc[-1]
    peak_row = monthly.loc[monthly["tickets"].idxmax()]

    # Segment summaries for insights verification
    prio_summary = {}
    for prio, grp in eval_breach.groupby("priority"):
        prio_summary[prio] = {
            "total_tickets": int((df["priority"] == prio).sum()),
            "evaluated_sla_tickets": int(len(grp)),
            "breach_rate_pct": safe_rate((grp["sla_breach_flag"] == "Y").sum(), len(grp)),
            "avg_resolution_hrs": round(float(grp["resolution_time_hrs"].mean()), 2),
            "median_resolution_hrs": round(float(grp["resolution_time_hrs"].median()), 2),
            "avg_first_response_mins": round(float(grp["first_response_mins"].mean()), 2),
        }

    cat_summary = {}
    for cat, grp in eval_breach.groupby("category_name"):
        cat_summary[cat] = {
            "total_tickets": int((df["category_name"] == cat).sum()),
            "share_pct": safe_rate((df["category_name"] == cat).sum(), total_tickets),
            "breach_rate_pct": safe_rate((grp["sla_breach_flag"] == "Y").sum(), len(grp)),
            "avg_resolution_hrs": round(float(grp["resolution_time_hrs"].mean()), 2),
            "fcr_rate_pct": safe_rate((grp["first_contact_resolution"] == "Y").sum(), grp["first_contact_resolution"].isin(["Y", "N"]).sum()),
        }

    channel_summary = {}
    for ch, grp in eval_breach.groupby("channel"):
        channel_summary[ch] = {
            "total_tickets": int((df["channel"] == ch).sum()),
            "breach_rate_pct": safe_rate((grp["sla_breach_flag"] == "Y").sum(), len(grp)),
            "avg_first_response_mins": round(float(grp["first_response_mins"].mean()), 2),
        }

    reassign_summary = {}
    re_df = eval_breach.dropna(subset=["reassignment_count"])
    for cnt, grp in re_df.groupby("reassignment_count"):
        reassign_summary[str(int(cnt))] = {
            "evaluated_tickets": int(len(grp)),
            "breach_rate_pct": safe_rate((grp["sla_breach_flag"] == "Y").sum(), len(grp)),
            "avg_resolution_hrs": round(float(grp["resolution_time_hrs"].mean()), 2),
            "avg_csat": round(float(grp["csat_score"].mean()), 2) if grp["csat_score"].notna().any() else None,
        }

    kpis = {
        "metadata": {
            "dataset_type": "synthetic",
            "date_range_start": str(df["created_at"].min().strftime("%Y-%m-%d")),
            "date_range_end": str(df["created_at"].max().strftime("%Y-%m-%d")),
            "total_escalations": int(len(escalations)),
        },
        "core_kpis": {
            "total_tickets": total_tickets,
            "completed_tickets": completed_tickets,
            "active_backlog_tickets": active_backlog,
            "cancelled_tickets": cancelled_tickets,
            "sla_evaluated_tickets": breach_den,
            "sla_breached_count": breached_count,
            "sla_breach_rate_pct": safe_rate(breached_count, breach_den),
            "sla_resolution_compliance_pct": safe_rate(res_met_count, res_den),
            "sla_response_compliance_pct": safe_rate(resp_met_count, resp_den),
            "avg_resolution_time_hrs": round(float(valid_res_hrs.mean()), 2),
            "median_resolution_time_hrs": round(float(valid_res_hrs.median()), 2),
            "avg_first_response_mins": round(float(valid_resp_mins.mean()), 2),
            "median_first_response_mins": round(float(valid_resp_mins.median()), 2),
            "fcr_rate_pct": safe_rate(fcr_count, fcr_den),
            "escalation_rate_pct": safe_rate(esc_distinct_tickets, total_tickets),
            "reopen_rate_pct": safe_rate(reopened_count, completed_tickets),
            "avg_csat_score": round(float(valid_csat.mean()), 2),
            "csat_survey_responses": int(len(valid_csat)),
            "top_category_name": top_cat_name,
            "top_category_count": top_cat_count,
            "top_category_share_pct": safe_rate(top_cat_count, total_tickets),
            "latest_month": str(latest_row["year_month"]),
            "latest_month_tickets": int(latest_row["tickets"]),
            "latest_mom_volume_change_pct": round(float(latest_row["mom_change_pct"]), 2),
            "peak_month": str(peak_row["year_month"]),
            "peak_month_tickets": int(peak_row["tickets"]),
            "peak_month_breach_rate_pct": round(float(peak_row["breach_rate_pct"]), 2),
        },
        "segment_breakdowns": {
            "by_priority": prio_summary,
            "by_category": cat_summary,
            "by_channel": channel_summary,
            "by_reassignment_count": reassign_summary,
        },
    }
    return kpis, monthly


def make_charts(df, monthly, escalations):
    """Create and save 7 analytical PNG charts + 1 stretch ML chart."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    eval_df = df[df["sla_breach_flag"].isin(["Y", "N"])].copy()

    # --------------------------------------------------------------------------
    # Chart 1: Monthly Ticket Volume & SLA Breach Rate Trend (24 Months)
    # --------------------------------------------------------------------------
    fig, ax1 = plt.subplots(figsize=(13, 5.5))
    x = np.arange(len(monthly))
    bars = ax1.bar(x, monthly["tickets"], color="#5B84B1", alpha=0.85, label="Monthly Ticket Volume")
    ax1.set_ylabel("Ticket Volume", fontsize=11, fontweight="bold", color=PALETTE_NAVY)
    ax1.set_xlabel("Month (YYYY-MM)", fontsize=11, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(monthly["year_month"], rotation=45, ha="right", fontsize=9)
    ax1.set_ylim(0, monthly["tickets"].max() * 1.22)

    ax2 = ax1.twinx()
    ax2.plot(
        x, monthly["breach_rate_pct"],
        color=PALETTE_CORAL, marker="o", linewidth=2.4, label="SLA Breach Rate (%)"
    )
    ax2.set_ylabel("SLA Breach Rate (%)", fontsize=11, fontweight="bold", color=PALETTE_CORAL)
    ax2.set_ylim(0, max(28, monthly["breach_rate_pct"].max() * 1.35))
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax2.grid(False)

    # Annotate peak volume month
    pk_idx = int(monthly["tickets"].idxmax())
    ax1.annotate(
        f"Peak: {monthly.loc[pk_idx, 'year_month']}\n({int(monthly.loc[pk_idx, 'tickets'])} tkts)",
        xy=(pk_idx, monthly.loc[pk_idx, "tickets"]),
        xytext=(pk_idx - 2.5, monthly.loc[pk_idx, "tickets"] + 60),
        arrowprops={"arrowstyle": "->", "color": PALETTE_NAVY},
        fontsize=9, fontweight="bold", color=PALETTE_NAVY,
    )

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)
    plt.title("24-Month IT Help-Desk Ticket Volume & SLA Breach Rate Trend (2024–2025)", fontsize=13, fontweight="bold", pad=12)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "01_monthly_volume_and_sla_breach_trend.png", dpi=180)
    plt.close()

    # --------------------------------------------------------------------------
    # Chart 2: Category Distribution & SLA Breach Rate
    # --------------------------------------------------------------------------
    cat_agg = (
        df.groupby("category_name")
        .agg(
            tickets=("ticket_id", "count"),
            breached=("sla_breach_flag", lambda s: (s == "Y").sum()),
            evaluated=("sla_breach_flag", lambda s: s.isin(["Y", "N"]).sum()),
        )
        .reset_index()
        .sort_values("tickets", ascending=True)
    )
    cat_agg["breach_rate_pct"] = (cat_agg["breached"] / cat_agg["evaluated"]) * 100.0
    cat_agg["share_pct"] = (cat_agg["tickets"] / len(df)) * 100.0

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    ax1.barh(cat_agg["category_name"], cat_agg["tickets"], color=PALETTE_NAVY, alpha=0.9)
    for i, row in enumerate(cat_agg.itertuples()):
        ax1.text(row.tickets + 80, i, f"{row.tickets:,} ({row.share_pct:.1f}%)", va="center", fontsize=9.5)
    ax1.set_xlim(0, cat_agg["tickets"].max() * 1.28)
    ax1.set_title("Ticket Volume & Share by Category", fontsize=12, fontweight="bold")
    ax1.set_xlabel("Total Tickets")

    cat_sorted_br = cat_agg.sort_values("breach_rate_pct", ascending=True)
    colors_br = [PALETTE_CORAL if v >= 20 else PALETTE_TEAL for v in cat_sorted_br["breach_rate_pct"]]
    ax2.barh(cat_sorted_br["category_name"], cat_sorted_br["breach_rate_pct"], color=colors_br, alpha=0.9)
    for i, row in enumerate(cat_sorted_br.itertuples()):
        ax2.text(row.breach_rate_pct + 0.5, i, f"{row.breach_rate_pct:.1f}%", va="center", fontsize=9.5)
    ax2.set_xlim(0, cat_sorted_br["breach_rate_pct"].max() * 1.25)
    ax2.set_title("SLA Breach Rate (%) by Category", fontsize=12, fontweight="bold")
    ax2.set_xlabel("SLA Breach Rate (%)")

    plt.suptitle("IT Category Workload Share vs. SLA Breach Risk", fontsize=13.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "02_category_distribution_and_breach_rate.png", dpi=180, bbox_inches="tight")
    plt.close()

    # --------------------------------------------------------------------------
    # Chart 3: Primary SLA Breach Rate by Priority & Channel
    # --------------------------------------------------------------------------
    prio_order = ["P1 - Critical", "P2 - High", "P3 - Medium", "P4 - Low"]
    prio_agg = (
        eval_df.groupby("priority")
        .agg(
            breach_rate=("sla_breach_flag", lambda s: (s == "Y").mean() * 100.0),
            resp_comp=("sla_response_met", lambda s: (s == "Y").mean() * 100.0),
            res_comp=("sla_resolution_met", lambda s: (s == "Y").mean() * 100.0),
        )
        .reindex(prio_order)
        .reset_index()
    )
    chan_agg = (
        eval_df[eval_df["channel"] != "Unknown"]
        .groupby("channel")
        .agg(breach_rate=("sla_breach_flag", lambda s: (s == "Y").mean() * 100.0))
        .reset_index()
        .sort_values("breach_rate", ascending=False)
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    x_p = np.arange(len(prio_agg))
    w = 0.27
    ax1.bar(x_p - w, prio_agg["breach_rate"], width=w, color=PALETTE_CORAL, label="Overall Breach %")
    ax1.bar(x_p, prio_agg["resp_comp"], width=w, color=PALETTE_TEAL, label="Response SLA Met %")
    ax1.bar(x_p + w, prio_agg["res_comp"], width=w, color=PALETTE_NAVY, label="Resolution SLA Met %")
    ax1.set_xticks(x_p)
    ax1.set_xticklabels(prio_agg["priority"], fontsize=9.5)
    ax1.set_ylim(0, 108)
    ax1.set_ylabel("Rate (%)")
    ax1.set_title("SLA Rates by Priority Tier", fontsize=12, fontweight="bold")
    ax1.legend(loc="lower right", fontsize=8.5)
    for idx, val in enumerate(prio_agg["breach_rate"]):
        ax1.text(idx - w, val + 1.5, f"{val:.1f}%", ha="center", fontsize=8.5, fontweight="bold", color=PALETTE_CORAL)

    sns.barplot(data=chan_agg, x="channel", y="breach_rate", hue="channel", palette="flare", legend=False, ax=ax2)
    ax2.set_title("SLA Breach Rate (%) by Intake Channel", fontsize=12, fontweight="bold")
    ax2.set_xlabel("Intake Channel")
    ax2.set_ylabel("SLA Breach Rate (%)")
    ax2.tick_params(axis="x", rotation=20)
    ax2.set_ylim(0, chan_agg["breach_rate"].max() * 1.25)
    for p_bar in ax2.patches:
        h = p_bar.get_height()
        ax2.text(p_bar.get_x() + p_bar.get_width() / 2, h + 0.4, f"{h:.1f}%", ha="center", fontsize=9.5)

    plt.suptitle("SLA Compliance Decomposition Across Priority Tiers & Channels", fontsize=13.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "03_sla_breach_rate_by_priority_and_channel.png", dpi=180, bbox_inches="tight")
    plt.close()

    # --------------------------------------------------------------------------
    # Chart 4: Resolution Time Distribution Split by SLA Outcome (Box Plot)
    # --------------------------------------------------------------------------
    box_df = eval_df.dropna(subset=["resolution_time_hrs"]).copy()
    box_df["SLA Outcome"] = box_df["sla_breach_flag"].map({"N": "SLA Met", "Y": "SLA Breached"})

    fig, ax = plt.subplots(figsize=(11, 5.5))
    sns.boxplot(
        data=box_df, x="priority", y="resolution_time_hrs", hue="SLA Outcome",
        order=prio_order, palette={"SLA Met": PALETTE_TEAL, "SLA Breached": PALETTE_CORAL},
        showfliers=False, ax=ax
    )
    ax.set_title("Resolution Time (Hours) Distribution by Priority & SLA Outcome (Outliers Hidden for Readability)", fontsize=12.5, fontweight="bold")
    ax.set_xlabel("Priority Tier", fontsize=11)
    ax.set_ylabel("Resolution Time (Hours)", fontsize=11)
    ax.legend(title="SLA Status", loc="upper left")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "04_resolution_time_distribution_by_sla_outcome.png", dpi=180)
    plt.close()

    # --------------------------------------------------------------------------
    # Chart 5: Top 6 & Bottom 6 Agents Ranking (SLA Resolution Compliance)
    # --------------------------------------------------------------------------
    agt_df = (
        eval_df.dropna(subset=["agent_name"])
        .groupby(["agent_id", "agent_name", "support_tier"])
        .agg(
            evaluated=("sla_resolution_met", "count"),
            comp_rate=("sla_resolution_met", lambda s: (s == "Y").mean() * 100.0),
        )
        .reset_index()
    )
    agt_df = agt_df[agt_df["evaluated"] >= 50].sort_values("comp_rate", ascending=False)
    top_6 = agt_df.head(6).assign(Group="Top 6 Agents")
    bot_6 = agt_df.tail(6).assign(Group="Bottom 6 Agents")
    rank_df = pd.concat([top_6, bot_6]).sort_values("comp_rate", ascending=True)
    rank_df["label"] = rank_df["agent_name"] + " (" + rank_df["support_tier"] + ")"

    fig, ax = plt.subplots(figsize=(11, 6))
    bar_colors = [PALETTE_TEAL if g == "Top 6 Agents" else PALETTE_CORAL for g in rank_df["Group"]]
    ax.barh(rank_df["label"], rank_df["comp_rate"], color=bar_colors, alpha=0.9)
    for i, row in enumerate(rank_df.itertuples()):
        ax.text(row.comp_rate + 0.6, i, f"{row.comp_rate:.1f}% (n={row.evaluated})", va="center", fontsize=9)
    ax.set_xlim(0, 108)
    ax.set_xlabel("SLA Resolution Compliance Rate (%)", fontsize=11)
    ax.set_title("Top 6 & Bottom 6 Support Agents by SLA Resolution Compliance (n >= 50 Tickets)", fontsize=12.5, fontweight="bold")
    fig.text(
        0.5, -0.02,
        "Note: Synthetic operational benchmark for capacity & training planning only; higher complexity queues (L2/L3) carry structurally lower compliance.",
        ha="center", fontsize=8.5, style="italic", color="#555555"
    )
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "05_top_bottom_agents_sla_ranking.png", dpi=180, bbox_inches="tight")
    plt.close()

    # --------------------------------------------------------------------------
    # Chart 6: Two-Dimension Relationship Heatmaps (Category x Priority & Shift)
    # --------------------------------------------------------------------------
    piv_cat_prio = (
        eval_df.assign(breach_num=(eval_df["sla_breach_flag"] == "Y").astype(float) * 100.0)
        .pivot_table(index="category_name", columns="priority", values="breach_num", aggfunc="mean")
        [prio_order]
    )

    dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    eval_df["hour_block"] = pd.cut(
        eval_df["hour"],
        bins=[-1, 5, 11, 17, 23],
        labels=["Night (00-05)", "Morning (06-11)", "Afternoon (12-17)", "Evening (18-23)"],
    )
    piv_time = (
        eval_df.assign(breach_num=(eval_df["sla_breach_flag"] == "Y").astype(float) * 100.0)
        .pivot_table(index="day_of_week", columns="hour_block", values="breach_num", aggfunc="mean", observed=False)
        .reindex(dow_order)
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))
    sns.heatmap(piv_cat_prio, annot=True, fmt=".1f", cmap="YlOrRd", linewidths=0.5, ax=ax1)
    ax1.set_title("SLA Breach Rate (%) — Category × Priority", fontsize=12, fontweight="bold")
    ax1.set_xlabel("Priority")
    ax1.set_ylabel("Category")

    sns.heatmap(piv_time, annot=True, fmt=".1f", cmap="YlOrRd", linewidths=0.5, ax=ax2)
    ax2.set_title("SLA Breach Rate (%) — Day of Week × Time Block", fontsize=12, fontweight="bold")
    ax2.set_xlabel("Arrival Time Window")
    ax2.set_ylabel("Day of Week")

    plt.suptitle("Multi-Dimensional SLA Breach Risk Heatmaps", fontsize=13.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "06_priority_category_and_shift_heatmaps.png", dpi=180, bbox_inches="tight")
    plt.close()

    # --------------------------------------------------------------------------
    # Chart 7: Reassignment & Escalation Friction Analysis
    # --------------------------------------------------------------------------
    re_df = eval_df.dropna(subset=["reassignment_count"]).copy()
    re_agg = (
        re_df.groupby("reassignment_count")
        .agg(
            tickets=("ticket_id", "count"),
            breach_rate=("sla_breach_flag", lambda s: (s == "Y").mean() * 100.0),
            avg_res_hrs=("resolution_time_hrs", "mean"),
            avg_csat=("csat_score", "mean"),
        )
        .reset_index()
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    ax1.bar(re_agg["reassignment_count"].astype(str), re_agg["avg_res_hrs"], color=PALETTE_NAVY, alpha=0.88)
    for i, row in enumerate(re_agg.itertuples()):
        ax1.text(i, row.avg_res_hrs + 0.4, f"{row.avg_res_hrs:.1f}h\n(n={row.tickets:,})", ha="center", fontsize=9)
    ax1.set_ylim(0, re_agg["avg_res_hrs"].max() * 1.25)
    ax1.set_title("Mean Resolution Hours by Reassignment Count", fontsize=12, fontweight="bold")
    ax1.set_xlabel("Number of Reassignments")
    ax1.set_ylabel("Mean Resolution Time (Hours)")

    ax2.plot(re_agg["reassignment_count"], re_agg["breach_rate"], marker="o", linewidth=2.5, color=PALETTE_CORAL, label="SLA Breach Rate (%)")
    ax2.set_ylabel("SLA Breach Rate (%)", color=PALETTE_CORAL, fontweight="bold")
    ax2.set_xlabel("Number of Reassignments")
    ax2.set_xticks(re_agg["reassignment_count"])
    ax2_twin = ax2.twinx()
    ax2_twin.plot(re_agg["reassignment_count"], re_agg["avg_csat"], marker="s", linewidth=2.5, color=PALETTE_TEAL, label="Avg CSAT (1-5)")
    ax2_twin.set_ylabel("Avg CSAT Score (1–5)", color=PALETTE_TEAL, fontweight="bold")
    ax2_twin.set_ylim(1, 5.2)
    ax2_twin.grid(False)
    ax2.set_title("Ping-Pong Effect: Breach Rate Surge & CSAT Drop", fontsize=12, fontweight="bold")

    l1, lb1 = ax2.get_legend_handles_labels()
    l2, lb2 = ax2_twin.get_legend_handles_labels()
    ax2.legend(l1 + l2, lb1 + lb2, loc="center right")
    plt.suptitle("Operational Bottleneck: Ticket Reassignments & Escalation Friction", fontsize=13.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "07_reassignment_escalation_friction.png", dpi=180, bbox_inches="tight")
    plt.close()

    # --------------------------------------------------------------------------
    # Chart 8 (Stretch / Optional): Synthetic SLA Breach Risk Baseline Model
    # --------------------------------------------------------------------------
    ml_df = eval_df.dropna(subset=["reassignment_count", "experience_years", "first_response_mins"]).copy()
    ml_df["target_breach"] = (ml_df["sla_breach_flag"] == "Y").astype(int)
    ml_df["is_weekend_int"] = ml_df["is_weekend"].astype(int)
    ml_df["is_night_hour"] = ((ml_df["hour"] >= 22) | (ml_df["hour"] < 6)).astype(int)

    cat_features = ["priority", "category_name", "channel", "criticality_tier", "support_tier"]
    num_features = [
        "complexity_weight", "reassignment_count", "experience_years",
        "first_response_mins", "is_weekend_int", "is_night_hour"
    ]
    X = ml_df[cat_features + num_features]
    y = ml_df["target_breach"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    preprocessor = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat_features),
        ("num", StandardScaler(), num_features),
    ])

    rf_pipe = Pipeline([
        ("prep", preprocessor),
        ("clf", RandomForestClassifier(
            n_estimators=150, max_depth=10, class_weight="balanced", random_state=42, n_jobs=-1
        )),
    ])
    rf_pipe.fit(X_train, y_train)
    y_prob = rf_pipe.predict_proba(X_test)[:, 1]
    y_pred = (y_prob >= 0.5).astype(int)

    ml_metrics = {
        "disclaimer": "STRETCH BASELINE: Describes statistical associations in synthetic data only; must NOT drive automated personnel or individual decisions.",
        "model": "RandomForestClassifier (class_weight='balanced')",
        "test_samples": int(len(y_test)),
        "positive_breach_rate_test_pct": round(float(y_test.mean() * 100.0), 2),
        "precision_breach": round(float(precision_score(y_test, y_pred)), 3),
        "recall_breach": round(float(recall_score(y_test, y_pred)), 3),
        "f1_breach": round(float(f1_score(y_test, y_pred)), 3),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 3),
        "pr_auc": round(float(average_precision_score(y_test, y_prob)), 3),
    }

    ohe_names = rf_pipe.named_steps["prep"].named_transformers_["cat"].get_feature_names_out(cat_features)
    feat_names = list(ohe_names) + num_features
    importances = pd.Series(rf_pipe.named_steps["clf"].feature_importances_, index=feat_names)
    top_imp = importances.sort_values(ascending=True).tail(10)

    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    ax.barh(top_imp.index, top_imp.values, color=PALETTE_SLATE, alpha=0.9)
    for i, val in enumerate(top_imp.values):
        ax.text(val + 0.004, i, f"{val:.3f}", va="center", fontsize=9)
    ax.set_xlim(0, top_imp.max() * 1.18)
    ax.set_xlabel("Random Forest Feature Importance (Gini)")
    ax.set_title(
        f"Stretch Baseline: Top SLA Breach Drivers (Precision={ml_metrics['precision_breach']}, "
        f"Recall={ml_metrics['recall_breach']}, ROC-AUC={ml_metrics['roc_auc']})",
        fontsize=11.5, fontweight="bold"
    )
    fig.text(
        0.5, -0.02,
        ml_metrics["disclaimer"],
        ha="center", fontsize=8.5, style="italic", color="#555555"
    )
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "08_ml_sla_breach_baseline_stretch.png", dpi=180, bbox_inches="tight")
    plt.close()

    return ml_metrics


def main():
    df, departments, categories, sla_policies, agents, escalations = load_clean_data()
    kpis, monthly = compute_kpis(df, escalations)
    ml_metrics = make_charts(df, monthly, escalations)
    kpis["stretch_ml_baseline"] = ml_metrics

    with open(REPORTS_DIR / "kpis.json", "w", encoding="utf-8") as f:
        json.dump(kpis, f, indent=2)

    print("=== PYTHON ANALYSIS & KPI SUMMARY ===")
    for k, v in kpis["core_kpis"].items():
        print(f"  {k}: {v}")
    print("\n=== STRETCH ML BASELINE (SYNTHETIC ASSOCIATIONS) ===")
    print(json.dumps(ml_metrics, indent=2))
    print(f"\nSaved KPIs to {REPORTS_DIR / 'kpis.json'} and 8 charts to {CHARTS_DIR}")


if __name__ == "__main__":
    main()
