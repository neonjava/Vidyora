"""Tests for Analytics Dashboard Engine (demand forecasting, popular titles, overdue trends, alerts)."""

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


def test_analytics_dashboard_metrics_and_rbac():
    with TestClient(app) as client:
        assert client.get("/api/analytics/overview").status_code == 401
        stu_tok = client.post("/api/auth/login", json={"username": "4GM24CS001", "password": "student123"}).json()["token"]
        assert client.get("/api/analytics/overview", headers={"Authorization": f"Bearer {stu_tok}"}).status_code == 403

        lib_tok = client.post("/api/auth/login", json={"username": "librarian", "password": "lib123"}).json()["token"]
        r = client.get("/api/analytics/overview", params={"periods": 7}, headers={"Authorization": f"Bearer {lib_tok}"})
        assert r.status_code == 200
        data = r.json()

        assert data["summary"]["total_titles"] == 8
        assert data["summary"]["critical_alerts"] >= 1
        assert len(data["popular_titles"]) == 8
        assert data["inventory_alerts"][0]["severity"] == "CRITICAL"
        assert data["overdue_trends"]["total_outstanding_fines_inr"] >= 170.0
        assert len(data["demand_forecast"]["inventory_projection"]) == 8
        assert len(data["demand_forecast"]["demand_projection"]) == 8
