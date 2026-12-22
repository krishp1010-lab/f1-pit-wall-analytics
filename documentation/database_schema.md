
# Entity Relationship Diagram

```mermaid
erDiagram
    MEETINGS ||--o{ SESSIONS : contains
    SESSIONS ||--o{ RACE_RESULTS : records
    DRIVERS ||--o{ RACE_RESULTS : participates
    TEAMS ||--o{ RACE_RESULTS : represents
    SESSIONS ||--o{ PIT_STOPS : records
    DRIVERS ||--o{ PIT_STOPS : makes
    SESSIONS ||--o{ STINTS : contains
    DRIVERS ||--o{ STINTS : completes
    SESSIONS ||--o| RACE_WEATHER : summarizes
```

## Primary Keys

| Table | Primary Key |
|---|---|
| meetings | meeting_key |
| sessions | session_key |
| drivers | driver_number |
| teams | team_name |
| race_results | result_id |
| pit_stops | pit_id |
| stints | stint_id |
| race_weather | session_key |

## Design Decisions

Team membership is stored in the race_results table
to preserve historical accuracy when drivers change teams.

Race weather is aggregated into one summary per race.

Race results, pit stops and tyre stints are connected
through session_key and driver_number.
