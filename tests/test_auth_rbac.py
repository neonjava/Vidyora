"""Unit and integration tests for JWT authentication and RBAC (Admin, Librarian, Student)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.auth import REVOKED_TOKENS
from backend.database import init_db
from backend.main import app


@pytest.fixture(autouse=True)
def reset_db():
    REVOKED_TOKENS.clear()
    init_db(force_reseed=True)
    yield
    REVOKED_TOKENS.clear()
    init_db(force_reseed=True)


def _login(client: TestClient, username: str, password: str) -> dict:
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200
    return r.json()


def test_jwt_auth_roles_and_logout_revocation():
    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "healthy"
        assert client.get("/api/auth/me").status_code == 401

        admin_data = _login(client, "admin", "admin123")
        assert admin_data["user"]["role"] == "ADMIN"
        lib_data = _login(client, "librarian", "lib123")
        assert lib_data["user"]["role"] == "LIBRARIAN"
        stu_data = _login(client, "4GM24CS001", "student123")
        assert stu_data["user"]["role"] == "STUDENT"

        # Logout revokes JWT
        tok = lib_data["token"]
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok}"}).status_code == 200
        assert client.post("/api/auth/logout", headers={"Authorization": f"Bearer {tok}"}).status_code == 200
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok}"}).status_code == 401


def test_rbac_admin_endpoints_and_registration():
    with TestClient(app) as client:
        stu_tok = _login(client, "4GM24CS001", "student123")["token"]
        lib_tok = _login(client, "librarian", "lib123")["token"]
        adm_tok = _login(client, "admin", "admin123")["token"]

        # Unauthenticated -> 401; Student/Librarian -> 403
        assert client.get("/api/admin/users").status_code == 401
        assert client.get("/api/admin/users", headers={"Authorization": f"Bearer {stu_tok}"}).status_code == 403
        assert client.get("/api/admin/users", headers={"Authorization": f"Bearer {lib_tok}"}).status_code == 403

        # Admin can list, create, update role, and toggle active status
        r_list = client.get("/api/admin/users", headers={"Authorization": f"Bearer {adm_tok}"})
        assert r_list.status_code == 200
        assert len(r_list.json()["users"]) == 8

        r_create = client.post(
            "/api/admin/users",
            headers={"Authorization": f"Bearer {adm_tok}"},
            json={"username": "lib2", "email": "lib2@gmu.edu.in", "full_name": "Assistant Lib", "password": "secret123", "role": "LIBRARIAN"},
        )
        assert r_create.status_code == 200
        uid = r_create.json()["user"]["id"]

        r_role = client.patch(
            f"/api/admin/users/{uid}/role",
            headers={"Authorization": f"Bearer {adm_tok}"},
            json={"role": "ADMIN"},
        )
        assert r_role.status_code == 200
        assert r_role.json()["user"]["role"] == "ADMIN"

        r_tog = client.patch(
            f"/api/admin/users/{uid}/toggle-active",
            headers={"Authorization": f"Bearer {adm_tok}"},
        )
        assert r_tog.status_code == 200
        assert r_tog.json()["user"]["is_active"] is False

        # Deactivated user cannot log in
        assert client.post("/api/auth/login", json={"username": "lib2", "password": "secret123"}).status_code == 401

        # Self-registration creates STUDENT + Student profile
        r_reg = client.post(
            "/api/auth/register",
            json={
                "username": "4GM24CS088",
                "email": "megha@gmu.edu.in",
                "full_name": "Megha Joshi",
                "password": "mypassword1",
                "department": "CSE",
                "semester": 3,
            },
        )
        assert r_reg.status_code == 200
        assert r_reg.json()["user"]["role"] == "STUDENT"
        assert r_reg.json()["user"]["student_id"] is not None
