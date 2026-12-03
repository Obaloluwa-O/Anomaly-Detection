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

overview_tab, anomalies_tab, agents_tab, shifts_tab = st.tabs(
    ["Overview", "Anomalies", "Agent monitoring", "Level shifts"]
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

st.download_button(
    "Download anomaly flags",
    data=flags.to_csv(index=False).encode("utf-8"),
    file_name="anomaly_flags.csv",
    mime="text/csv",
    icon=":material/download:",
)
