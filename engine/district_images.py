"""District area photos — bundled assets + Wikimedia/Unsplash credits."""

from __future__ import annotations

from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "districts"

DISTRICT_IMAGES: dict[str, dict[str, str]] = {
    "Corniche": {
        "path": ASSETS / "corniche.jpg",
        "credit": "Abu Dhabi Corniche — Wikimedia Commons (CC BY-SA 3.0)",
    },
    "Al Khalidiyah": {
        "path": ASSETS / "corniche.jpg",
        "credit": "Corniche waterfront area — Wikimedia Commons",
    },
    "Yas Island": {
        "path": ASSETS / "yas.jpg",
        "credit": "Waterfront development — Unsplash",
    },
    "Saadiyat Island": {
        "path": ASSETS / "yas.jpg",
        "credit": "Island development — Unsplash",
    },
    "Al Maryah Island": {
        "path": ASSETS / "skyline.jpg",
        "credit": "Abu Dhabi financial district skyline — Wikimedia Commons",
    },
    "Al Reem Island": {
        "path": ASSETS / "skyline.jpg",
        "credit": "Abu Dhabi skyline — Wikimedia Commons",
    },
    "Masdar City": {
        "path": ASSETS / "masdar.jpg",
        "credit": "Modern urban development — Unsplash",
    },
    "Khalifa City": {
        "path": ASSETS / "masdar.jpg",
        "credit": "Residential community — Unsplash",
    },
    "Al Ghadeer": {
        "path": ASSETS / "masdar.jpg",
        "credit": "Abu Dhabi community area — Unsplash",
    },
    "Mohammed Bin Zayed City": {
        "path": ASSETS / "masdar.jpg",
        "credit": "Abu Dhabi suburban community — Unsplash",
    },
}

FALLBACK = {
    "path": ASSETS / "skyline.jpg",
    "credit": "Abu Dhabi skyline — Nepenthes / Wikimedia Commons",
}


def get_district_image(district: str) -> dict[str, str]:
    meta = DISTRICT_IMAGES.get(district, FALLBACK)
    path = Path(meta["path"])
    return {"path": str(path), "credit": meta["credit"], "url": str(path)}
