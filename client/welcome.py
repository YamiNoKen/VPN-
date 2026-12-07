"""Mini-VPN welcome page."""

from __future__ import annotations

import streamlit as st

if "home_theme" not in st.session_state:
    st.session_state.home_theme = "Dark"

dark = st.session_state.home_theme == "Dark"
if dark:
    bg = "#0b1220"
    text = "#e8eef8"
    muted = "#a8b6ca"
    panel = "rgba(22, 36, 58, .68)"
    border = "rgba(148, 163, 184, .20)"
    button_bg = "#2563eb"
    button_text = "#ffffff"
else:
    bg = "#f3f6fb"
    text = "#17243a"
    muted = "#64748b"
    panel = "rgba(255, 255, 255, .72)"
    border = "rgba(100, 116, 139, .22)"
    button_bg = "#2563eb"
    button_text = "#ffffff"

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
    :root {{
      --home-bg: {bg}; --home-text: {text}; --home-muted: {muted};
      --home-panel: {panel}; --home-border: {border};
    }}
    html, body, [class*="css"] {{ font-family: 'DM Sans', sans-serif; }}
    .stApp {{ background: var(--home-bg); color: var(--home-text); }}
    .block-container {{ max-width: 1120px; padding-top: 2rem; padding-bottom: 4rem; }}
    .topbar {{
      display:flex; align-items:center; justify-content:space-between;
      padding: 13px 18px; border:1px solid var(--home-border);
      border-radius:15px; background:var(--home-panel);
      backdrop-filter:blur(18px); -webkit-backdrop-filter:blur(18px);
    }}
    .brand {{ font-size:1.05rem; font-weight:800; letter-spacing:-.03em; }}
    .brand span {{ color:#60a5fa; }}
    .topnote {{ color:var(--home-muted); font-size:.82rem; }}
    .hero {{
      margin-top: 26px; padding: clamp(30px, 6vw, 68px);
      border-radius:24px; color:white;
      background:linear-gradient(118deg,#12213c 0%,#1d3e70 58%,#2563eb 100%);
      border:1px solid rgba(255,255,255,.14);
      box-shadow:0 24px 70px rgba(15,35,70,.20);
    }}
    .eyebrow {{ color:#bfdbfe; text-transform:uppercase; letter-spacing:.16em;
      font-size:.72rem; font-weight:800; }}
    .hero h1 {{ color:white; font-size:clamp(2.25rem,5vw,4rem);
      line-height:1.08; letter-spacing:-.055em; margin:18px 0 14px; }}
    .hero p {{ color:#dbeafe; font-size:1.08rem; max-width:650px; line-height:1.7; }}
    .glass-card {{
      margin-top:22px; padding:24px; border-radius:18px;
      background:var(--home-panel); border:1px solid var(--home-border);
      backdrop-filter:blur(18px); -webkit-backdrop-filter:blur(18px);
      min-height:190px;
    }}
    .glass-card h3 {{ color:var(--home-text); margin:8px 0; }}
    .glass-card p {{ color:var(--home-muted); line-height:1.6; }}
    .card-label {{ color:#60a5fa; text-transform:uppercase; letter-spacing:.12em;
      font-size:.7rem; font-weight:800; }}
    .footer {{ color:var(--home-muted); text-align:center; font-size:.8rem; margin-top:36px; }}
    div.stButton > button, div[data-testid="stPageLink"] a {{
      border-radius:11px; font-weight:700; min-height:2.8rem;
    }}
    div[data-testid="stPageLink"] {{
      margin: 14px 0 0 8px;
      padding: 6px 8px 10px;
    }}
    div[data-testid="stPageLink"] a {{
      display: inline-flex; align-items: center; justify-content: center;
      min-height: 52px; border-radius: 12px;
      background: {button_bg} !important; color: {button_text} !important;
      border: 1px solid rgba(255,255,255,.12) !important;
      padding: 14px 24px !important; text-decoration: none;
      font-weight: 750; box-shadow: 0 8px 20px rgba(37,99,235,.22);
    }}
    div[data-testid="stPageLink"] a span,
    div[data-testid="stPageLink"] a p,
    div[data-testid="stPageLink"] a svg {{
      color: {button_text} !important; fill: {button_text} !important;
    }}
    div[data-testid="stPageLink"] a:hover {{
      background: #1d4ed8 !important; color: #ffffff !important;
      transform: translateY(-1px);
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

left, right = st.columns([5, 1])
with left:
    st.markdown(
        "<div class='topbar'><div class='brand'>MINI<span>·</span>VPN LAB</div>"
        "<div class='topnote'>CLIENT / SERVER PROTOTYPE</div></div>",
        unsafe_allow_html=True,
    )
with right:
    if st.button("☀ Light" if dark else "☾ Dark", use_container_width=True):
        st.session_state.home_theme = "Light" if dark else "Dark"
        st.rerun()

st.markdown(
    """
    <section class="hero">
      <div class="eyebrow">A simple, secure-networking learning lab</div>
      <h1>Welcome to<br>Mini‑VPN Lab.</h1>
      <p>Explore the foundations of client–server communication through a
      clean, interactive workspace. Start with the dashboard and follow the
      project as its networking features take shape.</p>
    </section>
    """,
    unsafe_allow_html=True,
)

st.write("")
st.markdown("### Your workspace")
card, details = st.columns([1.15, 1], gap="large")
with card:
    st.markdown(
        """
        <div class="glass-card">
          <div class="card-label">MAIN WORKSPACE</div>
          <h3>Client ↔ Server Dashboard</h3>
          <p>View the client and server states, explore the conceptual UDP
          tunnel, and inspect the communication demo in one place.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link(
        "app.py",
        label="Open dashboard  →",
        help="Go to the client/server dashboard.",
    )
with details:
    st.markdown(
        """
        <div class="glass-card">
          <div class="card-label">PROJECT STATUS</div>
          <h3>Frontend prototype</h3>
          <p>The current dashboard uses clearly labelled demonstration data.
          Real networking, authentication, encryption, and TUN integration
          are future implementation steps.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    "<div class='footer'>MINI‑VPN LAB · Educational prototype · No real VPN tunnel is active</div>",
    unsafe_allow_html=True,
)
