"""Mini-VPN client/server dashboard — frontend-only prototype.

All connection state and counters are simulated. No sockets, TUN device,
encryption, authentication, or VPN traffic is created by this UI.
"""
from __future__ import annotations

import streamlit as st

if "theme" not in st.session_state:
    st.session_state.theme = "Dark"
if "demo_connected" not in st.session_state:
    st.session_state.demo_connected = False
if "active_page" not in st.session_state:
    st.session_state.active_page = "Overview"

DARK = st.session_state.theme == "Dark"
if DARK:
    page_bg = "#0b1220"
    surface = "rgba(21, 33, 53, .76)"
    surface_solid = "#152135"
    text = "#e8eef8"
    muted = "#9aaac0"
    border = "rgba(148, 163, 184, .18)"
    accent = "#70a5ff"
    sidebar_bg = "rgba(18, 30, 49, .72)"
else:
    page_bg = "#f5f7fb"
    surface = "#ffffff"
    surface_solid = "#ffffff"
    text = "#1e293b"
    muted = "#64748b"
    border = "#e2e8f0"
    accent = "#2563eb"
    sidebar_bg = "#edf2f8"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
:root {{
  --vpn-bg:{page_bg}; --vpn-surface:{surface}; --vpn-solid:{surface_solid};
  --vpn-text:{text}; --vpn-muted:{muted}; --vpn-border:{border}; --vpn-accent:{accent};
}}
html, body, [class*="css"] {{ font-family:'DM Sans',sans-serif; }}
.stApp {{ background:var(--vpn-bg); color:var(--vpn-text); }}
.block-container {{ max-width:1450px; padding:2rem 2rem 3.5rem; }}
[data-testid="stAppViewContainer"] {{ background:var(--vpn-bg); }}
[data-testid="stHeader"] {{ background:transparent; }}
[data-testid="stSidebar"] {{
  background:{sidebar_bg};
  border-right:1px solid var(--vpn-border);
}}
[data-testid="stSidebar"] > div:first-child {{ padding:1.7rem 1.15rem; }}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] strong {{
  color:var(--vpn-text) !important;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] > div {{ gap:.45rem; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label {{
  border:1px solid transparent; border-radius:11px; padding:.62rem .75rem;
  color:var(--vpn-muted) !important; font-weight:600;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label p {{ color:inherit !important; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {{
  background:var(--vpn-surface); border-color:var(--vpn-border);
  color:var(--vpn-text) !important; box-shadow:0 2px 8px rgba(15,23,42,.04);
}}
[data-testid="stSidebar"] [data-testid="stRadio"] input {{ accent-color:var(--vpn-accent); }}
[data-testid="stMetric"] {{
  background:var(--vpn-surface); border:1px solid var(--vpn-border);
  padding:18px 20px; border-radius:15px;
  box-shadow:0 3px 12px rgba(15,23,42,.035);
}}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {{
  color:var(--vpn-muted) !important; font-weight:600 !important;
}}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] > div {{
  color:var(--vpn-text) !important; font-weight:750 !important;
}}
.stApp, .stApp p, .stApp label, .stApp [data-testid="stMarkdownContainer"] {{
  color:var(--vpn-text);
}}
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] p {{
  color:var(--vpn-muted) !important;
}}
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {{ color:var(--vpn-text) !important; }}

.panel {{
  background:var(--vpn-surface); border:1px solid var(--vpn-border);
  border-radius:16px; padding:18px 20px; min-height:125px;
  backdrop-filter:blur(14px); -webkit-backdrop-filter:blur(14px);
}}
.eyebrow {{ color:var(--vpn-muted); text-transform:uppercase; letter-spacing:.14em;
  font-size:.70rem; font-weight:800; }}
.muted {{ color:var(--vpn-muted); font-size:.88rem; }}
.hero {{
  padding:25px 28px; border-radius:18px; margin:12px 0 22px;
  background:linear-gradient(115deg,#14233f 0%,#1d3d70 58%,#2563eb 100%);
  border:1px solid rgba(255,255,255,.10);
}}
.hero h1, .hero h1 span, .hero [data-testid="stMarkdownContainer"] h1 {{
  color:#ffffff !important; -webkit-text-fill-color:#ffffff !important;
  font-size:2rem; font-weight:800; margin:.45rem 0 .7rem;
}}
.hero {{ color:#ffffff !important; }}
.hero p {{ color:#e6f0ff !important; }}
.hero .eyebrow {{ color:#dbeafe !important; }}
.hero p {{ color:#dbeafe; margin:0; }}
.hero .eyebrow {{ color:#bfdbfe; }}
.node {{
  text-align:center; background:var(--vpn-surface); border:1px solid var(--vpn-border);
  border-radius:14px; padding:20px 12px; min-height:110px;
}}
.node-title {{ font-size:1rem; font-weight:800; color:var(--vpn-text); }}
.node-sub {{ color:var(--vpn-muted); font-size:.78rem; margin-top:7px; }}
.tunnel {{
  text-align:center; color:var(--vpn-accent); font-size:.82rem; font-weight:700;
  padding-top:28px;
}}
.status-dot {{ display:inline-block; width:8px; height:8px; border-radius:50%;
  background:#22c55e; margin-right:7px; }}
div.stButton > button {{
  border-radius:11px; font-weight:650; min-height:2.7rem;
  border:1px solid var(--vpn-border) !important;
  background:var(--vpn-surface) !important;
  color:var(--vpn-text) !important;
  box-shadow:0 2px 8px rgba(15,23,42,.06);
}}
div.stButton > button p,
div.stButton > button span {{
  color:inherit !important; -webkit-text-fill-color:currentColor !important;
}}
div.stButton > button:hover {{
  border-color:var(--vpn-accent) !important;
  color:var(--vpn-accent) !important;
  background:var(--vpn-surface) !important;
}}
div.stButton > button[kind="primary"] {{
  background:#2563eb !important; border-color:#2563eb !important;
  color:#ffffff !important; -webkit-text-fill-color:#ffffff !important;
}}
div.stButton > button[kind="primary"]:hover {{
  background:#1d4ed8 !important; color:#ffffff !important;
}}
div.stButton > button:disabled {{
  color:#94a3b8 !important; background:#e9eef5 !important;
  border-color:#dbe3ed !important; opacity:1 !important;
}}
hr {{ border-color:var(--vpn-border); }}
.stTextInput input, .stNumberInput input {{
  background:var(--vpn-surface); color:var(--vpn-text);
  border-color:var(--vpn-border);
}}

</style>
""", unsafe_allow_html=True)

# Sidebar: text-only navigation with a restrained glass surface.
with st.sidebar:
    st.markdown("<div style='font-size:1.35rem;font-weight:800;letter-spacing:-.03em'>MINI-VPN</div>", unsafe_allow_html=True)
    st.markdown("<div class='eyebrow'>CLIENT / SERVER CONSOLE</div>", unsafe_allow_html=True)
    st.write("")
    st.markdown("<div class='eyebrow'>WORKSPACE</div>", unsafe_allow_html=True)
    st.session_state.active_page = st.radio(
        "Navigation",
        ["Overview", "Client", "Server", "Communication", "Settings"],
        label_visibility="collapsed",
        key="page_navigation",
    )
    st.divider()
    st.markdown("<div class='eyebrow'>ENVIRONMENT</div>", unsafe_allow_html=True)
    st.markdown("**Local demonstration**")
    st.caption("Frontend prototype · Simulated data")
    st.write("")
    if st.button("Reset demonstration", use_container_width=True):
        st.session_state.demo_connected = False
        st.rerun()

# Header and theme switch.
header_left, header_right = st.columns([5, 1])
with header_left:
    st.markdown("<div class='eyebrow'>VPN INFRASTRUCTURE / CLIENT ↔ SERVER</div>", unsafe_allow_html=True)
    st.markdown("## Client–Server dashboard")
with header_right:
    if st.button("☀ Light mode" if DARK else "☾ Dark mode", use_container_width=True):
        st.session_state.theme = "Light" if DARK else "Dark"
        st.rerun()

connected = st.session_state.demo_connected
state_label = "Connected (demo)" if connected else "Disconnected (demo)"
state_color = "#22c55e" if connected else "#f59e0b"

st.markdown(f"""
<div class="hero">
  <div class="eyebrow">VPN SESSION OVERVIEW</div>
  <h1>Client to server communication</h1>
  <p>Monitor the connection path and session information in one simple workspace.</p>
</div>
""", unsafe_allow_html=True)
st.caption("DEMO MODE — Every status, address, counter and action on this page is simulated. No real VPN connection is made.")

page = st.session_state.active_page

if page == "Overview":
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f"""<div class="panel"><div class="eyebrow">CLIENT STATUS</div>
        <div style="font-size:1.35rem;font-weight:800;margin-top:12px">{'Connected' if connected else 'Disconnected'}</div>
        <div class="muted">Virtual client · Demo state</div></div>""", unsafe_allow_html=True)
    with c2:
        st.markdown("""<div class="panel"><div class="eyebrow">SERVER STATUS</div>
        <div style="font-size:1.35rem;font-weight:800;margin-top:12px">Ready</div>
        <div class="muted">VPN server · Simulated</div></div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""<div class="panel"><div class="eyebrow">SESSION</div>
        <div style="font-size:1.35rem;font-weight:800;margin-top:12px">{'Active · 00:04:32' if connected else 'No active session'}</div>
        <div class="muted">Illustrative uptime only</div></div>""", unsafe_allow_html=True)

    st.write("")
    st.markdown("### Communication path")
    left, middle, right = st.columns([2, 1.25, 2])
    with left:
        st.markdown("""<div class="node"><div class="node-title">VPN Client</div>
        <div class="node-sub">Tunnel IP · 10.8.0.2</div><div class="node-sub">Local endpoint</div></div>""", unsafe_allow_html=True)
    with middle:
        st.markdown("<div class='tunnel'>ENCRYPTED UDP<br>──────────────▶<br><span class='muted'>Conceptual tunnel</span></div>", unsafe_allow_html=True)
    with right:
        st.markdown("""<div class="node"><div class="node-title">VPN Server</div>
        <div class="node-sub">Server address · 192.0.2.10:51820</div><div class="node-sub">Demo endpoint</div></div>""", unsafe_allow_html=True)

    st.write("")
    st.markdown("### Session activity")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Packets sent", "1,284" if connected else "0")
    m2.metric("Packets received", "1,196" if connected else "0")
    m3.metric("Data transferred", "2.8 MB" if connected else "0 MB")
    m4.metric("Latency", "8 ms" if connected else "—")
    st.write("")
    st.markdown("### Demo controls")
    a, b, note = st.columns([1, 1, 3])
    with a:
        if st.button("Connect (demo)", type="primary", disabled=connected, use_container_width=True):
            st.session_state.demo_connected = True
            st.rerun()
    with b:
        if st.button("Disconnect", disabled=not connected, use_container_width=True):
            st.session_state.demo_connected = False
            st.rerun()
    with note:
        st.caption("These controls only switch the displayed demo state. They do not start or stop a tunnel.")

elif page == "Client":
    st.markdown("### VPN client")
    st.markdown("Details shown here are placeholders for the future client implementation.")
    a, b = st.columns(2)
    with a:
        st.markdown("<div class='panel'><div class='eyebrow'>CLIENT CONFIGURATION</div><h3>Local client</h3><p class='muted'>Tunnel interface: tun0 (planned)</p><p class='muted'>Tunnel IP: 10.8.0.2</p><p class='muted'>Transport: UDP</p></div>", unsafe_allow_html=True)
    with b:
        st.markdown(f"<div class='panel'><div class='eyebrow'>CLIENT STATE</div><h3>{'Connected (demo)' if connected else 'Disconnected (demo)'}</h3><p class='muted'>No local interface is created by this prototype.</p><p class='muted'>No keys or credentials are loaded.</p></div>", unsafe_allow_html=True)

elif page == "Server":
    st.markdown("### VPN server")
    a, b = st.columns(2)
    with a:
        st.markdown("<div class='panel'><div class='eyebrow'>SERVER CONFIGURATION</div><h3>Demo server</h3><p class='muted'>Address: 192.0.2.10</p><p class='muted'>Port: 51820 / UDP</p><p class='muted'>Status: Ready (simulated)</p></div>", unsafe_allow_html=True)
    with b:
        st.markdown("<div class='panel'><div class='eyebrow'>SERVER ROLE</div><h3>Waiting for client</h3><p class='muted'>The actual UDP listener and peer handling will be implemented in a later networking milestone.</p></div>", unsafe_allow_html=True)

elif page == "Communication":
    st.markdown("### Communication monitor")
    st.caption("Illustrative values only. This page does not capture or transmit packets.")
    m1, m2, m3 = st.columns(3)
    m1.metric("Packets sent", "1,284" if connected else "0")
    m2.metric("Packets received", "1,196" if connected else "0")
    m3.metric("Round-trip latency", "8 ms" if connected else "—")
    st.markdown("#### Recent activity")
    if connected:
        st.dataframe([
            {"Time": "09:42:18", "Direction": "Client → Server", "Type": "Data packet", "Status": "Demo"},
            {"Time": "09:42:17", "Direction": "Server → Client", "Type": "Response", "Status": "Demo"},
            {"Time": "09:42:16", "Direction": "Client → Server", "Type": "Keepalive", "Status": "Demo"},
        ], use_container_width=True, hide_index=True)
    else:
        st.info("No session is active in the demonstration. Select Connect (demo) on the Overview page to display sample activity.")

elif page == "Settings":
    st.markdown("### Settings")
    st.markdown("#### Display")
    st.write(f"Current appearance: **{st.session_state.theme}**")
    st.caption("Use the theme button in the top-right corner to switch appearance.")
    st.markdown("#### Future client/server configuration")
    st.text_input("Server host", value="192.0.2.10", disabled=True)
    st.number_input("Server UDP port", min_value=1, max_value=65535, value=51820, disabled=True)
    st.text_input("Client tunnel address", value="10.8.0.2/24", disabled=True)
    st.caption("Configuration controls are placeholders and cannot change network settings.")

st.divider()
st.caption("MINI-VPN · Client–Server dashboard · Frontend-only prototype · Simulated values")
