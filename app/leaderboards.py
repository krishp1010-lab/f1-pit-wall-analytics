import pandas as pd
import streamlit as st
import plotly.express as px

from db import run_query


def show_leaderboards():

    st.header("Pit Wall Leaderboards")

    st.caption(
        "Explore the standout performances and "
        "race strategies of the 2025 season."
    )

    # ==============================
    # 1. LEADERBOARD SELECTION
    # ==============================

    left, right = st.columns([3, 1])

    with left:

        selection = st.selectbox(
            "Select a Leaderboard",
            [
                "Fastest Pit Stops",
                "Fastest Pit Crews",
                "Longest Tyre Stints",
                "Driver Average Finishing Position",
                "Hottest Races",
                "Most Pit Stops per Race"
            ]
        )

    with right:

        top_n = st.slider(
            "Number of Results",
            min_value=5,
            max_value=20,
            value=10,
            step=5
        )

    # ==============================
    # 2. FASTEST PIT STOPS
    # ==============================

    if selection == "Fastest Pit Stops":

        query = """
            SELECT
                d.full_name AS driver,
                r.team_name AS team,
                m.meeting_name AS grand_prix,
                p.lap_number,
                p.stop_duration

            FROM pit_stops p

            JOIN drivers d
                ON p.driver_number = d.driver_number

            JOIN race_results r
                ON p.session_key = r.session_key
                AND p.driver_number = r.driver_number

            JOIN sessions s
                ON p.session_key = s.session_key

            JOIN meetings m
                ON s.meeting_key = m.meeting_key

            WHERE p.stop_duration > 0

            ORDER BY p.stop_duration ASC, p.pit_id
        """

        metric = "stop_duration"
        name_column = "driver"
        metric_label = "Stationary Stop Duration (s)"
        decimals = 2

        description = (
            "Lower is better. Only positive stationary "
            "stop timings are included."
        )

    # ==============================
    # 3. FASTEST PIT CREWS
    # ==============================

    elif selection == "Fastest Pit Crews":

        query = """
            SELECT
                r.team_name AS team,
                COUNT(*) AS measured_stops,

                ROUND(
                    AVG(p.stop_duration), 3
                ) AS avg_stop_duration,

                MIN(p.stop_duration) AS fastest_stop

            FROM pit_stops p

            JOIN race_results r
                ON p.session_key = r.session_key
                AND p.driver_number = r.driver_number

            WHERE p.stop_duration > 0

            GROUP BY r.team_name

            ORDER BY
                AVG(p.stop_duration) ASC,
                r.team_name
        """

        metric = "avg_stop_duration"
        name_column = "team"
        metric_label = "Average Stationary Stop (s)"
        decimals = 3

        description = (
            "Lower is better. Measured stop counts "
            "indicate the available sample size."
        )

    # ==============================
    # 4. LONGEST TYRE STINTS
    # ==============================

    elif selection == "Longest Tyre Stints":

        query = """
            SELECT
                d.full_name AS driver,
                r.team_name AS team,
                m.meeting_name AS grand_prix,
                st.compound,
                st.stint_number,
                st.lap_start,
                st.lap_end,

                (st.lap_end - st.lap_start + 1)
                    AS stint_length

            FROM stints st

            JOIN drivers d
                ON st.driver_number = d.driver_number

            JOIN race_results r
                ON st.session_key = r.session_key
                AND st.driver_number = r.driver_number

            JOIN sessions s
                ON st.session_key = s.session_key

            JOIN meetings m
                ON s.meeting_key = m.meeting_key

            WHERE st.lap_start >= 1
                AND st.lap_end >= st.lap_start

            ORDER BY stint_length DESC, st.stint_id
        """

        metric = "stint_length"
        name_column = "driver"
        metric_label = "Stint Length (laps)"
        decimals = 0

        description = (
            "Stint length is lap end minus lap start plus one."
        )

    # ==============================
    # 5. DRIVER PERFORMANCE
    # ==============================

    elif selection == "Driver Average Finishing Position":

        query = """
            SELECT
                d.full_name AS driver,
                COUNT(*) AS races_finished,

                ROUND(
                    AVG(r.position), 2
                ) AS avg_finish

            FROM race_results r

            JOIN drivers d
                ON r.driver_number = d.driver_number

            WHERE r.position >= 1
                AND r.dnf = 0
                AND r.dns = 0
                AND r.dsq = 0

            GROUP BY d.driver_number, d.full_name

            HAVING COUNT(*) >= 10

            ORDER BY
                AVG(r.position) ASC,
                d.full_name
        """

        metric = "avg_finish"
        name_column = "driver"
        metric_label = "Average Finishing Position"
        decimals = 2

        description = (
            "Lower is better. Includes drivers with "
            "at least 10 valid completed races."
        )

    # ==============================
    # 6. HOTTEST RACES
    # ==============================

    elif selection == "Hottest Races":

        query = """
            SELECT
                m.meeting_name AS grand_prix,
                w.avg_air_temp,
                w.avg_track_temp,
                w.max_track_temp,
                w.avg_humidity

            FROM race_weather w

            JOIN sessions s
                ON w.session_key = s.session_key

            JOIN meetings m
                ON s.meeting_key = m.meeting_key

            ORDER BY
                w.avg_track_temp DESC,
                w.session_key
        """

        metric = "avg_track_temp"
        name_column = "grand_prix"
        metric_label = "Average Track Temperature (°C)"
        decimals = 1

        description = (
            "Races are ranked using average track temperature."
        )

    # ==============================
    # 7. MOST PIT STOPS PER RACE
    # ==============================

    else:

        query = """
            SELECT
                m.meeting_name AS grand_prix,
                m.country_name,
                COUNT(p.pit_id) AS total_pit_stops

            FROM sessions s

            JOIN meetings m
                ON s.meeting_key = m.meeting_key

            LEFT JOIN pit_stops p
                ON s.session_key = p.session_key

            WHERE s.session_name = 'Race'
                AND s.is_cancelled = 0
                AND m.year = 2025

            GROUP BY
                s.session_key,
                m.meeting_name,
                m.country_name

            ORDER BY total_pit_stops DESC, s.session_key
        """

        metric = "total_pit_stops"
        name_column = "grand_prix"
        metric_label = "Recorded Pit Stops"
        decimals = 0

        description = (
            "Total recorded pit lane visits per Grand Prix."
        )

    # ==============================
    # 8. DISPLAY SELECTED RANKING
    # ==============================

    df_ranking = run_query(query)

    df_ranking[metric] = pd.to_numeric(
        df_ranking[metric],
        errors="coerce"
    )

    df_ranking = df_ranking.dropna(
        subset=[metric]
    ).head(top_n).reset_index(drop=True)

    if df_ranking.empty:

        st.info("No valid leaderboard data available.")

    else:

        df_ranking.insert(
            0,
            "rank",
            range(1, len(df_ranking) + 1)
        )

        st.subheader(selection)

        best = df_ranking.iloc[0]

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Leading Entry",
            best[name_column]
        )

        c2.metric(
            metric_label,
            f"{best[metric]:.{decimals}f}"
        )

        c3.metric(
            "Results Displayed",
            len(df_ranking)
        )

        chart_data = df_ranking.copy()

        chart_data["entry"] = (
            chart_data["rank"].astype(str)
            + ". "
            + chart_data[name_column].astype(str)
        )

        fig = px.bar(
            chart_data,
            x=metric,
            y="entry",
            orientation="h",
            text=metric,
            color_discrete_sequence=["#E10600"],
            labels={
                metric: metric_label,
                "entry": "Ranked Entry"
            }
        )

        fig.update_traces(
            texttemplate="%{x:." + str(decimals) + "f}",
            textposition="auto"
        )

        fig.update_yaxes(
            categoryorder="array",
            categoryarray=chart_data["entry"].tolist(),
            autorange="reversed"
        )

        fig.update_layout(
            height=max(
                350,
                len(chart_data) * 32 + 100
            )
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.caption(description)

        st.dataframe(
            df_ranking,
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            label="Download Leaderboard CSV",
            data=df_ranking.to_csv(index=False),
            file_name=(
                selection.lower().replace(" ", "_")
                + ".csv"
            ),
            mime="text/csv"
        )

    st.divider()

    # ==============================
    # 9. PIT STOP STRATEGY ANALYSIS
    # ==============================

    st.subheader("Pit Stop Strategy Comparison")

    strategy_query = """
        WITH driver_stops AS (

            SELECT
                session_key,
                driver_number,
                COUNT(*) AS total_stops

            FROM pit_stops

            GROUP BY session_key, driver_number
        ),

        strategy_results AS (

            SELECT
                r.position,

                CASE
                    WHEN ds.total_stops = 1
                        THEN '1-stop'
                    WHEN ds.total_stops = 2
                        THEN '2-stop'
                    ELSE '3+ stops'
                END AS strategy

            FROM race_results r

            JOIN driver_stops ds
                ON r.session_key = ds.session_key
                AND r.driver_number = ds.driver_number

            WHERE r.dnf = 0
                AND r.dns = 0
                AND r.dsq = 0
                AND r.position >= 1
        )

        SELECT
            strategy,
            COUNT(*) AS driver_race_count,

            ROUND(
                AVG(position), 2
            ) AS avg_finishing_position,

            SUM(
                CASE WHEN position = 1
                THEN 1 ELSE 0 END
            ) AS total_wins,

            SUM(
                CASE WHEN position BETWEEN 1 AND 3
                THEN 1 ELSE 0 END
            ) AS total_podiums

        FROM strategy_results

        GROUP BY strategy

        ORDER BY AVG(position) ASC
    """

    df_strategy = run_query(strategy_query)

    if not df_strategy.empty:

        strategy_columns = [
            "driver_race_count",
            "avg_finishing_position",
            "total_wins",
            "total_podiums"
        ]

        for col in strategy_columns:

            df_strategy[col] = pd.to_numeric(
                df_strategy[col],
                errors="coerce"
            )

        left, right = st.columns(2)

        with left:

            st.markdown("**Average Finishing Position**")

            fig_strategy = px.bar(
                df_strategy,
                x="strategy",
                y="avg_finishing_position",
                color="strategy",
                text="avg_finishing_position",
                color_discrete_map={
                    "1-stop": "#22C55E",
                    "2-stop": "#F59E0B",
                    "3+ stops": "#E10600"
                },
                category_orders={
                    "strategy": [
                        "1-stop",
                        "2-stop",
                        "3+ stops"
                    ]
                },
                hover_data=["driver_race_count"],
                labels={
                    "strategy": "Strategy",
                    "avg_finishing_position":
                        "Average Finishing Position"
                }
            )

            fig_strategy.update_layout(
                height=350,
                showlegend=False
            )

            st.plotly_chart(
                fig_strategy,
                use_container_width=True
            )

        with right:

            st.markdown("**Wins and Podiums**")

            fig_outcomes = px.bar(
                df_strategy,
                x="strategy",
                y=["total_wins", "total_podiums"],
                barmode="group",
                labels={
                    "strategy": "Strategy",
                    "value": "Total Results",
                    "variable": "Metric"
                },
                color_discrete_sequence=[
                    "#E10600",
                    "#F5C518"
                ],
                category_orders={
                    "strategy": [
                        "1-stop",
                        "2-stop",
                        "3+ stops"
                    ]
                }
            )

            fig_outcomes.update_layout(height=350)

            st.plotly_chart(
                fig_outcomes,
                use_container_width=True
            )

        st.dataframe(
            df_strategy,
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            label="Download Strategy Analysis CSV",
            data=df_strategy.to_csv(index=False),
            file_name="f1_strategy_analysis_2025.csv",
            mime="text/csv"
        )

        st.info(
            "Strategy groups are based on recorded pit lane "
            "visits among valid completed races. "
            "Better average results show an association, "
            "not proof that the strategy caused the outcome."
        )

    else:

        st.info("No strategy comparison data available.")