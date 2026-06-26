"""Civic Foresight — polished Streamlit command centre."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.map_view import CATEGORY_COLORS, MAP_STYLES, render_city_map, render_map_legend
from engine.assistant import SUGGESTED_PROMPTS, assistant_reply
from engine.data_loader import load_data
from engine.district_images import get_district_image
from engine.pipeline import analyze_districts, get_district_memo, query_districts

GAP_COLS = ["healthcare_gap", "education_gap", "mobility_gap", "retail_gap", "community_gap"]
GAP_LABELS = ["Healthcare", "Education", "Mobility", "Retail", "Community"]
GAP_COLORS = ["#ff6b6b", "#ffd166", "#06d6a0", "#4cc9f0", "#a78bfa"]

PRESETS = [
    ("🔥 Overall risk", "show districts at highest risk"),
    ("🏥 Healthcare", "healthcare crisis districts"),
    ("🚌 Mobility", "mobility and transit risk"),
    ("📈 Inflow pressure", "population inflow and rent pressure"),
    ("🎓 Education", "education and school capacity risk"),
]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;1,9..40,400&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
#MainMenu, footer, header { visibility: hidden; }
.hero {
    background: linear-gradient(135deg, #0d1424 0%, #121826 45%, #0a1628 100%);
    border: 1px solid rgba(0, 212, 170, 0.25);
    border-radius: 16px;
    padding: 1.75rem 2rem 1.5rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35);
}
.hero-badge {
    display: inline-block;
    background: rgba(0, 212, 170, 0.12);
    color: #00d4aa;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 0.35rem 0.75rem;
    border-radius: 999px;
    border: 1px solid rgba(0, 212, 170, 0.35);
    margin-bottom: 0.75rem;
}
.hero h1 {
    font-size: 2.1rem;
    font-weight: 700;
    margin: 0 0 0.4rem 0;
    background: linear-gradient(90deg, #ffffff 0%, #00d4aa 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero p { color: #94a3b8; font-size: 1rem; margin: 0; line-height: 1.55; max-width: 52rem; }
.kpi-card {
    background: #121826;
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 12px;
    padding: 1rem 1.1rem;
    height: 100%;
}
.kpi-label {
    color: #64748b; font-size: 0.72rem; font-weight: 600;
    text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 0.35rem;
}
.kpi-value { color: #f1f5f9; font-size: 1.65rem; font-weight: 700; }
.kpi-sub { color: #64748b; font-size: 0.78rem; margin-top: 0.25rem; }
.district-card {
    background: #121826;
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 12px;
    padding: 0.85rem 1rem;
    margin-bottom: 0.55rem;
}
.district-card.active { border-color: #00d4aa; box-shadow: 0 0 0 1px rgba(0, 212, 170, 0.2); }
.district-name { color: #f8fafc; font-weight: 600; font-size: 0.95rem; }
.district-meta { color: #64748b; font-size: 0.78rem; margin-top: 0.2rem; }
.risk-pill {
    display: inline-block; padding: 0.2rem 0.55rem; border-radius: 999px;
    font-size: 0.68rem; font-weight: 700;
}
.risk-critical { background: rgba(239,68,68,0.2); color: #fca5a5; }
.risk-high { background: rgba(249,115,22,0.2); color: #fdba74; }
.risk-elevated { background: rgba(234,179,8,0.2); color: #fde047; }
.risk-stable { background: rgba(34,197,94,0.2); color: #86efac; }
.rx-card {
    background: linear-gradient(135deg, rgba(0,212,170,0.08) 0%, rgba(0,212,170,0.02) 100%);
    border: 1px solid rgba(0, 212, 170, 0.3);
    border-radius: 14px;
    padding: 1.25rem 1.35rem;
    margin: 0.75rem 0 1rem;
}
.rx-title {
    color: #00d4aa; font-size: 0.72rem; font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 0.5rem;
}
.rx-action { color: #f1f5f9; font-size: 1.05rem; font-weight: 600; line-height: 1.45; }
.rx-meta { color: #94a3b8; font-size: 0.85rem; margin-top: 0.65rem; }
.score-row { margin-bottom: 0.55rem; }
.score-label { color: #94a3b8; font-size: 0.78rem; display: flex; justify-content: space-between; }
.score-bar-bg { background: rgba(255,255,255,0.06); border-radius: 999px; height: 8px; margin-top: 0.25rem; overflow: hidden; }
.score-bar-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #00d4aa, #4cc9f0); }
.sidebar-title {
    color: #64748b; font-size: 0.7rem; font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.12em; margin-bottom: 0.5rem;
}
.chat-user {
    background: rgba(0,212,170,0.12);
    border: 1px solid rgba(0,212,170,0.25);
    border-radius: 12px 12px 4px 12px;
    padding: 0.75rem 1rem;
    margin: 0.5rem 0 0.5rem 2rem;
    color: #e2e8f0;
    font-size: 0.9rem;
}
.chat-bot {
    background: #121826;
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px 12px 12px 4px;
    padding: 0.75rem 1rem;
    margin: 0.5rem 2rem 0.5rem 0;
    color: #cbd5e1;
    font-size: 0.9rem;
    line-height: 1.55;
}
.assistant-header {
    background: linear-gradient(90deg, rgba(0,212,170,0.15), rgba(76,201,240,0.08));
    border: 1px solid rgba(0,212,170,0.2);
    border-radius: 12px;
    padding: 1rem 1.25rem;
    margin-bottom: 1rem;
}
div[data-testid="stSidebar"] { background: #0a0e17; border-right: 1px solid rgba(255,255,255,0.06); }
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def risk_tier(score: float) -> tuple[str, str]:
    if score >= 70:
        return "CRITICAL", "risk-critical"
    if score >= 55:
        return "HIGH", "risk-high"
    if score >= 40:
        return "ELEVATED", "risk-elevated"
    return "STABLE", "risk-stable"


def score_bar(label: str, value: float, weight: str) -> str:
    pct = min(max(float(value), 0), 100)
    return f"""
    <div class="score-row">
        <div class="score-label"><span>{label} ({weight})</span><span>{pct:.1f}</span></div>
        <div class="score-bar-bg"><div class="score-bar-fill" style="width:{pct}%"></div></div>
    </div>
    """


def kpi_html(label: str, value: str, sub: str = "") -> str:
    sub_line = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    return f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        {sub_line}
    </div>
    """


@st.cache_data(show_spinner=False)
def load_ranked() -> pd.DataFrame:
    return pd.DataFrame(analyze_districts())


@st.cache_data(show_spinner=False)
def load_map_coords(ranked: pd.DataFrame) -> pd.DataFrame:
    districts = load_data()["districts"][["district", "latitude", "longitude", "area_type", "profile"]]
    return districts.merge(
        ranked[["district", "risk_score", "dominant_gap", "service_demand_index"]],
        on="district",
        how="inner",
    )


def gap_chart(row: dict) -> go.Figure:
    values = [float(row[c]) for c in GAP_COLS]
    fig = go.Figure(
        go.Bar(
            x=values,
            y=GAP_LABELS,
            orientation="h",
            marker=dict(color=GAP_COLORS, line=dict(width=0)),
            text=[f"{v:+.0f}" for v in values],
            textposition="outside",
        )
    )
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=280,
        margin=dict(l=10, r=40, t=20, b=20),
        xaxis_title="Gap vs peer districts",
        font=dict(family="DM Sans, sans-serif", size=12, color="#94a3b8"),
        showlegend=False,
    )
    fig.add_vline(x=0, line_width=1, line_color="rgba(255,255,255,0.15)")
    return fig


def risk_donut(score: float) -> go.Figure:
    remainder = max(0, 100 - score)
    tier, _ = risk_tier(score)
    color = {"CRITICAL": "#ef4444", "HIGH": "#f97316", "ELEVATED": "#eab308", "STABLE": "#22c55e"}[tier]
    fig = go.Figure(
        go.Pie(
            values=[score, remainder],
            hole=0.72,
            marker=dict(colors=[color, "rgba(255,255,255,0.06)"]),
            textinfo="none",
            hoverinfo="skip",
        )
    )
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=200,
        width=200,
        margin=dict(l=10, r=10, t=10, b=10),
        annotations=[
            dict(
                text=f"<b>{score:.0f}</b><br><span style='font-size:11px'>{tier}</span>",
                x=0.5, y=0.5, font_size=14, font_color="#f1f5f9", showarrow=False,
            )
        ],
    )
    return fig


def render_hero() -> None:
    st.markdown(
        """
        <div class="hero">
            <div class="hero-badge">Abu Dhabi · Future Communities · Track 3</div>
            <h1>Civic Foresight</h1>
            <p>The city&rsquo;s nervous system — detect where schools, clinics, and transit will break
            <em>before</em> residents complain. Real OpenStreetMap supply vs modeled demand.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpis(ranked: pd.DataFrame) -> None:
    critical = (ranked["risk_score"] >= 55).sum()
    avg_demand = ranked["service_demand_index"].mean()
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(kpi_html("Districts monitored", "20", "Abu Dhabi emirate"), unsafe_allow_html=True)
    with k2:
        st.markdown(kpi_html("At elevated+ risk", str(int(critical)), "score ≥ 55"), unsafe_allow_html=True)
    with k3:
        st.markdown(kpi_html("OSM amenities", "3,155", "real ground-truth POIs"), unsafe_allow_html=True)
    with k4:
        st.markdown(kpi_html("Avg service demand", f"{avg_demand:.0f}", "index 0–100"), unsafe_allow_html=True)


def render_sidebar_query() -> dict:
    with st.sidebar:
        st.markdown('<p class="sidebar-title">Intelligence query</p>', unsafe_allow_html=True)
        preset_idx = st.radio("Analysis mode", range(len(PRESETS)), format_func=lambda i: PRESETS[i][0])
        query_text = PRESETS[preset_idx][1]
        custom = st.text_input("Custom question", placeholder="e.g. healthcare crisis near high demand")
        if custom.strip():
            query_text = custom.strip()
        limit = st.slider("Results", 3, 10, 5)
        if st.button("▶ Run analysis", type="primary", width="stretch") or "query_result" not in st.session_state:
            st.session_state["query_result"] = query_districts(query_text, limit=limit)
        qr = st.session_state["query_result"]
        st.markdown("---")
        st.markdown(f"**Intent:** `{qr['intent']}`")
        st.caption(f"Sorted by `{qr['sort_by']}`")
    return qr


def render_dashboard(qr: dict, ranked: pd.DataFrame, map_coords: pd.DataFrame) -> None:
    results = qr["results"]
    if not results:
        st.warning("No districts matched this query.")
        return

    if "selected_district" not in st.session_state:
        st.session_state["selected_district"] = results[0]["district"]

    left, right = st.columns([1, 1.35], gap="large")

    with left:
        st.markdown("#### 🗺️ Live risk map")
        map_style = st.session_state.get("map_style", "Satellite (real imagery)")
        render_city_map(
            map_coords,
            highlight=st.session_state["selected_district"],
            show_amenities=True,
            amenity_district=st.session_state["selected_district"],
            height=360,
            map_style=map_style,
            map_key="dashboard_map",
        )

        st.markdown("#### 📋 Ranked districts")
        district_options = [r["district"] for r in results]
        idx = (
            district_options.index(st.session_state["selected_district"])
            if st.session_state["selected_district"] in district_options
            else 0
        )
        picked = st.selectbox("Focus district", district_options, index=idx)
        st.session_state["selected_district"] = picked

        for row in results:
            tier, tier_cls = risk_tier(float(row["risk_score"]))
            active_cls = " active" if row["district"] == picked else ""
            st.markdown(
                f"""
                <div class="district-card{active_cls}">
                    <div class="district-name">{row['district']}</div>
                    <div class="district-meta">
                        <span class="risk-pill {tier_cls}">{tier}</span>
                        &nbsp;· risk <b>{row['risk_score']:.1f}</b>
                        · demand {row['service_demand_index']:.0f}
                        · inflow {row['inflow_pressure']:.0f}
                        · gap <b>{row['dominant_gap']}</b>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    district = st.session_state["selected_district"]
    detail = get_district_memo(district)
    if detail is None:
        st.error("District not found")
        return

    row = detail["analysis"]
    rx = detail["prescription"]
    tier, tier_cls = risk_tier(float(row["risk_score"]))

    with right:
        img = get_district_image(district)
        st.image(img["path"], caption=f"{district} — {img['credit']}", width="stretch")

        st.markdown(
            f"#### {district} "
            f'<span class="risk-pill {tier_cls}">{tier} · {row["risk_score"]:.1f}</span>',
            unsafe_allow_html=True,
        )
        donut_col, metrics_col = st.columns([1, 2])
        with donut_col:
            st.plotly_chart(risk_donut(float(row["risk_score"])), width="stretch")
        with metrics_col:
            m1, m2 = st.columns(2)
            m1.metric("Service demand", f"{row['service_demand_index']:.0f}", " / 100")
            m2.metric("Inflow pressure", f"{row['inflow_pressure']:.0f}", " / 100")
            m3, m4 = st.columns(2)
            m3.metric("Experience", f"{row['resident_experience_score']:.0f}")
            m4.metric("Rent listings", int(row.get("active_rent_listings", 0)))

        st.markdown("##### Amenity gap analysis")
        st.caption("Real OpenStreetMap supply vs modeled demand — positive = undersupplied")
        st.plotly_chart(gap_chart(row), width="stretch")

        st.markdown(
            f"""
            <div class="rx-card">
                <div class="rx-title">⚡ Prescribed intervention</div>
                <div class="rx-action">{rx['action']}</div>
                <div class="rx-meta"><b>Timeline:</b> {rx['timeline']}</div>
                <div class="rx-meta"><b>Owner:</b> {rx['owner']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        tab_scores, tab_memo = st.tabs(["Score breakdown", "Intervention memo"])
        with tab_scores:
            st.markdown(
                score_bar("Amenity gap severity", row["amenity_gap_severity"], "35%")
                + score_bar("Inflow pressure", row["inflow_pressure"], "25%")
                + score_bar("Experience / mobility lag", row["experience_mobility_lag"], "20%")
                + score_bar("Service demand index", row["service_demand_index"], "20%"),
                unsafe_allow_html=True,
            )
        with tab_memo:
            st.markdown(detail["memo"])


def render_full_map(map_coords: pd.DataFrame) -> None:
    st.markdown("#### 🗺️ Abu Dhabi — district risk on real satellite imagery")
    st.caption(
        "Esri World Imagery basemap · Select a district to zoom in and overlay real OSM amenities"
    )

    col_ctrl, col_map = st.columns([1, 3], gap="medium")
    with col_ctrl:
        map_style = st.selectbox(
            "Basemap",
            list(MAP_STYLES.keys()),
            index=0,
            key="map_style_picker",
        )
        st.session_state["map_style"] = map_style

        districts = sorted(map_coords["district"].tolist())
        default_idx = districts.index("Al Ghadeer") if "Al Ghadeer" in districts else 0
        focus_district = st.selectbox("Focus district", districts, index=default_idx)

        categories = st.multiselect(
            "Amenity categories",
            list(CATEGORY_COLORS.keys()),
            default=list(CATEGORY_COLORS.keys()),
        )
        show_amenities = st.toggle("Show OSM amenities", value=True)

        img = get_district_image(focus_district)
        st.image(img["path"], caption=img["credit"], width="stretch")

        detail = get_district_memo(focus_district)
        if detail:
            row = detail["analysis"]
            tier, _ = risk_tier(float(row["risk_score"]))
            st.markdown(f"### {focus_district}")
            st.metric("Risk score", f"{row['risk_score']:.1f}", tier)
            st.caption(f"Profile: {row.get('dominant_gap', '—')} gap · demand {row['service_demand_index']:.0f}")

        st.markdown("---")
        render_map_legend()
        st.markdown("**Category colours**")
        for cat, hex_c in CATEGORY_COLORS.items():
            st.markdown(f"<span style='color:{hex_c}'>●</span> {cat.title()}", unsafe_allow_html=True)

    with col_map:
        render_city_map(
            map_coords,
            highlight=focus_district,
            show_amenities=show_amenities,
            amenity_district=focus_district,
            amenity_categories=categories,
            height=620,
            map_style=map_style,
            map_key="full_city_map",
        )


def render_assistant() -> None:
    st.markdown(
        """
        <div class="assistant-header">
            <h3 style="margin:0;color:#00d4aa;">🤖 Civic Foresight AI</h3>
            <p style="margin:0.35rem 0 0;color:#94a3b8;font-size:0.9rem;">
            Grounded community intelligence — every answer cites real OSM amenities and demand data.
            No API key required.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            {
                "role": "assistant",
                "content": (
                    "I'm **Civic Foresight AI**. Ask me about district risk, healthcare gaps, "
                    "prescriptions, or any Abu Dhabi community. Try: _Which districts are at healthcare risk?_"
                ),
            }
        ]

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    st.markdown("**Suggested prompts**")
    prompt_cols = st.columns(2)
    for i, prompt in enumerate(SUGGESTED_PROMPTS):
        if prompt_cols[i % 2].button(prompt, key=f"suggest_{i}", width="stretch"):
            st.session_state.pending_prompt = prompt

    user_input = st.chat_input("Ask about districts, gaps, or interventions…")
    if "pending_prompt" in st.session_state:
        user_input = st.session_state.pop("pending_prompt")

    if user_input:
        st.session_state.chat_history.append({"role": "user", "content": user_input})
        reply = assistant_reply(user_input, st.session_state.chat_history)
        st.session_state.chat_history.append({"role": "assistant", "content": reply})
        st.rerun()

    if st.button("Clear conversation", width="stretch"):
        st.session_state.chat_history = []
        st.rerun()


def main() -> None:
    st.set_page_config(
        page_title="Civic Foresight",
        page_icon="🏙️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_css()
    render_hero()

    ranked = load_ranked()
    map_coords = load_map_coords(ranked)
    render_kpis(ranked)

    tab_dash, tab_map, tab_ai = st.tabs(["📊 Command Center", "🗺️ City Map", "🤖 AI Assistant"])

    qr = render_sidebar_query()

    with tab_dash:
        render_dashboard(qr, ranked, map_coords)

    with tab_map:
        render_full_map(map_coords)

    with tab_ai:
        render_assistant()


if __name__ == "__main__":
    main()
