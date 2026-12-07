"""Tests for QR/Barcode Check-In/Out, Email Reminders, and Bulk CSV Book Import."""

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


def _lib_headers(client: TestClient) -> dict:
    tok = client.post("/api/auth/login", json={"username": "librarian", "password": "lib123"}).json()["token"]
    return {"Authorization": f"Bearer {tok}"}


def test_qr_scan_checkin_checkout_email_reminders_and_csv_import():
    with TestClient(app) as client:
        hdr = _lib_headers(client)

        # 1. QR SVG generation for book & student
        r_qr_b = client.get("/api/library/books/4/qr")
        assert r_qr_b.status_code == 200
        assert "<svg" in r_qr_b.text

        r_qr_s = client.get("/api/library/students/1/qr")
        assert r_qr_s.status_code == 200
        assert "<svg" in r_qr_s.text

        # 2. QR Scan Check-Out (Book 4 + Student 1 card LIB-101)
        r_out = client.post(
            "/api/library/scan",
            headers=hdr,
            json={"code": "LIB-BOOK:4:978-0521833783", "student_code": "LIB-101"},
        )
        assert r_out.status_code == 200
        assert r_out.json()["operation"] == "CHECK_OUT"
        assert r_out.json()["success"] is True

        # 3. QR Scan Check-In (same Book 4 + Student 1 -> returns it)
        r_in = client.post(
            "/api/library/scan",
            headers=hdr,
            json={"code": "978-0521833783", "student_code": "LIB-STU:1:4GM24CS001"},
        )
        assert r_in.status_code == 200
        assert r_in.json()["operation"] == "CHECK_IN"
        assert r_in.json()["success"] is True

        # 3b. Book-only scan check-in on an active loan (Book 1 -> checks in Student 1's loan)
        r_book_only = client.post("/api/library/scan", headers=hdr, json={"code": "978-1260091991"})
        assert r_book_only.status_code == 200
        assert r_book_only.json()["operation"] == "CHECK_IN"

        # 3c. Unknown QR code -> 404
        assert client.post("/api/library/scan", headers=hdr, json={"code": "UNKNOWN-ISBN"}).status_code == 404

        # 4. Bulk CSV Book Import (2 new + 1 duplicate + 1 bad category)
        csv_payload = (
            "isbn,title,author,category_code,total_copies,demand_score,priority_level\n"
            "978-0262035613,Deep Learning,Ian Goodfellow,CAT-AI,4,95,High-Demand\n"
            "978-0131103627,The C Programming Language,Kernighan & Ritchie,CAT-GEN,3,80,Core\n"
            "978-1260091991,Duplicate Rosen,Rosen,CAT-DM,2,90,Core\n"
            "978-9999999999,Invalid Cat,Anon,BAD-CAT,2,50,Standard\n"
        )
        r_csv = client.post("/api/library/books/import-csv", headers=hdr, json={"csv_text": csv_payload})
        assert r_csv.status_code == 200
        res_csv = r_csv.json()
        assert res_csv["imported_count"] == 2
        assert res_csv["skipped_count"] == 1
        assert res_csv["error_count"] == 1

        # 5. Multipart CSV upload endpoint
        r_file = client.post(
            "/api/library/books/import-csv-file",
            headers=hdr,
            files={"file": ("books.csv", b"isbn,title,author,category_code\n978-0321573513,Algorithms,Sedgewick,CAT-ALG\n", "text/csv")},
        )
        assert r_file.status_code == 200
        assert r_file.json()["imported_count"] == 1

        # 6. Email Reminders Dispatch & Student Notification visibility
        r_rem = client.post("/api/notifications/send-reminders", headers=hdr)
        assert r_rem.status_code == 200
        assert r_rem.json()["sent_count"] >= 2

        r_notifs = client.get("/api/notifications", headers=hdr)
        assert r_notifs.status_code == 200
        assert len(r_notifs.json()["notifications"]) >= 2
