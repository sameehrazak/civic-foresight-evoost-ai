# Civic Foresight

**Track 3 — Future Communities**

Detect where community services will break before residents complain. Compares **real OpenStreetMap amenity supply** to **modeled community demand** and **population inflow signals**, then prescribes interventions with explainable evidence.

## Quick start

Needs [uv](https://docs.astral.sh/uv/) and Python 3.10+. Data lives at `../starter-kit/data/` (Hugging Face fallback if missing).

```bash
cd civic-foresight
chmod +x run.sh
./run.sh cli    # terminal demo
./run.sh api    # FastAPI on :8000
./run.sh ui     # Streamlit on :8501
```

Manual setup with uv:

```bash
uv sync
uv run python cli.py
uv run uvicorn api.main:app --reload
uv run streamlit run app/streamlit_app.py
```

No uv yet? `curl -LsSf https://astral.sh/uv/install.sh | sh`

## What it does

1. **load_data** — communities, OSM amenities, listings, districts
2. **compute_amenity_supply** — clinics/schools/transit per 10k residents (real OSM)
3. **compute_gap_scores** — demand vs supply gap per category
4. **compute_inflow_pressure** — rent listings + occupancy proxy
5. **rank_districts** — transparent weighted risk score
6. **prescribe** — rule-based intervention from dominant gap
7. **generate_memo** — IC-style brief with evidence
8. **AI assistant** — grounded chat over the engine (optional OpenAI if `OPENAI_API_KEY` set)

## UI tabs

| Tab | What you get |
|---|---|
| **Command Center** | KPIs, live map, ranked districts, gap charts, prescriptions |
| **City Map** | Full-screen PyDeck map — district risk bubbles + 3,155 real OSM amenity dots |
| **AI Assistant** | Chat — ask about healthcare risk, districts, prescriptions |

## API

| Endpoint | Description |
|---|---|
| `GET /analyze/districts` | Full ranked district list |
| `GET /district/{name}/memo` | Memo + prescription for one district |
| `POST /query` | `{ "question": "healthcare risk districts", "limit": 5 }` |

## Demo script (2 min)

1. Run `./run.sh ui`
2. Click **Healthcare risk districts**
3. Open top result (e.g. Al Ghadeer) — gap chart + prescription
4. Expand **Full intervention memo** — evidence cites OSM counts and demand index

## Data sources

- `sample_communities.csv` — demand, mobility, experience
- `osm_amenities.csv` — **real** Abu Dhabi amenities (© OSM contributors)
- `sample_listings.csv` — inflow proxy
- `districts.csv` — district context

## Hackathon track

**Future Communities** — Abu Dhabi AI PropTech Challenge
