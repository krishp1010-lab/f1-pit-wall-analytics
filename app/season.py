import re
import pandas as pd
import streamlit as st
import plotly.express as px

from db import run_query


def show_season_dashboard():

    st.header("2025 Season Overview")

    st.caption(
        "Driver performance, team results, "
        "pit stops and race strategy."
    )

    # ==============================
    # 1. KEY PERFORMANCE INDICATORS
    # ==============================

    kpi_query = """
        SELECT
            (SELECT COUNT(*) FROM meetings)
                AS total_races,

            (SELECT COUNT(DISTINCT driver_number)
             FROM race_results
             WHERE position = 1
             AND dnf = 0 AND dns = 0 AND dsq = 0)
                AS unique_winners,

            (SELECT COUNT(*) FROM pit_stops)
                AS total_pit_stops,

            (SELECT MIN(stop_duration)
             FROM pit_stops
             WHERE stop_duration > 0)
                AS fastest_stop
    """

    kpi = run_query(kpi_query).iloc[0]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Grand Prix", int(kpi["total_races"]))

    c2.metric(
        "Unique Winners",
        int(kpi["unique_winners"])
    )

    c3.metric(
        "Pit Stop Records",
        int(kpi["total_pit_stops"])
    )

    fastest = kpi["fastest_stop"]

    c4.metric(
        "Fastest Stationary Stop",
        "N/A" if pd.isna(fastest)
        else f"{fastest:.2f} s"
    )

    st.divider()

    # ==============================
    # 2. DRIVER WINS LEADERBOARD
    # ==============================

    driver_query = """
        SELECT
            d.full_name AS driver_name,
            COUNT(*) AS wins
        FROM race_results r
        JOIN drivers d
            ON r.driver_number = d.driver_number
        WHERE r.position = 1
            AND r.dnf = 0
            AND r.dns = 0
            AND r.dsq = 0
        GROUP BY d.driver_number, d.full_name
        ORDER BY wins DESC
    """

    df_wins = run_query(driver_query)

    fig_wins = px.bar(
        df_wins,
        x="wins",
        y="driver_name",
        orientation="h",
        text="wins",
        color_discrete_sequence=["#E10600"],
        labels={
            "wins": "Race Wins",
            "driver_name": "Driver"
        }
    )

    fig_wins.update_yaxes(
        categoryorder="total ascending"
    )

    fig_wins.update_layout(
        height=400,
        showlegend=False
    )

    # ==============================
    # 3. TEAM PODIUM PERFORMANCE
    # ==============================

    team_query = """
        SELECT
            t.team_name,
            t.team_colour,
            COUNT(
                CASE
                    WHEN r.position BETWEEN 1 AND 3
                    AND r.dns = 0
                    AND r.dsq = 0
                    THEN 1
                END
            ) AS podiums
        FROM teams t
        LEFT JOIN race_results r
            ON t.team_name = r.team_name
        GROUP BY t.team_name, t.team_colour
        ORDER BY podiums DESC
    """

    df_teams = run_query(team_query)

    team_colors = {}

    for _, row in df_teams.iterrows():

        colour = str(row["team_colour"]).lstrip("#")

        if re.fullmatch(r"[0-9A-Fa-f]{6}", colour):
            team_colors[row["team_name"]] = "#" + colour
        else:
            team_colors[row["team_name"]] = "#888888"

    fig_teams = px.bar(
        df_teams,
        x="podiums",
        y="team_name",
        orientation="h",
        color="team_name",
        color_discrete_map=team_colors,
        text="podiums",
        labels={
            "team_name": "Team",
            "podiums": "Podium Finishes"
        }
    )

    fig_teams.update_yaxes(
        categoryorder="total ascending"
    )

    fig_teams.update_layout(
        height=400,
        showlegend=False
    )

    left, right = st.columns(2)

    with left:
        st.subheader("Driver Wins Leaderboard")
        st.plotly_chart(fig_wins, use_container_width=True)

    with right:
        st.subheader("Team Podium Performance")
        st.plotly_chart(fig_teams, use_container_width=True)

    st.divider()

    # ==============================
    # 4. TYRE COMPOUND DISTRIBUTION
    # ==============================

    tyre_query = """
        SELECT
            COALESCE(compound, 'UNKNOWN') AS compound,
            COUNT(*) AS total_stints
        FROM stints
        GROUP BY COALESCE(compound, 'UNKNOWN')
        ORDER BY total_stints DESC
    """

    df_tyres = run_query(tyre_query)

    tyre_colors = {
        "SOFT": "#E10600",
        "MEDIUM": "#F5C518",
        "HARD": "#D1D5DB",
        "INTERMEDIATE": "#22C55E",
        "WET": "#3B82F6",
        "UNKNOWN": "#64748B"
    }

    fig_tyres = px.pie(
        df_tyres,
        names="compound",
        values="total_stints",
        color="compound",
        color_discrete_map=tyre_colors,
        hole=0.55
    )

    fig_tyres.update_traces(
        textinfo="percent+label"
    )

    fig_tyres.update_layout(height=400)

    # ==============================
    # 5. WEATHER AND PIT STOPS
    # ==============================

    weather_query = """
        WITH race_pit_counts AS (

            SELECT
                w.session_key,
                w.had_rain,
                COUNT(p.pit_id) AS total_pit_stops

            FROM race_weather w

            LEFT JOIN pit_stops p
                ON w.session_key = p.session_key

            GROUP BY w.session_key, w.had_rain
        )

        SELECT
            CASE
                WHEN had_rain = 1 THEN 'Wet'
                ELSE 'Dry'
            END AS weather_condition,

            COUNT(*) AS total_races,

            ROUND(AVG(total_pit_stops), 2)
                AS avg_pit_stops

        FROM race_pit_counts
        GROUP BY had_rain
    """

    df_weather = run_query(weather_query)

    fig_weather = px.bar(
        df_weather,
        x="weather_condition",
        y="avg_pit_stops",
        color="weather_condition",
        color_discrete_map={
            "Wet": "#3B82F6",
            "Dry": "#F59E0B"
        },
        text="avg_pit_stops",
        hover_data=["total_races"],
        labels={
            "weather_condition": "Weather",
            "avg_pit_stops": "Average Pit Stops per Race",
            "total_races": "Number of Races"
        }
    )

    fig_weather.update_layout(
        height=400,
        showlegend=False
    )

    left, right = st.columns(2)

    with left:
        st.subheader("Tyre Compound Usage")
        st.plotly_chart(fig_tyres, use_container_width=True)
        st.caption("Usage is measured by number of stints.")

    with right:
        st.subheader("Wet vs Dry Race Strategy")
        st.plotly_chart(fig_weather, use_container_width=True)
        st.caption("Wet means rainfall was recorded.")

    st.divider()

    # ==============================
    # 6. RACE WINNERS TABLE
    # ==============================

    winners_query = """
        SELECT
            DATE(s.date_start) AS race_date,
            m.meeting_name AS grand_prix,
            d.full_name AS winner,
            r.team_name AS team
        FROM race_results r
        JOIN drivers d
            ON r.driver_number = d.driver_number
        JOIN sessions s
            ON r.session_key = s.session_key
        JOIN meetings m
            ON s.meeting_key = m.meeting_key
        WHERE r.position = 1
            AND r.dnf = 0
            AND r.dns = 0
            AND r.dsq = 0
        ORDER BY s.date_start
    """

    df_winners = run_query(winners_query)

    st.subheader("2025 Grand Prix Winners")

    team_options = ["All Teams"] + sorted(
        df_winners["team"].dropna().unique().tolist()
    )

    selected_team = st.selectbox(
        "Filter winners by team",
        team_options
    )

    if selected_team != "All Teams":

        df_winners = df_winners[
            df_winners["team"] == selected_team
        ]

    st.dataframe(
        df_winners,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        label="Download Race Winners CSV",
        data=df_winners.to_csv(index=False),
        file_name="f1_2025_race_winners.csv",
        mime="text/csv"
    )