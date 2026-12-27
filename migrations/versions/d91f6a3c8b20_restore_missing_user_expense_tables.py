"""Restore missing core tables without altering existing tables.

Revision ID: d91f6a3c8b20
Revises: c04f18a6e2b1
"""
from alembic import op
import sqlalchemy as sa


revision = "d91f6a3c8b20"
down_revision = "c04f18a6e2b1"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    existing_tables = set(sa.inspect(bind).get_table_names())

    if "user" not in existing_tables:
        op.create_table(
            "user",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("username", sa.String(length=100), nullable=False),
            sa.Column("email", sa.String(length=120), nullable=False),
            sa.Column("password", sa.String(length=255), nullable=False),
            sa.Column(
                "email_verified", sa.Boolean(), nullable=False,
                server_default=sa.false()
            ),
            sa.Column("email_otp_hash", sa.String(length=255), nullable=True),
            sa.Column("email_otp_expires_at", sa.DateTime(), nullable=True),
            sa.Column(
                "email_otp_attempts", sa.Integer(), nullable=False,
                server_default="0"
            ),
            sa.Column("email_otp_last_sent_at", sa.DateTime(), nullable=True),
            sa.Column(
                "profile_picture", sa.String(length=255), nullable=True,
                server_default="default.png"
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("username"),
            sa.UniqueConstraint("email")
        )

    # Refresh inspection after User creation so the migration remains safe if
    # it is used against a database where only one of these tables is missing.
    existing_tables = set(sa.inspect(bind).get_table_names())
    if "expense" not in existing_tables:
        op.create_table(
            "expense",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("title", sa.String(length=100), nullable=False),
            sa.Column("amount", sa.Float(), nullable=False),
            sa.Column("category", sa.String(length=50), nullable=False),
            sa.Column("date", sa.Date(), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
            sa.PrimaryKeyConstraint("id")
        )


def downgrade():
    # Intentionally leave these tables and their data in place.
    pass
