import pandas as pd
import streamlit as st
import plotly.express as px

from db import run_query


def show_driver_profile():

    st.header("Driver Profile")

    # ==============================
    # 1. DRIVER SELECTION
    # ==============================

    drivers_query = """
        SELECT
            driver_number,
            full_name,
            name_acronym
        FROM drivers
        ORDER BY full_name
    """

    df_drivers = run_query(drivers_query)

    if df_drivers.empty:
        st.warning("No driver information available.")
        return

    driver_options = dict(zip(
        df_drivers["driver_number"].astype(int),
        df_drivers["full_name"]
    ))

    selected_driver = st.selectbox(
        "Select a Driver",
        options=list(driver_options.keys()),
        format_func=lambda number: driver_options[number]
    )

    params = {
        "driver_number": int(selected_driver)
    }

    st.subheader(driver_options[selected_driver])

    st.caption(f"Driver Number: {selected_driver}")

    # ==============================
    # 2. DRIVER RACE HISTORY
    # ==============================

    history_query = """
        SELECT
            m.meeting_name AS grand_prix,
            DATE(s.date_start) AS race_date,
            r.team_name AS team,
            r.position,
            r.number_of_laps AS laps_completed,
            r.gap_to_leader,
            r.dnf,
            r.dns,
            r.dsq,

            CASE
                WHEN r.dsq = 1 THEN 'DSQ'
                WHEN r.dns = 1 THEN 'DNS'
                WHEN r.dnf = 1 THEN 'DNF'
                WHEN r.position IS NULL
                    THEN 'Unclassified'
                ELSE 'Finished'
            END AS status

        FROM race_results r

        JOIN sessions s
            ON r.session_key = s.session_key

        JOIN meetings m
            ON s.meeting_key = m.meeting_key

        WHERE r.driver_number = :driver_number
            AND m.year = 2025
            AND s.session_name = 'Race'

        ORDER BY s.date_start
    """

    df_history = run_query(history_query, params)

    if df_history.empty:
        st.info("No race history available.")
        return

    # Display teams represented during the season

    teams = df_history["team"].dropna().unique()

    st.write(
        "Teams represented:",
        ", ".join(teams)
    )

    # ==============================
    # 3. DRIVER PERFORMANCE KPIs
    # ==============================

    finished_races = df_history[
        (df_history["status"] == "Finished")
        & (df_history["position"].notna())
        & (df_history["position"] >= 1)
    ]

    race_starts = (df_history["dns"] == 0).sum()

    total_wins = (
        finished_races["position"] == 1
    ).sum()

    total_podiums = (
        finished_races["position"].between(1, 3)
    ).sum()

    total_dnfs = (
        df_history["dnf"] == 1
    ).sum()

    avg_position = finished_races["position"].mean()

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Race Starts", int(race_starts))

    c2.metric("Wins", int(total_wins))

    c3.metric("Podiums", int(total_podiums))

    c4.metric("DNFs", int(total_dnfs))

    c5.metric(
        "Avg. Finish",
        f"{avg_position:.2f}"
        if pd.notna(avg_position)
        else "N/A"
    )

    st.caption(
        "Average finish is calculated using valid completed races."
    )

    st.divider()

    # ==============================
    # 4. FINISHING POSITION TREND
    # ==============================

    st.subheader("Race-by-Race Performance")

    df_trend = df_history.copy()

    df_trend["finish_position"] = pd.to_numeric(
        df_trend["position"],
        errors="coerce"
    ).where(
        df_trend["status"] == "Finished"
    )

    fig_performance = px.line(
        df_trend,
        x="grand_prix",
        y="finish_position",
        markers=True,
        hover_data=["team", "race_date"],
        labels={
            "grand_prix": "Grand Prix",
            "finish_position": "Finishing Position"
        }
    )

    fig_performance.update_traces(
        line=dict(color="#E10600", width=3),
        marker=dict(size=9),
        connectgaps=False
    )

    fig_performance.update_yaxes(
        autorange="reversed",
        dtick=1
    )

    fig_performance.update_xaxes(
        tickangle=-45
    )

    fig_performance.update_layout(height=450)

    st.plotly_chart(
        fig_performance,
        use_container_width=True
    )

    st.caption(
        "Lower finishing positions are better. "
        "Gaps represent races without a valid completed finish."
    )

    st.divider()

    # ==============================
    # 5. TYRE COMPOUND USAGE
    # ==============================

    tyre_query = """
        SELECT
            COALESCE(st.compound, 'UNKNOWN') AS compound,
            COUNT(*) AS total_stints

        FROM stints st

        JOIN sessions s
            ON st.session_key = s.session_key

        JOIN meetings m
            ON s.meeting_key = m.meeting_key

        WHERE st.driver_number = :driver_number
            AND m.year = 2025
            AND s.session_name = 'Race'

        GROUP BY COALESCE(st.compound, 'UNKNOWN')

        ORDER BY total_stints DESC
    """

    df_tyres = run_query(tyre_query, params)

    tyre_colors = {
        "SOFT": "#E10600",
        "MEDIUM": "#F5C518",
        "HARD": "#D1D5DB",
        "INTERMEDIATE": "#22C55E",
        "WET": "#3B82F6",
        "UNKNOWN": "#64748B"
    }

    left, right = st.columns(2)

    with left:

        st.subheader("Tyre Compound Usage")

        if not df_tyres.empty:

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

            fig_tyres.update_layout(height=350)

            st.plotly_chart(
                fig_tyres,
                use_container_width=True
            )

            st.caption(
                "Distribution based on recorded tyre stints."
            )

        else:

            st.info("No tyre usage information available.")

    # ==============================
    # 6. DRIVER PIT STOP DATA
    # ==============================

    pit_query = """
        SELECT
            m.meeting_name AS grand_prix,
            DATE(s.date_start) AS race_date,
            r.team_name AS team,
            p.lap_number,
            p.pit_duration,
            p.stop_duration

        FROM pit_stops p

        JOIN race_results r
            ON p.session_key = r.session_key
            AND p.driver_number = r.driver_number

        JOIN sessions s
            ON p.session_key = s.session_key

        JOIN meetings m
            ON s.meeting_key = m.meeting_key

        WHERE p.driver_number = :driver_number
            AND m.year = 2025
            AND s.session_name = 'Race'

        ORDER BY s.date_start, p.lap_number
    """

    df_pits = run_query(pit_query, params)

    df_pits["stop_duration"] = pd.to_numeric(
        df_pits["stop_duration"],
        errors="coerce"
    )

    valid_pits = df_pits[
        df_pits["stop_duration"] > 0
    ].copy()

    with right:

        st.subheader("Pit Stop Summary")

        st.metric(
            "Total Pit Stop Records",
            len(df_pits)
        )

        st.metric(
            "Measured Stationary Stops",
            len(valid_pits)
        )

        avg_stop = valid_pits["stop_duration"].mean()

        fastest_stop = valid_pits["stop_duration"].min()

        st.metric(
            "Average Stop Duration",
            f"{avg_stop:.2f} s"
            if pd.notna(avg_stop)
            else "N/A"
        )

        st.metric(
            "Fastest Stop Duration",
            f"{fastest_stop:.2f} s"
            if pd.notna(fastest_stop)
            else "N/A"
        )

    st.divider()

    # ==============================
    # 7. PIT STOP PERFORMANCE CHART
    # ==============================

    st.subheader("Pit Stop Performance Across Races")

    if not valid_pits.empty:

        fig_pits = px.scatter(
            valid_pits,
            x="grand_prix",
            y="stop_duration",
            color="team",
            hover_data=["lap_number", "pit_duration"],
            labels={
                "grand_prix": "Grand Prix",
                "stop_duration": "Stationary Stop (seconds)",
                "team": "Team"
            }
        )

        fig_pits.update_traces(
            marker=dict(size=10)
        )

        fig_pits.update_xaxes(
            tickangle=-45
        )

        fig_pits.update_layout(height=400)

        st.plotly_chart(
            fig_pits,
            use_container_width=True
        )

    else:

        st.info("No valid stationary stop timings.")

    # ==============================
    # 8. DRIVER RACE HISTORY
    # ==============================

    st.subheader("Complete Race History")

    display_history = df_history.drop(
        columns=["dnf", "dns", "dsq"]
    )

    st.dataframe(
        display_history,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        label="Download Driver Performance CSV",
        data=display_history.to_csv(index=False),
        file_name=f"driver_{selected_driver}_2025.csv",
        mime="text/csv"
    )