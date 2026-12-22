
# F1 Pit Wall Explorer

An end-to-end Formula 1 data engineering and analytics
project exploring race performance, pit stop execution,
tyre strategies and weather conditions during the 2025 season.

## Project Overview

- 24 Grand Prix races
- 10 Formula 1 teams
- 479 driver-race result records
- 821 pit stop records
- 8 relational MySQL tables
- 26 analytical SQL tasks
- 5 interactive Streamlit dashboards

## Project Objectives

- Extract historical Formula 1 data using the OpenF1 API.
- Clean and transform raw data into relational datasets.
- Design and populate a normalized MySQL database.
- Analyze driver, team, tyre and pit stop performance.
- Build an interactive data-driven application using Streamlit.

## Technology Stack

- Python 3.12
- Pandas and NumPy
- OpenF1 API
- MySQL and MySQL Workbench
- SQLAlchemy and PyMySQL
- Streamlit 1.37.1
- Plotly
- Jupyter Notebook
- Visual Studio Code

## Project Architecture

```mermaid
flowchart TD
    A[OpenF1 API] --> B[Python Data Extraction]
    B --> C[Raw CSV Data]
    C --> D[Pandas Data Cleaning]
    D --> E[Cleaned CSV Data]
    E --> F[MySQL Database]
    F --> G[SQL Analysis]
    F --> H[SQLAlchemy Connection]
    H --> I[Streamlit and Plotly Dashboards]
```

## Application Features

### Season Dashboard
Season-level KPIs, driver wins, team podiums,
tyre usage and weather analysis.

### Race Explorer
Interactive race selection, classification,
weather conditions, tyre stint timelines
and pit stop analysis.

### Driver Profile
Individual performance, race history, wins,
podiums, DNFs and pit stop timings.

### Team Comparison
Multi-team benchmarking, race reliability,
average finishing positions and pit crew performance.

### Pit Wall Leaderboards
Fastest pit stops, fastest pit crews,
longest tyre stints, driver performance,
weather rankings and strategy comparisons.

## Live Application
[Launch F1 Pit Wall Explorer](https://f1-pit-wall-analytics.streamlit.app/)

### Season Dashboard

![Season Dashboard](documentation/screenshots/season_dashboard.png)

### Race Explorer

![Race Explorer](documentation/screenshots/race_explorer.png)

### Driver Profile

![Driver Profile](documentation/screenshots/Driver_Profile.png)

### Team Comparison

![Team Comparison](documentation/screenshots/Team_comparison.png)

### Pit Wall Leaderboards

![Leaderboards](documentation/screenshots/Pit_wall_Leaderboards.png)

## Project Structure

```text
F1 Pit Wall Analytics Project/
├── app/
│   ├── .streamlit/
│   │   ├── config.toml
│   │   └── secrets.example.toml
│   ├── app.py
│   ├── db.py
│   ├── season.py
│   ├── race_explorer.py
│   ├── driver_profile.py
│   ├── team_comparison.py
│   └── leaderboards.py
├── notebooks/
│   ├── 01_data_extraction.ipynb
│   ├── 02_data_cleaning.ipynb
│   └── 03_database_loading.ipynb
├── sql/
│   ├── schema.sql
│   └── analysis_queries.sql
├── documentation/
│   └── screenshots/
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation and Setup

1. Install Python and MySQL Server.
2. Install dependencies from the project root:

```bash
python -m pip install -r requirements.txt
python -m pip install notebook
```

3. Create the local `Data/raw` and `Data/cleaned` directories.
4. Execute `01_data_extraction.ipynb` and
   `02_data_cleaning.ipynb` from the notebooks directory.
5. Execute `sql/schema.sql` in MySQL Workbench.
6. Execute `03_database_loading.ipynb` to populate MySQL.
7. Copy `app/.streamlit/secrets.example.toml`
   to `app/.streamlit/secrets.toml` and configure your
   local MySQL credentials.
8. Run the Streamlit application:

```bash
cd app
python -m streamlit run app.py
```

9. Open http://localhost:8501 in your browser.

## Analytical Methodology

- Average finishing positions exclude DNFs, DNSs
  and disqualifications.
- Pit crew timing calculations use positive
  stationary stop durations.
- Tyre usage is calculated using recorded stints.
- Wet races are identified by recorded rainfall.
- Strategy groups use recorded pit lane visit counts.
- Strategy comparisons describe associations rather
  than establishing causal relationships.

## Data Source

Historical race data is obtained from the
[OpenF1 API](https://openf1.org/).

This is an unofficial educational analytics project
and is not affiliated with Formula 1.

## Author

**Krish Patel**

Data Analytics | Python | SQL | Data Visualization
