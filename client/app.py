"""Mini-VPN Analyst — polished Streamlit interface skeleton.

The dashboard uses clearly labelled preview data while the Phase 1 API is
unavailable. API responses replace preview values when available.
"""
from __future__ import annotations

from typing import Any
import pandas as pd
import streamlit as st

try:
    from client.api import ApiUnavailableError, get_alerts, get_health, get_status, get_traffic
except ModuleNotFoundError:
    from api import ApiUnavailableError, get_alerts, get_health, get_status, get_traffic

st.set_page_config(page_title="Mini-VPN | Analyst Console", page_icon="🛡️",
                   layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
:root { --accent:#2563eb; --muted:#64748b; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:var(--background-color); }
.block-container { max-width:1500px; padding-top:1.55rem; padding-bottom:3rem; }
[data-testid="stSidebar"] { border-right:1px solid rgba(100,116,139,.16); }
[data-testid="stSidebar"] > div:first-child { padding-top:1.7rem; }
[data-testid="stMetric"] { background:var(--secondary-background-color); border:1px solid rgba(100,116,139,.16); padding:17px 18px; border-radius:14px; }
[data-testid="stMetricLabel"] { font-weight:600; }
div[data-testid="stAlert"] { border-radius:12px; }
.stButton > button, .stDownloadButton > button { border-radius:10px; font-weight:600; }
div[data-testid="stRadio"] label { padding:5px 4px; }
.eyebrow { color:#64748b; text-transform:uppercase; letter-spacing:.13em; font-size:.70rem; font-weight:800; }
.hero { border-radius:18px; padding:25px 28px; color:white;
        background:linear-gradient(115deg,#14233f 0%,#1d3d70 58%,#2563eb 100%);
        margin:4px 0 20px 0; }
.hero-kicker { color:#bfdbfe; font-size:.72rem; font-weight:700; letter-spacing:.14em; text-transform:uppercase; }
.hero h1 { color:white; font-size:2rem; line-height:1.15; margin:.45rem 0 .45rem 0; }
.hero p { color:#dbeafe; margin:0; font-size:.94rem; }
.pill { display:inline-block; border:1px solid rgba(255,255,255,.3); color:#e0f2fe;
        border-radius:99px; padding:5px 10px; font-size:.72rem; font-weight:700; }
.section-head { font-size:1.08rem; font-weight:750; margin:.45rem 0 .15rem 0; }
.subtle { color:var(--muted); font-size:.86rem; }
.panel { border:1px solid rgba(100,116,139,.18); border-radius:14px; padding:16px 18px; background:var(--secondary-background-color); }
.step { border:1px solid rgba(100,116,139,.18); border-radius:12px; padding:13px; min-height:108px; background:var(--secondary-background-color); }
.step-no { color:#2563eb; font-weight:800; font-size:.72rem; letter-spacing:.08em; }
.step-title { font-weight:700; margin-top:7px; }
.step-state { color:#64748b; font-size:.76rem; margin-top:5px; }
</style>
""", unsafe_allow_html=True)

PAGES = {
    "Overview": "⌂",
    "Performance": "⌁",
    "Traffic Dataset": "▦",
    "AI Classification": "✳",
    "Countermeasures": "◇",
    "Evaluation & Reports": "▤",
    "Event Logs": "≡",
}

PREVIEW = {
    "status": {"vpn_status":"Not connected", "connected_clients":0},
    "traffic": {"total_flows":1240, "throughput_mbps":82.6, "latency_ms":4.2,
                "packet_loss_percent":0.3, "total_bytes":"2.4 GB"},
    "alerts": {"total":3, "alerts":[
        {"time":"09:42:18","severity":"Medium","event":"Unusual packet-size pattern","source":"Flow #0841","status":"Under review"},
        {"time":"09:31:06","severity":"Low","event":"New dataset generated","source":"Analyst workspace","status":"Informational"},
        {"time":"09:12:44","severity":"High","event":"Authentication test rejected","source":"Test client 02","status":"Observed"},
    ]},
}
def fetch(loader):
    try:
        return loader(), None
    except ApiUnavailableError as exc:
        return {}, str(exc)

def val(data: dict[str, Any], *keys: str, default=None):
    for key in keys:
        if data.get(key) is not None:
            return data[key]
    return default

def table(data, empty):
    if isinstance(data, list) and data:
        st.dataframe(pd.json_normalize(data), use_container_width=True, hide_index=True)
    elif isinstance(data, dict) and data:
        st.dataframe(pd.DataFrame([{"Property":k.replace("_"," ").title(),"Value":str(v)} for k,v in data.items()]),
                     use_container_width=True, hide_index=True)
    else:
        st.caption(empty)

def planned(title, body):
    st.info(f"**{title} — planned integration.** {body}")

# Sidebar
with st.sidebar:
    st.markdown("<div style='font-size:1.35rem;font-weight:800'>🛡️ Mini-VPN</div><div class='eyebrow'>ANALYST CONSOLE</div>", unsafe_allow_html=True)
    st.write("")
    st.caption("WORKSPACE")
    page = st.radio("Navigation", list(PAGES), format_func=lambda x:f"{PAGES[x]}   {x}",
                    label_visibility="collapsed")
    st.divider()
    st.caption("ENVIRONMENT")
    st.markdown("**Local laboratory**")
    st.caption("Phase 1 · Dashboard & API")
    st.write("")
    if st.button("↻  Refresh workspace", use_container_width=True):
        st.rerun()
    st.divider()
    st.markdown("<div class='subtle'>MINI-VPN PROJECT<br>Security analysis laboratory</div>", unsafe_allow_html=True)

health, health_err = fetch(get_health)
status, status_err = fetch(get_status)
traffic, traffic_err = fetch(get_traffic)
alerts, alerts_err = fetch(get_alerts)
errors = [e for e in [health_err,status_err,traffic_err,alerts_err] if e]
api_live = not errors

# API data wins; preview values are visibly labelled when API is unavailable.
using_preview = not api_live
if using_preview:
    status = status or PREVIEW["status"]
    traffic = traffic or PREVIEW["traffic"]
    alerts = alerts or PREVIEW["alerts"]

titles = {
"Overview":("Your security workspace","A clear view of the encrypted-traffic experiment, from collection to evaluation."),
"Performance":("Network performance","Understand the performance cost of tunnelling and traffic protection."),
"Traffic Dataset":("Traffic dataset","Prepare, inspect and label controlled encrypted-flow experiments."),
"AI Classification":("AI classification","Measure how accurately encrypted flows reveal application identity."),
"Countermeasures":("Countermeasure lab","Configure traffic protections and understand their performance trade-offs."),
"Evaluation & Reports":("Experiment evaluation","Compare privacy improvement against network overhead."),
"Event Logs":("Event timeline","Review notable system, tunnel and experiment events."),
}
headline, subtitle = titles[page]
st.markdown(f"<div class='eyebrow'>MINI-VPN / ANALYST WORKSPACE</div>", unsafe_allow_html=True)
st.markdown(f"<div class='hero'><div class='hero-kicker'>SECURITY ANALYSIS PLATFORM &nbsp; <span class='pill'>{'PREVIEW MODE' if using_preview else 'API CONNECTED'}</span></div><h1>{headline}</h1><p>{subtitle}</p></div>", unsafe_allow_html=True)

if using_preview:
    st.warning("Preview mode · The Flask API is not fully reachable. Example values below are illustrative only and are not live VPN measurements.")
else:
    st.success("Connected to the local Flask API. Check the backend's data source before treating measurements as live telemetry.")

if page == "Overview":
    st.markdown("<div class='section-head'>Experiment at a glance</div><div class='subtle'>A quick summary of the current laboratory session.</div>", unsafe_allow_html=True)
    m1,m2,m3,m4 = st.columns(4)
    m1.metric("VPN session", val(status,"vpn_status","status","state",default="—"))
    m2.metric("Connected clients", val(status,"connected_clients","clients_count",default="—"))
    m3.metric("Flows analysed", val(traffic,"total_flows","flow_count",default="—"))
    m4.metric("Security events", val(alerts,"total","count","alert_count",default="—"))
    st.write("")
    st.markdown("<div class='section-head'>Experiment workflow</div><div class='subtle'>The stages that take an Analyst from traffic generation to measurable privacy evaluation.</div>", unsafe_allow_html=True)
    steps=[("01","Generate traffic","Traffic generator"),("02","Build dataset","Capture · features · labels"),("03","Classify flows","Scikit-learn model"),("04","Apply protections","Padding · smoothing"),("05","Evaluate results","Privacy · overhead")]
    cols=st.columns(5)
    for col,(n,t,d) in zip(cols,steps):
        with col: st.markdown(f"<div class='step'><div class='step-no'>STEP {n}</div><div class='step-title'>{t}</div><div class='step-state'>{d}</div><div class='step-state'>◷ Planned</div></div>",unsafe_allow_html=True)
    st.write("")
    left,right=st.columns([1.25,1])
    with left:
        st.markdown("<div class='section-head'>Traffic snapshot</div>",unsafe_allow_html=True)
        q1,q2,q3=st.columns(3)
        q1.metric("Throughput",val(traffic,"throughput_mbps",default="—"),"Mbps" if val(traffic,"throughput_mbps") is not None else None)
        q2.metric("Latency",val(traffic,"latency_ms",default="—"),"ms" if val(traffic,"latency_ms") is not None else None)
        q3.metric("Packet loss",val(traffic,"packet_loss_percent",default="—"),"%" if val(traffic,"packet_loss_percent") is not None else None)
        st.markdown("<div class='panel'><b>Traffic volume</b><br><span class='subtle'>Reported by the Phase 1 traffic endpoint</span></div>",unsafe_allow_html=True)
        st.metric("Total transferred",val(traffic,"total_bytes","traffic_volume",default="—"))
    with right:
        st.markdown("<div class='section-head'>Recent security events</div>",unsafe_allow_html=True)
        rows=val(alerts,"alerts","items","results",default=[])
        if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
        else: st.info("No alert records returned by the API.")

elif page == "Performance":
    st.markdown("#### Key network indicators")
    c1,c2,c3=st.columns(3)
    c1.metric("Throughput",val(traffic,"throughput_mbps",default="—"),"Mbps" if val(traffic,"throughput_mbps") is not None else None)
    c2.metric("Latency",val(traffic,"latency_ms",default="—"),"ms" if val(traffic,"latency_ms") is not None else None)
    c3.metric("Packet loss",val(traffic,"packet_loss_percent",default="—"),"%" if val(traffic,"packet_loss_percent") is not None else None)
    planned("Direct vs VPN benchmark","A measurement runner must record both paths under matching test conditions before comparison charts can be populated.")
    st.markdown("#### Metrics returned by API"); table(traffic,"No performance payload is available.")

elif page == "Traffic Dataset":
    planned("Traffic generation and capture","The current API has no generation or capture endpoint. These controls will be connected once the traffic module and API contract are implemented.")
    c1,c2=st.columns(2)
    with c1:
        st.markdown("#### Dataset preparation")
        st.selectbox("Application category",["Web browsing","Video streaming","SSH / remote access","File transfer","Other controlled traffic"],disabled=True)
        st.number_input("Target flow count",min_value=1,max_value=10000,value=100,disabled=True)
        st.button("＋ Generate traffic",disabled=True,use_container_width=True)
    with c2:
        st.markdown("#### Dataset management")
        st.file_uploader("Import labelled CSV",type=["csv"],disabled=True)
        st.button("Download dataset",disabled=True,use_container_width=True)
    st.markdown("#### Flow records"); table(traffic,"Flow records will appear here after capture is implemented.")

elif page == "AI Classification":
    planned("Model training and prediction","The scikit-learn pipeline is a later integration. No training or prediction is executed by this frontend skeleton.")
    a,b,c=st.columns(3); a.metric("Model status","Not trained"); b.metric("Accuracy","—"); c.metric("Inference time","—")
    st.markdown("#### Classification workspace")
    st.selectbox("Model",["Random Forest","Other implemented model"],disabled=True)
    st.button("Train model",disabled=True)
    st.markdown("#### Evaluation outputs")
    x,y=st.columns(2)
    with x: st.markdown("**Confusion matrix**"); st.caption("Available after a real evaluation run.")
    with y: st.markdown("**Per-class precision / recall**"); st.caption("Available after a real evaluation run.")

elif page == "Countermeasures":
    planned("Protection controls","Controls are intentionally disabled until backend actions, validation and safe experiment boundaries are implemented.")
    a,b=st.columns(2)
    with a:
        st.markdown("#### Fixed-size padding")
        st.toggle("Enable padding",disabled=True)
        st.number_input("Target packet size (bytes)",min_value=64,value=1200,disabled=True)
        st.caption("Adds padding to reduce packet-size information leakage.")
    with b:
        st.markdown("#### Traffic smoothing")
        st.toggle("Enable traffic smoothing",disabled=True)
        st.slider("Smoothing intensity",1,10,5,disabled=True)
        st.caption("Changes timing patterns to reduce traffic-analysis signals.")
    st.warning("No network settings are modified by this prototype.")

elif page == "Evaluation & Reports":
    planned("Before / after experiment comparison","Results require stored baseline and countermeasure runs. The interface will not fabricate accuracy or overhead values.")
    st.markdown("#### Comparison dimensions")
    st.columns(4)[0].metric("Classification accuracy","—")
    st.columns(4)[1].metric("Throughput overhead","—")
    st.columns(4)[2].metric("Added latency","—")
    st.columns(4)[3].metric("Packet loss","—")
    st.markdown("#### Report contents")
    st.write("Experiment configuration · Dataset version · Model metrics · Countermeasure settings · Performance overhead · Timestamp")
    st.button("Generate experiment report",disabled=True)

elif page == "Event Logs":
    rows=val(alerts,"alerts","items","results",default=[])
    if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    else: st.info("No event records returned by the API.")
    planned("Full event stream","Authentication, tunnel lifecycle, invalid packet, keepalive and reconnection events will be supplied by the monitoring module.")

st.divider()
foot1,foot2=st.columns([3,1])
with foot1: st.caption("MINI-VPN · Analyst workspace · Local laboratory use")
with foot2: st.caption("Frontend skeleton · Phase 1")
