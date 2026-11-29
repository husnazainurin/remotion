
import streamlit as st
import pyodbc
import time

@st.cache_resource
def init_connection():

    conn_str = (
        f"DRIVER={st.secrets['azure_sql']['driver']};"
        f"SERVER={st.secrets['azure_sql']['server']};"
        f"DATABASE={st.secrets['azure_sql']['database']};"
        f"UID={st.secrets['azure_sql']['username']};"
        f"PWD={st.secrets['azure_sql']['password']};"
        "Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"
    )

    max_attempts = 6

    for attempt in range(max_attempts):
        try:
            conn = pyodbc.connect(conn_str)
            return conn

        except pyodbc.Error as e:

            if attempt == max_attempts - 1:
                raise

            wait_time = min(5 * (attempt + 1), 15)

            print(
                f"Azure SQL unavailable. "
                f"Retrying in {wait_time} seconds... "
                f"({attempt + 1}/{max_attempts})"
            )

            time.sleep(wait_time)
