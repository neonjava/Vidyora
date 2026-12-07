"""Tests for full circulation: renewals, fines, overdue sweep, reservations, and audit logs."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from backend.database import Borrowing, SessionLocal, init_db
from backend.main import app


@pytest.fixture(autouse=True)
def reset_db():
    init_db(force_reseed=True)
    yield
    init_db(force_reseed=True)


def _auth_header(client: TestClient, username: str, password: str) -> dict:
    tok = client.post("/api/auth/login", json={"username": username, "password": password}).json()["token"]
    return {"Authorization": f"Bearer {tok}"}


def test_renewals_fines_overdue_sweep_and_audit_log():
    with TestClient(app) as client:
        lib_hdr = _auth_header(client, "librarian", "lib123")
        stu_hdr = _auth_header(client, "4GM24CS001", "student123")

        # Student 1 has active borrowing id=1 (Book 1, no waitlist) -> can renew up to max_renewals=2
        r_ren1 = client.post("/api/library/renew", headers=stu_hdr, json={"borrowing_id": 1})
        assert r_ren1.status_code == 200
        assert r_ren1.json()["success"] is True
        assert r_ren1.json()["renewals_count"] == 1

        r_ren2 = client.post("/api/library/renew", headers=stu_hdr, json={"borrowing_id": 1})
        assert r_ren2.json()["success"] is True
        assert r_ren2.json()["renewals_count"] == 2

        # 3rd renewal blocked by max_renewals
        r_ren3 = client.post("/api/library/renew", headers=stu_hdr, json={"borrowing_id": 1})
        assert r_ren3.json()["success"] is False
        assert "maximum renewals" in r_ren3.json()["message"]

        # Book 3 has waiting queue; Student 4 (borrowing_id=4) cannot renew because waitlist exists
        stu4_hdr = _auth_header(client, "4GM24CS027", "student123")
        r_wait_ren = client.post("/api/library/renew", headers=stu4_hdr, json={"borrowing_id": 4})
        assert r_wait_ren.json()["success"] is False
        assert "reservation queue" in r_wait_ren.json()["message"]

        # Make borrowing id=2 overdue in DB and trigger overdue sweep
        db = SessionLocal()
        loan2 = db.query(Borrowing).filter(Borrowing.id == 2).first()
        loan2.due_at = datetime.now(timezone.utc) - timedelta(days=3)
        db.commit()
        db.close()

        r_sweep = client.post("/api/library/overdue/sweep", headers=lib_hdr)
        assert r_sweep.status_code == 200
        assert r_sweep.json()["newly_flagged"] >= 1
        assert r_sweep.json()["total_overdue"] >= 3

        # Student 3 has ₹50 fine -> settle ₹20, then settle remaining ₹30
        r_pay1 = client.post("/api/library/fines/pay", headers=lib_hdr, json={"student_id": 3, "amount": 20.0})
        assert r_pay1.status_code == 200
        assert r_pay1.json()["remaining_fine_inr"] == 30.0

        r_pay2 = client.post("/api/library/fines/pay", headers=lib_hdr, json={"student_id": 3})
        assert r_pay2.status_code == 200
        assert r_pay2.json()["remaining_fine_inr"] == 0.0

        # Return overdue loan id=3 -> clears overdue flag
        r_ret = client.post("/api/library/return", headers=lib_hdr, json={"borrowing_id": 3})
        assert r_ret.status_code == 200
        assert r_ret.json()["success"] is True

        # Verify audit logs recorded actions
        r_audit = client.get("/api/audit-logs", headers=lib_hdr)
        assert r_audit.status_code == 200
        actions = {a["action"] for a in r_audit.json()["audit_logs"]}
        assert {"RENEW_BOOK", "OVERDUE_SWEEP", "PAY_FINE", "RETURN_BOOK"}.issubset(actions)
