from datetime import datetime, timedelta, timezone
from io import BytesIO
from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, session
from flask import send_file
from flask_wtf.csrf import CSRFProtect
from flask_migrate import Migrate
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask_login import LoginManager, login_user, logout_user, current_user, login_required
from google.cloud import storage
from extensions import db, mail
from forms import (
    RegistrationForm,
    LoginForm,
    ExpenseForm,
    ProfileForm,
    ForgotPasswordForm,
    VerifyResetOTPForm,
    ResetPasswordForm
)
from models import User, Expense, PasswordReset
import os
import uuid
import hashlib
import secrets
from sqlalchemy import func
from dotenv import load_dotenv
from otp_service import generate_email_otp, send_email_otp

load_dotenv()

app = Flask(__name__)
app.json.ensure_ascii = False
app.config["MAIL_SERVER"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 587
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME")
app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD")
app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_USERNAME")
mail.init_app(app)

# Secret key
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

if not app.config["SECRET_KEY"]:
    raise RuntimeError("SECRET_KEY is missing from environment variables.")

# Initialize CSRF protection
app.config["WTF_CSRF_SSL_STRICT"] = False
csrf = CSRFProtect(app)

# Database configuration
basedir = os.path.abspath(os.path.dirname(__file__))

database_url = os.getenv("DATABASE_URL")

if database_url:
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///" + os.path.join(basedir, "expense_tracker.db")
    )

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
# Google Cloud Storage configuration
GCS_BUCKET_NAME = os.getenv("GCS_BUCKET_NAME")

storage_client = storage.Client()
profile_bucket = storage_client.bucket(GCS_BUCKET_NAME)


def upload_profile_picture(image, filename):
    blob = profile_bucket.blob(f"profile_pictures/{filename}")
    blob.upload_from_file(
        image,
        content_type=image.content_type
    )


def delete_profile_picture(filename):
    if filename and filename != "default.png":
        blob = profile_bucket.blob(
            f"profile_pictures/{os.path.basename(filename)}"
        )
        blob.delete()

# Initialize shared database instance
db.init_app(app)

# Initialize migrations
migrate = Migrate(app, db)

# Initialize Flask-Login
login_manager = LoginManager()

login_manager.init_app(app)

# Redirect unauthorized users to login page
login_manager.login_view = "login"

login_manager.login_message = "Please log in to access this page."

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def _password_reset_token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _mask_email(email):
    local_part, separator, domain = email.partition("@")
    if not separator or not local_part or not domain:
        return "your email address"

    return f"{local_part[0]}***@{domain}"


@app.after_request
def protect_reset_token_referrers(response):
    if request.endpoint in {
        "forgot_password",
        "verify_reset_otp",
        "resend_reset_otp",
        "reset_password"
    }:
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():

    form = RegistrationForm()

    if form.validate_on_submit():

        username = form.username.data.strip()
        email = form.email.data.strip().lower()

        existing_user = User.query.filter(
            (User.username == username) |
            (User.email == email)
        ).first()

        if existing_user:
            flash("Username or email already exists!", "danger")
            return redirect(url_for("register"))

        # Generate a six-digit OTP and its secure hash
        otp, otp_hash = generate_email_otp()

        hashed_password = generate_password_hash(form.password.data)

        new_user = User(
            username=username,
            email=email,
            password=hashed_password,
            email_verified=False,
            email_otp_hash=otp_hash,
            email_otp_expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=10),
            email_otp_attempts=0,
            email_otp_last_sent_at=datetime.now(timezone.utc).replace(tzinfo=None)
        )

        try:
            db.session.add(new_user)

            # Send OTP to the submitted email
            send_email_otp(email, otp)

            db.session.commit()

            flash("OTP sent to your email. Please verify your account.", "success")

            return redirect(
                url_for("verify_email", email=email)
            )

        except Exception:
            db.session.rollback()
            app.logger.exception("Registration or OTP email delivery failed.")

            flash(
                "We couldn't complete registration or send the verification email. Please try again.",
                "danger"
            )

            return redirect(url_for("register"))

    return render_template("register.html", form=form)


@app.route("/verify-email/<email>", methods=["GET", "POST"])
def verify_email(email):

    email = email.strip().lower()

    try:
        user = User.query.filter_by(email=email).first()

        if not user:
            flash("Account not found. Please register again.", "danger")
            return redirect(url_for("register"))

        if user.email_verified:
            flash("Your email is already verified. Please log in.", "info")
            return redirect(url_for("login"))

        if request.method == "POST":

            if user.email_otp_attempts >= 5:
                flash(
                    "Maximum OTP attempts reached. Please request a new OTP.",
                    "danger"
                )
                return redirect(url_for("verify_email", email=email))

            entered_otp = request.form.get("otp", "").strip()

            if not entered_otp.isdigit() or len(entered_otp) != 6:
                flash("Please enter a valid six-digit OTP.", "danger")
                return redirect(url_for("verify_email", email=email))

            if not user.email_otp_hash or not user.email_otp_expires_at:
                flash("OTP is unavailable. Please request a new one.", "warning")
                return redirect(url_for("verify_email", email=email))

            if datetime.now(timezone.utc).replace(tzinfo=None) > user.email_otp_expires_at:

                user.email_otp_hash = None
                user.email_otp_expires_at = None

                db.session.commit()

                flash("Your OTP has expired. Please request a new one.", "warning")
                return redirect(url_for("verify_email", email=email))

            user.email_otp_attempts += 1

            if check_password_hash(user.email_otp_hash, entered_otp):

                user.email_verified = True
                user.email_otp_hash = None
                user.email_otp_expires_at = None
                user.email_otp_attempts = 0
                user.email_otp_last_sent_at = None

                db.session.commit()

                flash(
                    "Email verified successfully! You can now log in.",
                    "success"
                )

                return redirect(url_for("login"))

            db.session.commit()

            remaining_attempts = 5 - user.email_otp_attempts

            flash(
                f"Incorrect OTP. {remaining_attempts} attempts remaining.",
                "danger"
            )

            return redirect(url_for("verify_email", email=email))

        return render_template("verify_email.html", email=email)

    except Exception:
        db.session.rollback()

        app.logger.exception("Email verification failed.")

        flash(
            "Something went wrong during email verification. Please try again.",
            "danger"
        )

        return redirect(url_for("verify_email", email=email))
@app.route("/resend-email-otp/<email>", methods=["POST"])
def resend_email_otp(email):

    email = email.strip().lower()

    try:
        user = User.query.filter_by(email=email).first()

        if not user:
            flash("Account not found. Please register again.", "danger")
            return redirect(url_for("register"))

        if user.email_verified:
            flash("Your email is already verified. Please log in.", "info")
            return redirect(url_for("login"))

        # Check resend cooldown
        if user.email_otp_last_sent_at:

            elapsed = (
                datetime.now(timezone.utc).replace(tzinfo=None) - user.email_otp_last_sent_at
            ).total_seconds()

            if elapsed < 60:
                remaining = int(60 - elapsed) + 1

                flash(
                    f"Please wait {remaining} seconds before requesting another OTP.",
                    "warning"
                )

                return redirect(url_for("verify_email", email=email))

        # Generate a fresh OTP
        otp, otp_hash = generate_email_otp()

        # Send OTP
        send_email_otp(email, otp)

        # Update OTP details
        user.email_otp_hash = otp_hash
        user.email_otp_expires_at = (
            datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=10)
        )
        user.email_otp_attempts = 0
        user.email_otp_last_sent_at = datetime.now(timezone.utc).replace(tzinfo=None)

        db.session.commit()

        flash("A new OTP has been sent to your email.", "success")

    except Exception:
        db.session.rollback()

        app.logger.exception("Failed to resend verification OTP.")

        flash(
            "Unable to send OTP right now. Please try again later.",
            "danger"
        )

    return redirect(url_for("verify_email", email=email))
@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    form = LoginForm()

    if form.validate_on_submit():

        try:
            email = form.email.data.strip().lower()

            user = User.query.filter_by(email=email).first()

            if user and check_password_hash(
                user.password,
                form.password.data
            ):

                if not user.email_verified:

                    if not user.email_otp_hash:

                        otp, otp_hash = generate_email_otp()

                        try:
                            send_email_otp(user.email, otp)

                            user.email_otp_hash = otp_hash
                            user.email_otp_expires_at = (
                                datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=10)
                            )
                            user.email_otp_attempts = 0
                            user.email_otp_last_sent_at = datetime.now(timezone.utc).replace(tzinfo=None)

                            db.session.commit()

                        except Exception:
                            db.session.rollback()

                            app.logger.exception(
                                "Failed to send login verification OTP."
                            )

                            flash(
                                "Unable to send verification email. Please try again later.",
                                "danger"
                            )

                            return redirect(url_for("login"))

                    flash(
                        "Please verify your email address before logging in.",
                        "warning"
                    )

                    return redirect(
                        url_for("verify_email", email=user.email)
                    )

                login_user(user)

                flash("Login successful!", "success")

                return redirect(url_for("dashboard"))

            flash("Invalid email or password!", "danger")

        except Exception:
            db.session.rollback()

            app.logger.exception("Login process failed.")

            flash(
                "Something went wrong during login. Please try again.",
                "danger"
            )

            return redirect(url_for("login"))

    return render_template("login.html", form=form)


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    form = ForgotPasswordForm()

    if form.validate_on_submit():
        email = form.email.data
        challenge_token = secrets.token_urlsafe(32)
        challenge_hash = _password_reset_token_hash(challenge_token)
        session.setdefault("password_reset_display", {})[challenge_hash] = (
            _mask_email(email)
        )
        session.modified = True
        user = User.query.filter_by(email=email, email_verified=True).first()

        if user:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            reset = PasswordReset.query.filter_by(user_id=user.id).first()
            if reset is None:
                reset = PasswordReset(user_id=user.id)
                db.session.add(reset)

            # Rotate the opaque challenge and revoke any prior authorization.
            reset.flow_token_hash = challenge_hash
            reset.verified_at = None
            reset.reset_token_hash = None
            reset.reset_token_expires_at = None
            elapsed = (
                (now - reset.otp_last_sent_at).total_seconds()
                if reset.otp_last_sent_at else 60
            )

            # Keep the resend interval account-wide, including new requests.
            if elapsed >= 60:
                otp, otp_hash = generate_email_otp()
                try:
                    send_email_otp(user.email, otp, purpose="password_reset")
                    reset.otp_hash = otp_hash
                    reset.otp_expires_at = now + timedelta(minutes=10)
                    reset.otp_attempts = 0
                    reset.otp_last_sent_at = now
                    db.session.commit()
                except Exception:
                    db.session.rollback()
                    app.logger.exception("Password reset OTP delivery failed.")
            else:
                try:
                    db.session.commit()
                except Exception:
                    db.session.rollback()
                    app.logger.exception("Password reset challenge update failed.")

        flash(
            "If an account exists with this email address, an OTP has been sent.",
            "info"
        )
        return redirect(url_for("verify_reset_otp", challenge=challenge_token))

    return render_template("forgot_password.html", form=form)


@app.route("/verify-reset-otp/<challenge>", methods=["GET", "POST"])
def verify_reset_otp(challenge):
    form = VerifyResetOTPForm()
    challenge_hash = _password_reset_token_hash(challenge)
    reset = PasswordReset.query.filter_by(
        flow_token_hash=challenge_hash
    ).first()
    display_map = session.get("password_reset_display", {})
    masked_email = display_map.get(challenge_hash, "your email address")

    if form.validate_on_submit():
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if not reset or not reset.otp_hash or not reset.otp_expires_at:
            flash("This OTP is unavailable or expired. Request a new one.", "warning")
        elif reset.otp_attempts >= 5:
            flash("Maximum attempts reached. Request a new OTP.", "danger")
        elif now > reset.otp_expires_at:
            reset.otp_hash = None
            reset.otp_expires_at = None
            db.session.commit()
            flash("This OTP has expired. Request a new one.", "warning")
        elif check_password_hash(reset.otp_hash, form.otp.data):
            reset_token = secrets.token_urlsafe(32)
            reset.otp_hash = None
            reset.otp_expires_at = None
            reset.verified_at = now
            reset.reset_token_hash = _password_reset_token_hash(reset_token)
            reset.reset_token_expires_at = now + timedelta(minutes=10)
            db.session.commit()
            return redirect(url_for("reset_password", token=reset_token))
        else:
            reset.otp_attempts += 1
            db.session.commit()
            remaining = max(0, 5 - reset.otp_attempts)
            flash(f"Incorrect OTP. {remaining} attempts remaining.", "danger")

    return render_template(
        "verify_reset_otp.html", form=form, challenge=challenge,
        masked_email=masked_email
    )


@app.route("/resend-reset-otp/<challenge>", methods=["POST"])
def resend_reset_otp(challenge):
    challenge_hash = _password_reset_token_hash(challenge)
    reset = PasswordReset.query.filter_by(flow_token_hash=challenge_hash).first()
    if reset:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        elapsed = (
            (now - reset.otp_last_sent_at).total_seconds()
            if reset.otp_last_sent_at else 60
        )
        if elapsed < 60:
            flash(
                f"Please wait {int(60 - elapsed) + 1} seconds before requesting another OTP.",
                "warning"
            )
        else:
            otp, otp_hash = generate_email_otp()
            try:
                user = db.session.get(User, reset.user_id)
                if user:
                    send_email_otp(user.email, otp, purpose="password_reset")
                    reset.otp_hash = otp_hash
                    reset.otp_expires_at = now + timedelta(minutes=10)
                    reset.otp_attempts = 0
                    reset.otp_last_sent_at = now
                    reset.verified_at = None
                    reset.reset_token_hash = None
                    reset.reset_token_expires_at = None
                    db.session.commit()
            except Exception:
                db.session.rollback()
                app.logger.exception("Password reset OTP resend failed.")
                flash("Unable to send an OTP right now. Try again later.", "danger")
            else:
                flash("If an account exists, a new OTP has been sent.", "info")
    else:
        flash("Request a new password reset OTP to continue.", "warning")

    return redirect(url_for("verify_reset_otp", challenge=challenge))


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    token_hash = _password_reset_token_hash(token)
    reset = PasswordReset.query.filter_by(reset_token_hash=token_hash).first()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if (
        not reset or not reset.verified_at or
        not reset.reset_token_expires_at or now > reset.reset_token_expires_at
    ):
        flash("Your password reset authorization is invalid or expired. Request a new OTP.", "warning")
        return redirect(url_for("forgot_password"))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        user = db.session.get(User, reset.user_id)
        if not user:
            db.session.delete(reset)
            db.session.commit()
            flash("Your reset request is no longer valid. Request a new OTP.", "warning")
            return redirect(url_for("forgot_password"))

        user.password = generate_password_hash(form.password.data)
        db.session.delete(reset)
        db.session.commit()
        session.pop("password_reset_display", None)
        flash("Your password has been reset. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("reset_password.html", form=form)


@app.route("/dashboard")
@login_required
def dashboard():

    try:
        query = Expense.query.filter_by(
            user_id=current_user.id
        )

        # Category filter
        category = request.args.get("category", "")

        if category:
            query = query.filter_by(category=category)

        # Date filter
        date_filter = request.args.get("date", "")

        if date_filter:
            try:
                selected_date = datetime.strptime(
                    date_filter, "%d/%m/%Y"
                ).date()

                query = query.filter(
                    Expense.date == selected_date
                )

            except ValueError:
                flash("Invalid date selected.", "danger")

        # Sorting
        sort_by = request.args.get("sort", "date_desc")

        if sort_by == "amount_asc":
            query = query.order_by(Expense.amount.asc())

        elif sort_by == "amount_desc":
            query = query.order_by(Expense.amount.desc())

        elif sort_by == "date_asc":
            query = query.order_by(Expense.date.asc())

        else:
            sort_by = "date_desc"
            query = query.order_by(Expense.date.desc())

        expenses = query.all()

        # AJAX filter response
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return render_template(
                "_expense_table.html",
                expenses=expenses
            )

        total_expenses = sum(
            expense.amount for expense in expenses
        )

        # Monthly analytics - SQLite and PostgreSQL compatible
        if db.engine.dialect.name == "postgresql":
            month_expression = func.to_char(
                Expense.date, "YYYY-MM"
            )
        else:
            month_expression = func.strftime(
                "%Y-%m", Expense.date
            )

        monthly_totals = db.session.query(
            month_expression.label("month"),
            func.sum(Expense.amount).label("total")
        ).filter_by(
            user_id=current_user.id
        ).group_by(
            month_expression
        ).order_by(
            month_expression.desc()
        ).all()

        # Category analytics
        category_totals = db.session.query(
            Expense.category.label("category"),
            func.sum(Expense.amount).label("total")
        ).filter_by(
            user_id=current_user.id
        ).group_by(
            Expense.category
        ).all()

        return render_template(
            "dashboard.html",
            user=current_user,
            expenses=expenses,
            total_expenses=total_expenses,
            monthly_totals=monthly_totals,
            category_totals=category_totals
        )

    except Exception:
        db.session.rollback()

        app.logger.exception("Dashboard loading failed.")

        flash(
            "Unable to load your dashboard. Please try again.",
            "danger"
        )

        return redirect(url_for("home"))
@app.route("/delete-expense/<int:expense_id>", methods=["POST"])
@login_required
def delete_expense(expense_id):

    expense = Expense.query.filter_by(
        id=expense_id,
        user_id=current_user.id
    ).first_or_404()

    try:
        db.session.delete(expense)
        db.session.commit()

        flash("Expense deleted successfully!", "success")

    except Exception:
        db.session.rollback()

        app.logger.exception("Failed to delete expense.")

        flash(
            "Unable to delete this expense. Please try again.",
            "danger"
        )

    return redirect(url_for("dashboard"))
@app.route("/edit-expense/<int:expense_id>", methods=["GET", "POST"])
@login_required
def edit_expense(expense_id):

    expense = Expense.query.filter_by(
        id=expense_id,
        user_id=current_user.id
    ).first_or_404()

    form = ExpenseForm(obj=expense)

    # AJAX request: load existing expense details
    if request.method == "GET" and request.headers.get("X-Requested-With") == "XMLHttpRequest":

        return jsonify({
            "id": expense.id,
            "title": expense.title,
            "amount": expense.amount,
            "category": expense.category,
            "date": expense.date.strftime("%d/%m/%Y"),
            "description": expense.description or "",
            "csrf_token": form.csrf_token.current_token
        })

    # Update expense
    if form.validate_on_submit():

        try:
            expense.title = form.title.data
            expense.amount = form.amount.data
            expense.category = form.category.data
            expense.date = form.date.data
            expense.description = form.description.data

            db.session.commit()

            if request.headers.get("X-Requested-With") == "XMLHttpRequest":

                flash(
                    "Expense updated successfully! Your dashboard analytics have been refreshed.",
                    "success"
                )

                return jsonify({
                    "success": True,
                    "message": "Expense updated successfully!"
                })

            flash("Expense updated successfully!", "success")

            return redirect(url_for("dashboard"))

        except Exception:
            db.session.rollback()

            app.logger.exception("Failed to update expense.")

            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({
                    "success": False,
                    "message": "Unable to update expense. Please try again."
                }), 500

            flash(
                "Unable to update your expense. Please try again.",
                "danger"
            )

            return redirect(url_for("dashboard"))

    # Return validation errors for AJAX requests
    if request.method == "POST" and request.headers.get("X-Requested-With") == "XMLHttpRequest":

        return jsonify({
            "success": False,
            "errors": form.errors
        }), 400

    return render_template(
        "edit_expense.html",
        form=form,
        expense=expense
    )
@app.route("/logout")
@login_required
def logout():

    logout_user()

    flash("You have been logged out successfully!", "success")

    return redirect(url_for("login"))


@app.route("/add-expense", methods=["GET", "POST"])
@login_required
def add_expense():

    form = ExpenseForm()

    if form.validate_on_submit():

        try:
            new_expense = Expense(
                title=form.title.data,
                amount=form.amount.data,
                category=form.category.data,
                date=form.date.data,
                description=form.description.data,
                user_id=current_user.id
            )

            db.session.add(new_expense)
            db.session.commit()

            flash("Expense added successfully!", "success")

            return redirect(url_for("dashboard"))

        except Exception:
            db.session.rollback()

            app.logger.exception("Failed to add expense.")

            flash(
                "Unable to save your expense. Please try again.",
                "danger"
            )

            return redirect(url_for("add_expense"))

    return render_template("add_expense.html", form=form)
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():

    form = ProfileForm()

    if form.validate_on_submit():

        try:
            username = form.username.data.strip()
            new_email = form.email.data.strip().lower()

            # Check username availability
            existing_user = User.query.filter_by(
                username=username
            ).first()

            if existing_user and existing_user.id != current_user.id:
                flash("Username already exists!", "danger")
                return redirect(url_for("profile"))

            # Check email availability
            existing_email = User.query.filter(
                db.func.lower(User.email) == new_email
            ).first()

            if existing_email and existing_email.id != current_user.id:
                flash("Email address is already registered!", "danger")
                return redirect(url_for("profile"))

            email_changed = new_email != current_user.email.lower()

            # Validate password change
            if form.new_password.data:

                if not form.current_password.data:
                    flash("Enter your current password first.", "danger")
                    return redirect(url_for("profile"))

                if not check_password_hash(
                    current_user.password,
                    form.current_password.data
                ):
                    flash("Current password is incorrect.", "danger")
                    return redirect(url_for("profile"))

            elif form.current_password.data:
                flash("Enter a new password as well.", "danger")
                return redirect(url_for("profile"))

            # Generate OTP if email changes
            if email_changed:
                otp, otp_hash = generate_email_otp()

                try:
                    send_email_otp(new_email, otp)

                except Exception:
                    app.logger.exception(
                        "Failed to send email-change verification OTP."
                    )

                    flash(
                        "Unable to send verification email. Your profile was not updated.",
                        "danger"
                    )

                    return redirect(url_for("profile"))

            # Update username
            current_user.username = username

            # Update password
            if form.new_password.data:
                current_user.password = generate_password_hash(
                    form.new_password.data
                )

            # Update email verification details
            if email_changed:
                current_user.email = new_email
                current_user.email_verified = False
                current_user.email_otp_hash = otp_hash
                current_user.email_otp_expires_at = (
                    datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=10)
                )
                current_user.email_otp_attempts = 0
                current_user.email_otp_last_sent_at = datetime.now(timezone.utc).replace(tzinfo=None)

            db.session.commit()

            if email_changed:
                logout_user()

                flash(
                    "A verification OTP has been sent to your new email address.",
                    "success"
                )

                return redirect(
                    url_for("verify_email", email=new_email)
                )

            flash("Profile updated successfully!", "success")
            return redirect(url_for("profile"))

        except Exception:
            db.session.rollback()

            app.logger.exception("Profile update failed.")

            flash(
                "Unable to update your profile. Please try again.",
                "danger"
            )

            return redirect(url_for("profile"))

    if request.method == "GET":
        form.username.data = current_user.username
        form.email.data = current_user.email

    return render_template(
        "profile.html",
        form=form,
        user=current_user
    )
@app.route("/delete-account", methods=["POST"])
@login_required
def delete_account():

    password = request.form.get("delete_password", "")

    # Verify current password
    if not password or not check_password_hash(
        current_user.password,
        password
    ):
        flash(
            "Incorrect password. Your account has not been deleted.",
            "danger"
        )
        return redirect(url_for("profile"))

    try:
        # Keep a reference to the current user
        user_to_delete = current_user

        # Delete user and associated expenses
        db.session.delete(user_to_delete)
        db.session.commit()

        # Log out after successful deletion
        logout_user()

        flash(
            "Your account and associated expense data have been permanently deleted.",
            "success"
        )

        return redirect(url_for("home"))

    except Exception:
        db.session.rollback()

        app.logger.exception("Account deletion failed.")

        flash(
            "Unable to delete your account right now. Please try again.",
            "danger"
        )

        return redirect(url_for("profile"))


@app.route("/profile-picture/<filename>")
@login_required
def serve_profile_picture(filename):

    filename = os.path.basename(filename)

    try:
        blob = profile_bucket.blob(
            f"profile_pictures/{filename}"
        )

        image_data = blob.download_as_bytes()

        content_type = (
            "image/png" if filename.lower().endswith(".png")
            else "image/webp" if filename.lower().endswith(".webp")
            else "image/jpeg"
        )

        return send_file(
            BytesIO(image_data),
            mimetype=content_type,
            max_age=300
        )

    except Exception:
        app.logger.exception("Profile picture retrieval failed.")
        return "", 404

@app.route("/update-profile-picture", methods=["POST"])
@login_required
def update_profile_picture():

    image = request.files.get("profile_picture")

    if not image or not image.filename:
        flash("Choose a profile picture to upload.", "danger")
        return redirect(url_for("dashboard"))

    original_filename = secure_filename(image.filename)

    if "." not in original_filename:
        flash("Invalid image format.", "danger")
        return redirect(url_for("dashboard"))

    extension = original_filename.rsplit(".", 1)[-1].lower()

    if extension not in {"jpg", "jpeg", "png", "webp"}:
        flash("Invalid image format.", "danger")
        return redirect(url_for("dashboard"))

    old_picture = current_user.profile_picture
    filename = f"{uuid.uuid4().hex}.{extension}"

    try:
        upload_profile_picture(image, filename)

        current_user.profile_picture = filename
        db.session.commit()

        if old_picture and old_picture != "default.png":
            try:
                delete_profile_picture(old_picture)
            except Exception:
                app.logger.exception("Old profile picture deletion failed.")

        flash("Profile picture updated successfully!", "success")

    except Exception:
        db.session.rollback()

        try:
            delete_profile_picture(filename)
        except Exception:
            app.logger.exception("New profile picture cleanup failed.")

        app.logger.exception("Profile picture update failed.")

        flash(
            "Unable to update your profile picture. Please try again.",
            "danger"
        )

    return redirect(url_for("dashboard"))
@app.route("/remove-profile-picture", methods=["POST"])
@login_required
def remove_profile_picture():

    old_picture = current_user.profile_picture

    try:
        current_user.profile_picture = "default.png"
        db.session.commit()

        if old_picture and old_picture != "default.png":
            try:
                delete_profile_picture(old_picture)
            except Exception:
                app.logger.exception("Old profile picture deletion failed.")

        flash("Profile picture removed successfully!", "success")

    except Exception:
        db.session.rollback()

        app.logger.exception("Profile picture removal failed.")

        flash(
            "Unable to remove your profile picture. Please try again.",
            "danger"
        )

    return redirect(url_for("dashboard"))
if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "False").lower() == "true"
    app.run(debug=debug_mode)
