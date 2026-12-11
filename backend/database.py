"""SQLAlchemy database configuration, ORM models, and seed data (PostgreSQL & SQLite)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Generator

import bcrypt
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import Session, declarative_base, relationship, sessionmaker

from backend.config import get_settings

settings = get_settings()
DATABASE_URL = settings.database_url

_engine_kwargs = {"echo": False, "pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    _engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **_engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def hash_password(raw_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return bcrypt.hashpw(raw_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(raw_password: str, hashed_password: str) -> bool:
    """Verify plaintext password against stored bcrypt hash."""
    try:
        return bcrypt.checkpw(raw_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    usn = Column(String(20), unique=True, nullable=False, index=True)
    card_id = Column(String(20), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    email = Column(String(120), nullable=True)
    department = Column(String(50), nullable=False)
    semester = Column(Integer, nullable=False)
    is_eligible = Column(Boolean, default=True, nullable=False)
    has_overdue = Column(Boolean, default=False, nullable=False)
    overdue_days = Column(Integer, default=0, nullable=False)
    borrow_limit = Column(Integer, default=4, nullable=False)
    fine_balance = Column(Float, default=0.0, nullable=False)

    borrowings = relationship("Borrowing", back_populates="student", cascade="all, delete-orphan")
    reservations = relationship("Reservation", back_populates="student", cascade="all, delete-orphan")
    seat_bookings = relationship("SeatBooking", back_populates="student", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(60), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False)
    full_name = Column(String(100), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="STUDENT")  # ADMIN | LIBRARIAN | STUDENT
    is_active = Column(Boolean, default=True, nullable=False)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    parent_code = Column(String(20), nullable=True)
    access_tier = Column(Integer, nullable=False, default=1)
    section = Column(String(50), nullable=False)


class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True)
    isbn = Column(String(20), unique=True, nullable=False, index=True)
    title = Column(String(150), nullable=False)
    author = Column(String(100), nullable=False)
    category_code = Column(String(20), ForeignKey("categories.code"), nullable=False)
    section = Column(String(50), nullable=False)
    total_copies = Column(Integer, nullable=False)
    available_copies = Column(Integer, nullable=False)
    demand_score = Column(Integer, nullable=False, default=50)
    priority_level = Column(String(30), nullable=False, default="Standard")
    publisher = Column(String(120), nullable=True)
    cover_url = Column(String(300), nullable=True)
    summary = Column(Text, nullable=True)
    eresource_url = Column(String(350), nullable=True)
    eresource_format = Column(String(20), nullable=True)  # PDF | EPUB | LINK
    replacement_cost = Column(Float, nullable=False, default=550.0)

    copies = relationship("BookCopy", back_populates="book", cascade="all, delete-orphan")
    borrowings = relationship("Borrowing", back_populates="book", cascade="all, delete-orphan")
    reservations = relationship("Reservation", back_populates="book", cascade="all, delete-orphan")


class BookCopy(Base):
    __tablename__ = "book_copies"

    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(Integer, ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True)
    accession_number = Column(String(40), unique=True, nullable=False, index=True)
    barcode_id = Column(String(60), unique=True, nullable=False, index=True)
    shelf_location = Column(String(80), nullable=False)
    condition = Column(String(30), nullable=False, default="Good")  # Good | Fair | Damaged
    status = Column(String(20), nullable=False, default="Available")  # Available | Issued | Reserved | In Repair | Lost
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    book = relationship("Book", back_populates="copies")


class Borrowing(Base):
    __tablename__ = "borrowings"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    copy_id = Column(Integer, ForeignKey("book_copies.id", ondelete="SET NULL"), nullable=True)
    issued_at = Column(DateTime(timezone=True), nullable=False)
    due_at = Column(DateTime(timezone=True), nullable=False)
    returned_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), nullable=False, default="ACTIVE")  # ACTIVE | OVERDUE | RETURNED | LOST
    renewals_count = Column(Integer, nullable=False, default=0)
    max_renewals = Column(Integer, nullable=False, default=2)
    fine_amount = Column(Float, nullable=False, default=0.0)
    fine_paid = Column(Boolean, nullable=False, default=False)

    student = relationship("Student", back_populates="borrowings")
    book = relationship("Book", back_populates="borrowings")
    copy = relationship("BookCopy")


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    reserved_at = Column(DateTime(timezone=True), nullable=False)
    hold_expires_at = Column(DateTime(timezone=True), nullable=True)
    priority_rank = Column(Integer, nullable=False, default=1)
    status = Column(String(20), nullable=False, default="WAITING")  # WAITING | FULFILLED | CANCELLED | EXPIRED

    student = relationship("Student", back_populates="reservations")
    book = relationship("Book", back_populates="reservations")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_username = Column(String(60), nullable=False)
    actor_role = Column(String(20), nullable=False)
    action = Column(String(60), nullable=False)
    entity_type = Column(String(40), nullable=False)
    entity_id = Column(String(40), nullable=True)
    details = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class EmailNotification(Base):
    __tablename__ = "email_notifications"

    id = Column(Integer, primary_key=True, index=True)
    recipient_email = Column(String(120), nullable=False)
    recipient_name = Column(String(100), nullable=False)
    subject = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    notification_type = Column(String(40), nullable=False, default="OVERDUE_REMINDER")
    status = Column(String(30), nullable=False, default="SIMULATED_SENT")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class ApiExecutionLog(Base):
    __tablename__ = "api_execution_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    method = Column(String(10), nullable=False)
    path = Column(String(200), nullable=False)
    module = Column(String(80), nullable=False)
    status_code = Column(Integer, nullable=False)
    latency_ms = Column(Integer, nullable=False)
    pipeline_summary = Column(Text, nullable=False)


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token_jti = Column(String(80), unique=True, nullable=False, index=True)
    token_type = Column(String(20), nullable=False, default="ACCESS")
    revoked_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False, index=True)
    borrowing_id = Column(Integer, ForeignKey("borrowings.id", ondelete="SET NULL"), nullable=True)
    copy_id = Column(Integer, ForeignKey("book_copies.id", ondelete="SET NULL"), nullable=True)
    payment_type = Column(String(30), nullable=False, default="FINE")  # FINE | LOST_REPLACEMENT
    amount_inr = Column(Float, nullable=False)
    provider = Column(String(30), nullable=False, default="RAZORPAY_TEST")  # RAZORPAY_TEST | STRIPE_TEST | DESK_CASH
    gateway_order_id = Column(String(80), nullable=False, index=True)
    gateway_payment_id = Column(String(80), nullable=True)
    status = Column(String(20), nullable=False, default="PENDING")  # PENDING | CAPTURED | FAILED
    receipt_number = Column(String(60), unique=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class StudyRoomSeat(Base):
    __tablename__ = "study_seats"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False)
    zone = Column(String(60), nullable=False)
    seat_type = Column(String(30), nullable=False, default="QUIET_DESK")  # QUIET_DESK | DISCUSSION_ROOM
    capacity = Column(Integer, nullable=False, default=1)
    is_active = Column(Boolean, nullable=False, default=True)


class SeatBooking(Base):
    __tablename__ = "seat_bookings"

    id = Column(Integer, primary_key=True, index=True)
    seat_id = Column(Integer, ForeignKey("study_seats.id"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False, index=True)
    booking_date = Column(String(20), nullable=False)
    slot = Column(String(30), nullable=False)  # 09:00-12:00 | 12:00-15:00 | 15:00-18:00
    status = Column(String(20), nullable=False, default="CONFIRMED")  # CONFIRMED | CANCELLED
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    seat = relationship("StudyRoomSeat")
    student = relationship("Student", back_populates="seat_bookings")


class DepartmentBudget(Base):
    __tablename__ = "department_budgets"

    id = Column(Integer, primary_key=True, index=True)
    department = Column(String(50), unique=True, nullable=False)
    fiscal_year = Column(String(20), nullable=False, default="2026-27")
    allocated_inr = Column(Float, nullable=False, default=100000.0)
    spent_inr = Column(Float, nullable=False, default=0.0)


class AcquisitionRequest(Base):
    __tablename__ = "acquisition_requests"

    id = Column(Integer, primary_key=True, index=True)
    requester_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(160), nullable=False)
    author = Column(String(120), nullable=False)
    isbn = Column(String(25), nullable=True)
    department = Column(String(50), nullable=False, default="CSE")
    estimated_cost_inr = Column(Float, nullable=False, default=750.0)
    vendor_name = Column(String(120), nullable=True)
    po_number = Column(String(50), nullable=True)
    status = Column(String(25), nullable=False, default="REQUESTED")  # REQUESTED | APPROVED | ORDERED | RECEIVED | REJECTED
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class ScheduledJobRun(Base):
    __tablename__ = "scheduled_job_runs"

    id = Column(Integer, primary_key=True, index=True)
    job_name = Column(String(60), nullable=False)
    trigger_type = Column(String(30), nullable=False, default="CRON_MIDNIGHT")
    overdues_flagged = Column(Integer, nullable=False, default=0)
    holds_expired = Column(Integer, nullable=False, default=0)
    reminders_sent = Column(Integer, nullable=False, default=0)
    summary = Column(Text, nullable=False)
    ran_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_book_copies_for_book(
    db: Session,
    book: Book,
    total_copies: int,
    issued_count: int = 0,
) -> list[BookCopy]:
    """Generate unique accession and barcode BookCopy rows matching inventory counts."""
    clean_isbn = "".join(ch for ch in book.isbn if ch.isalnum())[-10:] or str(book.id)
    existing = db.query(BookCopy).filter(BookCopy.book_id == book.id).count()
    created: list[BookCopy] = []
    for idx in range(total_copies):
        seq = existing + idx + 1
        status_val = "Issued" if idx < issued_count else "Available"
        copy = BookCopy(
            book_id=book.id,
            accession_number=f"ACC-{book.id:03d}-{seq:02d}",
            barcode_id=f"BC-{clean_isbn}-{seq:02d}",
            shelf_location=f"{book.section} · Rack {(book.id % 4) + 1}",
            condition="Good",
            status=status_val,
        )
        db.add(copy)
        created.append(copy)
    db.flush()
    return created


def init_db(force_reseed: bool = False) -> None:
    """Create tables if missing and populate initial college library, copies, spaces, budgets & RBAC data."""
    if force_reseed and DATABASE_URL.startswith("sqlite"):
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if force_reseed:
            for model in (
                ScheduledJobRun,
                AcquisitionRequest,
                DepartmentBudget,
                SeatBooking,
                StudyRoomSeat,
                PaymentTransaction,
                RevokedToken,
                EmailNotification,
                AuditLog,
                Reservation,
                Borrowing,
                BookCopy,
                User,
                Book,
                Category,
                Student,
            ):
                db.query(model).delete()
            db.commit()

        if db.query(Student).count() > 0:
            return

        now = datetime.now(timezone.utc)

        categories = [
            Category(code="CAT-GEN", name="General Computing", parent_code=None, access_tier=1, section="Wing A - Foundations"),
            Category(code="CAT-DM", name="Discrete Mathematics", parent_code="CAT-GEN", access_tier=2, section="Wing B - Theory"),
            Category(code="CAT-ALG", name="Algorithms & Data Structures", parent_code="CAT-DM", access_tier=3, section="Wing B - Theory"),
            Category(code="CAT-AI", name="Artificial Intelligence", parent_code="CAT-DM", access_tier=3, section="Wing C - AI Lab"),
            Category(code="CAT-OPT", name="Mathematical Optimization", parent_code="CAT-AI", access_tier=4, section="Wing C - AI Lab"),
            Category(code="CAT-NET", name="Graph Networks & Security", parent_code="CAT-ALG", access_tier=4, section="Wing D - Systems"),
            Category(code="CAT-ARC", name="Research Theses & Archives", parent_code="CAT-OPT", access_tier=5, section="Wing E - Archive"),
        ]
        db.add_all(categories)
        db.flush()

        students = [
            Student(usn="4GM24CS001", card_id="LIB-101", name="Aarav Sharma", email="aarav.sharma@gmu.edu.in", department="CSE", semester=3, is_eligible=True, has_overdue=False, overdue_days=0, borrow_limit=4, fine_balance=0.0),
            Student(usn="4GM24CS014", card_id="LIB-102", name="Diya Kulkarni", email="diya.kulkarni@gmu.edu.in", department="CSE", semester=3, is_eligible=True, has_overdue=False, overdue_days=0, borrow_limit=4, fine_balance=0.0),
            Student(usn="4GM24AI008", card_id="LIB-103", name="Rohan Verma", email="rohan.verma@gmu.edu.in", department="AI&ML", semester=3, is_eligible=True, has_overdue=True, overdue_days=5, borrow_limit=4, fine_balance=50.0),
            Student(usn="4GM24CS027", card_id="LIB-104", name="Meera Nair", email="meera.nair@gmu.edu.in", department="CSE", semester=5, is_eligible=True, has_overdue=False, overdue_days=0, borrow_limit=5, fine_balance=0.0),
            Student(usn="4GM24IS011", card_id="LIB-105", name="Karthik Gowda", email="karthik.gowda@gmu.edu.in", department="ISE", semester=3, is_eligible=False, has_overdue=True, overdue_days=12, borrow_limit=3, fine_balance=120.0),
            Student(usn="4GM24AI022", card_id="LIB-106", name="Sneha Patil", email="sneha.patil@gmu.edu.in", department="AI&ML", semester=5, is_eligible=True, has_overdue=False, overdue_days=0, borrow_limit=5, fine_balance=0.0),
        ]
        db.add_all(students)
        db.flush()

        admin_hash = hash_password("admin123")
        lib_hash = hash_password("lib123")
        stu_hash = hash_password("student123")
        users = [
            User(username="admin", email="admin@gmu.edu.in", full_name="System Administrator", hashed_password=admin_hash, role="ADMIN", is_active=True),
            User(username="librarian", email="librarian@gmu.edu.in", full_name="Chief Librarian", hashed_password=lib_hash, role="LIBRARIAN", is_active=True),
            *[
                User(
                    username=s.usn,
                    email=s.email or f"{s.usn.lower()}@gmu.edu.in",
                    full_name=s.name,
                    hashed_password=stu_hash,
                    role="STUDENT",
                    is_active=True,
                    student_id=s.id,
                )
                for s in students
            ],
        ]
        db.add_all(users)
        db.flush()

        books = [
            Book(isbn="978-1260091991", title="Discrete Mathematics and Its Applications", author="Kenneth H. Rosen", category_code="CAT-DM", section="Wing B - Theory", total_copies=5, available_copies=4, demand_score=94, priority_level="Core", publisher="McGraw Hill", summary="Core discrete math textbook covering logic, combinatorics, relations, recurrences, and graphs.", eresource_url="https://openlibrary.org/isbn/9781260091991", eresource_format="LINK", replacement_cost=790.0),
            Book(isbn="978-0262046305", title="Introduction to Algorithms (CLRS)", author="Thomas H. Cormen", category_code="CAT-ALG", section="Wing B - Theory", total_copies=4, available_copies=3, demand_score=96, priority_level="Core", publisher="MIT Press", summary="Comprehensive algorithms reference covering asymptotic recurrences, graphs, and optimization.", eresource_url="https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/", eresource_format="LINK", replacement_cost=950.0),
            Book(isbn="978-0134610993", title="Artificial Intelligence: A Modern Approach", author="Stuart Russell & Peter Norvig", category_code="CAT-AI", section="Wing C - AI Lab", total_copies=3, available_copies=0, demand_score=92, priority_level="High-Demand", publisher="Pearson", summary="Foundational AI textbook covering search, logic inference, probabilistic reasoning, and ML.", eresource_url="https://aima.cs.berkeley.edu/", eresource_format="LINK", replacement_cost=890.0),
            Book(isbn="978-0521833783", title="Convex Optimization", author="Stephen Boyd & Lieven Vandenberghe", category_code="CAT-OPT", section="Wing C - AI Lab", total_copies=3, available_copies=3, demand_score=85, priority_level="Reference", publisher="Cambridge University Press", summary="Theory and algorithms for convex sets, gradients, Hessians, duality, and Lagrange multipliers.", eresource_url="https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf", eresource_format="PDF", replacement_cost=680.0),
            Book(isbn="978-0387790619", title="Graph Theory", author="Reinhard Diestel", category_code="CAT-NET", section="Wing D - Systems", total_copies=2, available_copies=1, demand_score=78, priority_level="Reference", publisher="Springer", summary="Graduate-level graph theory covering connectivity, blocks, planarity, and network structure.", eresource_url="https://diestel-graph-theory.com/", eresource_format="PDF", replacement_cost=620.0),
            Book(isbn="978-0201896831", title="The Art of Computer Programming Vol. 1", author="Donald E. Knuth", category_code="CAT-ARC", section="Wing E - Archive", total_copies=2, available_copies=2, demand_score=74, priority_level="Archive", publisher="Addison-Wesley", summary="Classical archival reference on fundamental algorithms and discrete combinatorial structures.", replacement_cost=1150.0),
            Book(isbn="978-0132122320", title="Discrete Mathematical Structures", author="Bernard Kolman", category_code="CAT-DM", section="Wing B - Theory", total_copies=4, available_copies=4, demand_score=81, priority_level="Core", publisher="Pearson", summary="Applied discrete structures including Hasse diagrams, zero-one matrices, and recurrence solutions.", replacement_cost=580.0),
            Book(isbn="978-1108493024", title="Mathematics for Machine Learning", author="Marc Peter Deisenroth", category_code="CAT-AI", section="Wing C - AI Lab", total_copies=3, available_copies=3, demand_score=89, priority_level="High-Demand", publisher="Cambridge University Press", summary="Linear algebra, vector calculus, and continuous optimization foundations for ML systems.", eresource_url="https://mml-book.github.io/book/mml-book.pdf", eresource_format="PDF", replacement_cost=720.0),
        ]
        db.add_all(books)
        db.flush()

        # Generate physical BookCopy rows matching active/overdue borrowings
        # Seeded active/overdue loan count per book index: 0->1, 1->1, 2->3, 4->1
        issued_by_book_idx = {0: 1, 1: 1, 2: 3, 4: 1}
        copies_by_book_idx = {}
        for idx, b in enumerate(books):
            created_copies = create_book_copies_for_book(db, b, b.total_copies, issued_count=issued_by_book_idx.get(idx, 0))
            copies_by_book_idx[idx] = created_copies
            b.available_copies = sum(1 for c in created_copies if c.status == "Available")

        borrowings = [
            Borrowing(student_id=students[0].id, book_id=books[0].id, copy_id=copies_by_book_idx[0][0].id, issued_at=now - timedelta(days=4), due_at=now + timedelta(days=10), status="ACTIVE"),
            Borrowing(student_id=students[1].id, book_id=books[1].id, copy_id=copies_by_book_idx[1][0].id, issued_at=now - timedelta(days=6), due_at=now + timedelta(days=8), status="ACTIVE"),
            Borrowing(student_id=students[2].id, book_id=books[2].id, copy_id=copies_by_book_idx[2][0].id, issued_at=now - timedelta(days=19), due_at=now - timedelta(days=5), status="OVERDUE", fine_amount=50.0),
            Borrowing(student_id=students[3].id, book_id=books[2].id, copy_id=copies_by_book_idx[2][1].id, issued_at=now - timedelta(days=3), due_at=now + timedelta(days=11), status="ACTIVE"),
            Borrowing(student_id=students[5].id, book_id=books[2].id, copy_id=copies_by_book_idx[2][2].id, issued_at=now - timedelta(days=2), due_at=now + timedelta(days=12), status="ACTIVE"),
            Borrowing(student_id=students[4].id, book_id=books[4].id, copy_id=copies_by_book_idx[4][0].id, issued_at=now - timedelta(days=26), due_at=now - timedelta(days=12), status="OVERDUE", fine_amount=120.0),
            Borrowing(student_id=students[0].id, book_id=books[6].id, copy_id=copies_by_book_idx[6][0].id, issued_at=now - timedelta(days=20), due_at=now - timedelta(days=6), returned_at=now - timedelta(days=7), status="RETURNED"),
        ]
        db.add_all(borrowings)

        reservations = [
            Reservation(student_id=students[1].id, book_id=books[2].id, reserved_at=now - timedelta(hours=18), hold_expires_at=now + timedelta(hours=30), priority_rank=1, status="WAITING"),
            Reservation(student_id=students[0].id, book_id=books[2].id, reserved_at=now - timedelta(hours=6), hold_expires_at=now + timedelta(hours=42), priority_rank=2, status="WAITING"),
        ]
        db.add_all(reservations)

        seats = [
            StudyRoomSeat(code="D-01", zone="Reading Hall (Floor 1)", seat_type="QUIET_DESK", capacity=1),
            StudyRoomSeat(code="D-02", zone="Reading Hall (Floor 1)", seat_type="QUIET_DESK", capacity=1),
            StudyRoomSeat(code="D-03", zone="Reading Hall (Floor 1)", seat_type="QUIET_DESK", capacity=1),
            StudyRoomSeat(code="D-04", zone="Reading Hall (Floor 1)", seat_type="QUIET_DESK", capacity=1),
            StudyRoomSeat(code="D-05", zone="Tech Stacks Alcove", seat_type="QUIET_DESK", capacity=1),
            StudyRoomSeat(code="D-06", zone="Tech Stacks Alcove", seat_type="QUIET_DESK", capacity=1),
            StudyRoomSeat(code="P-01", zone="Glass Pod Zone A", seat_type="DISCUSSION_ROOM", capacity=6),
            StudyRoomSeat(code="P-02", zone="Glass Pod Zone B", seat_type="DISCUSSION_ROOM", capacity=6),
        ]
        db.add_all(seats)
        db.flush()

        today_str = now.date().isoformat()
        db.add(
            SeatBooking(
                seat_id=seats[0].id,
                student_id=students[0].id,
                booking_date=today_str,
                slot="09:00-12:00",
                status="CONFIRMED",
            )
        )

        budgets = [
            DepartmentBudget(department="CSE", fiscal_year="2026-27", allocated_inr=150000.0, spent_inr=24500.0),
            DepartmentBudget(department="AI&ML", fiscal_year="2026-27", allocated_inr=120000.0, spent_inr=18200.0),
            DepartmentBudget(department="ISE", fiscal_year="2026-27", allocated_inr=90000.0, spent_inr=9400.0),
        ]
        db.add_all(budgets)

        acquisitions = [
            AcquisitionRequest(
                requester_user_id=users[2].id,
                title="Designing Data-Intensive Applications",
                author="Martin Kleppmann",
                isbn="978-1449373320",
                department="CSE",
                estimated_cost_inr=1250.0,
                vendor_name="O'Reilly Academic India",
                po_number="PO-2026-014",
                status="ORDERED",
                notes="High demand for distributed systems & DBMS elective.",
            ),
            AcquisitionRequest(
                requester_user_id=users[4].id,
                title="Pattern Recognition and Machine Learning",
                author="Christopher M. Bishop",
                isbn="978-0387310732",
                department="AI&ML",
                estimated_cost_inr=1480.0,
                status="REQUESTED",
                notes="Requested for Sem 5 AI lab reference shelf.",
            ),
        ]
        db.add_all(acquisitions)

        db.add(
            AuditLog(
                actor_username="system",
                actor_role="ADMIN",
                action="SYSTEM_SEED",
                entity_type="database",
                entity_id="init",
                details="Initialized college library with BookCopies, Reading Room Seats, Dept Budgets & RBAC users.",
            )
        )
        db.commit()
    finally:
        db.close()
