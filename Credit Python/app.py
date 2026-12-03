from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Credit journey anomaly monitor",
    page_icon=":material/analytics:",
    layout="wide",
)

DATA_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = DATA_DIR / "outputs"


@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(OUTPUT_DIR / name)


@st.cache_data
def load_source_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / name)


apps = load_source_csv("fact_loan_applications.csv")
episodes = load_csv("anomaly_episodes.csv")
flags = load_csv("anomaly_flags.csv")
agent_peer = load_csv("agent_peer_check.csv")
agent_watch = load_csv("agent_month_watchlist.csv")
level_shifts = load_csv("level_shifts.csv")
daily_apps = load_csv("daily_apps_overall.csv")
daily_channels = load_csv("daily_apps_channel.csv")
daily_branches = load_csv("daily_apps_branch.csv")
channel = load_source_csv("dim_channel.csv")

for frame, columns in (
    (episodes, ["start", "end"]),
    (flags, ["date"]),
    (agent_watch, ["month"]),
    (level_shifts, ["from_week"]),
    (daily_apps, ["date"]),
    (daily_channels, ["date"]),
    (daily_branches, ["date"]),
):
    for column in columns:
        frame[column] = pd.to_datetime(frame[column], errors="coerce")

st.title("Credit journey monitor")
st.caption("Loan application, anomaly and agent performance overview")

with st.sidebar:
    st.header("Filters")
    date_min = daily_apps["date"].min().date()
    date_max = daily_apps["date"].max().date()
    date_range = st.date_input(
        "Reporting period",
        value=(date_min, date_max),
        min_value=date_min,
        max_value=date_max,
    )

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = date_min, date_max

start_ts = pd.Timestamp(start_date)
end_ts = pd.Timestamp(end_date)
period_apps = daily_apps[daily_apps["date"].between(start_ts, end_ts)]
period_flags = flags[flags["date"].between(start_ts, end_ts)]
period_channels = daily_channels[daily_channels["date"].between(start_ts, end_ts)]
period_episodes = episodes[
    episodes["start"].notna() & episodes["start"].between(start_ts, end_ts)
]

latest_apps = int(period_apps["applications"].sum())
latest_disbursed = int(period_apps["disbursed"].sum())
period_conversion = latest_disbursed / latest_apps if latest_apps else 0
strong_flags = int((period_flags["z"].abs() >= 4).sum())

with st.container(horizontal=True):
    st.metric("Applications", f"{latest_apps:,}", border=True)
    st.metric("Disbursed", f"{latest_disbursed:,}", border=True)
    st.metric("Conversion", f"{period_conversion:.1%}", border=True)
    st.metric("Strong anomaly flags", f"{strong_flags:,}", border=True)

overview_tab, anomalies_tab, agents_tab, shifts_tab, weekly_tab, report_tab = st.tabs(
    ["Overview", "Anomalies", "Agent monitoring", "Level shifts", "Weekly digest", "Anomaly report"]
)

with overview_tab:
    chart_col, table_col = st.columns([2, 1])

    with chart_col:
        st.subheader("Daily applications and conversion")
        base = alt.Chart(period_apps).encode(x=alt.X("date:T", title="Date"))
        applications = base.mark_line(color="#2563eb").encode(
            y=alt.Y("applications:Q", title="Applications"),
            tooltip=["date:T", "applications:Q", "disbursed:Q", alt.Tooltip("conversion_rate:Q", format=".1%")],
        )
        st.altair_chart(applications, width="stretch")

    with table_col:
        st.subheader("Channel conversion")
        channel_summary = (
            period_channels.groupby("channel_name", as_index=False)
            .agg(applications=("applications", "sum"), disbursed=("disbursed", "sum"))
        )
        channel_summary["Conversion"] = (
            channel_summary["disbursed"] / channel_summary["applications"].replace(0, pd.NA)
        )
        st.dataframe(
            channel_summary.sort_values("Conversion", ascending=False),
            hide_index=True,
            column_config={
                "channel_name": "Channel",
                "applications": st.column_config.NumberColumn("Applications", format="%d"),
                "disbursed": st.column_config.NumberColumn("Disbursed", format="%d"),
                "Conversion": st.column_config.ProgressColumn("Conversion", format="%.1%", min_value=0, max_value=1),
            },
        )

    st.subheader("Channel trends")
    channel_chart = (
        alt.Chart(period_channels)
        .mark_line()
        .encode(
            x=alt.X("date:T", title="Date"),
            y=alt.Y("conversion_rate:Q", title="Conversion", axis=alt.Axis(format="%")),
            color=alt.Color("channel_name:N", title="Channel"),
            tooltip=["date:T", "channel_name:N", alt.Tooltip("conversion_rate:Q", format=".1%")],
        )
    )
    st.altair_chart(channel_chart, width="stretch")

with anomalies_tab:
    st.subheader("Anomaly episodes")

    if period_episodes.empty:
        st.info("No anomaly episodes found in the selected period.")
    else:
        for row in period_episodes.itertuples():
            severity = "High" if row.peak_z >= 6 else "Watch"
            color = "red" if severity == "High" else "orange"
            with st.container(border=True):
                st.markdown(f"**{row.metric}** — {row.segment}")
                st.markdown(f":{color}-badge[{severity}] Peak z-score: {row.peak_z:.1f}")
                st.caption(
                    f"Episode: {row.start:%d %b %Y} to {row.end:%d %b %Y} | "
                    f"{row.direction.capitalize()} movement | {row.flags} flag(s)"
                )

    st.subheader("Daily anomaly flags")
    if period_flags.empty:
        st.info("No strong anomaly flags found in the selected period.")
    else:
        dimensions = ["All"] + sorted(period_flags["dimension"].dropna().unique())
        metric_options = ["All"] + sorted(period_flags["metric"].dropna().unique())
        filter_col, search_col = st.columns(2)
        with filter_col:
            dimension = st.segmented_control(
                "Dimension", dimensions, selection_mode="single", default="All"
            )
        with search_col:
            metric = st.selectbox("Metric", metric_options)

        filtered_flags = period_flags.copy()
        if dimension != "All":
            filtered_flags = filtered_flags[filtered_flags["dimension"] == dimension]
        if metric != "All":
            filtered_flags = filtered_flags[filtered_flags["metric"] == metric]

        st.dataframe(
            filtered_flags.sort_values(["z"], key=lambda s: s.abs(), ascending=False),
            hide_index=True,
            column_config={
                "date": st.column_config.DateColumn("Date", format="DD MMM YYYY"),
                "z": st.column_config.NumberColumn("Z-score", format="%.1f"),
                "actual": st.column_config.NumberColumn("Actual", format="%d"),
                "out_of": st.column_config.NumberColumn("Out of", format="%d"),
                "expected": st.column_config.NumberColumn("Expected", format="%.1f"),
            },
        )

with agents_tab:
    st.subheader("Agent watchlist")
    if agent_watch.empty:
        st.success("No agents in the monthly watchlist.")
    else:
        watch_display = agent_watch.copy()
        watch_display["conversion"] = watch_display["conversion"].map("{:.1%}".format)
        watch_display["peer_conversion"] = watch_display["peer_conversion"].map("{:.1%}".format)
        st.dataframe(watch_display, hide_index=True)

    st.subheader("Agent peer comparison")
    peer_display = agent_peer.copy()
    peer_display["conversion"] = peer_display["conversion"]
    peer_display["peer_conversion"] = peer_display["peer_conversion"]

    selected_branch = st.pills(
        "Branch",
        ["All"] + sorted(peer_display["branch"].dropna().unique()),
        selection_mode="single",
        default="All",
    )
    if selected_branch and selected_branch != "All":
        peer_display = peer_display[peer_display["branch"] == selected_branch]

    st.dataframe(
        peer_display.sort_values("z_conversion", key=lambda s: s.abs(), ascending=False),
        hide_index=True,
        column_config={
            "agent": "Agent",
            "branch": "Branch",
            "applications": st.column_config.NumberColumn("Applications", format="%d"),
            "conversion": st.column_config.ProgressColumn("Conversion", format="%.1%", min_value=0, max_value=1),
            "peer_conversion": st.column_config.ProgressColumn("Peer conversion", format="%.1%", min_value=0, max_value=1),
            "z_conversion": st.column_config.NumberColumn("Conversion z", format="%.2f"),
            "night_share": st.column_config.ProgressColumn("Night share", format="%.1%", min_value=0, max_value=1),
            "median_step_seconds": st.column_config.NumberColumn("Median step", format="%.1f s"),
        },
    )

with shifts_tab:
    st.subheader("Persistent level shifts")
    if level_shifts.empty:
        st.success("No persistent level shifts detected.")
    else:
        st.dataframe(
            level_shifts.sort_values("z", key=lambda s: s.abs(), ascending=False),
            hide_index=True,
            column_config={
                "from_week": st.column_config.DateColumn("Start week", format="DD MMM YYYY"),
                "before": st.column_config.ProgressColumn("Before", format="%.1%", min_value=0, max_value=1),
                "after": st.column_config.ProgressColumn("After", format="%.1%", min_value=0, max_value=1),
                "z": st.column_config.NumberColumn("Z-score", format="%.2f"),
            },
        )

with weekly_tab:
    st.subheader("Weekly insight digest")
    st.caption("24–30 November 2026 | Leadership summary")

    week_start = pd.Timestamp("2026-11-24")
    week_end = pd.Timestamp("2026-11-30")
    prior_start = week_start - pd.Timedelta(days=7)
    prior_end = week_start - pd.Timedelta(days=1)

    week_apps = apps[pd.to_datetime(apps["start_ts"]).between(week_start, week_end + pd.Timedelta(days=1))]
    prior_apps = apps[pd.to_datetime(apps["start_ts"]).between(prior_start, prior_end + pd.Timedelta(days=1))]

    week_disbursed = int(week_apps["outcome"].eq("Disbursed").sum()) if "outcome" in week_apps else 0
    prior_disbursed = int(prior_apps["outcome"].eq("Disbursed").sum()) if "outcome" in prior_apps else 0
    week_conversion = week_disbursed / len(week_apps) if len(week_apps) else 0
    prior_conversion = prior_disbursed / len(prior_apps) if len(prior_apps) else 0

    with st.container(horizontal=True):
        st.metric("Applications", f"{len(week_apps):,}", f"{len(week_apps)-len(prior_apps):+,}", border=True)
        st.metric("Disbursed loans", f"{week_disbursed:,}", f"{week_disbursed-prior_disbursed:+,}", border=True)
        st.metric("Conversion", f"{week_conversion:.1%}", f"{(week_conversion-prior_conversion)*100:+.1f} pp", border=True)

    st.subheader("What changed")
    with st.container(border=True):
        st.markdown(
            "**Applications increased**, with 1,590 journeys in the latest week compared with "
            "1,119 in the previous week. **Conversion eased to 30.4%**, down from 32.9%, "
            "even though disbursement volume increased to 483 loans."
        )

    left, right = st.columns(2)
    with left:
        st.subheader("Channel performance")
        channel_week = (
            week_apps.groupby("channel_key", as_index=False)
            .agg(applications=("application_id", "count"))
        )
        channel_names = dict(zip(channel["channel_key"], channel["channel_name"]))
        channel_week["Channel"] = channel_week["channel_key"].map(channel_names)
        if "outcome" in week_apps:
            disbursed_by_channel = week_apps.groupby("channel_key")["outcome"].apply(lambda s: s.eq("Disbursed").sum())
            channel_week["Conversion"] = channel_week["channel_key"].map(disbursed_by_channel / channel_week.set_index("channel_key")["applications"])
        st.dataframe(
            channel_week[["Channel", "applications", "Conversion"]].sort_values("applications", ascending=False),
            hide_index=True,
            column_config={
                "applications": st.column_config.NumberColumn("Applications", format="%d"),
                "Conversion": st.column_config.ProgressColumn("Conversion", format="%.1%", min_value=0, max_value=1),
            },
        )

    with right:
        st.subheader("Priority watch items")
        for agent in agent_watch.itertuples():
            with st.container(border=True):
                st.markdown(f"**{agent.agent}** — {agent.month}")
                st.caption(f"{agent.disbursed} of {agent.applications} disbursed; review recommended")

    st.subheader("Suggested actions")
    st.markdown("1. Operations should confirm whether the increase in Agent-Assisted applications came from a campaign or tracking change.")
    st.markdown("2. Risk/Internal Audit should progress the open reviews for AG-017 and AG-025.")
    st.markdown("3. Product should review USSD session timeouts at Employment and Income Details.")

with report_tab:
    st.subheader("Anomaly report")
    st.caption("June–November 2026 | Significant historical incidents and persistent changes")

    with st.container(border=True):
        st.markdown("### Mobile App BVN failures, 14–21 October")
        st.markdown(":red-badge[High-priority incident]")
        st.markdown("**What changed:** BVN failure rate reached 20.5%, compared with 8.9% outside the incident period. Service timeouts were 14.7% versus 1.6% otherwise.")
        st.markdown("**Likely cause:** A BVN provider or Mobile App integration issue.")
        st.markdown("**Recommended action:** Review provider and application logs, add retry/timeout monitoring and contact affected customers.")

    with st.container(border=True):
        st.markdown("### Agent AG-017 requires review")
        st.markdown(":orange-badge[Watch]")
        st.markdown("**What changed:** Conversion was 86.8% versus 42.2% for peers. The agent handled 64% of applications overnight versus 15%, with a 10.5-second median step time versus 68.8 seconds.")
        st.markdown("**Likely cause:** The pattern is unusual and may indicate shared credentials or scripted entry, but it is not proof of wrongdoing.")
        st.markdown("**Recommended action:** Risk/Internal Audit should verify customer identity, device and login logs, and repayment outcomes.")

    with st.container(border=True):
        st.markdown("### Positive Web journey change")
        st.markdown(":green-badge[Positive change]")
        st.markdown("**What changed:** Web conversion improved from approximately 29.0% to 36.6% after a persistent level shift around 31 August.")
        st.markdown("**Likely cause:** A Web release or vendor fix may have improved verification or journey performance.")
        st.markdown("**Recommended action:** Confirm what changed and consider applying the improvement to Mobile App and USSD journeys.")

    st.subheader("Persistent level shifts")
    st.dataframe(
        level_shifts.sort_values("z", key=lambda s: s.abs(), ascending=False),
        hide_index=True,
        column_config={
            "from_week": st.column_config.DateColumn("Start week", format="DD MMM YYYY"),
            "before": st.column_config.ProgressColumn("Before", format="%.1%", min_value=0, max_value=1),
            "after": st.column_config.ProgressColumn("After", format="%.1%", min_value=0, max_value=1),
            "z": st.column_config.NumberColumn("Z-score", format="%.2f"),
        },
    )

st.download_button(
    "Download anomaly flags",
    data=flags.to_csv(index=False).encode("utf-8"),
    file_name="anomaly_flags.csv",
    mime="text/csv",
    icon=":material/download:",
)
