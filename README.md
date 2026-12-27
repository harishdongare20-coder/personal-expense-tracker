# Personal Expense Tracker

A web-based **Personal Expense Tracker** built with Python Flask that helps users manage daily expenses, monitor spending patterns, and understand their financial activities through an interactive dashboard and analytics.

## Project Overview

The Personal Expense Tracker allows users to securely create an account, log in, record their expenses, manage their profiles, and view expense statistics.

The application provides a user-friendly interface with expense management features, graphical analytics, and profile management functionality.

## Key Features

### 1. User Authentication
- User registration and account creation.
- Secure login and logout.
- Password handling and authentication.
- OTP-related functionality.

### 2. Expense Management
- Add and record personal expenses.
- View recorded expenses.
- Filter expenses based on available criteria.
- Reset applied filters.
- Manage expense records.

### 3. Dashboard
- Overview of recorded expenses.
- Expense summaries and visual representations.
- Interactive charts for understanding spending patterns.

### 4. Analytics Overview
- Graphical representation of expenses.
- Expense distribution through charts.
- Monthly expense comparison.
- Visual insights into spending behaviour.

### 5. Profile Management
- View personal profile information.
- Update username and email address.
- Change account password.
- Upload, update, and remove profile pictures.

### 6. User Interface
- Responsive web interface.
- Clean, light-themed design.
- Interactive elements and graphical reports.
- Automatically dismissing notification messages.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Flask | Backend web framework |
| Flask-SQLAlchemy | Database ORM |
| SQLite | Database |
| Flask-Migrate | Database migrations |
| Flask-Login | User authentication management |
| Flask-WTF | Forms and CSRF protection |
| HTML5 | Web page structure |
| CSS3 | Styling |
| JavaScript | Frontend interactions |
| Bootstrap 5.3.3 | UI components and responsive styling |
| Chart.js / JavaScript charts | Visual analytics, if used in the implementation |
| Git & GitHub | Version control and source code hosting |
| Render | Application hosting |

## Project Folder Structure

```text
personal-expense-tracker/
│
├── app.py
├── extensions.py
├── forms.py
├── models.py
├── otp_service.py
├── requirements.txt
├── README.md
│
├── migrations/
│   └── versions/
│
├── static/
│   ├── css/
│   ├── images/
│   ├── js/
│   └── uploads/
│
├── templates/
│
└── tests/
```

## Screenshots

The following screenshots demonstrate the application's interface and functionality.

### 1. Landing Page
![Landing Page](docs/screenshots/landing-page.png)

### 2. Login Page
![Login Page](docs/screenshots/login.png)

### 3. Create Account
![Create Account](docs/screenshots/create-account.png)

### 4. Dashboard
![Dashboard](docs/screenshots/dashboard.png)

### 5. Add Expense
![Add Expense](docs/screenshots/add-expense.png)

### 6. Analytics Overview
![Analytics Overview](docs/screenshots/analytics.png)

### 7. Monthly Expense Comparison
![Monthly Comparison](docs/screenshots/monthly-comparison.png)

### 8. My Profile
![My Profile](docs/screenshots/profile.png)

## Installation and Setup

Follow these steps to run the project locally.

### Prerequisites

- Python installed.
- Git installed.
- Code editor such as Visual Studio Code.

### Step 1: Clone the Repository

```bash
git clone https://github.com/harishdongare20-coder/personal-expense-tracker.git
```

### Step 2: Navigate to the Project Directory

```bash
cd personal-expense-tracker
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 4: Activate the Virtual Environment

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Run the Application

```bash
python app.py
```

Open the local application in your browser using the address displayed by Flask.

## Database

The project uses **SQLite** as its database and Flask-SQLAlchemy for database operations.

The local database file is:

```text
expense_tracker.db
```

Flask-Migrate and Alembic are used to manage database schema migrations.

## Deployment

The application is hosted on Render.

**Live Application:**  
https://personal-expense-tracker-dwyr.onrender.com

**GitHub Repository:**  
https://github.com/harishdongare20-coder/personal-expense-tracker

## Project Demonstration Video

A demonstration video will be added here after recording.

**Video Link:** [Add project demonstration video link here]

The demonstration will cover:
- Project introduction.
- Technologies used.
- User registration and login.
- Dashboard overview.
- Adding and managing expenses.
- Analytics and monthly comparisons.
- Profile management.
- Overall application workflow.

## Conclusion

The Personal Expense Tracker project demonstrates the development of a full-stack web application using Python Flask and SQLite.

It provides an organized way to record expenses, monitor spending activities, and understand financial patterns through interactive dashboards and analytics.

This project helped strengthen practical knowledge of Python web development, database integration, user authentication, form handling, frontend development, and application deployment.

---

**Developed as an Internship Project**

**Project:** Personal Expense Tracker  
**Backend:** Python Flask  
**Database:** SQLite  
**Repository:** [GitHub](https://github.com/harishdongare20-coder/personal-expense-tracker)  
**Live Application:** [Open Expense Tracker](https://personal-expense-tracker-dwyr.onrender.com)