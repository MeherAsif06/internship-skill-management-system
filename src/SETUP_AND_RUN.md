# Internship & Skill Management System — Windows Setup Guide

This guide explains how to install and run the project on Windows.

## 1. Prerequisites

Install the following software:

- Python 3.12 or compatible version
- Node.js and npm
- MySQL Server
- MySQL Workbench (recommended)
- Git

## 2. Project Technology

- Frontend: React, JavaScript, Vite, Tailwind CSS
- Backend: Python, FastAPI, SQLAlchemy, Pydantic
- Database: MySQL
- Web Scraping: Requests and BeautifulSoup
- Authentication: JWT and bcrypt

## 3. Clone the Repository

Open CMD and run:

```cmd
git clone https://github.com/MeherAsif06/internship-skill-management-system.git
cd internship-skill-management-system
```

## 4. Database Setup

1. Start the MySQL Server.
2. Open MySQL Workbench and connect as a MySQL administrator.
3. Open the file `src/backend/database/setup_mysql.sql`.
4. Replace `your_secure_password_here` with a password of your choice.
5. Execute the SQL script.

The script creates the project database and its development user.

## 5. Backend Setup

Open a CMD window in the project root.

Navigate to the backend:

```cmd
cd /d "internship-skill-management-system\src\backend"
```

Create a virtual environment:

```cmd
python -m venv .venv
```

Install the Python dependencies:

```cmd
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create your local environment file:

```cmd
copy .env.example .env
```

Open `.env`:

```cmd
notepad .env
```

Update the database settings with the same MySQL username and password used in the SQL setup.

Also replace the example JWT secret with a strong, unique secret.

Save the file.

Start the backend:

```cmd
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend creates the database tables automatically when it connects successfully to MySQL.

Useful backend URLs:

- API: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/health

### Run Backend Tests

Open another CMD window:

```cmd
cd /d "internship-skill-management-system\src\backend"
.venv\Scripts\python.exe -m pytest -v
```

## 6. Frontend Setup

Keep the backend running.

Open a second CMD window and navigate to the frontend:

```cmd
cd /d "internship-skill-management-system\src\frontend"
```

Create the frontend environment file:

```cmd
copy .env.example .env
```

Install frontend dependencies:

```cmd
npm.cmd install
```

Start the frontend:

```cmd
npm.cmd run dev
```

Open the frontend in your browser:

http://localhost:5173

## 7. Create an Admin Account

The admin dashboard is only available to accounts with the admin role. Registering on the website always creates a normal student account, so an admin is created from the command line.

With the MySQL server running, open a CMD window in the backend folder:

```cmd
cd /d "internship-skill-management-system\src\backend"
.venv\Scripts\python.exe -m app.create_admin --email admin@example.com --name "Your Name"
```

You will be asked to type a password (at least 8 characters). The password is hidden while typing and is not saved in any file.

If the email already belongs to a registered student, that account is promoted to admin instead. Add `--reset-password` to also set a new password in that case.

Sign in on the normal login page. Admin accounts open the Admin Dashboard automatically, with these pages:

- **Overview** - student, internship, application and skill statistics
- **Users** - search students, deactivate or reactivate accounts, delete accounts
- **Internships** - search stored internships, hide or show listings, delete listings
- **Applications** - read-only list of all student applications

Admin accounts cannot be deactivated or deleted from the dashboard.

## 8. Important Notes

- Keep both backend and frontend terminal windows open while using the application.
- The MySQL Server must be running.
- Each team member must create their own local `.env` files.
- Never upload `.env` files, passwords, JWT secrets, virtual environments, or `node_modules` to GitHub.
- Python dependencies are listed in `src/backend/requirements.txt`.
- Frontend dependencies are managed through `src/frontend/package.json` and `src/frontend/package-lock.json`.
- If a port is already in use, stop the other process or configure an available port.

## 9. Stopping the Application

Press `Ctrl + C` in each terminal window to stop the backend and frontend servers.