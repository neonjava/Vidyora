"""Pydantic schemas and input sanitization across all library, enterprise, and math endpoints."""

from __future__ import annotations

import re
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


_HTML_TAG_RE = re.compile(r"<[^>]+>")
_CTRL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_text(value: Optional[str]) -> Optional[str]:
    """Strip HTML tags and control characters from user-supplied text."""
    if value is None:
        return None
    cleaned = _HTML_TAG_RE.sub("", value)
    cleaned = _CTRL_CHAR_RE.sub("", cleaned)
    return cleaned.strip()


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=60)
    password: str = Field(..., min_length=1, max_length=60)


class RefreshTokenRequest(BaseModel):
    refresh_token: Optional[str] = None


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=60)
    email: str = Field(..., min_length=5, max_length=120)
    full_name: str = Field(..., min_length=2, max_length=100)
    password: str = Field(..., min_length=6, max_length=60)
    department: str = Field(default="CSE", min_length=2, max_length=50)
    semester: int = Field(default=3, ge=1, le=8)

    @field_validator("username", "email", "full_name", "department")
    @classmethod
    def _clean(cls, v: str) -> str:
        return sanitize_text(v) or ""


class AdminUserCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=60)
    email: str = Field(..., min_length=5, max_length=120)
    full_name: str = Field(..., min_length=2, max_length=100)
    password: str = Field(..., min_length=6, max_length=60)
    role: str = Field(default="LIBRARIAN", pattern="^(ADMIN|LIBRARIAN|STUDENT)$")


class AdminRoleUpdateRequest(BaseModel):
    role: str = Field(..., pattern="^(ADMIN|LIBRARIAN|STUDENT)$")


class RenewActionRequest(BaseModel):
    borrowing_id: int = Field(..., ge=1)


class FinePayRequest(BaseModel):
    student_id: int = Field(..., ge=1)
    amount: Optional[float] = Field(default=None, gt=0)


class PaymentOrderCreateRequest(BaseModel):
    student_id: int = Field(..., ge=1)
    amount: Optional[float] = Field(default=None, gt=0)
    payment_type: str = Field(default="FINE", pattern="^(FINE|LOST_REPLACEMENT)$")
    provider: str = Field(default="RAZORPAY_TEST", pattern="^(RAZORPAY_TEST|STRIPE_TEST|DESK_CASH)$")
    borrowing_id: Optional[int] = Field(default=None, ge=1)
    copy_id: Optional[int] = Field(default=None, ge=1)


class PaymentWebhookRequest(BaseModel):
    gateway_order_id: str = Field(..., min_length=4, max_length=80)
    gateway_payment_id: str = Field(..., min_length=4, max_length=80)
    status: str = Field(default="CAPTURED", pattern="^(CAPTURED|FAILED)$")


class LostReportRequest(BaseModel):
    borrowing_id: Optional[int] = Field(default=None, ge=1)
    notes: Optional[str] = Field(default="Reported lost at desk", max_length=200)


class ScanActionRequest(BaseModel):
    code: str = Field(..., min_length=2, max_length=120)
    student_code: Optional[str] = Field(default=None, max_length=120)


class CsvImportRequest(BaseModel):
    csv_text: str = Field(..., min_length=10)


class StudentCreateRequest(BaseModel):
    usn: str = Field(..., min_length=3, max_length=20)
    card_id: str = Field(..., min_length=3, max_length=20)
    name: str = Field(..., min_length=2, max_length=100)
    department: str = Field(..., min_length=2, max_length=50)
    semester: int = Field(default=3, ge=1, le=8)
    borrow_limit: int = Field(default=4, ge=1, le=10)


class BookCreateRequest(BaseModel):
    isbn: str = Field(..., min_length=5, max_length=20)
    title: str = Field(..., min_length=2, max_length=150)
    author: str = Field(..., min_length=2, max_length=100)
    category_code: str = Field(..., min_length=3, max_length=20)
    total_copies: int = Field(default=3, ge=1, le=50)
    demand_score: int = Field(default=80, ge=1, le=100)
    priority_level: str = Field(default="Core")
    publisher: Optional[str] = Field(default=None, max_length=120)
    cover_url: Optional[str] = Field(default=None, max_length=300)
    summary: Optional[str] = Field(default=None, max_length=1200)
    eresource_url: Optional[str] = Field(default=None, max_length=350)
    eresource_format: Optional[str] = Field(default=None, pattern="^(PDF|EPUB|LINK)$")
    replacement_cost: float = Field(default=550.0, ge=50.0, le=25000.0)


class BookCopyCreateRequest(BaseModel):
    accession_number: Optional[str] = Field(default=None, max_length=40)
    barcode_id: Optional[str] = Field(default=None, max_length=60)
    shelf_location: Optional[str] = Field(default=None, max_length=80)
    condition: str = Field(default="Good", pattern="^(Good|Fair|Damaged)$")
    status: str = Field(default="Available", pattern="^(Available|Issued|Reserved|In Repair|Lost)$")


class BookCopyUpdateRequest(BaseModel):
    shelf_location: Optional[str] = Field(default=None, max_length=80)
    condition: Optional[str] = Field(default=None, pattern="^(Good|Fair|Damaged)$")
    status: Optional[str] = Field(default=None, pattern="^(Available|Issued|Reserved|In Repair|Lost)$")


class EresourceAttachRequest(BaseModel):
    eresource_url: str = Field(..., min_length=4, max_length=350)
    eresource_format: str = Field(default="PDF", pattern="^(PDF|EPUB|LINK)$")


class LibraryActionRequest(BaseModel):
    student_id: int = Field(..., ge=1)
    book_id: int = Field(..., ge=1)
    copy_id: Optional[int] = Field(default=None, ge=1)


class ReturnActionRequest(BaseModel):
    borrowing_id: int = Field(..., ge=1)


class SeatBookingRequest(BaseModel):
    seat_id: int = Field(..., ge=1)
    booking_date: str = Field(..., min_length=8, max_length=20)
    slot: str = Field(..., pattern="^(09:00-12:00|12:00-15:00|15:00-18:00)$")
    student_id: Optional[int] = Field(default=None, ge=1)


class AcquisitionCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    author: str = Field(..., min_length=2, max_length=120)
    isbn: Optional[str] = Field(default=None, max_length=25)
    department: str = Field(default="CSE", min_length=2, max_length=50)
    estimated_cost_inr: float = Field(default=750.0, gt=0, le=50000.0)
    notes: Optional[str] = Field(default=None, max_length=400)

    @field_validator("title", "author", "notes")
    @classmethod
    def _clean(cls, v: Optional[str]) -> Optional[str]:
        return sanitize_text(v)


class AcquisitionUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(REQUESTED|APPROVED|ORDERED|RECEIVED|REJECTED)$")
    vendor_name: Optional[str] = Field(default=None, max_length=120)
    po_number: Optional[str] = Field(default=None, max_length=50)
    estimated_cost_inr: Optional[float] = Field(default=None, gt=0, le=50000.0)


class LogicEvalRequest(BaseModel):
    P: bool = True
    Q: bool = True
    R: bool = False
    S: bool = False
    action: str = Field(default="ISSUE", pattern="^(ISSUE|RESERVE|RETURN)$")


class CombinatoricsRequest(BaseModel):
    n_books: int = Field(default=8, ge=1, le=30)
    r_select: int = Field(default=3, ge=0, le=30)
    dept_counts: List[int] = Field(default=[3, 2, 3])
    n_bins: int = Field(default=4, ge=1, le=20)
    r_copies: int = Field(default=6, ge=0, le=25)
    binomial_n: int = Field(default=5, ge=1, le=12)
    binomial_a: float = Field(default=0.7, ge=0.0, le=1.0)
    binomial_b: float = Field(default=0.3, ge=0.0, le=1.0)
    induction_n: int = Field(default=6, ge=1, le=15)
    induction_formula: str = Field(default="subset_sum")
    overdue_days_sample: List[int] = Field(default=[12, 5, 8, 5, 19])


class RelationsRequest(BaseModel):
    relation_mode: str = Field(default="same_department")
    pigeon_students: Optional[int] = Field(default=None, ge=0, le=500)
    pigeon_resources: Optional[int] = Field(default=None, ge=1, le=100)
    custom_student_id: Optional[int] = Field(default=None, ge=1)


class RecurrenceRequest(BaseModel):
    first_a0: float = 120.0
    first_c: float = 0.85
    first_d: float = 18.0
    second_c1: float = 1.0
    second_c2: float = 0.5
    second_a0: float = 10.0
    second_a1: float = 16.0
    periods: int = Field(default=10, ge=2, le=24)
    catalog_size: int = Field(default=1024, ge=2, le=1048576)


class GraphRequest(BaseModel):
    source: str = "A"
    target: str = "G"
    subgraph_cluster: str = "ALL"
    huffman_message: str = "LIB-DM-9781260091991"


class OptimizationRequest(BaseModel):
    a: float = Field(default=2.0, ge=-20.0, le=20.0)
    b: float = Field(default=1.5, ge=-20.0, le=20.0)
    c: float = Field(default=0.8, ge=-10.0, le=10.0)
    x0: float = 6.0
    y0: float = 4.0
    eval_x: float = 2.0
    eval_y: float = 1.0
    learning_rates: List[float] = Field(default=[0.04, 0.15, 0.35, 0.52])
    iterations: int = Field(default=35, ge=5, le=80)
    budget: float = Field(default=100.0, ge=10.0, le=10000.0)
    price_x: float = Field(default=5.0, ge=0.5, le=500.0)
    price_y: float = Field(default=4.0, ge=0.5, le=500.0)
    alpha: float = Field(default=0.6, ge=0.1, le=5.0)
    beta: float = Field(default=0.4, ge=0.1, le=5.0)
