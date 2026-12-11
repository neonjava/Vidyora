"""Add copy-level asset tracking, e-resources, payments, study spaces, acquisitions, scheduler & token revocation.

Revision ID: 0002_enterprise_features
Revises: 0001_initial_schema
Create Date: 2026-12-11
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_enterprise_features"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(insp, table: str, column: str) -> bool:
    return any(c["name"] == column for c in insp.get_columns(table))


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    existing_tables = set(insp.get_table_names())

    # 1. Extend books metadata & digital e-resources
    for col_name, col_def in [
        ("publisher", sa.Column("publisher", sa.String(length=120), nullable=True)),
        ("cover_url", sa.Column("cover_url", sa.String(length=300), nullable=True)),
        ("summary", sa.Column("summary", sa.Text(), nullable=True)),
        ("eresource_url", sa.Column("eresource_url", sa.String(length=350), nullable=True)),
        ("eresource_format", sa.Column("eresource_format", sa.String(length=20), nullable=True)),
        ("replacement_cost", sa.Column("replacement_cost", sa.Float(), nullable=False, server_default="550")),
    ]:
        if not _has_column(insp, "books", col_name):
            op.add_column("books", col_def)

    # 2. Physical BookCopy table
    if "book_copies" not in existing_tables:
        op.create_table(
            "book_copies",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("book_id", sa.Integer(), sa.ForeignKey("books.id", ondelete="CASCADE"), nullable=False),
            sa.Column("accession_number", sa.String(length=40), nullable=False, unique=True),
            sa.Column("barcode_id", sa.String(length=60), nullable=False, unique=True),
            sa.Column("shelf_location", sa.String(length=80), nullable=False),
            sa.Column("condition", sa.String(length=30), nullable=False, server_default="Good"),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="Available"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    if not _has_column(insp, "borrowings", "copy_id"):
        with op.batch_alter_table("borrowings") as batch_op:
            batch_op.add_column(sa.Column("copy_id", sa.Integer(), nullable=True))
            batch_op.create_foreign_key("fk_borrowings_copy_id", "book_copies", ["copy_id"], ["id"], ondelete="SET NULL")
    if not _has_column(insp, "reservations", "hold_expires_at"):
        op.add_column("reservations", sa.Column("hold_expires_at", sa.DateTime(timezone=True), nullable=True))

    # 3. Persistent revoked JWT / refresh token store
    if "revoked_tokens" not in existing_tables:
        op.create_table(
            "revoked_tokens",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("token_jti", sa.String(length=80), nullable=False, unique=True),
            sa.Column("token_type", sa.String(length=20), nullable=False, server_default="ACCESS"),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 4. Payment transactions & receipts
    if "payment_transactions" not in existing_tables:
        op.create_table(
            "payment_transactions",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id"), nullable=False),
            sa.Column("borrowing_id", sa.Integer(), sa.ForeignKey("borrowings.id", ondelete="SET NULL"), nullable=True),
            sa.Column("copy_id", sa.Integer(), sa.ForeignKey("book_copies.id", ondelete="SET NULL"), nullable=True),
            sa.Column("payment_type", sa.String(length=30), nullable=False, server_default="FINE"),
            sa.Column("amount_inr", sa.Float(), nullable=False),
            sa.Column("provider", sa.String(length=30), nullable=False, server_default="RAZORPAY_TEST"),
            sa.Column("gateway_order_id", sa.String(length=80), nullable=False),
            sa.Column("gateway_payment_id", sa.String(length=80), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="PENDING"),
            sa.Column("receipt_number", sa.String(length=60), nullable=False, unique=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 5. Physical reading room / discussion room booking
    if "study_seats" not in existing_tables:
        op.create_table(
            "study_seats",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("code", sa.String(length=20), nullable=False, unique=True),
            sa.Column("zone", sa.String(length=60), nullable=False),
            sa.Column("seat_type", sa.String(length=30), nullable=False, server_default="QUIET_DESK"),
            sa.Column("capacity", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        )
    if "seat_bookings" not in existing_tables:
        op.create_table(
            "seat_bookings",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("seat_id", sa.Integer(), sa.ForeignKey("study_seats.id"), nullable=False),
            sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id"), nullable=False),
            sa.Column("booking_date", sa.String(length=20), nullable=False),
            sa.Column("slot", sa.String(length=30), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="CONFIRMED"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 6. Acquisitions & Department budgets
    if "department_budgets" not in existing_tables:
        op.create_table(
            "department_budgets",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("department", sa.String(length=50), nullable=False, unique=True),
            sa.Column("fiscal_year", sa.String(length=20), nullable=False, server_default="2026-27"),
            sa.Column("allocated_inr", sa.Float(), nullable=False, server_default="100000"),
            sa.Column("spent_inr", sa.Float(), nullable=False, server_default="0"),
        )
    if "acquisition_requests" not in existing_tables:
        op.create_table(
            "acquisition_requests",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("requester_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("title", sa.String(length=160), nullable=False),
            sa.Column("author", sa.String(length=120), nullable=False),
            sa.Column("isbn", sa.String(length=25), nullable=True),
            sa.Column("department", sa.String(length=50), nullable=False, server_default="CSE"),
            sa.Column("estimated_cost_inr", sa.Float(), nullable=False, server_default="750"),
            sa.Column("vendor_name", sa.String(length=120), nullable=True),
            sa.Column("po_number", sa.String(length=50), nullable=True),
            sa.Column("status", sa.String(length=25), nullable=False, server_default="REQUESTED"),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 7. Scheduled job execution log
    if "scheduled_job_runs" not in existing_tables:
        op.create_table(
            "scheduled_job_runs",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("job_name", sa.String(length=60), nullable=False),
            sa.Column("trigger_type", sa.String(length=30), nullable=False, server_default="CRON_MIDNIGHT"),
            sa.Column("overdues_flagged", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("holds_expired", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("reminders_sent", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("summary", sa.Text(), nullable=False),
            sa.Column("ran_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    for tbl in [
        "scheduled_job_runs",
        "acquisition_requests",
        "department_budgets",
        "seat_bookings",
        "study_seats",
        "payment_transactions",
        "revoked_tokens",
        "book_copies",
    ]:
        op.drop_table(tbl)

    with op.batch_alter_table("reservations") as batch_op:
        batch_op.drop_column("hold_expires_at")
    with op.batch_alter_table("borrowings") as batch_op:
        batch_op.drop_column("copy_id")
    with op.batch_alter_table("books") as batch_op:
        for col in ("replacement_cost", "eresource_format", "eresource_url", "summary", "cover_url", "publisher"):
            batch_op.drop_column(col)
