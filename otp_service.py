import os
import json
import secrets
import urllib.request
import urllib.error

from werkzeug.security import generate_password_hash


def generate_email_otp():
    """Generate a secure six-digit OTP."""
    otp = f"{secrets.randbelow(1000000):06d}"

    # Store only the hashed OTP in the database.
    otp_hash = generate_password_hash(otp)

    return otp, otp_hash


def send_email_otp(recipient_email, otp, purpose="verification"):
    """Send an account verification or password reset OTP through Brevo."""

    api_key = os.getenv("BREVO_API_KEY")

    if not api_key:
        raise RuntimeError("BREVO_API_KEY is not configured.")

    sender_email = os.getenv(
        "BREVO_SENDER_EMAIL",
        "exptracker.support@gmail.com"
    )

    is_password_reset = purpose == "password_reset"
    subject = (
        "Reset Your Expense Tracker Password"
        if is_password_reset
        else "Verify Your Expense Tracker Account"
    )
    message_purpose = (
        "password reset"
        if is_password_reset
        else "email verification"
    )

    payload = {
        "sender": {
            "name": "Expense Tracker",
            "email": sender_email
        },
        "to": [
            {
                "email": recipient_email
            }
        ],
        "subject": subject,
        "textContent": f"""
Hello,

{"We received a request to reset your Expense Tracker password." if is_password_reset else "Thank you for registering with Expense Tracker."}

Your {message_purpose} OTP is:

{otp}

This OTP is valid for 10 minutes.

Please do not share this OTP with anyone.

If you did not request this {message_purpose}, please ignore this email.

Regards,
Expense Tracker Team
"""
    }

    request = urllib.request.Request(
        url="https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        error_details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Brevo email API error ({error.code}): {error_details}"
        ) from error

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Could not connect to Brevo: {error.reason}"
        ) from error
