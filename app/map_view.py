"""Interactive Abu Dhabi map — satellite/street basemaps + OSM amenities."""

from __future__ import annotations

import folium
import pandas as pd
import streamlit as st
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

from engine.data_loader import load_data

CATEGORY_COLORS: dict[str, str] = {
    "healthcare": "#ff6b6b",
    "education": "#ffd166",
    "mobility": "#4cc9f0",
    "retail": "#06d6a0",
    "community": "#a78bfa",
    "services": "#94a3b8",
}

MAP_STYLES: dict[str, dict[str, str]] = {
    "Satellite (real imagery)": {
        "tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        "attr": "Esri World Imagery",
    },
    "Street map": {
        "tiles": "OpenStreetMap",
        "attr": "OpenStreetMap contributors",
    },
    "Light street (CARTO)": {
        "tiles": "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png",
        "attr": "CARTO / OpenStreetMap",
    },
}


def _risk_hex(score: float) -> str:
    if score >= 70:
        return "#ef4444"
    if score >= 55:
        return "#f97316"
    if score >= 40:
        return "#eab308"
    return "#22c55e"


@st.cache_data(show_spinner=False)
def load_amenities() -> pd.DataFrame:
    return load_data()["amenities"].copy()


def _base_map(style_name: str, lat: float = 24.46, lon: float = 54.41, zoom: int = 10) -> folium.Map:
    style = MAP_STYLES.get(style_name, MAP_STYLES["Satellite (real imagery)"])
    tiles = style["tiles"]
    if tiles == "OpenStreetMap":
        return folium.Map(location=[lat, lon], zoom_start=zoom, tiles="OpenStreetMap", control_scale=True)
    return folium.Map(
        location=[lat, lon],
        zoom_start=zoom,
        tiles=tiles,
        attr=style["attr"],
        control_scale=True,
    )


def build_folium_map(
    coords: pd.DataFrame,
    highlight: str | None = None,
    show_amenities: bool = True,
    amenity_district: str | None = None,
    amenity_categories: list[str] | None = None,
    map_style: str = "Satellite (real imagery)",
) -> folium.Map:
    focus = amenity_district or highlight
    center_lat = 24.46
    center_lon = 54.41
    zoom = 10

    if focus:
        match = coords[coords["district"] == focus]
        if not match.empty:
            center_lat = float(match.iloc[0]["latitude"])
            center_lon = float(match.iloc[0]["longitude"])
            zoom = 12

    m = _base_map(map_style, center_lat, center_lon, zoom)

    for _, row in coords.iterrows():
        district = row["district"]
        score = float(row["risk_score"])
        is_focus = district == focus
        radius = 14 + score / 4
        folium.CircleMarker(
            location=[row["latitude"], row["longitude"]],
            radius=radius,
            color="#00d4aa" if is_focus else "#ffffff",
            weight=4 if is_focus else 1,
            fill=True,
            fill_color=_risk_hex(score),
            fill_opacity=0.75 if is_focus else 0.55,
            popup=folium.Popup(
                f"<b>{district}</b><br>"
                f"Risk: {score:.1f}<br>"
                f"Demand: {row.get('service_demand_index', '—')}<br>"
                f"Dominant gap: {row.get('dominant_gap', '—')}",
                max_width=240,
            ),
            tooltip=district,
        ).add_to(m)

    # Only plot amenities when a district is focused — avoids 3k-dot blob
    if show_amenities and focus:
        amenities = load_amenities()
        sub = amenities[amenities["district"] == focus]
        if amenity_categories:
            sub = sub[sub["category"].isin(amenity_categories)]

        cluster = MarkerCluster(name=f"{focus} amenities").add_to(m)
        for _, amenity in sub.iterrows():
            color = CATEGORY_COLORS.get(amenity["category"], "#94a3b8")
            name = amenity.get("name") or amenity.get("subtype", "amenity")
            folium.CircleMarker(
                location=[amenity["latitude"], amenity["longitude"]],
                radius=5,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.85,
                weight=1,
                popup=f"<b>{name}</b><br>{amenity['category']} · {amenity.get('subtype', '')}",
                tooltip=str(name)[:40],
            ).add_to(cluster)

    if focus:
        bounds = coords[coords["district"] == focus]
        if not bounds.empty:
            lat, lon = float(bounds.iloc[0]["latitude"]), float(bounds.iloc[0]["longitude"])
            folium.Circle(
                location=[lat, lon],
                radius=3500,
                color="#00d4aa",
                weight=2,
                fill=False,
                dash_array="8",
                popup=f"{focus} catchment (~3.5 km)",
            ).add_to(m)

    folium.LayerControl().add_to(m)
    return m


def render_city_map(
    coords: pd.DataFrame,
    highlight: str | None = None,
    show_amenities: bool = True,
    amenity_district: str | None = None,
    amenity_categories: list[str] | None = None,
    height: int = 520,
    map_style: str = "Satellite (real imagery)",
    map_key: str = "city_map",
) -> None:
    m = build_folium_map(
        coords,
        highlight=highlight,
        show_amenities=show_amenities,
        amenity_district=amenity_district,
        amenity_categories=amenity_categories,
        map_style=map_style,
    )
    st_folium(m, width=None, height=height, returned_objects=[], key=map_key)


def render_map_legend() -> None:
    st.markdown(
        """
        **Map layers**
        - **Coloured circles** — district risk (green → red)
        - **Teal ring** — focused district catchment
        - **Small dots** — real OSM amenities *(when a district is selected)*
        - **Satellite** — Esri World Imagery (real aerial photos)
        """
    )
