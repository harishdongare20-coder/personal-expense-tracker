from datetime import date, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import re

import sys
import os
import pytest
from sqlalchemy import create_engine

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)

sys.path.insert(0, PROJECT_ROOT)

import app as app_module
from models import User, Expense

from app import app, db


@pytest.fixture
def client():

    app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI="sqlite://",
        WTF_CSRF_ENABLED=False
    )

    # Flask-SQLAlchemy creates its Engine in app.init_app(); changing the
    # config above does not replace that cached Engine. Swap in an isolated
    # in-memory Engine so fixture cleanup can never drop the local app tables.
    with app.app_context():
        extension = app.extensions["sqlalchemy"]
        original_engine = extension.engines[None]
        test_engine = create_engine("sqlite://")
        extension.engines[None] = test_engine

        db.create_all()

        with app.test_client() as test_client:
            yield test_client

        db.session.remove()
        db.drop_all()

        extension.engines[None] = original_engine
        test_engine.dispose()


def test_homepage(client):
    response = client.get("/")
    assert response.status_code == 200


def test_register_page(client):
    response = client.get("/register")
    assert response.status_code == 200


def test_login_page(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert b"Forgot Password?" in response.data


def test_https_forgot_password_accepts_valid_csrf_without_referer(client, monkeypatch):
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    monkeypatch.setitem(app.config, "WTF_CSRF_SSL_STRICT", False)
    monkeypatch.setattr(app_module, "send_email_otp", lambda *args, **kwargs: None)

    page = client.get("/forgot-password", base_url="https://localhost")
    token_match = re.search(
        rb'<input[^>]*name="csrf_token"[^>]*value="([^"]+)"',
        page.data
    )
    assert token_match is not None

    response = client.post(
        "/forgot-password",
        base_url="https://localhost",
        data={"csrf_token": token_match.group(1).decode(), "email": "unknown@example.com"}
    )
    assert response.status_code == 302


def test_https_forgot_password_rejects_missing_or_invalid_csrf(client, monkeypatch):
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    monkeypatch.setitem(app.config, "WTF_CSRF_SSL_STRICT", False)

    missing = client.post(
        "/forgot-password", base_url="https://localhost",
        data={"email": "unknown@example.com"}
    )
    invalid = client.post(
        "/forgot-password", base_url="https://localhost",
        data={"csrf_token": "invalid-token", "email": "unknown@example.com"}
    )
    assert missing.status_code == 400
    assert invalid.status_code == 400


def test_forgot_password_reset_flow(client, monkeypatch):
    sent = []
    monkeypatch.setattr(
        app_module,
        "send_email_otp",
        lambda email, otp, **kwargs: sent.append((email, otp, kwargs))
    )
    with app.app_context():
        user = User(
            username="resetuser",
            email="resetuser@example.com",
            password=generate_password_hash("OldPassword123"),
            email_verified=True
        )
        db.session.add(user)
        db.session.commit()

    response = client.post(
        "/forgot-password",
        data={"email": "resetuser@example.com"},
        follow_redirects=False
    )
    assert response.status_code == 302
    assert len(sent) == 1
    assert b"resetuser@example.com" not in response.data

    with app.app_context():
        reset = app_module.PasswordReset.query.one()
        otp = sent[0][1]
        challenge = response.location.rsplit("/", 1)[-1]

    response = client.post(
        f"/verify-reset-otp/{challenge}",
        data={"otp": otp},
        follow_redirects=False
    )
    assert response.status_code == 302
    reset_url = response.location
    assert "/reset-password/" in reset_url

    response = client.post(
        reset_url,
        data={"password": "NewPassword456", "confirm_password": "NewPassword456"},
        follow_redirects=False
    )
    assert response.status_code == 302
    assert response.location.endswith("/login")

    with app.app_context():
        user = User.query.filter_by(email="resetuser@example.com").one()
        assert check_password_hash(user.password, "NewPassword456")
        assert app_module.PasswordReset.query.count() == 0


def test_reset_password_requires_verified_otp(client):
    response = client.get("/reset-password/not-a-valid-token")
    assert response.status_code == 302
    assert response.location.endswith("/forgot-password")


def test_dashboard_requires_login(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.location

def test_registration_creates_unverified_user(client, monkeypatch):

    # Prevent an actual email from being sent
    monkeypatch.setattr(
        app_module,
        "send_email_otp",
        lambda email, otp: None
    )

    response = client.post(
        "/register",
        data={
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "TestPassword123",
            "confirm_password": "TestPassword123"
        },
        follow_redirects=False
    )

    assert response.status_code == 302
    assert "/verify-email/" in response.location

    with app.app_context():
        user = User.query.filter_by(
            email="testuser@example.com"
        ).first()

        assert user is not None
        assert user.username == "testuser"
        assert user.email_verified is False
        assert user.email_otp_hash is not None

def test_add_expense(client):

    with app.app_context():

        user = User(
            username="expenseuser",
            email="expenseuser@example.com",
            password=generate_password_hash("TestPassword123"),
            email_verified=True
        )

        db.session.add(user)
        db.session.commit()

        user_id = user.id

    # Log in using the test client
    with client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True

    response = client.post(
        "/add-expense",
        data={
            "title": "Grocery Shopping",
            "amount": "1500",
            "category": "Food",
            "date": date.today().strftime("%d/%m/%Y"),
            "description": "Monthly grocery expenses"
        },
        follow_redirects=False
    )

    assert response.status_code == 302
    assert "/dashboard" in response.location

    with app.app_context():

        expense = Expense.query.filter_by(
            user_id=user_id,
            title="Grocery Shopping"
        ).first()

        assert expense is not None
        assert expense.amount == 1500.0
        assert expense.category == "Food"
        assert expense.description == "Monthly grocery expenses"

def test_login_success(client):

    with app.app_context():

        user = User(
            username="loginuser",
            email="loginuser@example.com",
            password=generate_password_hash("TestPassword123"),
            email_verified=True
        )

        db.session.add(user)
        db.session.commit()

    response = client.post(
        "/login",
        data={
            "email": "loginuser@example.com",
            "password": "TestPassword123"
        },
        follow_redirects=False
    )

    assert response.status_code == 302
    assert "/dashboard" in response.location

    # Verify that the session is authenticated
    dashboard_response = client.get("/dashboard")

    assert dashboard_response.status_code == 200

def test_login_invalid_password(client):

    with app.app_context():

        user = User(
            username="invalidlogin",
            email="invalidlogin@example.com",
            password=generate_password_hash("CorrectPassword123"),
            email_verified=True
        )

        db.session.add(user)
        db.session.commit()

    response = client.post(
        "/login",
        data={
            "email": "invalidlogin@example.com",
            "password": "WrongPassword123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Invalid email or password!" in response.data

    # Confirm that the user was not authenticated
    dashboard_response = client.get("/dashboard")

    assert dashboard_response.status_code == 302
    assert "/login" in dashboard_response.location

def test_user_cannot_edit_another_users_expense(client):

    with app.app_context():

        user1 = User(
            username="owner",
            email="owner@example.com",
            password=generate_password_hash("Password123"),
            email_verified=True
        )

        user2 = User(
            username="otheruser",
            email="otheruser@example.com",
            password=generate_password_hash("Password123"),
            email_verified=True
        )

        db.session.add_all([user1, user2])
        db.session.commit()

        expense = Expense(
            title="Private Expense",
            amount=500,
            category="Food",
            date=date.today(),
            description="Owner's expense",
            user_id=user1.id
        )

        db.session.add(expense)
        db.session.commit()

        expense_id = expense.id
        user2_id = user2.id

    # Log in as the second user
    with client.session_transaction() as session:
        session["_user_id"] = str(user2_id)
        session["_fresh"] = True

    response = client.get(
        f"/edit-expense/{expense_id}"
    )

    assert response.status_code == 404

    response = client.post(
        f"/delete-expense/{expense_id}",
        follow_redirects=False
    )

    assert response.status_code == 404

    # Verify the original expense still exists
    with app.app_context():

        expense = db.session.get(Expense, expense_id)

        assert expense is not None
        assert expense.title == "Private Expense"

def test_add_expense_rejects_invalid_amount(client):

    with app.app_context():

        user = User(
            username="validationuser",
            email="validation@example.com",
            password=generate_password_hash("Password123"),
            email_verified=True
        )

        db.session.add(user)
        db.session.commit()
        user_id = user.id

    with client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True

    response = client.post(
        "/add-expense",
        data={
            "title": "Invalid Expense",
            "amount": "-100",
            "category": "Food",
            "date": date.today().strftime("%d/%m/%Y"),
            "description": "Invalid amount"
        }
    )

    assert response.status_code == 200

    with app.app_context():
        expense = Expense.query.filter_by(
            user_id=user_id,
            title="Invalid Expense"
        ).first()

        assert expense is None

def test_add_expense_rejects_future_date(client):

    with app.app_context():

        user = User(
            username="futureuser",
            email="future@example.com",
            password=generate_password_hash("Password123"),
            email_verified=True
        )

        db.session.add(user)
        db.session.commit()
        user_id = user.id

    with client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True

    future_date = (
        date.today() + timedelta(days=1)
    ).strftime("%d/%m/%Y")

    response = client.post(
        "/add-expense",
        data={
            "title": "Future Expense",
            "amount": "500",
            "category": "Food",
            "date": future_date,
            "description": "Testing future date validation"
        }
    )

    assert response.status_code == 200

    with app.app_context():
        expense = Expense.query.filter_by(
            user_id=user_id,
            title="Future Expense"
        ).first()

        assert expense is None

def test_add_expense_rejects_empty_title(client):

    with app.app_context():

        user = User(
            username="emptytitleuser",
            email="emptytitle@example.com",
            password=generate_password_hash("Password123"),
            email_verified=True
        )

        db.session.add(user)
        db.session.commit()
        user_id = user.id

    with client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True

    response = client.post(
        "/add-expense",
        data={
            "title": "   ",
            "amount": "500",
            "category": "Food",
            "date": date.today().strftime("%d/%m/%Y"),
            "description": "Testing empty title"
        }
    )

    assert response.status_code == 200

    with app.app_context():
        expense = Expense.query.filter_by(
            user_id=user_id
        ).first()

        assert expense is None
