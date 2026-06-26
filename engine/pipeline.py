"""End-to-end Civic Foresight pipeline."""

from __future__ import annotations

import pandas as pd

from engine.data_loader import load_data
from engine.gap_engine import (
    compute_amenity_supply,
    compute_gap_scores,
    compute_inflow_pressure,
    rank_districts,
)
from engine.memo import generate_memo
from engine.prescription import prescribe

QUERY_INTENTS: list[tuple[str, list[str], str]] = [
    ("healthcare_risk", ["healthcare", "clinic", "medical", "health"], "healthcare_gap"),
    ("mobility_risk", ["mobility", "transit", "transport", "bus", "metro"], "mobility_gap"),
    ("retail_risk", ["retail", "shop", "commercial"], "retail_gap"),
    ("education_risk", ["education", "school", "nursery"], "education_gap"),
    ("inflow_pressure", ["population", "inflow", "moving", "rent", "growth"], "inflow_pressure"),
    ("top_risk", ["risk", "critical", "worst", "top", "failure"], "risk_score"),
]


def _run_pipeline() -> pd.DataFrame:
    data = load_data()
    supply = compute_amenity_supply(data["amenities"], data["communities"])
    gaps = compute_gap_scores(data["communities"], supply)
    inflow = compute_inflow_pressure(data["communities"], data["listings"])
    return rank_districts(gaps, inflow)


def _row_to_dict(row: pd.Series) -> dict:
    return {k: (v.item() if hasattr(v, "item") else v) for k, v in row.items()}


def analyze_districts() -> list[dict]:
    """Run full pipeline and return ranked districts as records."""
    ranked = _run_pipeline()
    return [_row_to_dict(row) for _, row in ranked.iterrows()]


def get_district_memo(district: str) -> dict | None:
    """Return memo and structured analysis for one district."""
    for record in analyze_districts():
        if record["district"].lower() == district.lower():
            rx = prescribe(record)
            return {
                "district": record["district"],
                "analysis": record,
                "prescription": rx,
                "memo": generate_memo(record, rx),
            }
    return None


def _match_intent(question: str) -> tuple[str, str]:
    text = question.lower()
    for intent_id, keywords, sort_col in QUERY_INTENTS:
        if any(word in text for word in keywords):
            return intent_id, sort_col
    return "general_risk", "risk_score"


def query_districts(question: str, limit: int = 5) -> dict:
    """Keyword-routed NL query over ranked districts."""
    ranked = pd.DataFrame(analyze_districts())
    intent_id, sort_col = _match_intent(question)

    if sort_col == "risk_score":
        results = ranked.sort_values("risk_score", ascending=False)
    else:
        results = ranked.sort_values(sort_col, ascending=False)

    top = results.head(limit)
    districts = [_row_to_dict(row) for _, row in top.iterrows()]

    return {
        "question": question,
        "intent": intent_id,
        "sort_by": sort_col,
        "results": districts,
    }
