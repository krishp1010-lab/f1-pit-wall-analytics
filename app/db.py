import ssl
import certifi
import pandas as pd
import streamlit as st

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


@st.cache_resource
def get_engine():

    config = st.secrets["mysql"]

    url = URL.create(
        drivername="mysql+pymysql",
        username=config["user"],
        password=config["password"],
        host=config["host"],
        port=int(config["port"]),
        database=config["database"]
    )

    connect_args = {
        "connect_timeout": 15
    }

    if config.get("ssl", False):

        connect_args["ssl"] = (
            ssl.create_default_context(
                cafile=certifi.where()
            )
        )

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=300,
        connect_args=connect_args
    )


@st.cache_data(ttl=600)
def run_query(query, params=None):

    engine = get_engine()

    with engine.connect() as conn:

        return pd.read_sql_query(
            text(query),
            conn,
            params=params
        )