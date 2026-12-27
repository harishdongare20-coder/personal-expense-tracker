from datetime import datetime

from flask_wtf.file import FileAllowed
from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    PasswordField,
    SubmitField,
    FloatField,
    SelectField,
    DateField,
    TextAreaField,
    FileField
)
from wtforms.fields import SelectChoice
from wtforms.validators import (
    DataRequired,
    Email,
    Length,
    EqualTo,
    NumberRange,
    Optional,
    InputRequired,
    ValidationError,
    Regexp
)

class RegistrationForm(FlaskForm):

    username = StringField(
        "Username",
        validators=[
            DataRequired(),
            Length(min=3, max=100)
        ]
    )

    email = StringField(
        "Email",
        validators=[
            DataRequired(),
            Email()
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=8)
        ]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match.")
        ]
    )

    submit = SubmitField("Create Account")

class LoginForm(FlaskForm):

    email = StringField(
        "Email",
        validators=[
            DataRequired(),
            Email()
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired()
        ]
    )

    submit = SubmitField("Login")


class ForgotPasswordForm(FlaskForm):
    email = StringField(
        "Email Address",
        filters=[lambda value: value.strip().lower() if value else value],
        validators=[DataRequired(), Email()]
    )

    submit = SubmitField("Send OTP")


class VerifyResetOTPForm(FlaskForm):
    otp = StringField(
        "6-digit OTP",
        filters=[lambda value: value.strip() if value else value],
        validators=[
            DataRequired(),
            Regexp(r"^[0-9]{6}$", message="Enter the six-digit OTP.")
        ]
    )

    submit = SubmitField("Verify OTP")


class ResetPasswordForm(FlaskForm):
    password = PasswordField(
        "New Password",
        validators=[DataRequired(), Length(min=8)]
    )

    confirm_password = PasswordField(
        "Confirm New Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match.")
        ]
    )

    submit = SubmitField("Reset Password")


class ExpenseForm(FlaskForm):

    title = StringField(
        "Expense Title",
        filters=[lambda value: value.strip() if value else value],
        validators=[
            DataRequired(),
            Length(max=100)
        ]
    )

    amount = FloatField(
        "Amount",
        validators=[
            InputRequired(),
            NumberRange(
                min=0.01,
                max=100000000,
                message="Enter an amount between \u20b90.01 and \u20b910,00,00,000."
            )
        ]
    )

    category = SelectField(
        "Category",
        choices=[
            SelectChoice("Food", "Food"),
            SelectChoice("Travel", "Travel"),
            SelectChoice("Shopping", "Shopping"),
            SelectChoice("Bills", "Bills"),
            SelectChoice("Entertainment", "Entertainment"),
            SelectChoice("Health", "Health"),
            SelectChoice("Education", "Education"),
            SelectChoice("Other", "Other")
        ],
        validators=[DataRequired()]
    )

    date = DateField(
        "Expense Date",
        format="%d/%m/%Y",
        validators=[DataRequired()]
    )
    description = TextAreaField(
        "Description",
        filters=[lambda value: value.strip() if value else value],
        validators=[
            Optional(),
            Length(max=1000)
        ]
    )

    submit = SubmitField("Save Expense")

    def validate_date(self, field):
        if field.data and field.data > datetime.today().date():
            raise ValidationError(
                "Expense date cannot be in the future."
            )

class ProfileForm(FlaskForm):

    # Personal Information
    username = StringField(
        "Username",
        validators=[
            DataRequired(),
            Length(min=3, max=100)
        ]
    )

    email = StringField(
        "Email Address",
        validators=[
            DataRequired(),
            Email()
        ]
    )

    # Password Change
    current_password = PasswordField(
        "Current Password",
        validators=[Optional()]
    )

    new_password = PasswordField(
        "New Password",
        validators=[
            Optional(),
            Length(
                min=8,
                message="Password must contain at least 8 characters."
            )
        ]
    )

    confirm_password = PasswordField(
        "Confirm New Password",
        validators=[
            Optional(),
            EqualTo(
                "new_password",
                message="Passwords do not match."
            )
        ]
    )

    submit = SubmitField("Save Changes")
