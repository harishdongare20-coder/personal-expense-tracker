import os
import sqlite3
import psycopg
from dotenv import load_dotenv

load_dotenv()

SQLITE_DB = "expense_tracker.db"

# Read PostgreSQL credentials from environment variables.
PG_HOST = "127.0.0.1"
PG_PORT = 5432
PG_DATABASE = "expense_tracker"
PG_USER = "expense_app"
PG_PASSWORD = os.getenv("POSTGRES_PASSWORD")

if not PG_PASSWORD:
    raise RuntimeError("POSTGRES_PASSWORD is missing from .env")

# Read SQLite records without changing the source database.
sqlite_conn = sqlite3.connect(SQLITE_DB)
sqlite_conn.row_factory = sqlite3.Row

users = sqlite_conn.execute(
    "SELECT * FROM user ORDER BY id"
).fetchall()

expenses = sqlite_conn.execute(
    "SELECT * FROM expense ORDER BY id"
).fetchall()

password_resets = sqlite_conn.execute(
    "SELECT * FROM password_reset ORDER BY id"
).fetchall()

sqlite_conn.close()

print(f"SQLite users: {len(users)}")
print(f"SQLite expenses: {len(expenses)}")
print(f"SQLite password reset records: {len(password_resets)}")

# Transfer all records in one PostgreSQL transaction.
with psycopg.connect(
    host=PG_HOST,
    port=PG_PORT,
    dbname=PG_DATABASE,
    user=PG_USER,
    password=PG_PASSWORD,
    sslmode="disable",
) as pg_conn:

    with pg_conn.cursor() as cur:

        for user in users:
            cur.execute(
                """
                INSERT INTO "user" (
                    id, username, email, password, email_verified,
                    email_otp_hash, email_otp_expires_at,
                    email_otp_attempts, email_otp_last_sent_at,
                    profile_picture
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    user["id"], user["username"], user["email"],
                    user["password"], bool(user["email_verified"]),
                    user["email_otp_hash"], user["email_otp_expires_at"],
                    user["email_otp_attempts"], user["email_otp_last_sent_at"],
                    user["profile_picture"],
                ),
            )

        for expense in expenses:
            cur.execute(
                """
                INSERT INTO expense (
                    id, title, amount, category, date, description, user_id
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    expense["id"], expense["title"], expense["amount"],
                    expense["category"], expense["date"],
                    expense["description"], expense["user_id"],
                ),
            )

        for reset in password_resets:
            cur.execute(
                """
                INSERT INTO password_reset (
                    id, user_id, flow_token_hash, otp_hash,
                    otp_expires_at, otp_attempts, otp_last_sent_at,
                    verified_at, reset_token_hash, reset_token_expires_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    reset["id"], reset["user_id"], reset["flow_token_hash"],
                    reset["otp_hash"], reset["otp_expires_at"],
                    reset["otp_attempts"], reset["otp_last_sent_at"],
                    reset["verified_at"], reset["reset_token_hash"],
                    reset["reset_token_expires_at"],
                ),
            )

        # Synchronize identity sequences with imported IDs.
        for table in ("user", "expense", "password_reset"):
            cur.execute(
                f"""
                SELECT setval(
                    pg_get_serial_sequence('"{table}"', 'id'),
                    COALESCE((SELECT MAX(id) FROM "{table}"), 1),
                    EXISTS (SELECT 1 FROM "{table}")
                )
                """
            )
    # The transaction commits automatically on successful exit.

print("\nData migration completed successfully.")
