# Personal Expense Tracker

A web-based **Personal Expense Tracker** built using Python Flask that helps users manage daily expenses, monitor spending patterns, and understand their financial activities through an interactive dashboard and analytics.

## Project Overview

The Personal Expense Tracker allows users to securely create an account, log in, record expenses, manage their profiles, and view expense statistics.

The application provides a user-friendly interface with expense management features, graphical analytics, and profile management functionality.

The application is deployed on **Google Cloud Run**, uses **Google Cloud SQL (PostgreSQL)** for production database management, and stores profile pictures using **Google Cloud Storage**.

## Key Features

### 1. User Authentication
- User registration and account creation.
- Secure login and logout.
- Password handling and authentication.
- OTP-related functionality.
- Password reset functionality.

### 2. Expense Management
- Add and record personal expenses.
- View recorded expenses.
- Edit and delete expense records.
- Filter expenses based on available criteria.
- Reset applied filters.
- Sort and manage expense records.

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
- Cloud-based profile picture storage.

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
| PostgreSQL | Production database |
| SQLite | Local development database fallback |
| Flask-Migrate | Database schema migrations |
| Flask-Login | User authentication management |
| Flask-WTF | Forms and CSRF protection |
| HTML5 | Web page structure |
| CSS3 | Styling |
| JavaScript | Frontend interactions |
| Bootstrap 5.3.3 | UI components and responsive styling |
| Charting libraries | Visual analytics and expense reports |
| Psycopg | PostgreSQL database connectivity |
| Google Cloud SQL | Managed PostgreSQL database hosting |
| Google Cloud Storage | Profile picture storage |
| Google Secret Manager | Secure application configuration |
| Docker | Application containerization |
| Google Cloud Build | Container image building |
| Google Cloud Run | Application deployment and hosting |
| Git & GitHub | Version control and source code hosting |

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
├── Dockerfile
├── .dockerignore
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
├── docs/
│   ├── screenshots/
│   └── demo/
│
└── tests/
```

*Note: The structure above represents the main project components. Actual folders may vary.*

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

- Python 3.12 or compatible version.
- Git installed.
- Code editor such as Visual Studio Code.
- PostgreSQL access if using the PostgreSQL database.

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

### Step 6: Configure Environment Variables

Create a `.env` file in the project root directory and configure the required environment variables.

Example:

```env
SECRET_KEY=your-secret-key
DATABASE_URL=your-database-connection-string
BREVO_API_KEY=your-brevo-api-key
GCS_BUCKET_NAME=your-google-cloud-storage-bucket
```

Do not commit `.env` files, database passwords, API keys, or other sensitive credentials to GitHub.

For local PostgreSQL development, configure the database connection appropriately. The application also supports an SQLite fallback when no PostgreSQL `DATABASE_URL` is configured.

Google Cloud Storage functionality requires Google Cloud credentials and access to the configured storage bucket.

### Step 7: Run the Application

```bash
python app.py
```

Open the local application in your browser using the address displayed by Flask.

## Database Architecture

The application uses **PostgreSQL hosted on Google Cloud SQL** as its production database.

Flask-SQLAlchemy manages database operations and ORM interactions, while Psycopg provides PostgreSQL connectivity.

SQLite is retained as a fallback option for local development.

**Database configuration:**
- Production database: PostgreSQL
- Database hosting: Google Cloud SQL
- ORM: Flask-SQLAlchemy
- Migration management: Flask-Migrate and Alembic

## Cloud Deployment Architecture

The application is deployed using Google Cloud Platform services.

| Google Cloud Service | Purpose |
|---|---|
| Google Cloud Run | Hosts the Flask application |
| Google Cloud SQL | Stores application data using PostgreSQL |
| Google Cloud Storage | Stores user profile pictures |
| Google Secret Manager | Manages sensitive environment variables and credentials |
| Google Cloud Build | Builds the Docker container image |
| Artifact Registry | Stores the application container image |

### Deployment Workflow

1. Application source code is maintained in GitHub.
2. Google Cloud Build builds the Docker image.
3. The image is stored in Google Artifact Registry.
4. Google Cloud Run deploys and runs the application.
5. Cloud Run connects to PostgreSQL through Google Cloud SQL.
6. Profile pictures are stored in Google Cloud Storage.
7. Application secrets are retrieved from Google Secret Manager.

## Live Application

**Live Application:**
https://personal-expense-tracker-68921401699.asia-south1.run.app

**GitHub Repository:**
https://github.com/harishdongare20-coder/personal-expense-tracker

## Project Demonstration Video

The following video demonstrates the complete working of the Personal Expense Tracker application, including its features, technology stack, and user workflow.

**Watch Project Demonstration:**

[Click here to watch the Personal Expense Tracker Demo](docs/demo/expense-tracker-demo.mp4)

**Video:** `expense-tracker-demo.mp4`

## Conclusion

The Personal Expense Tracker demonstrates the development and deployment of a full-stack web application using Python Flask, PostgreSQL, and Google Cloud Platform.

It provides an organized way to record expenses, monitor spending activities, and understand financial patterns through interactive dashboards and analytics.

The project also demonstrates practical implementation of database migration, cloud storage integration, containerization, secure configuration management, and cloud application deployment.

This project helped strengthen practical knowledge of Python web development, database integration, user authentication, frontend development, and cloud deployment.

---

**Developed as an Internship Project**

**Project:** Personal Expense Tracker
**Backend:** Python Flask
**Database:** PostgreSQL (Google Cloud SQL)
**Cloud Hosting:** Google Cloud Run
**Cloud Storage:** Google Cloud Storage
**Repository:** [GitHub](https://github.com/harishdongare20-coder/personal-expense-tracker)
**Live Application:** [Open Expense Tracker](https://personal-expense-tracker-68921401699.asia-south1.run.app)
