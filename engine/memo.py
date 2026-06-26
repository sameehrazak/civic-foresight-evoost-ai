"""Plain-language intervention memos from structured district analysis."""

from __future__ import annotations

GAP_CATEGORIES = ("healthcare", "education", "mobility", "retail", "community")


def _risk_tier(score: float) -> str:
    if score >= 70:
        return "CRITICAL"
    if score >= 55:
        return "HIGH"
    if score >= 40:
        return "ELEVATED"
    return "STABLE"


def generate_memo(row: dict, prescription: dict[str, str]) -> str:
    """Template memo — swap for LLM at the marked section if an API key is available."""
    district = row["district"]
    tier = _risk_tier(float(row["risk_score"]))
    dominant = prescription["dominant_gap"].replace("_", " ")

    evidence_lines = []
    for category in GAP_CATEGORIES:
        gap = float(row.get(f"{category}_gap", 0))
        count = int(row.get(f"{category}_count", 0))
        per_10k = float(row.get(f"{category}_supply_per_10k", 0))
        if gap >= 5:
            evidence_lines.append(
                f"- {category.title()}: gap {gap:+.0f} vs peer districts; "
                f"{count} OSM amenities ({per_10k:.1f} per 10k residents)"
            )

    if not evidence_lines:
        evidence_lines.append("- Amenity profile is broadly balanced vs peer districts")

    evidence = "\n".join(evidence_lines)

    return f"""# Civic Foresight — Intervention Memo
## {district} — {tier} ({row['risk_score']}/100)

### Thesis
{district} is under service pressure before failure becomes visible to residents. The dominant gap is **{dominant}**, reinforced by inflow signals and lagging experience/mobility outcomes.

### Evidence
- Service demand index: **{row['service_demand_index']:.0f}/100**
- Inflow pressure: **{row['inflow_pressure']:.0f}/100** ({int(row.get('active_rent_listings', 0))} active rent listings; {row.get('listings_per_10k', 0):.1f} per 10k residents)
- Resident experience: **{row['resident_experience_score']:.0f}/100** · Mobility: **{row['mobility_score']:.0f}/100**
- Amenity gap severity: **{row['amenity_gap_severity']:.0f}** (demand vs real OpenStreetMap supply)
{evidence}

### Prescription
**Action:** {prescription['action']}
**Timeline:** {prescription['timeline']}
**Owner:** {prescription['owner']}

### Score breakdown (transparent weights)
- 35% amenity gap severity ({row['amenity_gap_severity']:.1f})
- 25% inflow pressure ({row['inflow_pressure']:.1f})
- 20% experience/mobility lag ({row['experience_mobility_lag']:.1f})
- 20% service demand index ({row['service_demand_index']:.1f})

### Why act now
Waiting increases resident churn risk and raises the cost of retroactive infrastructure. {district} matches the pattern: demand rising, real amenity supply lagging, outcomes starting to slip.

---
*Sources: sample_communities.csv, osm_amenities.csv (real OSM), sample_listings.csv*
"""
