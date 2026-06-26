"""Gap detection: real amenity supply vs modeled community demand."""

from __future__ import annotations

import pandas as pd

GAP_CATEGORIES = ("healthcare", "education", "mobility", "retail", "community")


def _district_communities(communities: pd.DataFrame) -> pd.DataFrame:
    return (
        communities.groupby("district", as_index=False)
        .agg(
            population=("population_estimate", "sum"),
            occupancy_rate=("occupancy_rate", "mean"),
            service_demand_index=("service_demand_index", "mean"),
            mobility_score=("mobility_score", "mean"),
            resident_experience_score=("resident_experience_score", "mean"),
            optimization_opportunity=("optimization_opportunity", lambda s: s.mode().iloc[0]),
        )
        .round(2)
    )


def compute_amenity_supply(amenities: pd.DataFrame, communities: pd.DataFrame) -> pd.DataFrame:
    """Count OSM amenities per district, normalized per 10k residents."""
    district_pop = _district_communities(communities)[["district", "population"]]
    counts = (
        amenities.groupby(["district", "category"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )

    for category in GAP_CATEGORIES:
        if category not in counts.columns:
            counts[category] = 0

    merged = counts.merge(district_pop, on="district", how="outer").fillna(0)
    pop_factor = (merged["population"] / 10_000).clip(lower=0.1)

    supply = merged[["district"]].copy()
    for category in GAP_CATEGORIES:
        supply[f"{category}_count"] = merged[category].astype(int)
        supply[f"{category}_per_10k"] = (merged[category] / pop_factor).round(2)

    return supply


def _percentile_rank(series: pd.Series) -> pd.Series:
    if len(series) <= 1:
        return pd.Series([50.0] * len(series), index=series.index)
    return series.rank(pct=True) * 100


def compute_gap_scores(
    communities: pd.DataFrame, supply: pd.DataFrame
) -> pd.DataFrame:
    """Demand pressure minus normalized supply, per category and district."""
    base = _district_communities(communities).merge(supply, on="district", how="left")

    gaps = base[["district", "population", "service_demand_index", "mobility_score",
                 "resident_experience_score", "occupancy_rate", "optimization_opportunity"]].copy()

    demand_overall = gaps["service_demand_index"]
    mobility_pressure = 100 - gaps["mobility_score"]

    for category in GAP_CATEGORIES:
        supply_col = f"{category}_per_10k"
        supply_pct = _percentile_rank(base[supply_col].fillna(0))

        if category == "mobility":
            demand_pct = _percentile_rank(mobility_pressure)
        else:
            demand_pct = demand_overall

        # Positive gap = demand exceeds supply relative to peer districts
        gaps[f"{category}_supply_per_10k"] = base[supply_col].round(2)
        gaps[f"{category}_count"] = base[f"{category}_count"].astype(int)
        gaps[f"{category}_gap"] = (demand_pct - supply_pct).round(1)

    gap_cols = [f"{c}_gap" for c in GAP_CATEGORIES]
    gaps["amenity_gap_severity"] = gaps[gap_cols].clip(lower=0).mean(axis=1).round(1)
    gaps["dominant_gap"] = gaps[gap_cols].idxmax(axis=1).str.replace("_gap", "")

    return gaps


def compute_inflow_pressure(communities: pd.DataFrame, listings: pd.DataFrame) -> pd.DataFrame:
    """Proxy population pressure from rental listings and occupancy."""
    district_pop = _district_communities(communities)[["district", "population", "occupancy_rate"]]
    rent = listings[(listings["listing_type"] == "rent") & (listings["status"] == "available")]
    listing_counts = rent.groupby("district").size().reset_index(name="active_rent_listings")

    merged = district_pop.merge(listing_counts, on="district", how="left").fillna(0)
    merged["listings_per_10k"] = (
        merged["active_rent_listings"] / (merged["population"] / 10_000).clip(lower=0.1)
    ).round(2)

    listing_pct = _percentile_rank(merged["listings_per_10k"])
    occupancy_pct = _percentile_rank(merged["occupancy_rate"] * 100)

    merged["inflow_pressure"] = (0.55 * listing_pct + 0.45 * occupancy_pct).round(1)
    return merged[
        ["district", "active_rent_listings", "listings_per_10k", "inflow_pressure"]
    ]


def rank_districts(gaps: pd.DataFrame, inflow: pd.DataFrame) -> pd.DataFrame:
    """Combine signals into one transparent risk score."""
    ranked = gaps.merge(inflow, on="district", how="left").fillna(0)

    experience_mobility_lag = (
        100 - ranked[["resident_experience_score", "mobility_score"]].mean(axis=1)
    ).clip(0, 100)

    ranked["experience_mobility_lag"] = experience_mobility_lag.round(1)
    ranked["risk_score"] = (
        0.35 * ranked["amenity_gap_severity"]
        + 0.25 * ranked["inflow_pressure"]
        + 0.20 * ranked["experience_mobility_lag"]
        + 0.20 * ranked["service_demand_index"]
    ).round(1)

    return ranked.sort_values("risk_score", ascending=False).reset_index(drop=True)
