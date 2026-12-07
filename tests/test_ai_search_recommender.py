"""Tests for Hybrid AI Recommender and Semantic/Fuzzy Natural-Language Search."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.database import init_db
from backend.main import app


@pytest.fixture(autouse=True)
def reset_db():
    init_db(force_reseed=True)
    yield
    init_db(force_reseed=True)


def test_semantic_fuzzy_search_and_hybrid_recommender():
    with TestClient(app) as client:
        # Semantic acronym query ("ml") should surface Machine Learning & AI titles
        r_ml = client.get("/api/ai/search", params={"q": "ml"})
        assert r_ml.status_code == 200
        titles_ml = [b["title"] for b in r_ml.json()["results"]]
        assert any("Machine Learning" in t for t in titles_ml)

        # Typo-tolerant fuzzy query ("algoritms cormn") should match CLRS
        r_typo = client.get("/api/ai/search", params={"q": "algoritms cormn"})
        assert r_typo.status_code == 200
        assert len(r_typo.json()["results"]) >= 1
        assert "Algorithms" in r_typo.json()["results"][0]["title"]

        # Hybrid recommendations for Student 1 (excludes currently held Book 1)
        r_rec = client.get("/api/ai/recommendations", params={"student_id": 1})
        assert r_rec.status_code == 200
        rec_data = r_rec.json()
        assert "Hybrid" in rec_data["strategy"]
        assert len(rec_data["recommendations"]) >= 4
        rec_ids = {r["book_id"] for r in rec_data["recommendations"]}
        assert 1 not in rec_ids
        assert all("reason" in r and "recommendation_score" in r for r in rec_data["recommendations"])

        # Cold-start recommendations (no student_id) still return ranked list
        r_cold = client.get("/api/ai/recommendations")
        assert r_cold.status_code == 200
        assert len(r_cold.json()["recommendations"]) >= 4
