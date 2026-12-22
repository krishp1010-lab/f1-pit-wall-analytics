import pandas as pd
import streamlit as st
import plotly.express as px

from db import run_query


def show_race_explorer():

    st.header("Race Explorer")

    # ==============================
    # 1. RACE SELECTION
    # ==============================

    races_query = """
        SELECT
            s.session_key,
            m.meeting_name,
            m.country_name,
            m.circuit_short_name,
            DATE(s.date_start) AS race_date

        FROM sessions s

        JOIN meetings m
            ON s.meeting_key = m.meeting_key

        WHERE s.session_name = 'Race'
            AND s.is_cancelled = 0
            AND m.year = 2025

        ORDER BY s.date_start
    """

    df_races = run_query(races_query)

    if df_races.empty:
        st.warning("No races available.")
        return

    race_options = dict(zip(
        df_races["session_key"].astype(int),
        df_races["meeting_name"]
    ))

    selected_race = st.selectbox(
        "Select a Grand Prix",
        options=list(race_options.keys()),
        format_func=lambda key: race_options[key]
    )

    params = {"session_key": int(selected_race)}

    race_info = df_races[
        df_races["session_key"] == selected_race
    ].iloc[0]

    st.subheader(race_info["meeting_name"])

    st.caption(
        f"{race_info['country_name']} | "
        f"{race_info['circuit_short_name']} | "
        f"{race_info['race_date']}"
    )

    # ==============================
    # 2. RACE RESULTS
    # ==============================

    results_query = """
        SELECT
            r.position,
            d.full_name AS driver,
            r.team_name AS team,
            r.number_of_laps AS laps_completed,
            r.gap_to_leader,

            CASE
                WHEN r.dsq = 1 THEN 'DSQ'
                WHEN r.dns = 1 THEN 'DNS'
                WHEN r.dnf = 1 THEN 'DNF'
                ELSE 'Finished'
            END AS status

        FROM race_results r

        JOIN drivers d
            ON r.driver_number = d.driver_number

        WHERE r.session_key = :session_key

        ORDER BY
            r.position IS NULL,
            r.position,
            d.full_name
    """

    df_results = run_query(results_query, params)

    # ==============================
    # 3. WEATHER DATA
    # ==============================

    weather_query = """
        SELECT
            avg_air_temp,
            avg_track_temp,
            max_track_temp,
            avg_humidity,
            had_rain

        FROM race_weather

        WHERE session_key = :session_key
    """

    df_weather = run_query(weather_query, params)

    # ==============================
    # 4. PIT STOP DATA
    # ==============================

    pit_query = """
        SELECT
            d.full_name AS driver,
            r.team_name AS team,
            p.lap_number,
            p.pit_duration,
            p.stop_duration

        FROM pit_stops p

        JOIN drivers d
            ON p.driver_number = d.driver_number

        JOIN race_results r
            ON p.session_key = r.session_key
            AND p.driver_number = r.driver_number

        WHERE p.session_key = :session_key

        ORDER BY p.lap_number, p.pit_id
    """

    df_pits = run_query(pit_query, params)

    df_pits["stop_duration"] = pd.to_numeric(
        df_pits["stop_duration"],
        errors="coerce"
    )

    valid_pits = df_pits[
        df_pits["stop_duration"] > 0
    ].copy()

    # ==============================
    # 5. RACE KPI CARDS
    # ==============================

    winners = df_results[
        (df_results["position"] == 1)
        & (df_results["status"] == "Finished")
    ]

    winner = (
        winners.iloc[0]["driver"]
        if not winners.empty
        else "N/A"
    )

    fastest_stop = valid_pits["stop_duration"].min()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Race Winner", winner)

    c2.metric(
        "Driver Records",
        len(df_results)
    )

    c3.metric(
        "Pit Stop Records",
        len(df_pits)
    )

    c4.metric(
        "Fastest Stationary Stop",
        f"{fastest_stop:.2f} s"
        if pd.notna(fastest_stop)
        else "N/A"
    )

    st.divider()

    # ==============================
    # 6. WEATHER METRICS
    # ==============================

    st.subheader("Race Weather Conditions")

    if not df_weather.empty:

        weather = df_weather.iloc[0]

        w1, w2, w3, w4 = st.columns(4)

        w1.metric(
            "Avg. Air Temperature",
            f"{weather['avg_air_temp']:.1f} °C"
        )

        w2.metric(
            "Avg. Track Temperature",
            f"{weather['avg_track_temp']:.1f} °C"
        )

        w3.metric(
            "Avg. Humidity",
            f"{weather['avg_humidity']:.1f}%"
        )

        w4.metric(
            "Rainfall Recorded",
            "Yes" if weather["had_rain"] == 1 else "No"
        )

    else:
        st.info("Weather data unavailable.")

    st.divider()

    # ==============================
    # 7. DASHBOARD TABS
    # ==============================

    tab1, tab2, tab3 = st.tabs([
        "Race Results",
        "Tyre Strategy",
        "Pit Stop Analysis"
    ])

    # ==============================
    # TAB 1: RACE RESULTS
    # ==============================

    with tab1:

        st.subheader("Race Classification")

        st.dataframe(
            df_results,
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            label="Download Race Results CSV",
            data=df_results.to_csv(index=False),
            file_name=f"race_{selected_race}_results.csv",
            mime="text/csv"
        )

    # ==============================
    # TAB 2: TYRE STRATEGY
    # ==============================

    with tab2:

        st.subheader("Driver Tyre Strategy")

        stint_query = """
            SELECT
                d.full_name AS driver,
                r.team_name AS team,
                st.stint_number,
                st.compound,
                st.lap_start,
                st.lap_end,
                st.tyre_age_at_start

            FROM stints st

            JOIN drivers d
                ON st.driver_number = d.driver_number

            JOIN race_results r
                ON st.session_key = r.session_key
                AND st.driver_number = r.driver_number

            WHERE st.session_key = :session_key
                AND st.lap_start >= 1
                AND st.lap_end >= st.lap_start

            ORDER BY
                r.position IS NULL,
                r.position,
                st.stint_number
        """

        df_stints = run_query(stint_query, params)

        if df_stints.empty:

            st.info("No valid tyre stint data available.")

        else:

            df_stints["compound"] = (
                df_stints["compound"].fillna("UNKNOWN")
            )

            df_stints["stint_length"] = (
                df_stints["lap_end"]
                - df_stints["lap_start"] + 1
            )

            df_stints["lap_offset"] = (
                df_stints["lap_start"] - 1
            )

            driver_options = (
                df_stints["driver"].unique().tolist()
            )

            selected_drivers = st.multiselect(
                "Filter drivers (empty = all drivers)",
                options=driver_options,
                key=f"drivers_{selected_race}"
            )

            if selected_drivers:

                df_stints = df_stints[
                    df_stints["driver"].isin(
                        selected_drivers
                    )
                ]

            tyre_colors = {
                "SOFT": "#E10600",
                "MEDIUM": "#F5C518",
                "HARD": "#D1D5DB",
                "INTERMEDIATE": "#22C55E",
                "WET": "#3B82F6",
                "UNKNOWN": "#64748B"
            }

            fig_strategy = px.bar(
                df_stints,
                x="stint_length",
                y="driver",
                base="lap_offset",
                orientation="h",
                color="compound",
                color_discrete_map=tyre_colors,
                barmode="overlay",
                hover_data={
                    "team": True,
                    "lap_start": True,
                    "lap_end": True,
                    "stint_number": True,
                    "lap_offset": False
                }
            )

            fig_strategy.update_layout(
                height=max(
                    400,
                    df_stints["driver"].nunique() * 30 + 120
                ),
                xaxis_title="Completed Laps",
                yaxis_title="Driver",
                legend_title="Tyre Compound"
            )

            fig_strategy.update_yaxes(
                categoryorder="array",
                categoryarray=driver_options,
                autorange="reversed"
            )

            st.plotly_chart(
                fig_strategy,
                use_container_width=True
            )

            st.caption(
                "Each coloured segment represents one "
                "recorded tyre stint with valid lap boundaries."
            )

            st.dataframe(
                df_stints.drop(columns="lap_offset"),
                hide_index=True,
                use_container_width=True
            )

    # ==============================
    # TAB 3: PIT STOP ANALYSIS
    # ==============================

    with tab3:

        st.subheader("Pit Stop Performance")

        if not valid_pits.empty:

            fig_pits = px.scatter(
                valid_pits,
                x="lap_number",
                y="stop_duration",
                color="team",
                hover_name="driver",
                hover_data=["pit_duration"],
                labels={
                    "lap_number": "Race Lap",
                    "stop_duration": "Stationary Stop (seconds)",
                    "team": "Team"
                }
            )

            fig_pits.update_traces(
                marker=dict(size=10)
            )

            fig_pits.update_layout(height=450)

            st.plotly_chart(
                fig_pits,
                use_container_width=True
            )

            st.subheader("10 Fastest Stationary Stops")

            fastest_pits = valid_pits.sort_values(
                "stop_duration"
            ).head(10)

            st.dataframe(
                fastest_pits,
                hide_index=True,
                use_container_width=True
            )

        else:

            st.info("No valid stationary stop timings.")

        st.subheader("All Pit Stop Records")

        st.dataframe(
            df_pits,
            hide_index=True,
            use_container_width=True
        )

        st.caption(
            "Pit duration means total pit lane time. "
            "Stop duration means stationary time."
        )