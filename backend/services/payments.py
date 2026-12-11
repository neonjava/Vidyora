"""Payment gateway test-mode orders, HMAC webhook settlement, PDF receipts & lost-book replacement."""

from __future__ import annotations

import hashlib
import hmac
import io
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import HTTPException
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import Book, BookCopy, Borrowing, PaymentTransaction, Student, User
from backend.services.circulation import record_audit, sync_book_copy_counts

settings = get_settings()


def compute_webhook_signature(gateway_order_id: str, gateway_payment_id: str, status_val: str) -> str:
    """Compute HMAC-SHA256 signature for Razorpay/Stripe webhook verification."""
    payload = f"{gateway_order_id}|{gateway_payment_id}|{status_val}".encode("utf-8")
    return hmac.new(settings.payment_webhook_secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def create_payment_order_service(
    db: Session,
    student_id: int,
    amount: Optional[float] = None,
    payment_type: str = "FINE",
    provider: str = "RAZORPAY_TEST",
    borrowing_id: Optional[int] = None,
    copy_id: Optional[int] = None,
    actor: Optional[User] = None,
) -> Dict[str, Any]:
    """Create a pending Razorpay/Stripe test-mode order for fines or lost-book replacement."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    due_amount = float(student.fine_balance or 0.0)
    if payment_type == "LOST_REPLACEMENT" and copy_id:
        copy = db.query(BookCopy).filter(BookCopy.id == copy_id).first()
        if copy and copy.book:
            due_amount = max(due_amount, float(copy.book.replacement_cost or 550.0))

    charge_amount = round(float(amount if amount is not None else due_amount), 2)
    if charge_amount <= 0:
        raise HTTPException(status_code=400, detail="No outstanding fine or replacement fee due")

    order_id = f"order_{provider[:3].lower()}_{uuid.uuid4().hex[:10]}"
    receipt_no = f"RCPT-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    tx = PaymentTransaction(
        student_id=student.id,
        borrowing_id=borrowing_id,
        copy_id=copy_id,
        payment_type=payment_type,
        amount_inr=charge_amount,
        provider=provider,
        gateway_order_id=order_id,
        status="PENDING",
        receipt_number=receipt_no,
    )
    db.add(tx)
    db.flush()
    record_audit(
        db,
        actor,
        "PAYMENT_ORDER_CREATED",
        "payment",
        str(tx.id),
        f"Created {provider} order {order_id} for ₹{charge_amount:.2f} ({student.usn}).",
    )
    db.commit()

    sample_payment_id = f"pay_{uuid.uuid4().hex[:10]}"
    sample_sig = compute_webhook_signature(order_id, sample_payment_id, "CAPTURED")
    return {
        "success": True,
        "transaction_id": tx.id,
        "student_id": student.id,
        "student_usn": student.usn,
        "provider": provider,
        "payment_type": payment_type,
        "amount_inr": charge_amount,
        "currency": "INR",
        "gateway_order_id": order_id,
        "receipt_number": receipt_no,
        "status": tx.status,
        "test_webhook_payload": {
            "gateway_order_id": order_id,
            "gateway_payment_id": sample_payment_id,
            "status": "CAPTURED",
            "signature": sample_sig,
        },
    }


def process_payment_webhook_service(
    db: Session,
    gateway_order_id: str,
    gateway_payment_id: str,
    status_val: str,
    signature: str,
    actor: Optional[User] = None,
) -> Dict[str, Any]:
    """Verify HMAC-SHA256 gateway webhook, capture payment, and settle student balances."""
    expected_sig = compute_webhook_signature(gateway_order_id, gateway_payment_id, status_val)
    if not signature or not hmac.compare_digest(signature.strip(), expected_sig):
        raise HTTPException(status_code=401, detail="Invalid payment webhook HMAC signature")

    tx = db.query(PaymentTransaction).filter(PaymentTransaction.gateway_order_id == gateway_order_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Payment order not found")

    if tx.status == "CAPTURED":
        return {
            "success": True,
            "idempotent": True,
            "message": f"Order {gateway_order_id} already captured (Receipt {tx.receipt_number}).",
            "receipt_number": tx.receipt_number,
            "status": tx.status,
        }

    tx.gateway_payment_id = gateway_payment_id
    tx.status = status_val
    student = db.query(Student).filter(Student.id == tx.student_id).first()

    if status_val == "CAPTURED" and student:
        student.fine_balance = round(max(0.0, float(student.fine_balance or 0.0) - tx.amount_inr), 2)
        if student.fine_balance == 0.0:
            loans = db.query(Borrowing).filter(Borrowing.student_id == student.id, Borrowing.fine_amount > 0).all()
            for ln in loans:
                ln.fine_paid = True
        if tx.borrowing_id:
            ln = db.query(Borrowing).filter(Borrowing.id == tx.borrowing_id).first()
            if ln:
                ln.fine_paid = True

    record_audit(
        db,
        actor,
        "PAYMENT_WEBHOOK",
        "payment",
        str(tx.id),
        f"Webhook {status_val} for {gateway_order_id} (₹{tx.amount_inr:.2f}, Receipt {tx.receipt_number}).",
    )
    db.commit()
    return {
        "success": status_val == "CAPTURED",
        "message": f"Payment {status_val} via {tx.provider}. Receipt {tx.receipt_number}.",
        "receipt_number": tx.receipt_number,
        "receipt_pdf_url": f"/api/payments/receipt/{tx.receipt_number}/pdf",
        "remaining_fine_inr": student.fine_balance if student else 0.0,
        "status": tx.status,
    }


def report_lost_copy_service(
    db: Session,
    copy_id: int,
    borrowing_id: Optional[int] = None,
    notes: Optional[str] = None,
    actor: Optional[User] = None,
) -> Dict[str, Any]:
    """Mark a physical BookCopy Lost, close active loan as LOST, and charge replacement fee."""
    copy = db.query(BookCopy).filter(BookCopy.id == copy_id).first()
    if not copy:
        raise HTTPException(status_code=404, detail="BookCopy not found")
    book = db.query(Book).filter(Book.id == copy.book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    loan: Optional[Borrowing] = None
    if borrowing_id:
        loan = db.query(Borrowing).filter(Borrowing.id == borrowing_id).first()
    if loan is None:
        loan = (
            db.query(Borrowing)
            .filter(Borrowing.copy_id == copy.id, Borrowing.status.in_(["ACTIVE", "OVERDUE"]))
            .first()
        )

    copy.status = "Lost"
    copy.condition = "Damaged"
    replacement_fee = float(book.replacement_cost or 550.0)
    charged_usn = None
    student: Optional[Student] = None

    if loan:
        loan.status = "LOST"
        loan.returned_at = datetime.now(timezone.utc)
        loan.fine_amount = float(loan.fine_amount or 0.0) + replacement_fee
        student = db.query(Student).filter(Student.id == loan.student_id).first()
        if student:
            student.fine_balance = round(float(student.fine_balance or 0.0) + replacement_fee, 2)
            charged_usn = student.usn

    sync_book_copy_counts(db, book)
    record_audit(
        db,
        actor,
        "REPORT_LOST_COPY",
        "book_copy",
        str(copy.id),
        f"Marked copy {copy.accession_number} ('{book.title}') LOST. Fee ₹{replacement_fee:.2f}"
        + (f" charged to {charged_usn}." if charged_usn else ".")
        + (f" Notes: {notes}" if notes else ""),
    )
    db.commit()
    return {
        "success": True,
        "copy_id": copy.id,
        "accession_number": copy.accession_number,
        "replacement_fee_inr": replacement_fee,
        "charged_student_usn": charged_usn,
        "student_fine_balance": student.fine_balance if student else None,
        "message": f"Copy {copy.accession_number} marked Lost. Replacement fee ₹{replacement_fee:.2f} assessed.",
    }


def build_receipt_pdf(tx: PaymentTransaction, student: Optional[Student]) -> bytes:
    """Render a clean PDF receipt using Pillow."""
    im = Image.new("RGB", (850, 560), (248, 254, 255))
    d = ImageDraw.Draw(im)
    try:
        f_title = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 28)
        f_sub = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 18)
        f_body = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 17)
    except Exception:
        f_title = f_sub = f_body = ImageFont.load_default()

    d.rectangle((0, 0, 850, 96), fill=(14, 116, 144))
    d.text((36, 22), "GMU INTELLIGENT LIBRARY", fill=(255, 255, 255), font=f_title)
    d.text((36, 58), "OFFICIAL PAYMENT RECEIPT", fill=(207, 250, 254), font=f_sub)

    d.rounded_rectangle((30, 120, 820, 520), radius=18, fill=(255, 255, 255), outline=(103, 232, 249), width=3)

    rows = [
        ("Receipt Number:", tx.receipt_number),
        ("Date (UTC):", tx.created_at.strftime("%Y-%m-%d %H:%M:%S") if tx.created_at else "-"),
        ("Student:", f"{student.name} ({student.usn})" if student else f"Student #{tx.student_id}"),
        ("Department:", student.department if student else "-"),
        ("Payment Type:", tx.payment_type),
        ("Provider:", tx.provider),
        ("Gateway Order ID:", tx.gateway_order_id),
        ("Gateway Payment ID:", tx.gateway_payment_id or "PENDING"),
        ("Amount Paid:", f"INR {tx.amount_inr:.2f}"),
        ("Transaction Status:", tx.status),
    ]
    y = 148
    for label, val in rows:
        d.text((56, y), label, fill=(61, 98, 112), font=f_sub)
        d.text((310, y), str(val), fill=(15, 45, 58), font=f_body)
        y += 35

    buf = io.BytesIO()
    im.save(buf, format="PDF", resolution=150.0)
    return buf.getvalue()
