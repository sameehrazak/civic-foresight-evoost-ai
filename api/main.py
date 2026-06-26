"""FastAPI wrapper for Civic Foresight."""

from pydantic import BaseModel, Field

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from engine.pipeline import analyze_districts, get_district_memo, query_districts

app = FastAPI(
    title="Civic Foresight API",
    description="Detect community service gaps and prescribe interventions.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, examples=["Which districts are at healthcare risk?"])
    limit: int = Field(default=5, ge=1, le=20)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/analyze/districts")
def analyze() -> dict:
    districts = analyze_districts()
    return {"count": len(districts), "districts": districts}


@app.get("/district/{district_name}/memo")
def district_memo(district_name: str) -> dict:
    memo = get_district_memo(district_name)
    if memo is None:
        raise HTTPException(status_code=404, detail=f"District not found: {district_name}")
    return memo


@app.post("/query")
def query(body: QueryRequest) -> dict:
    return query_districts(body.question, limit=body.limit)
