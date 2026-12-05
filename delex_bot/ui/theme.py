"""Streamlit CSS theme and reusable UI formatting helpers."""

import streamlit as st

THEME = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"]{font-family:Inter,sans-serif}
.stApp{background:#070d18;color:#e7edf7}
[data-testid="stHeader"]{background:rgba(7,13,24,.94)}
.block-container{max-width:1750px;padding-top:1rem;padding-bottom:2rem}
h1,h2,h3,h4{color:#f6f9ff!important;letter-spacing:-.025em}
p,label,[data-testid="stWidgetLabel"] p,.stMarkdown{color:#d4deed}
label,[data-testid="stWidgetLabel"] p{font-size:14px!important}
.metric-icon{font-size:19px;margin-right:6px}
.value-positive{color:#35d399!important}.value-negative{color:#fb7185!important}.value-neutral{color:#e6edf7!important}
.metric-card{background:linear-gradient(145deg,#14243a,#0d1727);border:1px solid #253953;border-radius:14px;padding:14px 16px;min-height:96px;box-shadow:0 4px 18px #0002}
.metric-card .metric-label{color:#9eafc7;font-size:13px;margin-bottom:9px}
.metric-card .metric-value{font-size:22px;font-weight:780;letter-spacing:-.025em}
div[data-testid="stMetric"]{background:linear-gradient(145deg,#14243a,#0d1727);border:1px solid #253953;padding:13px 15px;border-radius:14px}
div[data-testid="stMetricLabel"]{color:#9eafc7;font-size:.82rem}
div[data-testid="stMetricValue"]{color:#f3f7ff;font-size:1.4rem}
div[data-testid="stTabs"] button{color:#9eafc7;font-weight:650;padding:12px 16px}
div[data-testid="stTabs"] button[aria-selected="true"]{color:#60a5fa;border-bottom-color:#3b82f6}
.stButton button,.stDownloadButton button{border-radius:10px;font-weight:700;font-size:14px;min-height:2.55rem}
div[data-testid="stDataFrame"]{border:1px solid #253953;border-radius:11px;overflow:hidden}
.pill{display:inline-block;border-radius:999px;padding:5px 11px;font-size:.74rem;font-weight:750;letter-spacing:.03em}
.pill-green{background:#103b31;color:#45d6a0;border:1px solid #17694f}
.pill-amber{background:#3a2b12;color:#f6c76b;border:1px solid #73521e}
.pill-red{background:#421e28;color:#ff8794;border:1px solid #783342}
.panel-card{background:linear-gradient(145deg,#111e30,#0d1727);border:1px solid #263b57;border-radius:15px;padding:14px 16px}
.panel-heading{font-size:1rem;font-weight:750;color:#f0f5fd;margin-bottom:8px}
.subtle{color:#91a3bc;font-size:.82rem}
.strategy-banner{display:flex;align-items:center;gap:14px;padding:15px 18px;margin:8px 0 16px;border:1px solid #24466d;border-radius:14px;background:linear-gradient(110deg,#102744,#101d30 65%,#102b35)}
.strategy-icon{font-size:1.8rem;background:#173b61;padding:9px 12px;border-radius:12px}
.strategy-kicker{font-weight:800;letter-spacing:.07em;color:#eaf4ff;font-size:1rem}
.strategy-sub{font-size:.78rem;color:#9eb3ce;margin-top:3px}
.state-pill{margin-left:auto;background:#123b32;color:#5ee3b0;border:1px solid #1b765c;padding:6px 11px;border-radius:99px;font-size:.72rem;font-weight:800}
.profit-footer{display:flex;justify-content:space-between;align-items:center;background:linear-gradient(90deg,#102c2b,#12233a);border:1px solid #1d6954;border-radius:10px;padding:12px 14px;margin-top:8px;color:#a9c8c2;font-size:.74rem;font-weight:700}
.profit-footer strong{font-size:1.1rem}
.empty-chart{height:310px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:#9eb3ce;background:linear-gradient(145deg,#101d30,#0d1a2c);border-radius:10px}
.empty-chart b{color:#e6edf7;margin-top:10px}.empty-chart p{font-size:.8rem;max-width:260px;color:#91a3bc}
div[data-testid="stAlert"]{border-radius:11px}
hr{border-color:#253953}
.stApp{background:radial-gradient(ellipse at 12% 0%,#14243b 0%,#09111e 38%,#070d18 76%);}
.block-container{max-width:1680px;padding-top:1.35rem;padding-left:clamp(1rem,2.5vw,2.6rem);padding-right:clamp(1rem,2.5vw,2.6rem)}
[data-testid="stTabs"]{background:rgba(12,22,36,.78);border:1px solid #223650;border-radius:15px;padding:5px 8px;margin:12px 0 16px}
[data-testid="stTabs"] button{border-radius:10px!important;padding:10px 14px!important;transition:all .18s ease}
[data-testid="stTabs"] button[aria-selected="true"]{background:#173455;color:#e8f3ff!important;border-bottom:0!important;box-shadow:inset 0 0 0 1px #2e5d8a}
.metric-card{background:linear-gradient(145deg,rgba(23,39,61,.96),rgba(11,21,35,.98));border-color:#2b405c;border-radius:16px;padding:15px 17px;min-height:104px;box-shadow:0 7px 24px rgba(0,0,0,.15)}
.metric-card .metric-label{display:flex;align-items:center;color:#a8bad2;font-size:.79rem;font-weight:650;letter-spacing:.025em}
.metric-card .metric-value{font-size:clamp(1.05rem,1.6vw,1.45rem);line-height:1.25;margin-top:2px;overflow-wrap:anywhere}
div[data-testid="stMetric"]{border-radius:15px;background:linear-gradient(145deg,#17283f,#0c1727);border-color:#2a405d;box-shadow:0 6px 20px rgba(0,0,0,.12)}
.strategy-banner{border-radius:16px;padding:16px 18px;background:linear-gradient(110deg,#142d49,#101c2e 62%,#102a31);border-color:#2c4e73;box-shadow:0 5px 20px rgba(0,0,0,.12)}
.state-pill{white-space:nowrap}
.panel-card{border-radius:16px}
.stButton button,.stDownloadButton button{border-radius:11px;transition:transform .12s ease,filter .12s ease}
.stButton button:hover,.stDownloadButton button:hover{filter:brightness(1.08);transform:translateY(-1px)}
[data-testid="stDataFrame"],[data-testid="stTable"]{border-radius:13px}
[data-testid="stAlert"]{border:1px solid rgba(120,150,190,.2);box-shadow:0 3px 15px rgba(0,0,0,.08)}
@media (max-width:900px){.block-container{padding-top:.8rem;padding-left:.8rem;padding-right:.8rem}.metric-card{padding:12px;min-height:88px}.metric-card .metric-value{font-size:1.05rem}.strategy-banner{padding:12px;gap:8px}.strategy-kicker{font-size:.88rem}.strategy-sub{font-size:.72rem}.state-pill{font-size:.65rem;padding:5px 8px}[data-testid="stTabs"]{overflow-x:auto}[data-testid="stTabs"] button{padding:8px 9px!important;font-size:.78rem}}
@media (max-width:520px){.block-container{padding-left:.55rem;padding-right:.55rem}.metric-card .metric-label{font-size:.7rem}.metric-card .metric-value{font-size:.95rem}.strategy-icon{font-size:1.3rem;padding:7px}.state-pill{margin-left:0}.stButton button,.stDownloadButton button{min-height:2.35rem;font-size:.78rem}}
.brand-header{display:flex;align-items:center;gap:14px;padding:15px 18px;border:1px solid #263f5e;border-radius:18px;background:linear-gradient(110deg,rgba(19,39,65,.98),rgba(12,22,37,.98));box-shadow:0 8px 28px rgba(0,0,0,.18)}
.brand-mark{width:44px;height:44px;display:flex;align-items:center;justify-content:center;border-radius:13px;background:linear-gradient(145deg,#2563eb,#0f3c70);font-size:1.3rem;font-weight:900;color:white;box-shadow:0 4px 16px #2563eb33}
.brand-name{font-size:1.18rem;font-weight:850;letter-spacing:.08em;color:#f3f8ff}.brand-sub{font-size:.72rem;color:#9fb5d1;letter-spacing:.06em;margin-top:3px}
.header-right{margin-left:auto;text-align:right}.header-time{color:#a9bdd7;font-size:.78rem;margin-top:7px}
.overview-strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:12px 0 4px}
.overview-tile{border:1px solid #263b56;background:linear-gradient(145deg,#14253b,#0b1728);border-radius:13px;padding:11px 14px}
.overview-label{font-size:.7rem;color:#91a8c5;text-transform:uppercase;letter-spacing:.08em}.overview-value{font-size:1rem;font-weight:800;color:#edf5ff;margin-top:5px}
@media(max-width:700px){.brand-header{align-items:flex-start;padding:12px}.brand-mark{width:36px;height:36px}.brand-name{font-size:1rem}.brand-sub{font-size:.62rem}.header-right{font-size:.7rem}.overview-strip{grid-template-columns:repeat(2,minmax(0,1fr))}}
.block-container{padding-bottom:2rem}
[data-testid="stVerticalBlock"]{gap:.72rem}
[data-testid="stHorizontalBlock"]{gap:clamp(.55rem,1.15vw,1rem)}
[data-testid="stMarkdownContainer"] p{line-height:1.48;margin-bottom:.38rem}
[data-testid="stMarkdownContainer"] h3,[data-testid="stMarkdownContainer"] h4{line-height:1.25;margin-top:.45rem;margin-bottom:.45rem}
.closed-summary{padding:16px 18px;border:1px solid #285276;border-radius:15px;background:linear-gradient(110deg,#142c47,#102032 65%,#10302f);margin:8px 0 12px}
.closed-summary-title{font-weight:850;letter-spacing:.045em;color:#e8f3ff;font-size:1rem;line-height:1.35}
.closed-summary-sub{color:#a9bdd6;font-size:.82rem;line-height:1.5;margin-top:6px}
.closed-summary-pnl{font-size:1.55rem;font-weight:850;margin-top:10px;line-height:1.25}
.closed-summary-result{font-size:.72rem;vertical-align:middle;padding:4px 8px;border-radius:99px;background:#173347;color:#c5d7e9;letter-spacing:.04em}
.control-button-offset{height:27px}
.stButton button,.stDownloadButton button{padding-left:1rem!important;padding-right:1rem!important}
@media(max-width:760px){.closed-summary{padding:12px}.closed-summary-title{font-size:.88rem}.closed-summary-sub{font-size:.75rem}.closed-summary-pnl{font-size:1.25rem}.control-button-offset{height:0}}
</style>"""


def value_class(value):
    try:
        return "value-negative" if float(value) < 0 else "value-positive" if float(value) > 0 else "value-neutral"
    except (TypeError, ValueError):
        return "value-neutral"


def metric_card(label, value, icon=""):
    cls = value_class(value) if isinstance(value, (int, float)) else (
        "value-negative" if isinstance(value, str) and value.strip().startswith("-$") else
        "value-positive" if isinstance(value, str) and value.strip().startswith(("+$", "$")) else
        "value-neutral"
    )
    st.markdown(
        f"<div class='metric-card'><div class='metric-label'><span class='metric-icon'>{icon}</span>{label}</div>"
        f"<div class='metric-value {cls}'>{value}</div></div>",
        unsafe_allow_html=True,
    )


def color_money_table(df):
    def color_cell(v):
        if isinstance(v, str) and "$" in v:
            return "color: #fb7185; font-weight:600" if v.strip().startswith("-") else "color: #35d399; font-weight:600"
        return ""
    return df.style.map(color_cell)
