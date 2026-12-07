"""Streamlit application entry point and page registry."""

import streamlit as st

st.set_page_config(
    page_title="Mini-VPN Lab",
    page_icon="🔒",
    layout="wide",
    initial_sidebar_state="collapsed",
)

welcome_page = st.Page(
    "welcome.py",
    title="Welcome",
    default=True,
)
dashboard_page = st.Page(
    "app.py",
    title="Client / Server Dashboard",
)

navigation = st.navigation(
    [welcome_page, dashboard_page],
    position="hidden",
)
navigation.run()
