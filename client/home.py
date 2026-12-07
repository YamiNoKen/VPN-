"""Mini-VPN public landing page.

This is the application's first screen. It introduces the two project roles and
routes analysts to the existing Analyst console. It does not claim that a real
VPN tunnel is active.
"""
from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="Mini-VPN | Secure Network Lab",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');
    :root { --ink:#10213b; --muted:#64748b; --blue:#2563eb; --line:#e5edf7; }
    html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
    .stApp { background:#f6f9fe; color:var(--ink); }
    .block-container { max-width:1240px; padding-top:1.2rem; padding-bottom:3rem; }
    header[data-testid="stHeader"] { background:transparent; }
    .topbar { display:flex; align-items:center; justify-content:space-between; padding:8px 0 24px; }
    .brand { display:flex; align-items:center; gap:11px; color:#10213b; font-weight:800; font-size:1.08rem; }
    .brand-mark { display:grid; place-items:center; width:38px; height:38px; border-radius:12px;
                  color:white; background:linear-gradient(145deg,#2563eb,#0f3e9e); font-size:1.15rem; }
    .top-note { color:#64748b; font-size:.83rem; font-weight:600; }
    .hero { position:relative; overflow:hidden; border-radius:26px; padding:54px 54px 48px;
            background:radial-gradient(circle at 84% 12%,rgba(96,165,250,.35),transparent 29%),
                       linear-gradient(120deg,#0c1d38 0%,#123d79 57%,#1d5bc1 100%);
            color:white; box-shadow:0 22px 55px rgba(22,65,130,.16); }
    .hero:after { content:""; position:absolute; width:310px; height:310px; right:-75px; bottom:-190px;
                  border:1px solid rgba(255,255,255,.17); border-radius:50%;
                  box-shadow:0 0 0 35px rgba(255,255,255,.035),0 0 0 75px rgba(255,255,255,.025); }
    .eyebrow { text-transform:uppercase; letter-spacing:.16em; font-size:.72rem; font-weight:800;
               color:#a9caff; margin-bottom:17px; }
    .hero h1 { font-family:'Space Grotesk',sans-serif; font-size:clamp(2.45rem,5vw,4.2rem);
               line-height:1.04; letter-spacing:-.045em; color:white; max-width:760px; margin:0 0 18px; }
    .hero p { color:#d5e5ff; font-size:1.05rem; line-height:1.75; max-width:690px; margin:0; }
    .hero-pills { display:flex; flex-wrap:wrap; gap:9px; margin-top:27px; }
    .pill { border:1px solid rgba(255,255,255,.23); background:rgba(255,255,255,.09);
            border-radius:99px; padding:7px 12px; color:#eff6ff; font-size:.78rem; font-weight:600; }
    .section-kicker { color:#2563eb; text-transform:uppercase; letter-spacing:.14em;
                      font-size:.7rem; font-weight:800; margin:0 0 8px; }
    .section-title { font-family:'Space Grotesk',sans-serif; font-size:1.8rem; letter-spacing:-.035em;
                     color:#10213b; font-weight:700; margin:0 0 8px; }
    .section-copy { color:#64748b; font-size:.96rem; line-height:1.65; margin:0; }
    .role-card { background:white; border:1px solid #e5edf7; border-radius:20px; padding:25px 25px 22px;
                 min-height:260px; box-shadow:0 8px 28px rgba(15,35,70,.045); }
    .role-icon { display:grid; place-items:center; width:48px; height:48px; border-radius:15px;
                 background:#edf4ff; font-size:1.4rem; margin-bottom:17px; }
    .role-card h3 { color:#10213b; font-family:'Space Grotesk',sans-serif; font-size:1.24rem;
                    margin:0 0 8px; }
    .role-card p { color:#64748b; font-size:.91rem; line-height:1.65; min-height:72px; }
    .role-tag { color:#2563eb; font-size:.75rem; font-weight:800; letter-spacing:.08em;
                text-transform:uppercase; }
    .feature { background:white; border:1px solid #e5edf7; border-radius:16px; padding:18px 19px; height:100%; }
    .feature strong { display:block; color:#10213b; margin:8px 0 5px; font-size:.94rem; }
    .feature span { color:#64748b; font-size:.84rem; line-height:1.55; }
    .feature-icon { font-size:1.25rem; }
    .flow { background:#eef4fc; border:1px solid #e1eaf6; border-radius:18px; padding:22px 24px; }
    .flow-step { color:#17365f; font-weight:700; font-size:.9rem; }
    .flow-num { display:inline-grid; place-items:center; width:27px; height:27px; border-radius:50%;
                background:#dbeafe; color:#1d4ed8; font-size:.78rem; margin-right:8px; }
    .foot { border-top:1px solid #e3ebf5; margin-top:42px; padding-top:20px; color:#8190a5;
            font-size:.78rem; display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap; }
    div[data-testid="stPageLink"] a { border-radius:11px; font-weight:700; }
    .stButton > button { border-radius:11px; font-weight:700; }
    @media(max-width:700px) { .hero { padding:34px 25px; } .hero h1 { font-size:2.55rem; } }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="topbar">
      <div class="brand"><div class="brand-mark">⌁</div><span>MINI-VPN <span style="color:#2563eb">LAB</span></span></div>
      <div class="top-note">SECURE NETWORK · ANALYSIS · LEARNING</div>
    </div>
    <section class="hero">
      <div class="eyebrow">A practical VPN security environment</div>
      <h1>Take control of your network security.</h1>
      <p>Explore a secure-tunnelling workflow and understand what happens across your network.
         Connect as a user or enter the analyst workspace to inspect traffic, investigate alerts,
         and evaluate defensive measures.</p>
      <div class="hero-pills">
        <span class="pill">◈ Encrypted communication</span>
        <span class="pill">◎ Traffic visibility</span>
        <span class="pill">⌁ Security analysis</span>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

st.write("")
st.write("")
st.markdown(
    """
    <div class="section-kicker">Choose your workspace</div>
    <div class="section-title">Where would you like to go?</div>
    <p class="section-copy">The platform has two roles, each with a focused experience.</p>
    """,
    unsafe_allow_html=True,
)
st.write("")

left, right = st.columns(2, gap="large")
with left:
    st.markdown(
        """
        <div class="role-card">
          <div class="role-icon">🔐</div>
          <div class="role-tag">For VPN users</div>
          <h3>User workspace</h3>
          <p>Prepare a VPN session, follow the connection workflow, and review your
             secure-session information from the user side.</p>
          <span style="color:#94a3b8;font-size:.8rem;font-weight:700">USER CLIENT · IN DEVELOPMENT</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.button("User workspace · coming soon", key="user_soon", disabled=True, use_container_width=True)
with right:
    st.markdown(
        """
        <div class="role-card">
          <div class="role-icon">📊</div>
          <div class="role-tag">For security analysts</div>
          <h3>Analyst console</h3>
          <p>Inspect traffic metrics, review security events, explore classification,
             and evaluate countermeasure experiments in one workspace.</p>
          <span style="color:#2563eb;font-size:.8rem;font-weight:700">DASHBOARD AVAILABLE</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("app.py", label="Enter Analyst console", icon="📈", use_container_width=True)

st.write("")
st.write("")
st.markdown(
    """
    <div class="section-kicker">Inside the lab</div>
    <div class="section-title">One environment. A clearer security picture.</div>
    <p class="section-copy">A guided workspace for understanding network behaviour and defensive decisions.</p>
    """,
    unsafe_allow_html=True,
)
st.write("")
features = st.columns(4, gap="medium")
items = [
    ("🛰️", "Traffic insights", "Understand traffic patterns and key performance indicators."),
    ("🧠", "Threat analysis", "Explore classification results and suspicious behaviour."),
    ("🛡️", "Defensive actions", "Review countermeasures and their intended effects."),
    ("🧾", "Experiment reports", "Compare outcomes and document what the lab demonstrates."),
]
for col, (icon, title, desc) in zip(features, items):
    with col:
        st.markdown(
            f'<div class="feature"><div class="feature-icon">{icon}</div><strong>{title}</strong><span>{desc}</span></div>',
            unsafe_allow_html=True,
        )

st.write("")
st.markdown(
    """
    <div class="flow">
      <div class="section-kicker">How the analyst workflow fits together</div>
      <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-top:12px">
        <span class="flow-step"><span class="flow-num">1</span>Generate traffic</span>
        <span style="color:#9aabc1">→</span>
        <span class="flow-step"><span class="flow-num">2</span>Capture & label</span>
        <span style="color:#9aabc1">→</span>
        <span class="flow-step"><span class="flow-num">3</span>Analyse</span>
        <span style="color:#9aabc1">→</span>
        <span class="flow-step"><span class="flow-num">4</span>Evaluate defence</span>
      </div>
    </div>
    <div class="foot">
      <span>MINI-VPN LAB · Educational cybersecurity prototype</span>
      <span>Local laboratory use · No production VPN service is provided</span>
    </div>
    """,
    unsafe_allow_html=True,
)
