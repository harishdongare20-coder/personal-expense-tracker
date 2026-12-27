"""Repair databases stamped at head with missing core tables.

Revision ID: c04f18a6e2b1
Revises: b73c2f948a1d
"""
from alembic import op
import sqlalchemy as sa


revision = "c04f18a6e2b1"
down_revision = "b73c2f948a1d"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    existing_tables = set(inspector.get_table_names())

    # Existing user data is untouched. Create the current schema only when a
    # database was incorrectly stamped at head without the original tables.
    if "user" not in existing_tables:
        op.create_table(
            "user",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("username", sa.String(length=100), nullable=False),
            sa.Column("email", sa.String(length=120), nullable=False),
            sa.Column("password", sa.String(length=255), nullable=False),
            sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("email_otp_hash", sa.String(length=255), nullable=True),
            sa.Column("email_otp_expires_at", sa.DateTime(), nullable=True),
            sa.Column("email_otp_attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("email_otp_last_sent_at", sa.DateTime(), nullable=True),
            sa.Column("profile_picture", sa.String(length=255), nullable=True, server_default="default.png"),
            sa.UniqueConstraint("username"),
            sa.UniqueConstraint("email")
        )

    if "expense" not in existing_tables:
        op.create_table(
            "expense",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("title", sa.String(length=100), nullable=False),
            sa.Column("amount", sa.Float(), nullable=False),
            sa.Column("category", sa.String(length=50), nullable=False),
            sa.Column("date", sa.Date(), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["user.id"])
        )


def downgrade():
    # The tables may contain user data, so this repair is intentionally
    # irreversible and never drops them during a downgrade.
    pass
