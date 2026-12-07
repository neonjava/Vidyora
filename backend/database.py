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

    borrowings = relationship("Borrowing", back_populates="book", cascade="all, delete-orphan")
    reservations = relationship("Reservation", back_populates="book", cascade="all, delete-orphan")


class Borrowing(Base):
    __tablename__ = "borrowings"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    issued_at = Column(DateTime(timezone=True), nullable=False)
    due_at = Column(DateTime(timezone=True), nullable=False)
    returned_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), nullable=False, default="ACTIVE")
    renewals_count = Column(Integer, nullable=False, default=0)
    max_renewals = Column(Integer, nullable=False, default=2)
    fine_amount = Column(Float, nullable=False, default=0.0)
    fine_paid = Column(Boolean, nullable=False, default=False)

    student = relationship("Student", back_populates="borrowings")
    book = relationship("Book", back_populates="borrowings")


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    reserved_at = Column(DateTime(timezone=True), nullable=False)
    priority_rank = Column(Integer, nullable=False, default=1)
    status = Column(String(20), nullable=False, default="WAITING")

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


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(force_reseed: bool = False) -> None:
    """Create tables if missing and populate initial college library & RBAC seed data."""
    if force_reseed and DATABASE_URL.startswith("sqlite"):
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if force_reseed:
            db.query(EmailNotification).delete()
            db.query(AuditLog).delete()
            db.query(Reservation).delete()
            db.query(Borrowing).delete()
            db.query(User).delete()
            db.query(Book).delete()
            db.query(Category).delete()
            db.query(Student).delete()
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

        books = [
            Book(isbn="978-1260091991", title="Discrete Mathematics and Its Applications", author="Kenneth H. Rosen", category_code="CAT-DM", section="Wing B - Theory", total_copies=5, available_copies=3, demand_score=94, priority_level="Core"),
            Book(isbn="978-0262046305", title="Introduction to Algorithms (CLRS)", author="Thomas H. Cormen", category_code="CAT-ALG", section="Wing B - Theory", total_copies=4, available_copies=1, demand_score=96, priority_level="Core"),
            Book(isbn="978-0134610993", title="Artificial Intelligence: A Modern Approach", author="Stuart Russell & Peter Norvig", category_code="CAT-AI", section="Wing C - AI Lab", total_copies=3, available_copies=0, demand_score=92, priority_level="High-Demand"),
            Book(isbn="978-0521833783", title="Convex Optimization", author="Stephen Boyd & Lieven Vandenberghe", category_code="CAT-OPT", section="Wing C - AI Lab", total_copies=3, available_copies=2, demand_score=85, priority_level="Reference"),
            Book(isbn="978-0387790619", title="Graph Theory", author="Reinhard Diestel", category_code="CAT-NET", section="Wing D - Systems", total_copies=2, available_copies=1, demand_score=78, priority_level="Reference"),
            Book(isbn="978-0201896831", title="The Art of Computer Programming Vol. 1", author="Donald E. Knuth", category_code="CAT-ARC", section="Wing E - Archive", total_copies=2, available_copies=2, demand_score=74, priority_level="Archive"),
            Book(isbn="978-0132122320", title="Discrete Mathematical Structures", author="Bernard Kolman", category_code="CAT-DM", section="Wing B - Theory", total_copies=4, available_copies=2, demand_score=81, priority_level="Core"),
            Book(isbn="978-1108493024", title="Mathematics for Machine Learning", author="Marc Peter Deisenroth", category_code="CAT-AI", section="Wing C - AI Lab", total_copies=3, available_copies=1, demand_score=89, priority_level="High-Demand"),
        ]
        db.add_all(books)
        db.flush()

        borrowings = [
            Borrowing(student_id=students[0].id, book_id=books[0].id, issued_at=now - timedelta(days=4), due_at=now + timedelta(days=10), status="ACTIVE"),
            Borrowing(student_id=students[1].id, book_id=books[1].id, issued_at=now - timedelta(days=6), due_at=now + timedelta(days=8), status="ACTIVE"),
            Borrowing(student_id=students[2].id, book_id=books[2].id, issued_at=now - timedelta(days=19), due_at=now - timedelta(days=5), status="OVERDUE", fine_amount=50.0),
            Borrowing(student_id=students[3].id, book_id=books[2].id, issued_at=now - timedelta(days=3), due_at=now + timedelta(days=11), status="ACTIVE"),
            Borrowing(student_id=students[5].id, book_id=books[2].id, issued_at=now - timedelta(days=2), due_at=now + timedelta(days=12), status="ACTIVE"),
            Borrowing(student_id=students[4].id, book_id=books[4].id, issued_at=now - timedelta(days=26), due_at=now - timedelta(days=12), status="OVERDUE", fine_amount=120.0),
            Borrowing(student_id=students[0].id, book_id=books[6].id, issued_at=now - timedelta(days=20), due_at=now - timedelta(days=6), returned_at=now - timedelta(days=7), status="RETURNED"),
        ]
        db.add_all(borrowings)

        reservations = [
            Reservation(student_id=students[1].id, book_id=books[2].id, reserved_at=now - timedelta(hours=18), priority_rank=1, status="WAITING"),
            Reservation(student_id=students[0].id, book_id=books[2].id, reserved_at=now - timedelta(hours=6), priority_rank=2, status="WAITING"),
        ]
        db.add_all(reservations)

        db.add(
            AuditLog(
                actor_username="system",
                actor_role="ADMIN",
                action="SYSTEM_SEED",
                entity_type="database",
                entity_id="init",
                details="Initialized college library dataset with 8 RBAC users, 7 categories, 8 books, and 7 borrowings.",
            )
        )
        db.commit()
    finally:
        db.close()
