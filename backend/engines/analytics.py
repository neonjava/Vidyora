"""Analytics Dashboard Engine: Demand Forecasting, Popular Titles, Overdue Trends & Inventory Alerts."""

from __future__ import annotations

from typing import Any, Dict, List

from backend.engines import unit4_recurrence


def compute_analytics_overview(
    students: List[Dict[str, Any]],
    books: List[Dict[str, Any]],
    borrowings: List[Dict[str, Any]],
    reservations: List[Dict[str, Any]],
    forecast_periods: int = 8,
) -> Dict[str, Any]:
    """Aggregate live library data into demand forecasts, popular titles, overdue trends & inventory alerts."""
    # 1. Popular Titles
    borrow_counts: Dict[int, int] = {}
    active_counts: Dict[int, int] = {}
    for br in borrowings:
        bid = br["book_id"]
        borrow_counts[bid] = borrow_counts.get(bid, 0) + 1
        if br.get("status") in {"ACTIVE", "OVERDUE"}:
            active_counts[bid] = active_counts.get(bid, 0) + 1

    wait_counts: Dict[int, int] = {}
    for rs in reservations:
        if rs.get("status") == "WAITING":
            bid = rs["book_id"]
            wait_counts[bid] = wait_counts.get(bid, 0) + 1

    popular_titles = []
    for b in books:
        bid = b["id"]
        total_br = borrow_counts.get(bid, 0)
        waiting = wait_counts.get(bid, 0)
        total_c = max(1, b["total_copies"])
        avail_c = b["available_copies"]
        util_pct = round(((total_c - avail_c) / total_c) * 100.0, 1)
        popularity_index = round(total_br * 20 + waiting * 15 + b.get("demand_score", 50), 1)
        popular_titles.append({
            "book_id": bid,
            "title": b["title"],
            "author": b["author"],
            "category_code": b["category_code"],
            "total_borrowings": total_br,
            "active_borrowings": active_counts.get(bid, 0),
            "waiting_reservations": waiting,
            "utilization_pct": util_pct,
            "demand_score": b.get("demand_score", 50),
            "popularity_index": popularity_index,
        })
    popular_titles.sort(key=lambda x: x["popularity_index"], reverse=True)

    # 2. Inventory Alerts
    inventory_alerts = []
    for b in books:
        bid = b["id"]
        avail = b["available_copies"]
        waiting = wait_counts.get(bid, 0)
        if avail == 0 and waiting > 0:
            severity = "CRITICAL"
            recommended_add = max(2, waiting + 1)
            msg = f"Out of stock with {waiting} waiting student(s) — restock +{recommended_add} copies."
        elif avail == 0:
            severity = "HIGH"
            recommended_add = 2
            msg = "Zero copies on shelf — monitor returns closely."
        elif avail <= 1:
            severity = "LOW_STOCK"
            recommended_add = 1
            msg = f"Only {avail} copy remaining (utilization {round((1 - avail / max(1, b['total_copies'])) * 100)}%)."
        else:
            continue
        inventory_alerts.append({
            "book_id": bid,
            "isbn": b["isbn"],
            "title": b["title"],
            "category_code": b["category_code"],
            "available_copies": avail,
            "total_copies": b["total_copies"],
            "waiting_reservations": waiting,
            "severity": severity,
            "recommended_restock": recommended_add,
            "message": msg,
        })
    sev_order = {"CRITICAL": 0, "HIGH": 1, "LOW_STOCK": 2}
    inventory_alerts.sort(key=lambda a: (sev_order.get(a["severity"], 9), -a["waiting_reservations"]))

    # 3. Overdue Trends (by department & overall)
    stu_map = {s["id"]: s for s in students}
    dept_stats: Dict[str, Dict[str, Any]] = {}
    for s in students:
        dept = s["department"]
        entry = dept_stats.setdefault(dept, {"department": dept, "students": 0, "overdue_students": 0, "total_fine_inr": 0.0})
        entry["students"] += 1
        if s.get("has_overdue"):
            entry["overdue_students"] += 1
        entry["total_fine_inr"] = round(entry["total_fine_inr"] + float(s.get("fine_balance", 0.0)), 2)

    overdue_loans = [br for br in borrowings if br.get("status") == "OVERDUE"]
    active_loans = [br for br in borrowings if br.get("status") in {"ACTIVE", "OVERDUE"}]
    overdue_rate_pct = round((len(overdue_loans) / max(1, len(active_loans))) * 100.0, 1)
    total_fines_inr = round(sum(float(s.get("fine_balance", 0.0)) for s in students), 2)

    # 4. Demand Forecasting (Unit 4 1st-order & 2nd-order projection anchored to live metrics)
    total_avail = sum(b["available_copies"] for b in books)
    avg_demand = sum(b.get("demand_score", 50) for b in books) / max(1, len(books))
    inv_forecast = unit4_recurrence.solve_first_order(
        a0=float(max(10, total_avail)),
        c=0.88,
        d=round(max(2.0, len(active_loans) * 0.65), 2),
        periods=forecast_periods,
    )
    demand_forecast = unit4_recurrence.solve_second_order(
        c1=0.95,
        c2=0.15,
        a0=round(avg_demand * 0.25, 2),
        a1=round(avg_demand * 0.29, 2),
        periods=forecast_periods,
    )

    return {
        "summary": {
            "total_titles": len(books),
            "total_borrowings": len(borrowings),
            "active_loans": len(active_loans),
            "overdue_loans": len(overdue_loans),
            "overdue_rate_pct": overdue_rate_pct,
            "total_outstanding_fines_inr": total_fines_inr,
            "critical_alerts": sum(1 for a in inventory_alerts if a["severity"] == "CRITICAL"),
            "total_alerts": len(inventory_alerts),
        },
        "popular_titles": popular_titles,
        "inventory_alerts": inventory_alerts,
        "overdue_trends": {
            "overdue_rate_pct": overdue_rate_pct,
            "total_outstanding_fines_inr": total_fines_inr,
            "department_breakdown": list(dept_stats.values()),
            "overdue_students": [
                {
                    "student_id": s["id"],
                    "usn": s["usn"],
                    "name": s["name"],
                    "department": s["department"],
                    "overdue_days": s["overdue_days"],
                    "fine_balance": s.get("fine_balance", 0.0),
                }
                for s in students
                if s.get("has_overdue") or float(s.get("fine_balance", 0.0)) > 0
            ],
        },
        "demand_forecast": {
            "inventory_projection": inv_forecast["table"],
            "inventory_closed_form": inv_forecast["closed_form_solution"],
            "demand_projection": demand_forecast["table"],
            "demand_closed_form": demand_forecast["closed_form_solution"],
        },
    }
