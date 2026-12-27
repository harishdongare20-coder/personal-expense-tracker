"""Recreate absent core tables without touching existing tables.

Revision ID: e52d7c3a91bf
Revises: d91f6a3c8b20
"""
from alembic import op


revision = "e52d7c3a91bf"
down_revision = "d91f6a3c8b20"
branch_labels = None
depends_on = None


def upgrade():
    # This database is SQLite. IF NOT EXISTS makes each creation idempotent,
    # while leaving any existing rows and schema untouched.
    op.execute('''
        CREATE TABLE IF NOT EXISTS "user" (
            id INTEGER NOT NULL PRIMARY KEY,
            username VARCHAR(100) NOT NULL UNIQUE,
            email VARCHAR(120) NOT NULL UNIQUE,
            password VARCHAR(255) NOT NULL,
            email_verified BOOLEAN NOT NULL DEFAULT 0,
            email_otp_hash VARCHAR(255),
            email_otp_expires_at DATETIME,
            email_otp_attempts INTEGER NOT NULL DEFAULT 0,
            email_otp_last_sent_at DATETIME,
            profile_picture VARCHAR(255) DEFAULT 'default.png'
        )
    ''')
    op.execute('''
        CREATE TABLE IF NOT EXISTS expense (
            id INTEGER NOT NULL PRIMARY KEY,
            title VARCHAR(100) NOT NULL,
            amount FLOAT NOT NULL,
            category VARCHAR(50) NOT NULL,
            date DATE NOT NULL,
            description TEXT,
            user_id INTEGER NOT NULL,
            FOREIGN KEY(user_id) REFERENCES "user" (id)
        )
    ''')


def downgrade():
    # Keep core data tables and their records in place on downgrade.
    pass
