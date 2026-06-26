"""Civic Foresight AI assistant — grounded answers from the engine (no API key required)."""

from __future__ import annotations

import os
import re

from engine.pipeline import analyze_districts, get_district_memo, query_districts
from engine.prescription import prescribe

DISTRICTS = [
    "Saadiyat Island", "Al Maryah Island", "Yas Island", "Al Reem Island",
    "Al Raha Beach", "Al Bateen", "Corniche", "Al Khalidiyah", "Al Zahiyah",
    "Danet Abu Dhabi", "Al Maqta", "Khalifa City", "Mohammed Bin Zayed City",
    "Al Reef", "Al Ghadeer", "Masdar City", "Zayed City", "Al Shamkha",
    "Al Bahia", "Mussafah",
]

SUGGESTED_PROMPTS = [
    "Which districts are at healthcare risk?",
    "Tell me about Al Ghadeer",
    "What should we fix in Khalifa City?",
    "Show top 3 districts by overall risk",
    "Where is population inflow highest?",
]


def _find_district(text: str) -> str | None:
    lower = text.lower()
    for district in DISTRICTS:
        if district.lower() in lower:
            return district
    return None


def _format_district_brief(district: str) -> str:
    detail = get_district_memo(district)
    if not detail:
        return f"I couldn't find data for **{district}**."

    row = detail["analysis"]
    rx = detail["prescription"]
    tier = "CRITICAL" if row["risk_score"] >= 70 else "HIGH" if row["risk_score"] >= 55 else "ELEVATED" if row["risk_score"] >= 40 else "STABLE"

    gaps = []
    for cat in ("healthcare", "education", "mobility", "retail", "community"):
        g = float(row.get(f"{cat}_gap", 0))
        if g >= 10:
            gaps.append(f"**{cat.title()}** (+{g:.0f} vs peers)")

    gap_text = ", ".join(gaps) if gaps else "no severe category gaps vs peers"

    return f"""**{district}** — {tier} risk (**{row['risk_score']:.1f}/100**)

**Situation:** Service demand is **{row['service_demand_index']:.0f}/100**. Inflow pressure **{row['inflow_pressure']:.0f}/100** ({int(row.get('active_rent_listings', 0))} active rent listings). Resident experience **{row['resident_experience_score']:.0f}/100**, mobility **{row['mobility_score']:.0f}/100**.

**Amenity gaps (real OSM vs demand):** {gap_text}.

**Prescription:** {rx['action']}

**Timeline:** {rx['timeline']} · **Owner:** {rx['owner']}

*Sources: sample_communities.csv, osm_amenities.csv, sample_listings.csv*"""


def _format_query_reply(question: str, limit: int = 5) -> str:
    qr = query_districts(question, limit=limit)
    lines = [
        f"**Query:** _{question}_",
        f"**Intent:** `{qr['intent']}` · sorted by `{qr['sort_by']}`",
        "",
        "**Top districts:**",
    ]
    for i, row in enumerate(qr["results"], 1):
        lines.append(
            f"{i}. **{row['district']}** — risk **{row['risk_score']:.1f}**, "
            f"demand {row['service_demand_index']:.0f}, dominant gap **{row['dominant_gap']}**"
        )

    top = qr["results"][0]["district"]
    detail = get_district_memo(top)
    if detail:
        rx = detail["prescription"]
        lines.extend([
            "",
            f"**Recommended focus — {top}:** {rx['action']}",
        ])
    return "\n".join(lines)


def _try_llm(message: str, context: str) -> str | None:
    """Optional OpenAI polish — only if OPENAI_API_KEY is set."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            max_tokens=400,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Civic Foresight, an Abu Dhabi community intelligence assistant. "
                        "Answer ONLY using the provided data context. Be concise, evidence-based, "
                        "and cite numbers. If context is insufficient, say so."
                    ),
                },
                {"role": "user", "content": f"Context:\n{context}\n\nUser question: {message}"},
            ],
        )
        return resp.choices[0].message.content
    except Exception:
        return None


def assistant_reply(message: str, history: list[dict] | None = None) -> str:
    """Grounded assistant — rules engine first, optional LLM if key present."""
    text = message.strip()
    if not text:
        return "Ask me about district risk, healthcare gaps, prescriptions, or say **help**."

    lower = text.lower()

    if lower in {"help", "?", "what can you do"} or "what can you" in lower:
        return """I'm **Civic Foresight AI** — grounded on real OpenStreetMap amenities + community demand data.

**Try asking:**
- _Which districts are at healthcare risk?_
- _Tell me about Al Ghadeer_
- _What should we fix in Khalifa City?_
- _Show top districts by inflow pressure_

I rank districts, explain amenity gaps, and prescribe interventions — every answer cites the underlying datasets."""

    if "hello" in lower or "hi" in lower:
        ranked = analyze_districts()
        top = ranked[0]
        return (
            f"Hello — Civic Foresight online. Right now **{top['district']}** shows the highest "
            f"overall risk score (**{top['risk_score']:.1f}/100**). Ask me about any district or service category."
        )

    district = _find_district(text)
    if district:
        context = _format_district_brief(district)
        llm = _try_llm(text, context)
        return llm or context

    if any(w in lower for w in ("prescription", "fix", "intervention", "what should we")) and district:
        detail = get_district_memo(district)
        if detail:
            rx = detail["prescription"]
            return f"For **{district}**: {rx['action']} ({rx['timeline']})"

    if re.search(r"\btop\b|\bworst\b|\bhighest risk\b|\brank\b", lower):
        return _format_query_reply("districts at highest risk", limit=5)

    if any(w in lower for w in (
        "healthcare", "clinic", "medical", "health", "mobility", "transit", "education",
        "school", "retail", "inflow", "population", "risk", "crisis", "demand",
    )):
        context = _format_query_reply(text, limit=5)
        llm = _try_llm(text, context)
        return llm or context

    if "how many" in lower and "district" in lower:
        return f"I monitor **{len(DISTRICTS)}** Abu Dhabi districts using **3,155** real OSM amenity records."

    # Fallback: overall risk query
    context = _format_query_reply(text, limit=3)
    llm = _try_llm(text, context)
    return llm or context
