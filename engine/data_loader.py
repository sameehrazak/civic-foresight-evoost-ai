"""Load hackathon datasets from local starter-kit or Hugging Face."""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "starter-kit" / "data"
HF_BASE = "https://huggingface.co/datasets/eVoost/abu-dhabi-ai-proptech-challenge/resolve/main/"

OSM_CATEGORY_MAP = {
    "education": "education",
    "healthcare": "healthcare",
    "mobility": "mobility",
    "retail": "retail",
    "community": "community",
    "services": "services",
}


def data_source(filename: str) -> str:
    local = DATA_DIR / filename
    return str(local) if local.exists() else HF_BASE + filename


def load_data() -> dict[str, pd.DataFrame]:
    """Load the four datasets used by Civic Foresight."""
    return {
        "communities": pd.read_csv(data_source("sample_communities.csv")),
        "amenities": pd.read_csv(data_source("osm_amenities.csv")),
        "listings": pd.read_csv(data_source("sample_listings.csv")),
        "districts": pd.read_csv(data_source("districts.csv")),
    }
