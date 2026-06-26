"""Rule-based intervention lookup from dominant gap type."""

from __future__ import annotations

PRESCRIPTIONS: dict[str, dict[str, str]] = {
    "healthcare": {
        "action": "Deploy mobile clinic immediately; initiate permanent primary care within 2 km",
        "timeline": "Mobile clinic within 90 days; permanent facility planning within 12 months",
        "owner": "Health operator + master developer",
    },
    "education": {
        "action": "Expand school capacity — temporary learning hub plus nursery/school wing study",
        "timeline": "Pop-up capacity within 6 months; permanent expansion within 18 months",
        "owner": "Education authority + community operator",
    },
    "mobility": {
        "action": "Accelerate transit link — shuttle to nearest metro hub and add bus stops",
        "timeline": "Shuttle pilot within 60 days; bus stop upgrades within 9 months",
        "owner": "Mobility operator + municipality",
    },
    "retail": {
        "action": "Introduce convenience retail pod and community mall extension study",
        "timeline": "Pop-up retail within 4 months; permanent retail mix review within 12 months",
        "owner": "Retail operator + asset management",
    },
    "community": {
        "action": "Launch community events program and upgrade parks/public realm",
        "timeline": "Events program within 30 days; park upgrades within 9 months",
        "owner": "Community management + placemaking team",
    },
    "services": {
        "action": "Add essential services cluster — banking, postal, and civic amenities",
        "timeline": "Interim service point within 90 days; permanent cluster within 15 months",
        "owner": "Master developer + municipal services",
    },
}

OPTIMIZATION_HINTS: dict[str, str] = {
    "add_clinic_capacity": "healthcare",
    "expand_school_capacity": "education",
    "accelerate_transit_link": "mobility",
    "expand_retail_offering": "retail",
    "add_community_events": "community",
    "improve_cycle_paths": "mobility",
}


def prescribe(row: dict) -> dict[str, str]:
    """Map dominant gap (with optimization hint override) to an intervention."""
    dominant = row.get("dominant_gap", "healthcare")
    hint = row.get("optimization_opportunity", "")
    if hint in OPTIMIZATION_HINTS:
        dominant = OPTIMIZATION_HINTS[hint]

    if dominant not in PRESCRIPTIONS:
        dominant = "community"

    rx = PRESCRIPTIONS[dominant].copy()
    rx["dominant_gap"] = dominant
    return rx
