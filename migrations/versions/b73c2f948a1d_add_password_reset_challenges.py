"""Add database-backed password reset challenges.

Revision ID: b73c2f948a1d
Revises: 6a7fd7d7d8f0
Create Date: 2026-12-27 12:00:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = "b73c2f948a1d"
down_revision = "6a7fd7d7d8f0"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "password_reset",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("flow_token_hash", sa.String(length=64), nullable=False),
        sa.Column("otp_hash", sa.String(length=255), nullable=True),
        sa.Column("otp_expires_at", sa.DateTime(), nullable=True),
        sa.Column("otp_attempts", sa.Integer(), nullable=False),
        sa.Column("otp_last_sent_at", sa.DateTime(), nullable=True),
        sa.Column("verified_at", sa.DateTime(), nullable=True),
        sa.Column("reset_token_hash", sa.String(length=64), nullable=True),
        sa.Column("reset_token_expires_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("flow_token_hash"),
        sa.UniqueConstraint("reset_token_hash"),
        sa.UniqueConstraint("user_id")
    )
    op.create_index("ix_password_reset_user_id", "password_reset", ["user_id"], unique=True)


def downgrade():
    op.drop_index("ix_password_reset_user_id", table_name="password_reset")
    op.drop_table("password_reset")
