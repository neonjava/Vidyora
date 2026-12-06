"""Comprehensive unit & integration test suite for the Intelligent Library Management System."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.database import init_db
from backend.engines import (
    unit1_logic,
    unit2_combinatorics,
    unit3_relations,
    unit4_recurrence,
    unit5_graphs,
    unit6_optimization,
)
from backend.main import app


@pytest.fixture(autouse=True)
def reset_db():
    init_db(force_reseed=True)
    yield
    init_db(force_reseed=True)


def test_unit1_logic_equivalence_and_rules():
    res = unit1_logic.evaluate_rules(p=True, q=True, r=False, s=False, action="ISSUE")
    assert res["decisions"]["can_issue"] is True
    assert res["equivalence_tautology_verified"] is True
    assert len(res["truth_table"]) == 16
    assert len(res["rules_of_inference_summary"]) == 4

    denied = unit1_logic.evaluate_rules(p=True, q=False, r=False, s=False, action="ISSUE")
    assert denied["decisions"]["can_issue"] is False
    assert denied["decisions"]["can_reserve"] is True

    ret = unit1_logic.evaluate_rules(p=True, q=True, r=True, s=True, action="RETURN")
    assert ret["decisions"]["can_return"] is True
    assert len(ret["inference_steps"]) == 3


def test_unit2_combinatorics_and_induction():
    res = unit2_combinatorics.compute_counting(
        n_books=8, r_select=3, dept_counts=[3, 2, 3], n_bins=4, r_copies=6, binomial_n=5, induction_n=6
    )
    assert res["fundamental_counting"]["sum_rule"]["result"] == 8
    assert res["fundamental_counting"]["product_rule"]["result"] == 18
    assert res["arrangements_and_selections"]["permutations"]["result"] == 336
    assert res["arrangements_and_selections"]["combinations"]["result"] == 56
    assert res["combinations_with_repetition"]["result"] == 84
    assert abs(res["binomial_theorem"]["direct_power"] - res["binomial_theorem"]["expansion_sum"]) < 1e-5
    assert res["mathematical_induction"]["all_verified"] is True
    assert res["well_ordering_principle"]["least_element"] == 5

    sq = unit2_combinatorics.compute_counting(induction_n=5, induction_formula="sum_of_squares")
    assert sq["mathematical_induction"]["all_verified"] is True
    assert sq["mathematical_induction"]["verification_table"][-1]["lhs"] == 55


def test_unit4_recurrence_distinct_and_repeated():
    suite = unit4_recurrence.compute_recurrence_suite(
        first_a0=120, first_c=0.85, first_d=18, second_c1=1.0, second_c2=0.5, second_a0=10, second_a1=16, periods=10
    )
    assert suite["first_order_inventory"]["max_numerical_error"] < 1e-6
    assert suite["second_order_demand"]["root_type"] == "DISTINCT_REAL_ROOTS"
    assert suite["second_order_demand"]["max_numerical_error"] < 1e-6
    assert suite["repeated_root_benchmark"]["root_type"] == "REPEATED_REAL_ROOT"
    assert suite["repeated_root_benchmark"]["max_numerical_error"] < 1e-6
    assert suite["first_order_reservations"]["max_numerical_error"] < 1e-6
    assert suite["counting_recurrence_fibonacci"]["max_numerical_error"] < 1e-6
    assert suite["catalog_search_recurrence"]["exact_comparisons"] == 11


def test_unit5_graphs_tarjan_and_huffman():
    res = unit5_graphs.analyze_graph_suite(source="A", target="G", huffman_message="LIB-DM-9781260091991")
    assert res["undirected_network"]["handshaking_lemma"]["verified"] is True
    assert res["path_and_distances"]["shortest_distance"] == 4
    assert set(res["biconnectivity"]["cut_points"]) == {"C", "D"}
    assert ["C", "D"] in res["biconnectivity"]["bridges"]
    assert ["D", "H"] in res["biconnectivity"]["bridges"]
    assert res["self_complementary_analysis"]["is_self_complementary"] is True
    huf = res["huffman_prefix_codes"]
    assert huf["is_prefix_free"] is True
    assert huf["roundtrip_verified"] is True


def test_unit6_optimization_and_lagrange():
    res = unit6_optimization.run_optimization_suite()
    assert res["hessian_and_convexity"]["is_convex"] is True
    assert res["lagrange_multipliers"]["optimal_x"] == pytest.approx(12.0, abs=1e-3)
    assert res["lagrange_multipliers"]["optimal_y"] == pytest.approx(10.0, abs=1e-3)
    statuses = {e["learning_rate"]: e["status"] for e in res["gradient_descent_experiments"]}
    assert statuses[0.15] == "CONVERGED"

    saddle = unit6_optimization.run_optimization_suite(a=1.0, b=-1.0, c=2.0)
    assert saddle["hessian_and_convexity"]["is_convex"] is False
    assert "Indefinite" in saddle["hessian_and_convexity"]["classification"]

    concave = unit6_optimization.run_optimization_suite(a=-2.0, b=-1.5, c=0.4)
    assert "Negative Definite" in concave["hessian_and_convexity"]["classification"]


def test_api_end_to_end_and_backend_inspector():
    with TestClient(app) as client:
        r_home = client.get("/")
        assert r_home.status_code == 200
        assert "Intelligent Library" in r_home.text

        # Auth login / me / logout
        r_bad = client.post("/api/auth/login", json={"username": "librarian", "password": "wrong"})
        assert r_bad.status_code == 401

        r_login = client.post("/api/auth/login", json={"username": "librarian", "password": "lib123"})
        assert r_login.status_code == 200
        token = r_login.json()["token"]
        assert r_login.json()["user"]["role"] == "LIBRARIAN"

        r_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert r_me.status_code == 200
        assert r_me.json()["user"]["username"] == "librarian"

        r_stu_login = client.post("/api/auth/login", json={"username": "4GM24CS001", "password": "student123"})
        assert r_stu_login.status_code == 200
        assert r_stu_login.json()["user"]["role"] == "STUDENT"

        r_logout = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
        assert r_logout.status_code == 200

        r_over = client.get("/api/library/overview")
        assert r_over.status_code == 200
        overview = r_over.json()
        assert "_backend_trace" in overview
        assert overview["kpis"]["total_students"] == 6

        # Student 1 (Aarav, eligible, no overdue) borrows Book 4 (Convex Optimization, 2 avail)
        r_issue = client.post("/api/library/issue", json={"student_id": 1, "book_id": 4})
        assert r_issue.status_code == 200
        assert r_issue.json()["success"] is True
        assert "_backend_trace" in r_issue.json()

        # Student 3 (Rohan, has_overdue=True) tries to borrow Book 4 -> Denied by Unit 1 Logic
        r_deny = client.post("/api/library/issue", json={"student_id": 3, "book_id": 4})
        assert r_deny.status_code == 200
        assert r_deny.json()["success"] is False

        # Unit 3 API
        r_u3 = client.post("/api/units/3-relations", json={"relation_mode": "same_department"})
        assert r_u3.status_code == 200
        u3_data = r_u3.json()
        assert u3_data["relation_matrix_analysis"]["properties"]["is_equivalence_relation"] is True
        assert len(u3_data["hasse_diagram"]["covering_edges"]) >= 5
        assert len(u3_data["priority_hasse_diagram"]["covering_edges"]) == 4
        assert u3_data["cartesian_products"]["B_cross_A_size"] >= 8

        # Unit 5 & 6 APIs with live DB snapshot
        r_u5 = client.post("/api/units/5-graphs", json={"source": "A", "target": "G", "subgraph_cluster": "Core"})
        assert r_u5.status_code == 200
        assert r_u5.json()["live_bipartite_borrowing_graph"]["edge_count"] >= 7

        r_u6 = client.post("/api/units/6-optimization", json={"budget": 100, "alpha": 0.6, "beta": 0.4})
        assert r_u6.status_code == 200
        assert len(r_u6.json()["book_recommendations"]) >= 8

        # Student & Book CRUD + Eligibility Toggle + Return
        r_stu = client.post(
            "/api/library/students",
            json={"usn": "4GM24CS099", "card_id": "LIB-199", "name": "Ananya Rao", "department": "CSE", "semester": 3, "borrow_limit": 4},
        )
        assert r_stu.status_code == 200
        assert r_stu.json()["overview"]["kpis"]["total_students"] == 7

        r_bk = client.post(
            "/api/library/books",
            json={"isbn": "978-0201558029", "title": "Concrete Mathematics", "author": "Ronald Graham", "category_code": "CAT-DM", "total_copies": 3, "demand_score": 88, "priority_level": "Core"},
        )
        assert r_bk.status_code == 200
        assert r_bk.json()["overview"]["kpis"]["total_titles"] == 9

        r_tog = client.post("/api/library/students/1/toggle-eligibility")
        assert r_tog.status_code == 200
        assert r_tog.json()["success"] is True

        # Student Dashboard & Reservation Cancel
        r_sd = client.get("/api/library/student-dashboard/3")
        assert r_sd.status_code == 200
        sd = r_sd.json()
        assert sd["kpis"]["pending_fine_inr"] == 50
        assert sd["eligibility_summary"]["can_borrow_available"] is False

        r_sd1 = client.get("/api/library/student-dashboard/1")
        assert r_sd1.status_code == 200
        waiting_res = [r for r in r_sd1.json()["my_reservations"] if r["status"] == "WAITING"]
        assert len(waiting_res) >= 1
        r_cancel = client.post(f"/api/library/reservations/{waiting_res[0]['id']}/cancel")
        assert r_cancel.status_code == 200
        assert r_cancel.json()["success"] is True

        # Backend Architecture & Logs
        r_arch = client.get("/api/backend/architecture")
        assert r_arch.status_code == 200
        arch = r_arch.json()
        assert len(arch["database_tables"]) >= 6
        assert len(arch["recent_traces"]) >= 1

        r_logs = client.get("/api/backend/logs")
        assert r_logs.status_code == 200
        assert len(r_logs.json()["persisted_logs"]) >= 1
