"""SQLAlchemy database configuration, ORM models, and sample college library seed data."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Generator

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import Session, declarative_base, relationship, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "library.db"
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    usn = Column(String(20), unique=True, nullable=False, index=True)
    card_id = Column(String(20), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    department = Column(String(50), nullable=False)
    semester = Column(Integer, nullable=False)
    is_eligible = Column(Boolean, default=True, nullable=False)
    has_overdue = Column(Boolean, default=False, nullable=False)
    overdue_days = Column(Integer, default=0, nullable=False)
    borrow_limit = Column(Integer, default=4, nullable=False)

    borrowings = relationship("Borrowing", back_populates="student", cascade="all, delete-orphan")
    reservations = relationship("Reservation", back_populates="student", cascade="all, delete-orphan")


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
    issued_at = Column(DateTime, nullable=False)
    due_at = Column(DateTime, nullable=False)
    returned_at = Column(DateTime, nullable=True)
    status = Column(String(20), nullable=False, default="ACTIVE")

    student = relationship("Student", back_populates="borrowings")
    book = relationship("Book", back_populates="borrowings")


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    reserved_at = Column(DateTime, nullable=False)
    priority_rank = Column(Integer, nullable=False, default=1)
    status = Column(String(20), nullable=False, default="WAITING")

    student = relationship("Student", back_populates="reservations")
    book = relationship("Book", back_populates="reservations")


class ApiExecutionLog(Base):
    __tablename__ = "api_execution_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, nullable=False)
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
    """Create tables and populate rich realistic college library dataset if empty."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if force_reseed:
            db.query(Reservation).delete()
            db.query(Borrowing).delete()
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
            Student(usn="4GM24CS001", card_id="LIB-101", name="Aarav Sharma", department="CSE", semester=3, is_eligible=True, has_overdue=False, overdue_days=0, borrow_limit=4),
            Student(usn="4GM24CS014", card_id="LIB-102", name="Diya Kulkarni", department="CSE", semester=3, is_eligible=True, has_overdue=False, overdue_days=0, borrow_limit=4),
            Student(usn="4GM24AI008", card_id="LIB-103", name="Rohan Verma", department="AI&ML", semester=3, is_eligible=True, has_overdue=True, overdue_days=5, borrow_limit=4),
            Student(usn="4GM24CS027", card_id="LIB-104", name="Meera Nair", department="CSE", semester=5, is_eligible=True, has_overdue=False, overdue_days=0, borrow_limit=5),
            Student(usn="4GM24IS011", card_id="LIB-105", name="Karthik Gowda", department="ISE", semester=3, is_eligible=False, has_overdue=True, overdue_days=12, borrow_limit=3),
            Student(usn="4GM24AI022", card_id="LIB-106", name="Sneha Patil", department="AI&ML", semester=5, is_eligible=True, has_overdue=False, overdue_days=0, borrow_limit=5),
        ]
        db.add_all(students)
        db.flush()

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
            Borrowing(student_id=students[2].id, book_id=books[2].id, issued_at=now - timedelta(days=19), due_at=now - timedelta(days=5), status="OVERDUE"),
            Borrowing(student_id=students[3].id, book_id=books[2].id, issued_at=now - timedelta(days=3), due_at=now + timedelta(days=11), status="ACTIVE"),
            Borrowing(student_id=students[5].id, book_id=books[2].id, issued_at=now - timedelta(days=2), due_at=now + timedelta(days=12), status="ACTIVE"),
            Borrowing(student_id=students[4].id, book_id=books[4].id, issued_at=now - timedelta(days=26), due_at=now - timedelta(days=12), status="OVERDUE"),
            Borrowing(student_id=students[0].id, book_id=books[6].id, issued_at=now - timedelta(days=20), due_at=now - timedelta(days=6), returned_at=now - timedelta(days=7), status="RETURNED"),
        ]
        db.add_all(borrowings)

        reservations = [
            Reservation(student_id=students[1].id, book_id=books[2].id, reserved_at=now - timedelta(hours=18), priority_rank=1, status="WAITING"),
            Reservation(student_id=students[0].id, book_id=books[2].id, reserved_at=now - timedelta(hours=6), priority_rank=2, status="WAITING"),
        ]
        db.add_all(reservations)
        db.commit()
    finally:
        db.close()
