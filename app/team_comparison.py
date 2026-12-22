import re
import pandas as pd
import streamlit as st
import plotly.express as px

from db import run_query


def show_team_comparison():

    st.header("Team Comparison")

    st.caption(
        "Compare constructor performance, reliability "
        "and pit stop execution."
    )

    # ==============================
    # 1. TEAM PERFORMANCE DATA
    # ==============================

    team_query = """
        WITH season_results AS (

            SELECT r.*

            FROM race_results r

            JOIN sessions s
                ON r.session_key = s.session_key

            JOIN meetings m
                ON s.meeting_key = m.meeting_key

            WHERE m.year = 2025
                AND s.session_name = 'Race'
        ),

        team_results AS (

            SELECT
                team_name,

                SUM(
                    CASE WHEN dns = 0
                    THEN 1 ELSE 0 END
                ) AS race_starts,

                SUM(
                    CASE WHEN position = 1
                        AND dnf = 0
                        AND dns = 0
                        AND dsq = 0
                    THEN 1 ELSE 0 END
                ) AS wins,

                SUM(
                    CASE WHEN position BETWEEN 1 AND 3
                        AND dns = 0
                        AND dsq = 0
                    THEN 1 ELSE 0 END
                ) AS podiums,

                SUM(
                    CASE WHEN position BETWEEN 1 AND 10
                        AND dns = 0
                        AND dsq = 0
                    THEN 1 ELSE 0 END
                ) AS top_10_finishes,

                SUM(
                    CASE WHEN dnf = 1 AND dns = 0
                    THEN 1 ELSE 0 END
                ) AS total_dnfs,

                ROUND(
                    AVG(
                        CASE WHEN dnf = 0
                            AND dns = 0
                            AND dsq = 0
                            AND position >= 1
                        THEN position END
                    ), 2
                ) AS avg_finish

            FROM season_results

            GROUP BY team_name
        ),

        team_pits AS (

            SELECT
                r.team_name,

                COUNT(p.pit_id) AS total_pit_stops,

                COUNT(
                    CASE WHEN p.stop_duration > 0
                    THEN 1 END
                ) AS measured_stops,

                ROUND(
                    AVG(
                        CASE WHEN p.stop_duration > 0
                        THEN p.stop_duration END
                    ), 3
                ) AS avg_stop_duration,

                MIN(
                    CASE WHEN p.stop_duration > 0
                    THEN p.stop_duration END
                ) AS fastest_stop

            FROM pit_stops p

            JOIN season_results r
                ON p.session_key = r.session_key
                AND p.driver_number = r.driver_number

            GROUP BY r.team_name
        )

        SELECT
            t.team_name AS team,
            t.team_colour,

            COALESCE(tr.race_starts, 0) AS race_starts,
            COALESCE(tr.wins, 0) AS wins,
            COALESCE(tr.podiums, 0) AS podiums,
            COALESCE(tr.top_10_finishes, 0)
                AS top_10_finishes,

            COALESCE(tr.total_dnfs, 0) AS total_dnfs,

            ROUND(
                100.0 * tr.total_dnfs
                / NULLIF(tr.race_starts, 0),
                2
            ) AS dnf_rate_pct,

            tr.avg_finish,

            COALESCE(tp.total_pit_stops, 0)
                AS total_pit_stops,

            COALESCE(tp.measured_stops, 0)
                AS measured_stops,

            tp.avg_stop_duration,
            tp.fastest_stop

        FROM teams t

        LEFT JOIN team_results tr
            ON t.team_name = tr.team_name

        LEFT JOIN team_pits tp
            ON t.team_name = tp.team_name

        ORDER BY wins DESC, podiums DESC
    """

    df_teams = run_query(team_query)

    if df_teams.empty:
        st.warning("No team data available.")
        return

    # ==============================
    # 2. TEAM COLOUR MAPPING
    # ==============================

    team_colors = {}

    for _, row in df_teams.iterrows():

        colour = str(row["team_colour"]).lstrip("#")

        if re.fullmatch(r"[0-9A-Fa-f]{6}", colour):
            team_colors[row["team"]] = "#" + colour
        else:
            team_colors[row["team"]] = "#888888"

    # Convert numerical columns

    numeric_columns = [
        "race_starts",
        "wins",
        "podiums",
        "top_10_finishes",
        "total_dnfs",
        "dnf_rate_pct",
        "avg_finish",
        "total_pit_stops",
        "measured_stops",
        "avg_stop_duration",
        "fastest_stop"
    ]

    for col in numeric_columns:

        df_teams[col] = pd.to_numeric(
            df_teams[col],
            errors="coerce"
        )

    # ==============================
    # 3. INTERACTIVE TEAM FILTER
    # ==============================

    all_teams = sorted(
        df_teams["team"].unique().tolist()
    )

    selected_teams = st.multiselect(
        "Select teams to compare",
        options=all_teams,
        default=all_teams
    )

    if not selected_teams:

        st.info("Select at least one team.")
        return

    df_filtered = df_teams[
        df_teams["team"].isin(selected_teams)
    ].copy()

    # ==============================
    # 4. COMPARISON SUMMARY KPIs
    # ==============================

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Teams Selected",
        len(df_filtered)
    )

    c2.metric(
        "Combined Race Starts",
        int(df_filtered["race_starts"].sum())
    )

    c3.metric(
        "Combined Wins",
        int(df_filtered["wins"].sum())
    )

    c4.metric(
        "Combined Podiums",
        int(df_filtered["podiums"].sum())
    )

    st.divider()

    # ==============================
    # 5. REUSABLE TEAM BAR CHART
    # ==============================

    def show_team_bar(
        metric,
        label,
        ascending=False,
        decimals=0,
        hover_columns=None
    ):

        chart_data = df_filtered.dropna(
            subset=[metric]
        ).sort_values(
            metric,
            ascending=ascending
        )

        if chart_data.empty:

            st.info("No valid data for this metric.")
            return

        fig = px.bar(
            chart_data,
            x=metric,
            y="team",
            orientation="h",
            color="team",
            color_discrete_map=team_colors,
            text=metric,
            hover_data=hover_columns,
            labels={
                metric: label,
                "team": "Team"
            }
        )

        fig.update_traces(
            texttemplate="%{x:." + str(decimals) + "f}",
            textposition="auto"
        )

        fig.update_yaxes(
            categoryorder="array",
            categoryarray=chart_data["team"].tolist(),
            autorange="reversed"
        )

        fig.update_layout(
            height=max(350, len(chart_data) * 30 + 100),
            showlegend=False
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    # ==============================
    # 6. TEAM RACE PERFORMANCE
    # ==============================

    left, right = st.columns(2)

    with left:

        st.subheader("Team Race Performance")

        performance_metrics = {
            "Race Wins": "wins",
            "Podium Finishes": "podiums",
            "Top-10 Finishes": "top_10_finishes"
        }

        selected_metric = st.selectbox(
            "Select performance metric",
            options=list(performance_metrics.keys())
        )

        show_team_bar(
            metric=performance_metrics[selected_metric],
            label=selected_metric
        )

    with right:

        st.subheader("Average Finishing Position")

        show_team_bar(
            metric="avg_finish",
            label="Average Finishing Position",
            ascending=True,
            decimals=2
        )

        st.caption(
            "Lower is better. Based on valid completed races."
        )

    st.divider()

    # ==============================
    # 7. RELIABILITY AND PIT STOPS
    # ==============================

    left, right = st.columns(2)

    with left:

        st.subheader("Team Race Reliability")

        reliability_metrics = {
            "DNF Rate (%)": "dnf_rate_pct",
            "Total DNFs": "total_dnfs"
        }

        selected_reliability = st.selectbox(
            "Select reliability metric",
            options=list(reliability_metrics.keys())
        )

        show_team_bar(
            metric=reliability_metrics[selected_reliability],
            label=selected_reliability,
            ascending=True,
            decimals=2 if selected_reliability == "DNF Rate (%)"
            else 0,
            hover_columns=["race_starts", "total_dnfs"]
        )

        st.caption(
            "DNF rate = DNFs divided by race starts × 100."
        )

    with right:

        st.subheader("Pit Crew Performance")

        pit_metrics = {
            "Average Stop (seconds)": "avg_stop_duration",
            "Fastest Stop (seconds)": "fastest_stop"
        }

        selected_pit_metric = st.selectbox(
            "Select pit stop metric",
            options=list(pit_metrics.keys())
        )

        show_team_bar(
            metric=pit_metrics[selected_pit_metric],
            label=selected_pit_metric,
            ascending=True,
            decimals=3,
            hover_columns=[
                "measured_stops",
                "total_pit_stops"
            ]
        )

        st.caption(
            "Only positive stationary stop timings are included."
        )

    st.divider()

    # ==============================
    # 8. RACE-BY-RACE TEAM TREND
    # ==============================

    st.subheader("Team Performance Across the Season")

    trend_query = """
        SELECT
            m.meeting_name AS grand_prix,
            DATE(s.date_start) AS race_date,
            r.team_name AS team,

            ROUND(
                AVG(
                    CASE WHEN r.dnf = 0
                        AND r.dns = 0
                        AND r.dsq = 0
                        AND r.position >= 1
                    THEN r.position END
                ), 2
            ) AS avg_finish

        FROM race_results r

        JOIN sessions s
            ON r.session_key = s.session_key

        JOIN meetings m
            ON s.meeting_key = m.meeting_key

        WHERE m.year = 2025
            AND s.session_name = 'Race'

        GROUP BY
            s.session_key,
            m.meeting_name,
            DATE(s.date_start),
            r.team_name

        ORDER BY race_date, team
    """

    df_trend = run_query(trend_query)

    df_trend = df_trend[
        df_trend["team"].isin(selected_teams)
    ].copy()

    df_trend["avg_finish"] = pd.to_numeric(
        df_trend["avg_finish"],
        errors="coerce"
    )

    if not df_trend.empty:

        fig_trend = px.line(
            df_trend,
            x="grand_prix",
            y="avg_finish",
            color="team",
            color_discrete_map=team_colors,
            markers=True,
            labels={
                "grand_prix": "Grand Prix",
                "avg_finish": "Average Finishing Position",
                "team": "Team"
            }
        )

        fig_trend.update_traces(
            connectgaps=False
        )

        fig_trend.update_yaxes(
            autorange="reversed"
        )

        fig_trend.update_xaxes(
            tickangle=-45,
            categoryorder="array",
            categoryarray=df_trend["grand_prix"].unique().tolist()
        )

        fig_trend.update_layout(height=500)

        st.plotly_chart(
            fig_trend,
            use_container_width=True
        )

        st.caption(
            "Select fewer teams for a clearer head-to-head "
            "comparison. Lower finishing positions are better."
        )

    st.divider()

    # ==============================
    # 9. TEAM COMPARISON TABLE
    # ==============================

    st.subheader("Complete Team Performance Table")

    df_display = df_filtered.drop(
        columns=["team_colour"]
    ).sort_values(
        ["wins", "podiums"],
        ascending=False
    )

    st.dataframe(
        df_display,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        label="Download Team Comparison CSV",
        data=df_display.to_csv(index=False),
        file_name="f1_team_comparison_2025.csv",
        mime="text/csv"
    )