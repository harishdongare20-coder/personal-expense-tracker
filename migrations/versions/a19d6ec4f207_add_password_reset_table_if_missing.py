"""Create the password reset table when it is absent.

Revision ID: a19d6ec4f207
Revises: e52d7c3a91bf
"""
from alembic import op
import sqlalchemy as sa


revision = "a19d6ec4f207"
down_revision = "e52d7c3a91bf"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if "password_reset" in sa.inspect(bind).get_table_names():
        return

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
    )
    op.create_index(
        "ix_password_reset_user_id",
        "password_reset",
        ["user_id"],
        unique=True,
    )


def downgrade():
    # Keep the table and its rows in place if this revision is downgraded.
    pass
