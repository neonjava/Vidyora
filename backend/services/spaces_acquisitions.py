"""Physical Reading Room Seat Booking and Acquisitions / Department Budget workflows."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.database import AcquisitionRequest, DepartmentBudget, SeatBooking, Student, StudyRoomSeat, User
from backend.services.circulation import record_audit


def list_spaces_overview(db: Session, booking_date: Optional[str] = None, student_id: Optional[int] = None) -> Dict[str, Any]:
    """List reading room desks/discussion pods and active bookings."""
    target_date = booking_date or datetime.now(timezone.utc).date().isoformat()
    seats = db.query(StudyRoomSeat).order_by(StudyRoomSeat.id).all()
    bookings_q = db.query(SeatBooking).filter(SeatBooking.booking_date == target_date, SeatBooking.status == "CONFIRMED")
    bookings = bookings_q.all()

    booked_slots_by_seat: Dict[int, list[str]] = {}
    for bk in bookings:
        booked_slots_by_seat.setdefault(bk.seat_id, []).append(bk.slot)

    student_lookup = {s.id: s for s in db.query(Student).all()}
    seat_lookup = {s.id: s for s in seats}

    my_q = db.query(SeatBooking).order_by(SeatBooking.id.desc())
    if student_id:
        my_q = my_q.filter(SeatBooking.student_id == student_id)
    recent_bookings = my_q.limit(30).all()

    return {
        "booking_date": target_date,
        "slots": ["09:00-12:00", "12:00-15:00", "15:00-18:00"],
        "seats": [
            {
                "id": st.id,
                "code": st.code,
                "zone": st.zone,
                "seat_type": st.seat_type,
                "capacity": st.capacity,
                "is_active": st.is_active,
                "booked_slots": booked_slots_by_seat.get(st.id, []),
            }
            for st in seats
        ],
        "bookings": [
            {
                "id": b.id,
                "seat_id": b.seat_id,
                "seat_code": seat_lookup[b.seat_id].code if b.seat_id in seat_lookup else "",
                "zone": seat_lookup[b.seat_id].zone if b.seat_id in seat_lookup else "",
                "student_id": b.student_id,
                "student_name": student_lookup[b.student_id].name if b.student_id in student_lookup else "",
                "student_usn": student_lookup[b.student_id].usn if b.student_id in student_lookup else "",
                "booking_date": b.booking_date,
                "slot": b.slot,
                "status": b.status,
            }
            for b in recent_bookings
        ],
    }


def book_seat_service(
    db: Session,
    seat_id: int,
    student_id: int,
    booking_date: str,
    slot: str,
    actor: Optional[User] = None,
) -> Dict[str, Any]:
    """Reserve a reading hall seat or discussion pod for a date + slot, preventing double booking."""
    seat = db.query(StudyRoomSeat).filter(StudyRoomSeat.id == seat_id, StudyRoomSeat.is_active == True).first()  # noqa: E712
    student = db.query(Student).filter(Student.id == student_id).first()
    if not seat or not student:
        raise HTTPException(status_code=404, detail="Seat or Student not found")

    conflict = (
        db.query(SeatBooking)
        .filter(
            SeatBooking.seat_id == seat.id,
            SeatBooking.booking_date == booking_date.strip(),
            SeatBooking.slot == slot,
            SeatBooking.status == "CONFIRMED",
        )
        .first()
    )
    if conflict:
        raise HTTPException(status_code=409, detail=f"Seat {seat.code} is already booked on {booking_date} ({slot})")

    booking = SeatBooking(
        seat_id=seat.id,
        student_id=student.id,
        booking_date=booking_date.strip(),
        slot=slot,
        status="CONFIRMED",
    )
    db.add(booking)
    db.flush()
    record_audit(
        db,
        actor,
        "BOOK_SEAT",
        "seat_booking",
        str(booking.id),
        f"Booked {seat.code} ({seat.zone}) for {student.usn} on {booking_date} {slot}.",
    )
    db.commit()
    return {
        "success": True,
        "booking_id": booking.id,
        "message": f"Confirmed {seat.code} ({seat.zone}) for {booking_date} · {slot}.",
    }


def cancel_seat_booking_service(
    db: Session,
    booking_id: int,
    current_user: User,
) -> Dict[str, Any]:
    """Cancel a confirmed reading room seat booking."""
    booking = db.query(SeatBooking).filter(SeatBooking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Seat booking not found")
    if current_user.role == "STUDENT" and booking.student_id != current_user.student_id:
        raise HTTPException(status_code=403, detail="Cannot cancel another student's seat booking")
    if booking.status == "CANCELLED":
        return {"success": True, "message": "Booking was already cancelled."}
    booking.status = "CANCELLED"
    record_audit(db, current_user, "CANCEL_SEAT", "seat_booking", str(booking.id), f"Cancelled seat booking #{booking.id}.")
    db.commit()
    return {"success": True, "message": "Seat booking cancelled."}


def list_acquisitions_overview(db: Session) -> Dict[str, Any]:
    """List student/faculty acquisition requests and department acquisition budgets."""
    budgets = db.query(DepartmentBudget).order_by(DepartmentBudget.department).all()
    requests = db.query(AcquisitionRequest).order_by(AcquisitionRequest.id.desc()).all()
    user_map = {u.id: u for u in db.query(User).all()}

    return {
        "budgets": [
            {
                "id": b.id,
                "department": b.department,
                "fiscal_year": b.fiscal_year,
                "allocated_inr": round(b.allocated_inr, 2),
                "spent_inr": round(b.spent_inr, 2),
                "remaining_inr": round(max(0.0, b.allocated_inr - b.spent_inr), 2),
            }
            for b in budgets
        ],
        "requests": [
            {
                "id": r.id,
                "title": r.title,
                "author": r.author,
                "isbn": r.isbn,
                "department": r.department,
                "estimated_cost_inr": round(r.estimated_cost_inr, 2),
                "vendor_name": r.vendor_name,
                "po_number": r.po_number,
                "status": r.status,
                "notes": r.notes,
                "requester": user_map[r.requester_user_id].full_name if r.requester_user_id in user_map else "User",
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in requests
        ],
    }


def create_acquisition_request_service(
    db: Session,
    requester: User,
    title: str,
    author: str,
    department: str,
    estimated_cost_inr: float,
    isbn: Optional[str] = None,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Submit a new book purchase/acquisition suggestion."""
    row = AcquisitionRequest(
        requester_user_id=requester.id,
        title=title.strip(),
        author=author.strip(),
        isbn=isbn.strip() if isbn else None,
        department=department.strip(),
        estimated_cost_inr=round(float(estimated_cost_inr), 2),
        status="REQUESTED",
        notes=notes,
    )
    db.add(row)
    db.flush()
    record_audit(
        db,
        requester,
        "ACQUISITION_REQUEST",
        "acquisition",
        str(row.id),
        f"Requested purchase of '{row.title}' ({row.department}, est ₹{row.estimated_cost_inr:.0f}).",
    )
    db.commit()
    return {"success": True, "request_id": row.id, "message": f"Submitted book request '{row.title}' for review."}


def update_acquisition_service(
    db: Session,
    request_id: int,
    status_val: str,
    vendor_name: Optional[str] = None,
    po_number: Optional[str] = None,
    estimated_cost_inr: Optional[float] = None,
    actor: Optional[User] = None,
) -> Dict[str, Any]:
    """Approve/Order/Receive acquisition requests and debit department budgets on PO placement."""
    row = db.query(AcquisitionRequest).filter(AcquisitionRequest.id == request_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Acquisition request not found")

    prev_status = row.status
    if vendor_name is not None:
        row.vendor_name = vendor_name.strip() or None
    if po_number is not None:
        row.po_number = po_number.strip() or None
    if estimated_cost_inr is not None:
        row.estimated_cost_inr = round(float(estimated_cost_inr), 2)

    # Debit department budget once when transitioning into ORDERED or RECEIVED from pre-order status
    if status_val in {"ORDERED", "RECEIVED"} and prev_status not in {"ORDERED", "RECEIVED"}:
        budget = db.query(DepartmentBudget).filter(DepartmentBudget.department == row.department).first()
        if budget:
            if budget.spent_inr + row.estimated_cost_inr > budget.allocated_inr:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient {row.department} budget (remaining ₹{budget.allocated_inr - budget.spent_inr:.0f})",
                )
            budget.spent_inr = round(budget.spent_inr + row.estimated_cost_inr, 2)

    row.status = status_val
    record_audit(
        db,
        actor,
        "ACQUISITION_UPDATE",
        "acquisition",
        str(row.id),
        f"Acquisition '{row.title}' -> {status_val}" + (f" (PO {row.po_number})" if row.po_number else ""),
    )
    db.commit()
    return {"success": True, "message": f"Updated '{row.title}' to {status_val}."}
