"""
Interactive Streamlit Dashboard: Smart IT Help-Desk Ticket Analysis & SLA Monitoring.

Reads cleaned relational CSVs from data/clean/ via relative paths, provides
multi-section navigation, sidebar filters (date + 5 dimensions), dynamic KPI
cards, interactive Plotly visualizations, dynamically computed key insights,
a downloadable filtered ticket explorer, and safe empty-filter handling.

Run locally from project root:
    streamlit run app/streamlit_app.py
"""

from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(
    page_title="Smart IT Help-Desk & SLA Monitor",
    page_icon="🛠️",
    layout="wide",
    initial_sidebar_state="expanded",
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"


@st.cache_data
def load_data():
    """Load cleaned CSV tables and join dimensions onto tickets."""
    departments = pd.read_csv(CLEAN_DIR / "departments.csv")
    categories = pd.read_csv(CLEAN_DIR / "categories.csv")
    sla_policies = pd.read_csv(CLEAN_DIR / "sla_policies.csv")
    agents = pd.read_csv(CLEAN_DIR / "agents.csv")
    tickets = pd.read_csv(CLEAN_DIR / "tickets.csv")
    escalations = pd.read_csv(CLEAN_DIR / "ticket_escalations.csv")

    for col in ["created_at", "first_response_at", "resolved_at", "closed_at"]:
        tickets[col] = pd.to_datetime(tickets[col], errors="coerce")

    df = (
        tickets.merge(departments, on="department_id", how="left")
        .merge(categories, on="category_id", how="left")
        .merge(
            sla_policies[["sla_policy_id", "response_target_mins", "resolution_target_hrs"]],
            on="sla_policy_id",
            how="left",
        )
        .merge(
            agents[["agent_id", "agent_name", "support_tier", "primary_team", "shift_window", "experience_years"]],
            on="agent_id",
            how="left",
        )
    )
    df["created_date"] = df["created_at"].dt.date
    df["year_month"] = df["created_at"].dt.to_period("M").astype(str)
    df["day_of_week"] = df["created_at"].dt.day_name()
    df["hour"] = df["created_at"].dt.hour
    return df, escalations


def safe_pct(numerator, denominator):
    """Return percentage rounded to 2 decimals, or None if denominator is 0."""
    if denominator is None or denominator == 0:
        return None
    return round(float(numerator) * 100.0 / float(denominator), 2)


def fmt_metric(val, suffix=""):
    """Format nullable metric cleanly for KPI cards."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return "N/A"
    return f"{val}{suffix}"


def main():
    df, escalations = load_data()

    # Header & Synthetic Source Caption
    st.title("Smart IT Help-Desk Ticket Analysis & SLA Monitoring Dashboard")
    st.caption(
        "Data Source: `data/clean/*.csv` (6-table relational model) | "
        "**Synthetic Dataset (`RANDOM_SEED = 42`)** modeled for fictional NexaCore Technologies (2024–2025). "
        "Metrics reflect engineered analytical relationships, not real corporate logs."
    )

    # --------------------------------------------------------------------------
    # Sidebar Navigation & Filters (Date + 5 Key Dimensions)
    # --------------------------------------------------------------------------
    st.sidebar.header("Navigation")
    section = st.sidebar.radio(
        "Select View",
        ["Overview", "SLA & Driver Analysis", "Segments & Agents", "Key Insights", "Data Explorer"],
    )

    st.sidebar.markdown("---")
    st.sidebar.header("Filters")

    min_date = df["created_date"].min()
    max_date = df["created_date"].max()
    date_range = st.sidebar.date_input(
        "Created Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_d, end_d = date_range
    else:
        start_d, end_d = min_date, max_date

    prio_options = ["P1 - Critical", "P2 - High", "P3 - Medium", "P4 - Low"]
    selected_prios = st.sidebar.multiselect("Priority", prio_options, default=prio_options)

    cat_options = sorted(df["category_name"].dropna().unique().tolist())
    selected_cats = st.sidebar.multiselect("IT Category", cat_options, default=cat_options)

    city_options = sorted(df["location_city"].dropna().unique().tolist())
    selected_cities = st.sidebar.multiselect("Hub City", city_options, default=city_options)

    chan_options = sorted(df["channel"].dropna().unique().tolist())
    selected_channels = st.sidebar.multiselect("Intake Channel", chan_options, default=chan_options)

    status_options = sorted(df["status"].dropna().unique().tolist())
    selected_statuses = st.sidebar.multiselect("Ticket Status", status_options, default=status_options)

    # Apply filters safely
    mask = (
        (df["created_date"] >= start_d)
        & (df["created_date"] <= end_d)
        & (df["priority"].isin(selected_prios))
        & (df["category_name"].isin(selected_cats))
        & (df["location_city"].isin(selected_cities))
        & (df["channel"].isin(selected_channels))
        & (df["status"].isin(selected_statuses))
    )
    fdf = df.loc[mask].copy()

    # Empty Filter Guard
    if fdf.empty:
        st.warning(
            "No tickets match the current sidebar filter selection. "
            "Please broaden your Date Range, Priority, Category, City, Channel, or Status filters."
        )
        st.stop()

    # Compute Core Filtered KPIs (Zero-Division Safe)
    total_tickets = int(len(fdf))
    completed_df = fdf[fdf["status"].isin(["Resolved", "Closed"])]
    eval_breach = fdf[fdf["sla_breach_flag"].isin(["Y", "N"])]
    eval_res = fdf[fdf["sla_resolution_met"].isin(["Y", "N"])]
    eval_resp = fdf[fdf["sla_response_met"].isin(["Y", "N"])]
    eval_fcr = fdf[fdf["first_contact_resolution"].isin(["Y", "N"])]

    breach_rate = safe_pct((eval_breach["sla_breach_flag"] == "Y").sum(), len(eval_breach))
    res_comp_rate = safe_pct((eval_res["sla_resolution_met"] == "Y").sum(), len(eval_res))
    resp_comp_rate = safe_pct((eval_resp["sla_response_met"] == "Y").sum(), len(eval_resp))
    fcr_rate = safe_pct((eval_fcr["first_contact_resolution"] == "Y").sum(), len(eval_fcr))

    avg_res_hrs = round(float(fdf["resolution_time_hrs"].mean()), 2) if fdf["resolution_time_hrs"].notna().any() else None
    med_res_hrs = round(float(fdf["resolution_time_hrs"].median()), 2) if fdf["resolution_time_hrs"].notna().any() else None
    avg_resp_mins = round(float(fdf["first_response_mins"].mean()), 1) if fdf["first_response_mins"].notna().any() else None
    avg_csat = round(float(fdf["csat_score"].mean()), 2) if fdf["csat_score"].notna().any() else None
    active_backlog = int(fdf["status"].isin(["Open", "In Progress", "Pending Vendor"]).sum())

    # Top KPI Card Row (4 Primary Cards + Secondary Strip)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Tickets", f"{total_tickets:,}", f"Active Backlog: {active_backlog:,}")
    c2.metric("SLA Breach Rate", fmt_metric(breach_rate, "%"), f"Evaluated: {len(eval_breach):,}")
    c3.metric("Resolution Compliance", fmt_metric(res_comp_rate, "%"), f"Response SLA: {fmt_metric(resp_comp_rate, '%')}")
    c4.metric("Avg Resolution Time", fmt_metric(avg_res_hrs, " hrs"), f"Median: {fmt_metric(med_res_hrs, ' hrs')}")

    st.markdown("---")

    # --------------------------------------------------------------------------
    # Section 1: Overview
    # --------------------------------------------------------------------------
    if section == "Overview":
        monthly = (
            fdf.groupby("year_month")
            .agg(
                tickets=("ticket_id", "count"),
                breached=("sla_breach_flag", lambda s: int((s == "Y").sum())),
                evaluated=("sla_breach_flag", lambda s: int(s.isin(["Y", "N"]).sum())),
            )
            .reset_index()
            .sort_values("year_month")
        )
        monthly["breach_rate_pct"] = monthly.apply(
            lambda r: safe_pct(r["breached"], r["evaluated"]), axis=1
        )

        fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
        fig_trend.add_trace(
            go.Bar(x=monthly["year_month"], y=monthly["tickets"], name="Ticket Volume", marker_color="#1B365D", opacity=0.85),
            secondary_y=False,
        )
        fig_trend.add_trace(
            go.Scatter(
                x=monthly["year_month"], y=monthly["breach_rate_pct"],
                name="SLA Breach Rate (%)", mode="lines+markers",
                line={"color": "#D95F43", "width": 3},
            ),
            secondary_y=True,
        )
        fig_trend.update_layout(
            title="Monthly Ticket Volume & SLA Breach Rate Trend",
            hovermode="x unified",
            height=410,
            legend={"orientation": "h", "y": 1.12, "x": 0},
        )
        fig_trend.update_yaxes(title_text="Ticket Volume", secondary_y=False)
        fig_trend.update_yaxes(title_text="SLA Breach Rate (%)", secondary_y=True)
        st.plotly_chart(fig_trend, use_container_width=True)

        col_l, col_r = st.columns(2)
        with col_l:
            cat_agg = (
                fdf.groupby("category_name")
                .agg(
                    tickets=("ticket_id", "count"),
                    breached=("sla_breach_flag", lambda s: int((s == "Y").sum())),
                    evaluated=("sla_breach_flag", lambda s: int(s.isin(["Y", "N"]).sum())),
                )
                .reset_index()
                .sort_values("tickets", ascending=True)
            )
            cat_agg["breach_rate_pct"] = cat_agg.apply(
                lambda r: safe_pct(r["breached"], r["evaluated"]) or 0.0, axis=1
            )
            fig_cat = px.bar(
                cat_agg, x="tickets", y="category_name", orientation="h",
                color="breach_rate_pct", color_continuous_scale="RdYlGn_r",
                text="tickets", title="Workload & SLA Breach Risk by IT Category",
                labels={"tickets": "Tickets", "category_name": "Category", "breach_rate_pct": "Breach %"},
            )
            fig_cat.update_layout(height=380)
            st.plotly_chart(fig_cat, use_container_width=True)

        with col_r:
            stat_df = fdf["status"].value_counts().reset_index()
            stat_df.columns = ["status", "tickets"]
            fig_stat = px.pie(
                stat_df, names="status", values="tickets", hole=0.48,
                title="Ticket Lifecycle Status Distribution",
                color_discrete_sequence=px.colors.qualitative.Set2,
            )
            fig_stat.update_layout(height=380)
            st.plotly_chart(fig_stat, use_container_width=True)

    # --------------------------------------------------------------------------
    # Section 2: SLA & Driver Analysis
    # --------------------------------------------------------------------------
    elif section == "SLA & Driver Analysis":
        col_a, col_b = st.columns(2)
        with col_a:
            if eval_breach.empty:
                st.info("No SLA-evaluated tickets in current filter to render Priority breakdown.")
            else:
                p_agg = (
                    eval_breach.groupby("priority")
                    .agg(
                        breach_pct=("sla_breach_flag", lambda s: (s == "Y").mean() * 100.0),
                        resp_pct=("sla_response_met", lambda s: (s == "Y").mean() * 100.0),
                        res_pct=("sla_resolution_met", lambda s: (s == "Y").mean() * 100.0),
                    )
                    .reindex([p for p in prio_options if p in eval_breach["priority"].unique()])
                    .reset_index()
                )
                p_melt = p_agg.melt(id_vars="priority", var_name="Metric", value_name="Rate (%)")
                p_melt["Metric"] = p_melt["Metric"].map({
                    "breach_pct": "Overall Breach %",
                    "resp_pct": "Response SLA Met %",
                    "res_pct": "Resolution SLA Met %",
                })
                fig_p = px.bar(
                    p_melt, x="priority", y="Rate (%)", color="Metric", barmode="group",
                    title="SLA Compliance vs. Breach Rate by Priority",
                    color_discrete_map={
                        "Overall Breach %": "#D95F43",
                        "Response SLA Met %": "#008080",
                        "Resolution SLA Met %": "#1B365D",
                    },
                )
                fig_p.update_layout(height=390)
                st.plotly_chart(fig_p, use_container_width=True)

        with col_b:
            re_df = eval_breach.dropna(subset=["reassignment_count"])
            if re_df.empty:
                st.info("No evaluated tickets with reassignment data in current filter.")
            else:
                re_agg = (
                    re_df.groupby("reassignment_count")
                    .agg(
                        tickets=("ticket_id", "count"),
                        avg_res_hrs=("resolution_time_hrs", "mean"),
                        breach_rate=("sla_breach_flag", lambda s: (s == "Y").mean() * 100.0),
                    )
                    .reset_index()
                )
                fig_re = make_subplots(specs=[[{"secondary_y": True}]])
                fig_re.add_trace(
                    go.Bar(
                        x=re_agg["reassignment_count"].astype(str),
                        y=re_agg["avg_res_hrs"].round(2),
                        name="Mean Resolution (hrs)", marker_color="#1B365D"
                    ),
                    secondary_y=False,
                )
                fig_re.add_trace(
                    go.Scatter(
                        x=re_agg["reassignment_count"].astype(str),
                        y=re_agg["breach_rate"].round(2),
                        name="SLA Breach Rate (%)", mode="lines+markers",
                        line={"color": "#D95F43", "width": 3},
                    ),
                    secondary_y=True,
                )
                fig_re.update_layout(
                    title="Reassignment Friction: Duration & Breach Surge",
                    height=390,
                    legend={"orientation": "h", "y": 1.12, "x": 0},
                )
                fig_re.update_xaxes(title_text="Reassignment Count")
                fig_re.update_yaxes(title_text="Mean Resolution (hrs)", secondary_y=False)
                fig_re.update_yaxes(title_text="SLA Breach Rate (%)", secondary_y=True)
                st.plotly_chart(fig_re, use_container_width=True)

        col_c, col_d = st.columns(2)
        with col_c:
            ch_df = (
                eval_breach.groupby("channel")
                .agg(
                    tickets=("ticket_id", "count"),
                    breach_rate=("sla_breach_flag", lambda s: round((s == "Y").mean() * 100.0, 2)),
                    avg_resp_mins=("first_response_mins", "mean"),
                )
                .reset_index()
                .sort_values("breach_rate", ascending=False)
            )
            if ch_df.empty:
                st.info("No SLA-evaluated channel rows in current filter.")
            else:
                fig_ch = px.bar(
                    ch_df, x="channel", y="breach_rate", color="avg_resp_mins",
                    color_continuous_scale="Tealrose", text="breach_rate",
                    title="SLA Breach Rate (%) & Mean Response Mins by Channel",
                    labels={"breach_rate": "Breach Rate (%)", "avg_resp_mins": "Avg Resp (m)"},
                )
                fig_ch.update_layout(height=380)
                st.plotly_chart(fig_ch, use_container_width=True)

        with col_d:
            box_df = eval_breach.dropna(subset=["resolution_time_hrs"]).copy()
            if box_df.empty:
                st.info("No resolved duration observations in current filter.")
            else:
                box_df["SLA Outcome"] = box_df["sla_breach_flag"].map({"N": "SLA Met", "Y": "SLA Breached"})
                q98 = box_df["resolution_time_hrs"].quantile(0.98)
                fig_box = px.box(
                    box_df[box_df["resolution_time_hrs"] <= q98],
                    x="priority", y="resolution_time_hrs", color="SLA Outcome",
                    category_orders={"priority": prio_options},
                    color_discrete_map={"SLA Met": "#008080", "SLA Breached": "#D95F43"},
                    title="Resolution Time Distribution (≤98th Pct) by Priority & Outcome",
                    labels={"resolution_time_hrs": "Resolution Hours", "priority": "Priority"},
                )
                fig_box.update_layout(height=380)
                st.plotly_chart(fig_box, use_container_width=True)

    # --------------------------------------------------------------------------
    # Section 3: Segments & Agents
    # --------------------------------------------------------------------------
    elif section == "Segments & Agents":
        col_1, col_2 = st.columns(2)
        with col_1:
            dept_df = (
                fdf.groupby(["location_city", "department_name"])
                .agg(
                    tickets=("ticket_id", "count"),
                    evaluated=("sla_breach_flag", lambda s: int(s.isin(["Y", "N"]).sum())),
                    breached=("sla_breach_flag", lambda s: int((s == "Y").sum())),
                )
                .reset_index()
            )
            dept_df["breach_rate_pct"] = dept_df.apply(
                lambda r: safe_pct(r["breached"], r["evaluated"]) or 0.0, axis=1
            )
            fig_dept = px.bar(
                dept_df.sort_values("tickets", ascending=True),
                x="tickets", y="department_name", color="location_city",
                orientation="h", title="Ticket Volume by Department & Hub City",
                hover_data=["breach_rate_pct"],
            )
            fig_dept.update_layout(height=400)
            st.plotly_chart(fig_dept, use_container_width=True)

        with col_2:
            if eval_breach.empty:
                st.info("No evaluated tickets for arrival heatmap.")
            else:
                dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
                hm_df = eval_breach.copy()
                hm_df["hour_block"] = pd.cut(
                    hm_df["hour"], bins=[-1, 5, 11, 17, 23],
                    labels=["Night (00-05)", "Morning (06-11)", "Afternoon (12-17)", "Evening (18-23)"],
                )
                piv = (
                    hm_df.assign(b=(hm_df["sla_breach_flag"] == "Y").astype(float) * 100.0)
                    .pivot_table(index="day_of_week", columns="hour_block", values="b", aggfunc="mean", observed=False)
                    .reindex([d for d in dow_order if d in hm_df["day_of_week"].unique()])
                )
                fig_hm = px.imshow(
                    piv.round(1), text_auto=True, color_continuous_scale="YlOrRd",
                    title="SLA Breach Rate (%) — Day of Week × Arrival Window",
                    labels={"color": "Breach %"},
                )
                fig_hm.update_layout(height=400)
                st.plotly_chart(fig_hm, use_container_width=True)

        st.subheader("Agent Queue Load & SLA Compliance Benchmark (Capacity Planning Only)")
        st.caption(
            "Ethics Notice: Synthetic agent metrics reflect queue complexity and tier routing effects; "
            "designed for training & staffing balance, never automated individual evaluation."
        )
        agt_df = (
            fdf.dropna(subset=["agent_name"])
            .groupby(["agent_id", "agent_name", "support_tier", "primary_team", "shift_window"])
            .agg(
                tickets=("ticket_id", "count"),
                eval_res=("sla_resolution_met", lambda s: int(s.isin(["Y", "N"]).sum())),
                met_res=("sla_resolution_met", lambda s: int((s == "Y").sum())),
                fcr_eval=("first_contact_resolution", lambda s: int(s.isin(["Y", "N"]).sum())),
                fcr_met=("first_contact_resolution", lambda s: int((s == "Y").sum())),
                avg_csat=("csat_score", "mean"),
            )
            .reset_index()
        )
        if agt_df.empty:
            st.info("No agent-assigned tickets in current filter.")
        else:
            agt_df["sla_compliance_pct"] = agt_df.apply(lambda r: safe_pct(r["met_res"], r["eval_res"]), axis=1)
            agt_df["fcr_pct"] = agt_df.apply(lambda r: safe_pct(r["fcr_met"], r["fcr_eval"]), axis=1)
            agt_df["avg_csat"] = agt_df["avg_csat"].round(2)
            st.dataframe(
                agt_df.sort_values("tickets", ascending=False),
                use_container_width=True,
                hide_index=True,
            )

    # --------------------------------------------------------------------------
    # Section 4: Key Insights (100% Dynamically Computed from Filtered Data)
    # --------------------------------------------------------------------------
    elif section == "Key Insights":
        st.subheader("Dynamically Computed Insights (Updates Live With Sidebar Filters)")
        top_cat = fdf["category_name"].value_counts()
        top_cat_name = top_cat.index[0]
        top_cat_share = safe_pct(top_cat.iloc[0], total_tickets)

        esc_filtered = escalations[escalations["ticket_id"].isin(set(fdf["ticket_id"]))]
        esc_rate = safe_pct(esc_filtered["ticket_id"].nunique(), total_tickets)

        st.markdown(f"""
        - **Filtered Volume & Backlog:** Currently viewing **{total_tickets:,} tickets** (`{len(completed_df):,}` completed, `{active_backlog:,}` active backlog).
        - **Dominant Workload Category:** **{top_cat_name}** leads filtered volume with **{int(top_cat.iloc[0]):,} tickets ({top_cat_share}% share)**.
        - **SLA Execution Gap:** Across **{len(eval_breach):,}** SLA-evaluated tickets, the overall SLA breach rate is **{fmt_metric(breach_rate, '%')}**. First-response compliance stands at **{fmt_metric(resp_comp_rate, '%')}** (avg **{fmt_metric(avg_resp_mins, ' mins')}**), while resolution compliance is **{fmt_metric(res_comp_rate, '%')}** (avg **{fmt_metric(avg_res_hrs, ' hrs')}**, median **{fmt_metric(med_res_hrs, ' hrs')}**).
        - **Resolution Quality & Escalation:** First Contact Resolution (FCR) is **{fmt_metric(fcr_rate, '%')}**, ticket escalation rate is **{fmt_metric(esc_rate, '%')}** (`{len(esc_filtered):,}` escalation events), and average CSAT is **{fmt_metric(avg_csat, ' / 5.0')}**.
        """)

        if not eval_breach.empty:
            worst_cat = (
                eval_breach.groupby("category_name")["sla_breach_flag"]
                .agg(n="count", breach=lambda s: round((s == "Y").mean() * 100.0, 2))
                .sort_values("breach", ascending=False)
            )
            worst_prio = (
                eval_breach.groupby("priority")["sla_breach_flag"]
                .agg(n="count", breach=lambda s: round((s == "Y").mean() * 100.0, 2))
                .sort_values("breach", ascending=False)
            )
            st.info(
                f"**Highest Breach Segments in Current Slice:** Category = **{worst_cat.index[0]}** "
                f"({worst_cat.iloc[0]['breach']}% breach over {int(worst_cat.iloc[0]['n']):,} tickets) | "
                f"Priority = **{worst_prio.index[0]}** ({worst_prio.iloc[0]['breach']}% breach over {int(worst_prio.iloc[0]['n']):,} tickets)."
            )

    # --------------------------------------------------------------------------
    # Section 5: Data Explorer & CSV Download
    # --------------------------------------------------------------------------
    elif section == "Data Explorer":
        st.subheader(f"Filtered Ticket Records ({total_tickets:,} rows)")
        display_cols = [
            "ticket_id", "created_at", "priority", "category_name", "subcategory_name",
            "department_name", "location_city", "channel", "status", "agent_name",
            "first_response_mins", "resolution_time_hrs", "sla_response_met",
            "sla_resolution_met", "sla_breach_flag", "reassignment_count", "csat_score"
        ]
        st.dataframe(fdf[display_cols].head(500), use_container_width=True, hide_index=True)
        st.caption("Showing top 500 rows in preview table; use the button below to download the complete filtered CSV.")

        csv_bytes = fdf[display_cols].to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Filtered Tickets as CSV",
            data=csv_bytes,
            file_name="filtered_helpdesk_tickets.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
