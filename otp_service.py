import secrets

from flask import current_app
from flask_mail import Message
from werkzeug.security import generate_password_hash
from extensions import mail


def generate_email_otp():
    """Generate a secure six-digit OTP."""
    otp = f"{secrets.randbelow(1000000):06d}"

    # Store only the hashed OTP in the database.
    otp_hash = generate_password_hash(otp)

    return otp, otp_hash


def send_email_otp(recipient_email, otp):
    """Send the OTP to the user's email address."""

    message = Message(
        subject="Verify Your Expense Tracker Account",
        recipients=[recipient_email],
        body=f"""
Hello,

Thank you for registering with Expense Tracker.

Your email verification OTP is:

{otp}

This OTP is valid for 10 minutes.

Please do not share this OTP with anyone.

If you did not request this verification, please ignore this email.

Regards,
Expense Tracker Team
"""
    )

    mail.send(message)
