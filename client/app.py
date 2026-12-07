"""Modern Streamlit Analyst workspace for the Mini-VPN project.

Phase 1 is a dashboard/API demonstration. Values are only displayed when
returned by the Flask API; future workflow actions are intentionally marked
as planned until their backend modules exist.
"""
from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

try:
    from client.api import (
        ApiUnavailableError,
        get_alerts,
        get_health,
        get_status,
        get_traffic,
    )
except ModuleNotFoundError:  # Also support: streamlit run app.py from client/
    from api import ApiUnavailableError, get_alerts, get_health, get_status, get_traffic


st.set_page_config(
    page_title="Mini-VPN | Analyst",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');
      html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
      .block-container { padding-top: 1.8rem; padding-bottom: 3rem; max-width: 1500px; }
      [data-testid="stSidebar"] { border-right: 1px solid rgba(128,128,128,.18); }
      [data-testid="stMetric"] {
        background: var(--secondary-background-color);
        border: 1px solid rgba(128,128,128,.16);
        padding: 16px 18px; border-radius: 12px;
      }
      .eyebrow { color: #64748b; font-size: .75rem; font-weight: 700;
                 letter-spacing: .10em; text-transform: uppercase; }
      .muted { color: #64748b; font-size: .9rem; }
      .section-card { border: 1px solid rgba(128,128,128,.18);
                      border-radius: 12px; padding: 16px 18px; }
      div[data-testid="stAlert"] { border-radius: 10px; }
      .stButton > button { border-radius: 9px; }
    </style>
    """,
    unsafe_allow_html=True,
)


PAGES = [
    "Overview",
    "Performance",
    "Traffic Dataset",
    "AI Classification",
    "Countermeasures",
    "Evaluation & Reports",
    "Event Logs",
]


def fetch_data() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], list[str]]:
    """Fetch Phase 1 API resources independently so one failure doesn't hide all pages."""
    resources = {
        "health": get_health,
        "status": get_status,
        "traffic": get_traffic,
        "alerts": get_alerts,
    }
    data: dict[str, Any] = {}
    errors: list[str] = []
    for name, loader in resources.items():
        try:
            data[name] = loader()
        except ApiUnavailableError as exc:
            errors.append(str(exc))
            data[name] = {}
    return data["health"], data["status"], data["traffic"], data["alerts"], errors


def first_value(payload: dict[str, Any], *keys: str) -> Any:
    """Read the first present key without assuming one exact API schema."""
    for key in keys:
        if key in payload and payload[key] is not None:
            return payload[key]
    return None


def display_value(value: Any, suffix: str = "") -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return f"{value}{suffix}"


def show_json_table(payload: Any, empty_message: str) -> None:
    if isinstance(payload, list) and payload:
        st.dataframe(pd.json_normalize(payload), use_container_width=True, hide_index=True)
    elif isinstance(payload, dict) and payload:
        st.dataframe(
            pd.DataFrame([{"Field": key, "Value": str(value)} for key, value in payload.items()]),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info(empty_message)


def planned_notice(feature: str, detail: str) -> None:
    st.info(f"**{feature} is a planned integration.** {detail}")


with st.sidebar:
    st.markdown("## 🛡️ Mini-VPN")
    st.caption("SECURITY ANALYST WORKSPACE")
    st.divider()
    selected_page = st.radio("WORKSPACE", PAGES, label_visibility="collapsed")
    st.divider()
    st.caption("PROJECT PHASE")
    st.markdown("**Phase 1 · Dashboard & API**")
    st.caption("Local demonstration · No production VPN controls")
    if st.button("↻ Refresh data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

health, status, traffic, alerts, api_errors = fetch_data()

header_left, header_right = st.columns([4, 1])
with header_left:
    st.markdown('<div class="eyebrow">MINI-VPN / ANALYST</div>', unsafe_allow_html=True)
    st.title(selected_page)
    st.caption("Encrypted traffic analysis and countermeasure evaluation workspace")
with header_right:
    st.write("")
    if api_errors:
        st.warning("API connection issue")
    else:
        st.success("API reachable")

if api_errors:
    with st.expander("Backend connection details", expanded=True):
        st.warning(
            "The dashboard is running, but one or more Flask endpoints could not be reached. "
            "Start the API at the configured local URL and refresh."
        )
        for error in api_errors:
            st.code(error, language="text")
else:
    st.caption("Connected to the local Flask API. Phase 1 responses may contain simulated data.")

# Phase 1 payloads are expected to be demonstration data. Keep that visible.
if status or traffic or alerts:
    st.info("Phase 1 demonstration: API-provided sample data is not live VPN telemetry.")


if selected_page == "Overview":
    st.markdown("### Experiment snapshot")
    a, b, c, d = st.columns(4)
    a.metric("VPN status", display_value(first_value(status, "vpn_status", "status", "state")))
    b.metric("Connected clients", display_value(first_value(status, "connected_clients", "clients_count")))
    c.metric("Traffic volume", display_value(first_value(traffic, "total_bytes", "total_traffic", "traffic_volume")))
    d.metric("Security alerts", display_value(first_value(alerts, "total", "count", "alert_count")))
    st.markdown("### Current project workflow")
    stages = [
        ("01", "Generate traffic", "Planned integration"),
        ("02", "Capture and label flows", "Planned integration"),
        ("03", "Extract features and classify", "Planned integration"),
        ("04", "Apply countermeasures", "Planned integration"),
        ("05", "Compare and report", "Planned integration"),
    ]
    cols = st.columns(len(stages))
    for col, (number, title, state) in zip(cols, stages):
        with col:
            st.markdown(f"**{number} · {title}**")
            st.caption(state)
    left, right = st.columns(2)
    with left:
        st.markdown("### Traffic summary")
        show_json_table(traffic, "No traffic statistics have been returned by the API yet.")
    with right:
        st.markdown("### Recent alerts")
        alert_rows = first_value(alerts, "alerts", "items", "results")
        show_json_table(alert_rows if alert_rows is not None else alerts,
                        "No alert records have been returned by the API yet.")

elif selected_page == "Performance":
    st.markdown("### Network performance")
    st.caption("The page is ready for measured values; Phase 1 does not yet collect live tunnel metrics.")
    x, y, z = st.columns(3)
    x.metric("Throughput", display_value(first_value(traffic, "throughput_mbps", "throughput"), " Mbps"))
    y.metric("Latency", display_value(first_value(traffic, "latency_ms", "latency"), " ms"))
    z.metric("Packet loss", display_value(first_value(traffic, "packet_loss_percent", "packet_loss"), "%"))
    st.markdown("### API traffic response")
    show_json_table(traffic, "Performance metrics will appear when the backend exposes them.")
    planned_notice("Direct vs VPN comparison",
                   "Requires a measurement module that records both baselines using the same test conditions.")

elif selected_page == "Traffic Dataset":
    st.markdown("### Dataset workspace")
    planned_notice("Traffic generation and capture",
                   "The current Phase 1 API has no dataset-generation or packet-capture endpoint. "
                   "This page reserves the workspace without claiming that flows are being collected.")
    st.markdown("#### Dataset requirements")
    st.write("- Generate controlled test traffic for supported application categories.")
    st.write("- Extract flow metadata such as packet sizes, timing and direction.")
    st.write("- Label generated flows and inspect individual records.")
    st.write("- Export the resulting dataset as CSV.")
    st.markdown("#### Available traffic response")
    show_json_table(traffic, "No traffic data is currently available.")

elif selected_page == "AI Classification":
    st.markdown("### Machine-learning analysis")
    planned_notice("Model training and prediction",
                   "The scikit-learn pipeline and its API endpoints have not been implemented in Phase 1.")
    st.write("The completed page will contain:")
    st.write("- Model training status and selected feature set.")
    st.write("- Prediction results for selected encrypted flows.")
    st.write("- Accuracy, precision, recall and confusion matrix.")
    st.write("- Classification execution time.")
    st.caption("No model metrics are displayed until they are produced by a real training/evaluation run.")

elif selected_page == "Countermeasures":
    st.markdown("### Traffic protection controls")
    planned_notice("Countermeasure execution",
                   "Padding and traffic smoothing controls are placeholders. No network changes are made by this page.")
    one, two = st.columns(2)
    with one:
        st.markdown("#### Fixed-size padding")
        st.toggle("Enable padding", value=False, disabled=True, key="padding_disabled")
        st.number_input("Target packet size (bytes)", min_value=64, value=1200, disabled=True)
        st.caption("Waiting for the countermeasure module and backend contract.")
    with two:
        st.markdown("#### Traffic smoothing")
        st.toggle("Enable traffic smoothing", value=False, disabled=True, key="smoothing_disabled")
        st.slider("Smoothing intensity", min_value=1, max_value=10, value=5, disabled=True)
        st.caption("Waiting for the countermeasure module and backend contract.")
    st.warning("Controls are disabled intentionally; this frontend skeleton cannot alter network traffic.")

elif selected_page == "Evaluation & Reports":
    st.markdown("### Before / after evaluation")
    planned_notice("Experiment comparison",
                   "A valid comparison requires recorded baseline and countermeasure runs. "
                   "No sample accuracy or overhead values are fabricated here.")
    st.markdown("#### Metrics to compare")
    st.write("- Application-classification accuracy before and after each countermeasure.")
    st.write("- Throughput, latency and packet loss.")
    st.write("- Bandwidth overhead introduced by padding or smoothing.")
    st.write("- Experiment configuration, dataset version and run timestamp.")
    st.button("Generate report", disabled=True, help="Available after the evaluation/report backend is implemented.")

elif selected_page == "Event Logs":
    st.markdown("### System and security events")
    alert_rows = first_value(alerts, "alerts", "items", "results")
    show_json_table(alert_rows if alert_rows is not None else alerts,
                    "No event records have been returned by the current API.")
    planned_notice("Detailed VPN event stream",
                   "Authentication, tunnel lifecycle, invalid-packet, keepalive and reconnection events "
                   "will appear when the monitoring module supplies them.")

st.divider()
st.caption("Mini-VPN Analyst · Local development interface · Not a production VPN management console")
