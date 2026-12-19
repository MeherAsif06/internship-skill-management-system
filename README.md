# Internship & Skill Management System

A shared web-based platform that helps university students manage their skills, search real internship opportunities, run skill gap analysis, and track internship applications.

## Live Application (Deployed)

All team members can use the deployed application directly in their web browser — **you do NOT need to install Python, Node.js, MySQL, VS Code, or Git** just to use the live website.

| Service | URL | Hosting |
| --- | --- | --- |
| **Website (Frontend)** | https://internship-skill-management-system.vercel.app/ | Vercel |
| **Backend API** | https://internship-skill-management-system-production.up.railway.app/ | Railway |
| **API Health Check** | https://internship-skill-management-system-production.up.railway.app/api/health | Railway |
| **API Docs (Swagger)** | https://internship-skill-management-system-production.up.railway.app/docs | Railway |

> For full step-by-step usage, testing, troubleshooting, and optional local development instructions, see [src/SETUP_AND_RUN.md](src/SETUP_AND_RUN.md).

## Team Members

- Sabila
- Meher Asif
- Kashaf Bukhari

## Architecture & Technology Stack

```text
Team Members' Browsers
        │
        ▼
React + Vite Frontend (Vercel)
        │
        ▼
Python + FastAPI Backend (Railway)
        │
        ▼
Central MySQL Database (Railway)
```

- **Frontend:** React, JavaScript, Vite, Tailwind CSS, Axios (deployed on **Vercel**)
- **Backend:** Python, FastAPI, SQLAlchemy, PyMySQL, Pydantic (deployed on **Railway**)
- **Database:** Central **Railway MySQL** (for the deployed app)
- **Authentication:** JWT and bcrypt
- **Web Scraping:** Requests and BeautifulSoup
- **Testing:** Pytest

## Accounts & Shared Database

### How the Shared Database Works

- The deployed website connects to **one central Railway MySQL database**.
- Every student registration, skill, saved/discovered internship, and application made on **any** team member's computer is stored in that same central database.
- Local MySQL databases on your personal computer are **completely separate** from Railway MySQL and are only for local development/testing.

### Student Accounts

- Open the live website and choose **Create Account**.
- Register with your full name, a valid **`@gmail.com`** email address, and a password (at least 8 characters with at least one letter and one number).
- **Gmail-only rule:** Student registration only accepts properly formatted addresses ending in `@gmail.com`. Other domains (Yahoo, Outlook, university emails, and typos like `@gmail.co` or `@gamil.com`) are rejected.
- Each student has their own isolated profile, skills, internships, skill gap analysis, and applications — students cannot view or modify another student's private data.

### Shared Admin Account

- **Admin Email:** `admin@example.com`
- **Admin Password:** Provided privately to the team (**never** written in GitHub or documentation).
- Log in through the normal **Sign In** page on the website. Admin accounts are taken straight to the **Admin Dashboard** (`Overview`, `Users`, `Internships`, `Applications`).
- All three team members share this single admin account so everyone sees the exact same students, internships, applications, and statistics.
- **Please do not change the shared admin password without informing the rest of the team.**
- Click the **Refresh** button on **Overview** or **Users** (or reload the page / switch back to the tab) to load newly registered students and updated statistics.
- Registering a new student in the same browser while an admin is logged in will **not** replace the admin session; a confirmation banner appears with a **Return to Admin Dashboard** button.

## Main Features

- Student registration (strict `@gmail.com`) and login
- Student dashboard and personal data isolation
- Student skill management (CRUD)
- On-demand internship search through web scraping
- Skill Gap Analysis comparing student skills against internship descriptions
- Internship application tracking
- Admin Dashboard (platform overview statistics, user management, internship visibility management, application monitoring)

## Local Development (Optional)

You only need local setup if you are editing code or running automated tests. See [src/SETUP_AND_RUN.md](src/SETUP_AND_RUN.md) for full Windows commands and setup steps.

## Security Reminders

- Never commit `.env` files, passwords, database URLs, JWT secrets, or database backups to GitHub.
- Do not connect your local MySQL server to the production Railway database.
- Do not share the admin password publicly or inside repository files.

## Project Structure

```text
internship-skill-management-system/
├── docs/
│   └── requirements-document.pdf
├── src/
│   ├── backend/
│   │   ├── app/
│   │   ├── database/
│   │   ├── tests/
│   │   ├── Procfile
│   │   ├── .env.example
│   │   └── requirements.txt
│   ├── frontend/
│   │   ├── src/
│   │   ├── vercel.json
│   │   ├── .env.example
│   │   ├── package.json
│   │   └── package-lock.json
│   └── SETUP_AND_RUN.md
├── tasks/
│   ├── backlog.md
│   └── TEAM_TASKS.md
├── .gitignore
└── README.md
```
