import streamlit as st

st.set_page_config(
    page_title="F1 Pit Wall Explorer",
    page_icon="🏎️",
    layout="wide"
)

from season import show_season_dashboard
from race_explorer import show_race_explorer
from driver_profile import show_driver_profile
from team_comparison import show_team_comparison
from leaderboards import show_leaderboards


# ==============================
# SIDEBAR NAVIGATION
# ==============================

st.sidebar.title("🏎️ Pit Wall Explorer")

st.sidebar.caption("2025 Formula 1 Analytics")

page = st.sidebar.radio(
    "Navigation",
    [
        "Season Dashboard",
        "Race Explorer",
        "Driver Profile",
        "Team Comparison",
        "Pit Wall Leaderboards"
    ]
)

st.sidebar.divider()

st.sidebar.caption("Data Source: OpenF1 API")
st.sidebar.caption("Database: MySQL")
st.sidebar.caption("Developed by Krish Patel")


# ==============================
# APPLICATION HEADER
# ==============================

st.title("F1 Pit Wall Explorer")

st.divider()


# ==============================
# PAGE ROUTING
# ==============================

if page == "Season Dashboard":

    show_season_dashboard()

elif page == "Race Explorer":

    show_race_explorer()

elif page == "Driver Profile":

    show_driver_profile()

elif page == "Team Comparison":

    show_team_comparison()

elif page == "Pit Wall Leaderboards":

    show_leaderboards()