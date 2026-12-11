"""End-to-end tests for all 6 enterprise feature modules."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.auth import REVOKED_TOKENS
from backend.database import Book, BookCopy, Borrowing, DepartmentBudget, Reservation, SessionLocal, init_db
from backend.main import ERESOURCE_DIR, app
from backend.services import metadata as metadata_service


@pytest.fixture(autouse=True)
def reset_db():
    REVOKED_TOKENS.clear()
    init_db(force_reseed=True)
    yield
    REVOKED_TOKENS.clear()
    init_db(force_reseed=True)


def _auth_header(client: TestClient, username: str, password: str) -> tuple[dict, dict]:
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200
    data = r.json()
    return {"Authorization": f"Bearer {data['token']}"}, data


def test_copy_level_tracking_and_qr_checkout():
    with TestClient(app) as client:
        lib_hdr, _ = _auth_header(client, "librarian", "lib123")

        copies_res = client.get("/api/library/books/4/copies")
        assert copies_res.status_code == 200
        copies = copies_res.json()["copies"]
        assert len(copies) == 3
        first_copy = copies[0]

        # Copy QR generation returns valid SVG with copy identifier
        qr = client.get(f"/api/library/copies/{first_copy['id']}/qr")
        assert qr.status_code == 200
        assert "<svg" in qr.text

        # Add a 4th copy and mark 2nd copy In Repair -> syncs Book available_copies
        add_cp = client.post("/api/library/books/4/copies", headers=lib_hdr, json={"shelf_location": "Wing C · Rack 9"})
        assert add_cp.status_code == 200
        upd = client.patch(f"/api/library/copies/{copies[1]['id']}", headers=lib_hdr, json={"status": "In Repair", "condition": "Damaged"})
        assert upd.status_code == 200

        # Scan specific copy barcode to issue -> returns Issued accession -> scan again to return
        scan_out = client.post("/api/library/scan", headers=lib_hdr, json={"code": first_copy["accession_number"], "student_code": "4GM24CS001"})
        assert scan_out.status_code == 200
        assert scan_out.json()["operation"] == "CHECK_OUT"
        assert scan_out.json()["copy_accession"] == first_copy["accession_number"]

        scan_in = client.post("/api/library/scan", headers=lib_hdr, json={"code": first_copy["accession_number"]})
        assert scan_in.status_code == 200
        assert scan_in.json()["operation"] == "CHECK_IN"


def test_scheduler_hold_expiration_and_maintenance_job():
    with TestClient(app) as client:
        adm_hdr, _ = _auth_header(client, "admin", "admin123")

        # Insert an expired 72-hour old WAITING hold
        db = SessionLocal()
        try:
            old_ts = datetime.now(timezone.utc) - timedelta(hours=72)
            db.add(
                Reservation(
                    student_id=4,
                    book_id=3,
                    reserved_at=old_ts,
                    hold_expires_at=old_ts + timedelta(hours=48),
                    priority_rank=9,
                    status="WAITING",
                )
            )
            db.commit()
        finally:
            db.close()

        status_res = client.get("/api/scheduler/status", headers=adm_hdr)
        assert status_res.status_code == 200
        assert status_res.json()["hold_expiry_hours"] == 48

        run_res = client.post("/api/scheduler/run-now", headers=adm_hdr)
        assert run_res.status_code == 200
        payload = run_res.json()
        assert payload["holds_expired"] >= 1
        assert payload["reminders_sent"] >= 1
        assert len(payload["scheduler"]["recent_runs"]) >= 1


def test_isbn_metadata_lookup_and_digital_eresources(monkeypatch):
    class _FakeResp:
        def __init__(self, code: int, body: dict):
            self.status_code = code
            self._body = body

        def json(self) -> dict:
            return self._body

    def _fake_get(url: str, timeout: float = 4.0):
        if "openlibrary.org" in url:
            return _FakeResp(
                200,
                {
                    "ISBN:9780131103627": {
                        "title": "The C Programming Language",
                        "authors": [{"name": "Brian W. Kernighan"}],
                        "publishers": [{"name": "Prentice Hall"}],
                        "cover": {"medium": "https://example.org/c.jpg"},
                        "subtitle": "2nd Edition",
                    }
                },
            )
        return _FakeResp(404, {})

    monkeypatch.setattr(metadata_service.httpx, "get", _fake_get)

    with TestClient(app) as client:
        lib_hdr, _ = _auth_header(client, "librarian", "lib123")
        meta = client.get("/api/library/books/isbn-lookup/978-0131103627", headers=lib_hdr)
        assert meta.status_code == 200
        assert meta.json()["found"] is True
        assert meta.json()["source"] == "Open Library API"
        assert "Kernighan" in meta.json()["author"]

        # Link & upload e-resource
        link_res = client.post("/api/library/books/1/eresource", headers=lib_hdr, json={"eresource_url": "https://example.org/dm.pdf", "eresource_format": "PDF"})
        assert link_res.status_code == 200

        up_res = client.post(
            "/api/library/books/2/eresource-upload",
            headers=lib_hdr,
            files={"file": ("clrs_notes.pdf", b"%PDF-1.4\n%test syllabus pdf\n", "application/pdf")},
        )
        assert up_res.status_code == 200
        assert up_res.json()["eresource_url"].endswith("book_2_clrs_notes.pdf")

        # Cleanup uploaded test artifact
        uploaded = ERESOURCE_DIR / "book_2_clrs_notes.pdf"
        if uploaded.exists():
            uploaded.unlink()

        elist = client.get("/api/library/eresources")
        assert elist.status_code == 200
        assert elist.json()["count"] >= 4


def test_lost_copy_payment_webhook_and_pdf_receipt():
    with TestClient(app) as client:
        stu_hdr, stu_data = _auth_header(client, "4GM24AI008", "student123")
        sid = stu_data["user"]["student_id"]

        # Create payment order for Rohan's ₹50 overdue fine
        order = client.post(
            "/api/payments/create-order",
            headers=stu_hdr,
            json={"student_id": sid, "payment_type": "FINE", "provider": "RAZORPAY_TEST"},
        )
        assert order.status_code == 200
        wh = order.json()["test_webhook_payload"]

        # Invalid HMAC rejected
        bad_wh = client.post(
            "/api/payments/webhook",
            headers={"X-Webhook-Signature": "deadbeef"},
            json={"gateway_order_id": wh["gateway_order_id"], "gateway_payment_id": wh["gateway_payment_id"], "status": "CAPTURED"},
        )
        assert bad_wh.status_code == 401

        # Valid HMAC settles fine
        good_wh = client.post(
            "/api/payments/webhook",
            headers={"X-Webhook-Signature": wh["signature"]},
            json={"gateway_order_id": wh["gateway_order_id"], "gateway_payment_id": wh["gateway_payment_id"], "status": "CAPTURED"},
        )
        assert good_wh.status_code == 200
        assert good_wh.json()["remaining_fine_inr"] == 0.0
        rcpt_url = good_wh.json()["receipt_pdf_url"]

        # Download real PDF receipt
        pdf_res = client.get(rcpt_url)
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"].startswith("application/pdf")
        assert pdf_res.content.startswith(b"%PDF")

        # Report a copy lost -> increases student fine balance by replacement cost
        lib_hdr, _ = _auth_header(client, "librarian", "lib123")
        db = SessionLocal()
        try:
            active_br = db.query(Borrowing).filter(Borrowing.student_id == 1, Borrowing.status == "ACTIVE").first()
            assert active_br is not None and active_br.copy_id is not None
            copy_id, br_id = active_br.copy_id, active_br.id
        finally:
            db.close()

        lost = client.post(f"/api/library/copies/{copy_id}/report-lost", headers=lib_hdr, json={"borrowing_id": br_id, "notes": "Lost on bus"})
        assert lost.status_code == 200
        assert lost.json()["replacement_fee_inr"] > 0
        assert lost.json()["student_fine_balance"] > 0


def test_refresh_token_revocation_sanitization_and_public_opac():
    with TestClient(app) as client:
        # Guest OPAC works unauthenticated
        opac = client.get("/api/opac/catalog?q=Algorithms")
        assert opac.status_code == 200
        assert opac.json()["total_matches"] >= 1
        assert "Algorithms" in opac.json()["books"][0]["title"]

        # Login issues HTTP-only refresh cookie + refresh endpoint works
        login_res = client.post("/api/auth/login", json={"username": "4GM24CS001", "password": "student123"})
        assert login_res.status_code == 200
        access = login_res.json()["token"]
        refresh = login_res.json()["refresh_token"]

        ref_res = client.post("/api/auth/refresh", json={"refresh_token": refresh})
        assert ref_res.status_code == 200
        assert "token" in ref_res.json()

        # Logout revokes BOTH access and refresh persistently
        out = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {access}"})
        assert out.status_code == 200
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {access}"}).status_code == 401
        assert client.post("/api/auth/refresh", json={"refresh_token": refresh}).status_code == 401


def test_reading_room_seat_booking_and_acquisitions_budget():
    with TestClient(app) as client:
        stu_hdr, _ = _auth_header(client, "4GM24CS001", "student123")
        adm_hdr, _ = _auth_header(client, "admin", "admin123")

        seats = client.get("/api/spaces/seats", headers=stu_hdr).json()
        assert len(seats["seats"]) >= 8
        target_seat = seats["seats"][1]["id"]

        b1 = client.post("/api/spaces/book", headers=stu_hdr, json={"seat_id": target_seat, "booking_date": "2026-12-20", "slot": "12:00-15:00"})
        assert b1.status_code == 200
        booking_id = b1.json()["booking_id"]

        # Double booking same seat/date/slot blocked (409)
        b_dup = client.post("/api/spaces/book", headers=stu_hdr, json={"seat_id": target_seat, "booking_date": "2026-12-20", "slot": "12:00-15:00"})
        assert b_dup.status_code == 409

        cancel = client.post(f"/api/spaces/bookings/{booking_id}/cancel", headers=stu_hdr)
        assert cancel.status_code == 200

        # Acquisition request + budget debit on ORDERED
        req_res = client.post(
            "/api/acquisitions/request",
            headers=stu_hdr,
            json={"title": "<b>Database Internals</b>", "author": "Alex Petrov", "department": "CSE", "estimated_cost_inr": 1000.0},
        )
        assert req_res.status_code == 200
        acq_id = req_res.json()["request_id"]
        # Input sanitization stripped <b> tags
        created = next(r for r in req_res.json()["acquisitions"]["requests"] if r["id"] == acq_id)
        assert created["title"] == "Database Internals"

        budgets_before = next(b["spent_inr"] for b in req_res.json()["acquisitions"]["budgets"] if b["department"] == "CSE")
        ord_res = client.patch(
            f"/api/acquisitions/{acq_id}",
            headers=adm_hdr,
            json={"status": "ORDERED", "vendor_name": "O'Reilly", "po_number": "PO-999"},
        )
        assert ord_res.status_code == 200
        budgets_after = next(b["spent_inr"] for b in ord_res.json()["acquisitions"]["budgets"] if b["department"] == "CSE")
        assert budgets_after == budgets_before + 1000.0
