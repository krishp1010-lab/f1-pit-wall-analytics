CREATE DATABASE IF NOT EXISTS f1_pit_wall_analytics
CHARACTER SET utf8mb4;

USE f1_pit_wall_analytics;

CREATE TABLE meetings (
    meeting_key INT PRIMARY KEY,
    meeting_name VARCHAR(100) NOT NULL,
    country_name VARCHAR(100) NOT NULL,
    country_code CHAR(3) NOT NULL,
    location VARCHAR(100) NOT NULL,
    circuit_short_name VARCHAR(100) NOT NULL,
    circuit_type VARCHAR(50),
    date_start DATETIME NOT NULL,
    year INT NOT NULL
) ENGINE=InnoDB;

CREATE TABLE sessions (
    session_key INT PRIMARY KEY,
    meeting_key INT NOT NULL,
    session_name VARCHAR(50) NOT NULL,
    session_type VARCHAR(50) NOT NULL,
    date_start DATETIME NOT NULL,
    date_end DATETIME NOT NULL,
    is_cancelled BOOLEAN NOT NULL DEFAULT FALSE,

    FOREIGN KEY (meeting_key)
        REFERENCES meetings(meeting_key)
) ENGINE=InnoDB;

CREATE TABLE drivers (
    driver_number INT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    name_acronym CHAR(3) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE teams (
    team_name VARCHAR(100) PRIMARY KEY,
    team_colour CHAR(6)
) ENGINE=InnoDB;

CREATE TABLE race_results (
    result_id INT PRIMARY KEY AUTO_INCREMENT,
    session_key INT NOT NULL,
    driver_number INT NOT NULL,
    team_name VARCHAR(100) NOT NULL,
    position INT,
    number_of_laps INT,
    gap_to_leader VARCHAR(20),
    dnf BOOLEAN NOT NULL,
    dns BOOLEAN NOT NULL,
    dsq BOOLEAN NOT NULL,

    FOREIGN KEY (session_key)
        REFERENCES sessions(session_key),

    FOREIGN KEY (driver_number)
        REFERENCES drivers(driver_number),

    FOREIGN KEY (team_name)
        REFERENCES teams(team_name),

    UNIQUE (session_key, driver_number)
) ENGINE=InnoDB;

CREATE TABLE pit_stops (
    pit_id INT PRIMARY KEY AUTO_INCREMENT,
    session_key INT NOT NULL,
    driver_number INT NOT NULL,
    lap_number INT NOT NULL,
    pit_duration DECIMAL(6,3),
    stop_duration DECIMAL(5,2),

    FOREIGN KEY (session_key)
        REFERENCES sessions(session_key),

    FOREIGN KEY (driver_number)
        REFERENCES drivers(driver_number),

    INDEX idx_pit_race_driver (
        session_key, driver_number
    )
) ENGINE=InnoDB;

CREATE TABLE stints (
    stint_id INT PRIMARY KEY AUTO_INCREMENT,
    session_key INT NOT NULL,
    driver_number INT NOT NULL,
    stint_number INT NOT NULL,
    compound VARCHAR(20),
    lap_start INT,
    lap_end INT,
    tyre_age_at_start INT,

    FOREIGN KEY (session_key)
        REFERENCES sessions(session_key),

    FOREIGN KEY (driver_number)
        REFERENCES drivers(driver_number),

    UNIQUE (
        session_key,
        driver_number,
        stint_number
    )
) ENGINE=InnoDB;

CREATE TABLE race_weather (
    session_key INT PRIMARY KEY,
    avg_air_temp DECIMAL(4,1) NOT NULL,
    avg_track_temp DECIMAL(4,1) NOT NULL,
    max_track_temp DECIMAL(4,1) NOT NULL,
    avg_humidity DECIMAL(4,1) NOT NULL,
    had_rain BOOLEAN NOT NULL,

    FOREIGN KEY (session_key)
        REFERENCES sessions(session_key)
) ENGINE=InnoDB;

SHOW TABLES;

# Verify the data in MySQL Workbench
USE f1_pit_wall_analytics;
SELECT
    'meetings' AS table_name,
    COUNT(*) AS total_records
FROM meetings
UNION ALL
SELECT 'sessions', COUNT(*) FROM sessions
UNION ALL
SELECT 'drivers', COUNT(*) FROM drivers
UNION ALL
SELECT 'teams', COUNT(*) FROM teams
UNION ALL
SELECT 'race_results', COUNT(*) FROM race_results
UNION ALL
SELECT 'pit_stops', COUNT(*) FROM pit_stops
UNION ALL
SELECT 'stints', COUNT(*) FROM stints
UNION ALL
SELECT 'race_weather', COUNT(*) FROM race_weather;

# Execute our first relational SQL query

SELECT
    m.meeting_name,
    d.full_name,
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
    AND s.session_name = 'Race'

ORDER BY s.date_start;