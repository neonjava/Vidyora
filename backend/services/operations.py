"""Library Operations: QR/Barcode Check-in/out, Email Reminders, and Bulk CSV Book Import."""

from __future__ import annotations

import csv
import io
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any, Dict, List, Optional

import qrcode
import qrcode.image.svg
from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import Book, BookCopy, Borrowing, Category, EmailNotification, Student, User, create_book_copies_for_book
from backend.services.circulation import issue_book_service, record_audit, return_book_service

settings = get_settings()


def generate_qr_svg(payload: str) -> str:
    """Generate a compact SVG QR code string for a book ISBN or student card."""
    qr = qrcode.QRCode(border=2, box_size=8)
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode("utf-8")


def _resolve_book_or_copy(db: Session, code: str) -> tuple[Optional[Book], Optional[BookCopy]]:
    raw = code.strip()
    if raw.upper().startswith("LIB-COPY:"):
        parts = raw.split(":", 3)
        if len(parts) >= 2 and parts[1].isdigit():
            cp = db.query(BookCopy).filter(BookCopy.id == int(parts[1])).first()
            if cp:
                return cp.book, cp
        if len(parts) >= 3:
            cp = db.query(BookCopy).filter(BookCopy.accession_number.ilike(parts[2])).first()
            if cp:
                return cp.book, cp

    cp = (
        db.query(BookCopy)
        .filter((BookCopy.accession_number.ilike(raw)) | (BookCopy.barcode_id.ilike(raw)))
        .first()
    )
    if cp:
        return cp.book, cp

    if raw.upper().startswith("LIB-BOOK:"):
        parts = raw.split(":", 2)
        if len(parts) >= 2 and parts[1].isdigit():
            bk = db.query(Book).filter(Book.id == int(parts[1])).first()
            if bk:
                return bk, None
        if len(parts) == 3:
            bk = db.query(Book).filter(Book.isbn == parts[2]).first()
            if bk:
                return bk, None

    bk = db.query(Book).filter(Book.isbn == raw).first()
    if bk:
        return bk, None
    if raw.isdigit():
        return db.query(Book).filter(Book.id == int(raw)).first(), None
    return None, None


def _resolve_student(db: Session, student_code: str) -> Optional[Student]:
    raw = student_code.strip()
    if raw.upper().startswith("LIB-STU:"):
        parts = raw.split(":", 2)
        if len(parts) >= 2 and parts[1].isdigit():
            st = db.query(Student).filter(Student.id == int(parts[1])).first()
            if st:
                return st
        if len(parts) == 3:
            raw = parts[2]
    return (
        db.query(Student)
        .filter((Student.usn.ilike(raw)) | (Student.card_id.ilike(raw)))
        .first()
    )


def process_qr_scan(
    db: Session,
    code: str,
    student_code: Optional[str] = None,
    actor: Optional[User] = None,
) -> Dict[str, Any]:
    """Perform copy-aware QR/Barcode Check-Out (issue) or Check-In (return)."""
    book, copy = _resolve_book_or_copy(db, code)
    if not book:
        raise HTTPException(status_code=404, detail=f"No book or copy matched QR/Barcode '{code}'")

    student = _resolve_student(db, student_code) if student_code and student_code.strip() else None
    if student_code and student_code.strip() and not student:
        raise HTTPException(status_code=404, detail=f"No student matched card/USN '{student_code}'")

    if student:
        loan_q = db.query(Borrowing).filter(
            Borrowing.student_id == student.id,
            Borrowing.book_id == book.id,
            Borrowing.status.in_(["ACTIVE", "OVERDUE"]),
        )
        if copy:
            active_loan = loan_q.filter(Borrowing.copy_id == copy.id).first() or loan_q.first()
        else:
            active_loan = loan_q.first()

        if active_loan:
            res = return_book_service(db, active_loan.id, actor=actor)
            return {
                "operation": "CHECK_IN",
                "book_title": book.title,
                "student_usn": student.usn,
                **res,
            }
        res = issue_book_service(db, student.id, book.id, actor=actor, copy_id=copy.id if copy else None)
        return {
            "operation": "CHECK_OUT",
            "book_title": book.title,
            "student_usn": student.usn,
            **res,
        }

    # Book/Copy scan without student card -> check in active loan for exact copy or oldest loan
    loan_q = db.query(Borrowing).filter(Borrowing.book_id == book.id, Borrowing.status.in_(["ACTIVE", "OVERDUE"]))
    active_loan = (loan_q.filter(Borrowing.copy_id == copy.id).first() if copy else None) or loan_q.order_by(Borrowing.id.asc()).first()
    if active_loan:
        res = return_book_service(db, active_loan.id, actor=actor)
        return {"operation": "CHECK_IN", "book_title": book.title, **res}

    raise HTTPException(
        status_code=400,
        detail=f"Book '{book.title}' has no active loans to check in. Scan a student card/USN to check out.",
    )


def _try_send_smtp(to_email: str, subject: str, body: str) -> str:
    if not settings.smtp_host:
        return "SIMULATED_SENT"
    try:
        msg = EmailMessage()
        msg["From"] = settings.smtp_from
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=5) as server:
            server.starttls()
            if settings.smtp_user:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
        return "SENT_SMTP"
    except Exception:
        return "FAILED_SMTP_LOGGED"


def dispatch_email_reminders(db: Session, actor: Optional[User] = None) -> Dict[str, Any]:
    """Send/log email reminders for overdue borrowings and loans due within 3 days."""
    now = datetime.now(timezone.utc)
    soon_cutoff = now + timedelta(days=3)

    active_loans = db.query(Borrowing).filter(Borrowing.status.in_(["ACTIVE", "OVERDUE"])).all()
    sent_items: List[Dict[str, Any]] = []

    for br in active_loans:
        due = br.due_at.replace(tzinfo=timezone.utc) if br.due_at.tzinfo is None else br.due_at.astimezone(timezone.utc)
        is_overdue = br.status == "OVERDUE" or due < now
        is_due_soon = (not is_overdue) and (due <= soon_cutoff)
        if not (is_overdue or is_due_soon):
            continue

        student = db.query(Student).filter(Student.id == br.student_id).first()
        book = db.query(Book).filter(Book.id == br.book_id).first()
        if not student or not book:
            continue

        recipient = student.email or f"{student.usn.lower()}@gmu.edu.in"
        if is_overdue:
            days = max(1, (now - due).days)
            fine = days * settings.fine_per_day_inr
            ntype = "OVERDUE_REMINDER"
            subject = f"[Library Overdue Notice] '{book.title}' ({days}d overdue)"
            body = (
                f"Dear {student.name} ({student.usn}),\n\n"
                f"Your borrowed book '{book.title}' was due on {due.date()} ({days} day(s) overdue).\n"
                f"Accrued fine: ₹{fine:.2f}. Please return it to the library desk promptly."
            )
        else:
            ntype = "DUE_SOON_REMINDER"
            subject = f"[Library Reminder] '{book.title}' due on {due.date()}"
            body = (
                f"Dear {student.name} ({student.usn}),\n\n"
                f"Friendly reminder that '{book.title}' is due on {due.date()}. "
                f"You may renew it online if no waitlist exists."
            )

        status_str = _try_send_smtp(recipient, subject, body)
        notif = EmailNotification(
            recipient_email=recipient,
            recipient_name=student.name,
            subject=subject,
            body=body,
            notification_type=ntype,
            status=status_str,
        )
        db.add(notif)
        sent_items.append({
            "recipient_email": recipient,
            "recipient_name": student.name,
            "subject": subject,
            "notification_type": ntype,
            "status": status_str,
        })

    record_audit(
        db,
        actor,
        "SEND_REMINDERS",
        "email_notifications",
        str(len(sent_items)),
        f"Dispatched {len(sent_items)} overdue/due-soon email reminder(s).",
    )
    db.commit()
    return {"success": True, "sent_count": len(sent_items), "reminders": sent_items}


def import_books_from_csv(db: Session, csv_text: str, actor: Optional[User] = None) -> Dict[str, Any]:
    """Bulk import books from CSV text (columns: isbn,title,author,category_code,total_copies,demand_score,priority_level)."""
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail="Empty or invalid CSV header")

    cat_map = {c.code: c for c in db.query(Category).all()}
    existing_isbns = {b.isbn for b in db.query(Book.isbn).all()}

    imported: List[Dict[str, Any]] = []
    skipped: List[str] = []
    errors: List[str] = []

    for row_num, raw in enumerate(reader, start=2):
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items()}
        isbn = row.get("isbn", "")
        title = row.get("title", "")
        author = row.get("author", "")
        cat_code = row.get("category_code", "CAT-GEN").upper()

        if not isbn or not title or not author:
            errors.append(f"Row {row_num}: missing isbn, title, or author")
            continue
        if isbn in existing_isbns:
            skipped.append(isbn)
            continue
        cat = cat_map.get(cat_code)
        if not cat:
            errors.append(f"Row {row_num}: unknown category_code '{cat_code}'")
            continue

        try:
            total_copies = max(1, int(row.get("total_copies") or 3))
            demand_score = max(1, min(100, int(row.get("demand_score") or 75)))
        except ValueError:
            errors.append(f"Row {row_num}: invalid integer for total_copies or demand_score")
            continue

        prio = row.get("priority_level") or "Standard"
        bk = Book(
            isbn=isbn,
            title=title,
            author=author,
            category_code=cat.code,
            section=cat.section,
            total_copies=total_copies,
            available_copies=total_copies,
            demand_score=demand_score,
            priority_level=prio,
        )
        db.add(bk)
        db.flush()
        create_book_copies_for_book(db, bk, total_copies, issued_count=0)
        existing_isbns.add(isbn)
        imported.append({"isbn": isbn, "title": title, "category_code": cat.code, "total_copies": total_copies})

    record_audit(
        db,
        actor,
        "BULK_CSV_IMPORT",
        "books",
        str(len(imported)),
        f"Imported {len(imported)} book(s), skipped {len(skipped)} duplicate(s), {len(errors)} error(s).",
    )
    db.commit()
    return {
        "success": True,
        "imported_count": len(imported),
        "skipped_count": len(skipped),
        "error_count": len(errors),
        "imported": imported,
        "skipped_isbns": skipped,
        "errors": errors,
    }
