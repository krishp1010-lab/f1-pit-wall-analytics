USE f1_pit_wall_analytics;

# Display the entire race calendar in chronological order, including the host country and circuit.
-- Q1: 2025 Grand Prix Calendar
SELECT
    meeting_name,
    country_name,
    circuit_short_name,
    DATE(date_start) AS weekend_start_date
FROM meetings
WHERE year = 2025
ORDER BY date_start;

# Objective: Understand how many races were hosted on each type of circuit.

-- Q2: Race Weekends by Circuit Type

SELECT
    COALESCE(circuit_type, 'Unknown') AS circuit_type,
    COUNT(*) AS total_races
FROM meetings
WHERE year = 2025
GROUP BY circuit_type
ORDER BY total_races DESC;

# Objective: Identify Grand Prix weekends that included a Sprint race.
-- Q3: Sprint Weekends

SELECT DISTINCT
    m.meeting_name,
    m.country_name,
    m.circuit_short_name,
    s.date_start AS sprint_date
FROM meetings m
JOIN sessions s
    ON m.meeting_key = s.meeting_key
WHERE m.year = 2025
    AND s.session_name = 'Sprint'
ORDER BY sprint_date;

# Objective: Explore all the activities conducted during a specific Grand Prix weekend.
-- Q4: Sessions of Monaco Grand Prix

SELECT
    m.meeting_name,
    s.session_name,
    s.session_type,
    s.date_start,
    s.date_end
FROM sessions s
JOIN meetings m
    ON s.meeting_key = m.meeting_key
WHERE m.meeting_name LIKE '%Monaco%'
    AND m.year = 2025
ORDER BY s.date_start;

# Objective: Find countries that hosted multiple Formula 1 race weekends in 2025.
-- Q5: Countries Hosting Multiple Races

SELECT
    country_name,
    COUNT(*) AS total_races
FROM meetings
WHERE year = 2025
GROUP BY country_name
HAVING COUNT(*) > 1
ORDER BY total_races DESC;

# Objective: Identify the race with the longest recorded session duration.
-- Q6: Longest Race Session

SELECT
    m.meeting_name,
    m.country_name,
    s.date_start,
    s.date_end,
    TIMESTAMPDIFF(
        MINUTE,
        s.date_start,
        s.date_end
    ) AS duration_minutes
FROM sessions s
JOIN meetings m
    ON s.meeting_key = m.meeting_key
WHERE m.year = 2025
    AND s.session_name = 'Race'
    AND s.is_cancelled = FALSE
ORDER BY TIMESTAMPDIFF(
    SECOND, s.date_start, s.date_end
) DESC
LIMIT 1;

# Objective: Determine how many days passed between each Grand Prix and the previous race.
-- Q7: Days Between Consecutive Races

WITH race_calendar AS (
    SELECT
        m.meeting_name,
        DATE(s.date_start) AS race_date,

        LAG(DATE(s.date_start)) OVER (
            ORDER BY s.date_start, s.session_key
        ) AS previous_race_date

    FROM sessions s
    JOIN meetings m
        ON s.meeting_key = m.meeting_key
    WHERE m.year = 2025
        AND s.session_name = 'Race'
        AND s.is_cancelled = FALSE
)

SELECT
    meeting_name,
    race_date,
    previous_race_date,

    DATEDIFF(
        race_date,
        previous_race_date
    ) AS days_since_previous_race

FROM race_calendar
ORDER BY race_date;

# Objective: Identify the winning driver and team for each Grand Prix.
-- Q8: Winners of All 2025 Races

SELECT
    m.meeting_name,
    d.full_name AS driver_name,
    r.team_name,
    r.position
FROM race_results r
JOIN drivers d
    ON r.driver_number = d.driver_number
JOIN sessions s
    ON r.session_key = s.session_key
JOIN meetings m
    ON s.meeting_key = m.meeting_key
WHERE r.position = 1
    AND r.dsq = FALSE
    AND r.dns = FALSE
    AND r.dnf = FALSE
ORDER BY s.date_start;

# Objective: Rank drivers based on their total Grand Prix victories.
-- Q9: Driver Wins Leaderboard

SELECT
    d.full_name AS driver_name,
    COUNT(*) AS total_wins
FROM race_results r
JOIN drivers d
    ON r.driver_number = d.driver_number
WHERE r.position = 1
    AND r.dsq = FALSE
    AND r.dns = FALSE
    AND r.dnf = FALSE
GROUP BY d.driver_number, d.full_name
ORDER BY total_wins DESC, driver_name;

#Count podium finishes per team 
-- Q10: Team Podium Leaderboard

SELECT
    team_name,
    COUNT(*) AS total_podiums
FROM race_results
WHERE position BETWEEN 1 AND 3
    AND dsq = FALSE
    AND dns = FALSE
GROUP BY team_name
ORDER BY total_podiums DESC, team_name;

-- Q11A: All Driver DNFs
SELECT
    m.meeting_name,
    d.full_name AS driver_name,
    r.team_name,
    r.number_of_laps
FROM race_results r
JOIN drivers d
    ON r.driver_number = d.driver_number
JOIN sessions s
    ON r.session_key = s.session_key
JOIN meetings m
    ON s.meeting_key = m.meeting_key
WHERE r.dnf = TRUE
ORDER BY s.date_start, r.team_name;

-- Q11B: Team Reliability Analysis

SELECT
    team_name,
    SUM(CASE WHEN dnf = TRUE THEN 1 ELSE 0 END)
        AS total_dnfs
FROM race_results
GROUP BY team_name
ORDER BY total_dnfs DESC, team_name;

-- Bonus: Team DNF Percentage

SELECT
    team_name,
    COUNT(*) AS race_starts,
    SUM(CASE WHEN dnf = TRUE THEN 1 ELSE 0 END)
        AS total_dnfs,
    ROUND(
        100.0 * SUM(CASE WHEN dnf = TRUE THEN 1 ELSE 0 END)
        / COUNT(*), 2
    ) AS dnf_rate_pct
FROM race_results
WHERE dns = FALSE
GROUP BY team_name
ORDER BY dnf_rate_pct DESC, team_name;

# Objective: Find drivers who represented more than one team during the 2025 season.
-- Q12: Drivers Who Changed Teams

SELECT
    d.full_name AS driver_name,
    COUNT(DISTINCT r.team_name) AS total_teams,
    GROUP_CONCAT(
        DISTINCT r.team_name
        ORDER BY r.team_name
        SEPARATOR ', '
    ) AS teams_represented
FROM race_results r
JOIN drivers d
    ON r.driver_number = d.driver_number
GROUP BY d.driver_number, d.full_name
HAVING COUNT(DISTINCT r.team_name) > 1
ORDER BY total_teams DESC, driver_name;

# Objective: Identify the best average finishing performance among drivers who completed at least 10 races.
-- Q13: Average Driver Finishing Position

SELECT
    d.full_name AS driver_name,
    COUNT(*) AS races_finished,
    ROUND(AVG(r.position), 2)
        AS avg_finishing_position
FROM race_results r
JOIN drivers d
    ON r.driver_number = d.driver_number
WHERE r.position IS NOT NULL
    AND r.dnf = FALSE
    AND r.dns = FALSE
    AND r.dsq = FALSE
GROUP BY d.driver_number, d.full_name
HAVING COUNT(*) >= 10
ORDER BY avg_finishing_position ASC, driver_name;

# Analyse an individual driver's race results
# Our PDF specifies Nico Hülkenberg, driver number 27, as the example.

-- Q14: Individual Driver Performance

SELECT
    m.meeting_name,
    DATE(s.date_start) AS race_date,
    d.full_name AS driver_name,
    r.team_name,
    r.position,
    r.number_of_laps,
    r.gap_to_leader,
    r.dnf,
    r.dns,
    r.dsq
FROM race_results r
JOIN drivers d
    ON r.driver_number = d.driver_number
JOIN sessions s
    ON r.session_key = s.session_key
JOIN meetings m
    ON s.meeting_key = m.meeting_key
WHERE r.driver_number = 27
ORDER BY s.date_start;

# Objective: Identify which teams achieved the most points-scoring finishes.
-- Q15: Team Top-10 Finishes

SELECT
    team_name,
    COUNT(*) AS top_10_finishes
FROM race_results
WHERE position BETWEEN 1 AND 10
    AND dsq = FALSE
    AND dns = FALSE
GROUP BY team_name
ORDER BY top_10_finishes DESC, team_name;

# Objective: Identify the fastest recorded stationary pit stops of the season, along with their drivers, teams and races.
-- Q16: Top 10 Fastest Pit Stops

SELECT
    m.meeting_name,
    d.full_name AS driver_name,
    r.team_name,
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
LIMIT 10;

# Objective: Identify which teams have the fastest average pit stop performance.
-- Q17: Team Pit Stop Performance

SELECT
    r.team_name,

    COUNT(*) AS total_pit_records,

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

JOIN race_results r
    ON p.session_key = r.session_key
    AND p.driver_number = r.driver_number

GROUP BY r.team_name

ORDER BY
    avg_stop_duration IS NULL,
    avg_stop_duration ASC;
    
# Objective: Identify the Grand Prix with the highest number of recorded pit stops.
-- Q18: Total Pit Stops per Race

SELECT
    m.meeting_name,
    m.country_name,
    COUNT(p.pit_id) AS total_pit_stops

FROM sessions s

JOIN meetings m
    ON s.meeting_key = m.meeting_key

LEFT JOIN pit_stops p
    ON s.session_key = p.session_key

WHERE s.session_name = 'Race'
    AND s.is_cancelled = FALSE
    AND m.year = 2025

GROUP BY
    s.session_key,
    m.meeting_name,
    m.country_name

ORDER BY total_pit_stops DESC;

# Find the most used tyre compound in each race
# We will define tyre usage as the number of recorded stints using each compound.
-- Q19: Most Used Tyre Compound per Race

WITH compound_usage AS (

    SELECT
        session_key,
        compound,
        COUNT(*) AS total_stints

    FROM stints

    WHERE compound IN (
        'SOFT', 'MEDIUM', 'HARD',
        'INTERMEDIATE', 'WET'
    )

    GROUP BY session_key, compound
),

ranked_compounds AS (

    SELECT
        session_key,
        compound,
        total_stints,

        DENSE_RANK() OVER (
            PARTITION BY session_key
            ORDER BY total_stints DESC
        ) AS compound_rank

    FROM compound_usage
)

SELECT
    m.meeting_name,
    rc.compound,
    rc.total_stints

FROM ranked_compounds rc

JOIN sessions s
    ON rc.session_key = s.session_key

JOIN meetings m
    ON s.meeting_key = m.meeting_key

WHERE rc.compound_rank = 1

ORDER BY s.date_start, rc.compound;

# Objective: Identify the longest recorded stint on a single set of tyres during the season.
-- Q20: Longest Tyre Stint

SELECT
    m.meeting_name,
    d.full_name AS driver_name,
    r.team_name,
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

WHERE st.lap_start IS NOT NULL
    AND st.lap_end >= st.lap_start

ORDER BY stint_length DESC, st.stint_id

LIMIT 1;

# Query 21 — Compare one-stop, two-stop and three-plus-stop strategies
# This is arguably the most important analytical query in our entire project.

-- Q21: Pit Stop Strategy vs Finishing Position

WITH driver_stops AS (

    SELECT
        session_key,
        driver_number,
        COUNT(*) AS total_stops

    FROM pit_stops

    GROUP BY session_key, driver_number
),

strategy_analysis AS (

    SELECT
        r.session_key,
        r.driver_number,
        r.position,
        COALESCE(ds.total_stops, 0) AS total_stops,

        CASE
            WHEN COALESCE(ds.total_stops, 0) = 0
                THEN '0-stop'
            WHEN ds.total_stops = 1
                THEN '1-stop'
            WHEN ds.total_stops = 2
                THEN '2-stop'
            ELSE '3+ stops'
        END AS strategy

    FROM race_results r

    LEFT JOIN driver_stops ds
        ON r.session_key = ds.session_key
        AND r.driver_number = ds.driver_number

    WHERE r.dnf = FALSE
        AND r.dns = FALSE
        AND r.dsq = FALSE
        AND r.position IS NOT NULL
)

SELECT
    strategy,
    COUNT(*) AS driver_race_count,
    ROUND(AVG(position), 2)
        AS avg_finishing_position,

    SUM(
        CASE WHEN position = 1
        THEN 1 ELSE 0 END
    ) AS total_wins,

    SUM(
        CASE WHEN position BETWEEN 1 AND 3
        THEN 1 ELSE 0 END
    ) AS total_podiums

FROM strategy_analysis

WHERE total_stops >= 1

GROUP BY strategy

ORDER BY avg_finishing_position ASC;

# Objective: Understand which tyre compounds race winners started on.
-- Q22: Starting Tyre Compound of Race Winners

SELECT
    m.meeting_name,
    d.full_name AS winner,
    r.team_name,
    st.compound AS starting_compound,
    st.tyre_age_at_start

FROM race_results r

JOIN drivers d
    ON r.driver_number = d.driver_number

JOIN sessions s
    ON r.session_key = s.session_key

JOIN meetings m
    ON s.meeting_key = m.meeting_key

LEFT JOIN stints st
    ON r.session_key = st.session_key
    AND r.driver_number = st.driver_number
    AND st.stint_number = 1

WHERE r.position = 1
    AND r.dnf = FALSE
    AND r.dns = FALSE
    AND r.dsq = FALSE

ORDER BY s.date_start;

# Bonus query — Most common starting tyre among winners
-- Bonus: Starting Tyre Preference of Winners

SELECT
    COALESCE(st.compound, 'Unknown')
        AS starting_compound,

    COUNT(*) AS total_wins

FROM race_results r

LEFT JOIN stints st
    ON r.session_key = st.session_key
    AND r.driver_number = st.driver_number
    AND st.stint_number = 1

WHERE r.position = 1
    AND r.dnf = FALSE
    AND r.dns = FALSE
    AND r.dsq = FALSE

GROUP BY COALESCE(st.compound, 'Unknown')

ORDER BY total_wins DESC;

# Weather
# Objective: Identify the five races with the highest average track temperature.

-- Q23: Top 5 Hottest Races

SELECT
    m.meeting_name,
    m.country_name,
    w.avg_air_temp,
    w.avg_track_temp,
    w.max_track_temp,
    w.avg_humidity

FROM race_weather w

JOIN sessions s
    ON w.session_key = s.session_key

JOIN meetings m
    ON s.meeting_key = m.meeting_key

ORDER BY w.avg_track_temp DESC, w.session_key

LIMIT 5;

# Objective: Identify every race where rainfall was recorded and calculate its total pit stops.
-- Q24: Rain-Affected Races and Pit Stops

SELECT
    m.meeting_name,
    m.country_name,
    w.avg_track_temp,
    w.avg_humidity,
    COUNT(p.pit_id) AS total_pit_stops

FROM race_weather w

JOIN sessions s
    ON w.session_key = s.session_key

JOIN meetings m
    ON s.meeting_key = m.meeting_key

LEFT JOIN pit_stops p
    ON w.session_key = p.session_key

WHERE w.had_rain = TRUE

GROUP BY
    w.session_key,
    m.meeting_name,
    m.country_name,
    w.avg_track_temp,
    w.avg_humidity

ORDER BY total_pit_stops DESC;

# Objective: Determine whether rain-affected races have more pit stops on average than dry races.
-- Q25: Wet vs Dry Race Pit Stop Analysis

WITH race_pit_counts AS (

    SELECT
        w.session_key,
        w.had_rain,
        COUNT(p.pit_id) AS total_pit_stops

    FROM race_weather w

    LEFT JOIN pit_stops p
        ON w.session_key = p.session_key

    GROUP BY
        w.session_key,
        w.had_rain
)

SELECT

    CASE
        WHEN had_rain = TRUE THEN 'Wet'
        ELSE 'Dry'
    END AS weather_condition,

    COUNT(*) AS total_races,

    SUM(total_pit_stops) AS total_pit_stops,

    ROUND(AVG(total_pit_stops), 2)
        AS avg_pit_stops_per_race

FROM race_pit_counts

GROUP BY had_rain

ORDER BY avg_pit_stops_per_race DESC;

# Objective: Categorize races into three temperature bands and determine how pit stop frequency varies across them.

-- Q26: Track Temperature vs Pit Stop Frequency

WITH race_temperature AS (

    SELECT
        w.session_key,
        w.avg_track_temp,

        CASE
            WHEN w.avg_track_temp < 30
                THEN 'Below 30°C'
            WHEN w.avg_track_temp <= 40
                THEN '30-40°C'
            ELSE 'Above 40°C'
        END AS temperature_band,

        COUNT(p.pit_id) AS total_pit_stops

    FROM race_weather w

    LEFT JOIN pit_stops p
        ON w.session_key = p.session_key

    GROUP BY
        w.session_key,
        w.avg_track_temp
)

SELECT
    temperature_band,
    COUNT(*) AS total_races,

    ROUND(AVG(avg_track_temp), 2)
        AS avg_track_temperature,

    SUM(total_pit_stops) AS total_pit_stops,

    ROUND(AVG(total_pit_stops), 2)
        AS avg_pit_stops_per_race

FROM race_temperature

GROUP BY temperature_band

ORDER BY avg_track_temperature ASC;

# Bonus
-- Bonus: Weather and Pit Stop Relationship

SELECT
    m.meeting_name,
    w.avg_track_temp,
    w.avg_humidity,
    w.had_rain,
    COUNT(p.pit_id) AS total_pit_stops

FROM race_weather w

JOIN sessions s
    ON w.session_key = s.session_key

JOIN meetings m
    ON s.meeting_key = m.meeting_key

LEFT JOIN pit_stops p
    ON w.session_key = p.session_key

GROUP BY
    w.session_key,
    m.meeting_name,
    w.avg_track_temp,
    w.avg_humidity,
    w.had_rain

ORDER BY w.avg_track_temp;


# Final 
USE f1_pit_wall_analytics;

SELECT
    m.meeting_name,
    d.full_name,
    st.stint_number,
    st.compound,
    st.lap_start,
    st.lap_end,
    st.lap_end - st.lap_start + 1 AS stint_length,
    r.number_of_laps AS completed_race_laps
FROM stints st
JOIN drivers d
    ON st.driver_number = d.driver_number
JOIN sessions s
    ON st.session_key = s.session_key
JOIN meetings m
    ON s.meeting_key = m.meeting_key
JOIN race_results r
    ON st.session_key = r.session_key
    AND st.driver_number = r.driver_number
WHERE m.meeting_name = 'Monaco Grand Prix'
    AND UPPER(d.full_name) LIKE '%TSUNODA%'
ORDER BY st.stint_number;

# Final 2
SELECT
    m.meeting_name,
    d.full_name,
    p.lap_number,
    p.pit_duration,
    p.stop_duration
FROM pit_stops p
JOIN drivers d
    ON p.driver_number = d.driver_number
JOIN sessions s
    ON p.session_key = s.session_key
JOIN meetings m
    ON s.meeting_key = m.meeting_key
WHERE m.meeting_name = 'Monaco Grand Prix'
    AND UPPER(d.full_name) LIKE '%TSUNODA%'
ORDER BY p.lap_number;