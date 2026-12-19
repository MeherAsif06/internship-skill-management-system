# Internship & Skill Management System — Team Access, Testing & Setup Guide

This guide covers **two different ways** to use the project:

- **Option A — Use the Live Deployed Website (Recommended for testing & demos):** Nothing to install. Open the link in your browser.
- **Option B — Run Locally on Windows (Only for developers editing code):** Requires Python, Node.js, MySQL Server, and Git.

---

## Option A: Using the Live Deployed Website

All three team members (Sabila, Meher, and Kashaf) can use the live application directly from their own computers. **You do NOT need Python, Node.js, MySQL, VS Code, or Git to use the live website.**

### Live Links

- **Website (Frontend on Vercel):** https://internship-skill-management-system.vercel.app/
- **Backend API (FastAPI on Railway):** https://internship-skill-management-system-production.up.railway.app/
- **Health Check:** https://internship-skill-management-system-production.up.railway.app/api/health
- **Interactive API Docs:** https://internship-skill-management-system-production.up.railway.app/docs

When you open the Health Check link, `"database_connected": true` confirms the Railway backend is connected to the central MySQL database.

### How the Shared Central Database Works

```text
Sabila's Computer ──┐
Meher's Computer  ──┼──► Vercel Website ──► Railway FastAPI ──► Central Railway MySQL
Kashaf's Computer ──┘
```

- All registrations, profiles, skills, discovered internships, and applications on the live website are stored in **one central Railway MySQL database**.
- Any student who registers on one computer is immediately stored centrally and visible in the Admin Dashboard on all three computers.
- **Important:** Local MySQL databases on your laptop are **separate** and are **not** the shared production database.

### 1. Registering a Student Account

1. Open https://internship-skill-management-system.vercel.app/
2. Click the **Create Account** tab.
3. Fill in:
   - **Full Name** (at least 2 characters)
   - **Email Address** — **must be a valid `@gmail.com` address**
   - **Password** — at least 8 characters, containing at least one letter and one number
   - **University** and **Major** (optional)
4. Click **Create Student Account**.

**Important rules:**
- Student registration strictly accepts valid **`@gmail.com`** email addresses only. Non-Gmail addresses (such as `@yahoo.com`, `@outlook.com`, `@nu.edu.pk`) and typos (such as `@gmail.co`, `@gamil.com`, `@gail.com`, `@gmial.com`) are rejected by both the website and the backend.
- Every student account gets its own private dashboard, skills, internships, skill gap analysis, and applications. One student can never view or change another student's private data.
- Self-registration always creates a `student` account (never an `admin`).

### 2. Using the Shared Admin Account

All three team members share **one** admin account so everyone sees the exact same platform-wide data:

- **Admin Email:** `admin@example.com`
- **Admin Password:** Provided privately to the team (**never** put the actual password in GitHub, README files, or commits)

**How to log in as admin:**
1. Open https://internship-skill-management-system.vercel.app/
2. Stay on the **Sign In** tab.
3. Enter `admin@example.com` and the shared admin password.
4. Click **Sign In** — you will open the **Admin Dashboard** automatically.

**Admin Dashboard pages:**
- **Overview:** Platform statistics (students, new registrations this week, internships, applications, skills, recent students, and recent applications).
- **Users:** Search students, filter by role or status, activate/deactivate student accounts, or delete student accounts (admin accounts are protected).
- **Internships:** Search collected internships, filter by source/visibility, hide or show listings, or delete listings.
- **Applications:** Read-only monitoring table of applications across all students.

**Refreshing dashboard data:**
- Click the **Refresh** button at the top right of **Overview** or **Users**, switch back to the tab, or press `F5` to reload the browser.
- The backend disables HTTP caching for `/api/admin/*` routes, so you always see the latest data from Railway MySQL.

**Important team rules for the shared admin account:**
- All three team members use the same admin credentials.
- **Do not change the shared admin password without telling the other team members.**
- If a student registers in the same browser while an admin is logged in, the app preserves the existing admin session and displays a confirmation message with a **Return to Admin Dashboard** button. For side-by-side student and admin testing, using an **Incognito/Private window** or a second browser is still the clearest option.

---

## Team Testing Checklist (Live Website)

Use this checklist to verify the deployed application end to end:

1. **Register a new Gmail student account:**
   - Open an Incognito/Private window and go to https://internship-skill-management-system.vercel.app/
   - Confirm a non-Gmail or typo email (e.g., `test@gmail.co` or `test@yahoo.com`) is **rejected** with `"Only valid @gmail.com email addresses are allowed."`
   - Register with a valid `@gmail.com` address and a password with 8+ characters including a letter and a number.
2. **Log in as a student:**
   - Sign out, then sign back in with that new Gmail student account.
   - Verify the **Student Dashboard** loads.
3. **Verify student-specific profile and skills:**
   - Add a skill in **Skill Management**.
   - Search for an internship in **Find Internships** and open **Skill Gap Analysis**.
   - Confirm your student dashboard shows only **your own** skills and applications.
4. **Log in as admin:**
   - In a normal window (or after signing out), sign in with `admin@example.com` and the shared admin password.
   - Verify the **Admin Dashboard** opens.
5. **Verify the new student appears in Users:**
   - Open **Users** in the Admin Dashboard.
   - Confirm the newly registered Gmail student appears in the list with their skill/application counts.
6. **Refresh the admin dashboard and verify statistics:**
   - Open **Overview** and click **Refresh** (or press `F5`).
   - Confirm the **Students** count and **Newest Students** list reflect the new registration.
7. **Verify student accounts cannot access admin pages:**
   - While logged in as a student, try visiting `/admin` or `/admin/users`.
   - Confirm you are redirected back to the Student Dashboard and cannot view admin data.
8. **Verify all three computers see the same central data:**
   - Register or update a record on one computer.
   - Have the other two team members open/refresh the Admin Dashboard on their computers and confirm they see the exact same students, internships, applications, and statistics.

---

## Option B: Local Development Setup (Windows)

Follow this section **only** if you want to run the code locally on your computer for development or automated testing.

> **Do NOT connect your local MySQL setup to the production Railway database.** Local development uses its own separate MySQL database on `localhost`.

### 1. Prerequisites

- Python 3.12 or compatible version
- Node.js and npm
- MySQL Server
- MySQL Workbench (recommended)
- Git

### 2. Clone the Repository

Open CMD and run:

```cmd
git clone https://github.com/MeherAsif06/internship-skill-management-system.git
cd internship-skill-management-system
```

*(If you are working on a team fork such as `sabilaakhan/internship-skill-management-system`, clone that URL instead.)*

### 3. Local MySQL Database Setup

1. Start your local MySQL Server.
2. Open MySQL Workbench and connect as a MySQL administrator (for example, `root`).
3. Open `src/backend/database/setup_mysql.sql`.
4. Replace `your_secure_password_here` with a local password of your choice.
5. Execute the SQL script.

This creates your **local** `internship_skill_db` database and local development user (`internship_dev`).

### 4. Backend Setup

Open a CMD window inside the repository root and run:

```cmd
cd /d "src\backend"
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
notepad .env
```

In `src/backend/.env`:
- Set `DB_PASSWORD` to match the local MySQL password you chose in step 3.
- Keep `DB_HOST=localhost`, `DB_PORT=3306`, `DB_USER=internship_dev`, `DB_NAME=internship_skill_db`, and leave `DATABASE_URL=` empty for local MySQL.
- Replace `JWT_SECRET_KEY` with a strong random secret. You can generate one with:

```cmd
.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Save the file, then start the local backend:

```cmd
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

FastAPI creates the database tables automatically when it connects to MySQL.

Useful local backend URLs:
- API: http://127.0.0.1:8000
- Swagger docs: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/health

### 5. Frontend Setup

Keep the backend running. Open a second CMD window inside the repository root and run:

```cmd
cd /d "src\frontend"
copy .env.example .env
npm.cmd install
npm.cmd run dev
```

Open the local frontend in your browser:

http://localhost:5173

*(To verify the production frontend bundle builds cleanly, run `npm.cmd run build` inside `src\frontend`.)*

### 6. Create a Local Admin Account

Your local MySQL database is separate from Railway, so if you want an admin account locally, run from `src\backend` with your local MySQL server running:

```cmd
.venv\Scripts\python.exe -m app.create_admin --email admin@example.com --name "Project Admin"
```

You will be prompted for a password (at least 8 characters). Input is hidden and never saved in any file. If the account already exists, add `--reset-password` to set a new password.

### 7. Run Automated Tests

Open a CMD window in `src\backend`:

```cmd
.venv\Scripts\python.exe -m pytest -v
```

*(The backend test suite uses an isolated temporary in-memory SQLite database — it does not touch your local MySQL or Railway MySQL database.)*

### 8. Stopping Local Servers

Press `Ctrl + C` in both the backend and frontend terminal windows.

---

## Live Website vs. Local Development

| | Live Deployed Website | Local Development |
| --- | --- | --- |
| **URL** | https://internship-skill-management-system.vercel.app/ | http://localhost:5173 |
| **Backend** | Railway FastAPI | Local Uvicorn (`127.0.0.1:8000`) |
| **Database** | Central **Railway MySQL** (shared by team) | Your own local MySQL (`localhost:3306`) |
| **Setup Needed** | None (just a browser) | Python, Node.js, MySQL, `.env` files |
| **When to Use** | Testing, demos, and shared team data | Writing code and running `pytest` / builds |

---

## Troubleshooting

### Login & Registration Issues
- **"Only valid @gmail.com email addresses are allowed."**
  Student registration only accepts properly formatted addresses ending in `@gmail.com`. Fix typos like `@gmail.co`, `@gamil.com`, or `@gail.com`, and avoid non-Gmail domains when creating a student account.
- **"Invalid email or password."**
  Double-check the spelling of your email and password (use the eye icon to verify). If you are trying to log in with `admin@example.com`, remember that your **local** admin password and the **deployed Railway** admin password are stored in two separate databases.
- **Admin session replaced or seems logged out**
  Use an Incognito/Private window or a separate browser when testing a student account and admin account at the same time in the same browser.
- **Password rejected during signup**
  Use at least 8 characters with at least one letter and one number (max 72 bytes).

### Live Deployment Issues
- **Admin Dashboard doesn't show a brand-new student yet**
  Click the **Refresh** button on **Overview** or **Users**, or press `F5`.
- **"Cannot reach the backend server" / network error**
  Check https://internship-skill-management-system-production.up.railway.app/api/health. Wait a few seconds and retry if Railway is waking up or redeploying.
- **Page shows 404 on refresh**
  Make sure you are using https://internship-skill-management-system.vercel.app/ (Vercel SPA rewrites are configured in `src/frontend/vercel.json`).

### Local Database & Server Issues
- **Health check shows `"database_connected": false`**
  Confirm your local MySQL Server service is running, verify you executed `src/backend/database/setup_mysql.sql`, and check that `DB_USER`, `DB_PASSWORD`, and `DB_NAME` in `src/backend/.env` match.
- **Port already in use (`8000` or `5173`)**
  Stop the other running terminal window (`Ctrl + C`) or close the process using that port.
- **Changes not appearing locally**
  Confirm both the local FastAPI terminal and Vite terminal are running, and that `src/frontend/.env` contains `VITE_API_BASE_URL=http://127.0.0.1:8000`.
- **Frontend shows old API responses after editing `.env`**
  Stop Vite (`Ctrl + C`) and restart `npm.cmd run dev` whenever you edit `src/frontend/.env`.

---

## Security Rules

- Never commit `.env` files, passwords, database URLs, JWT secrets, or `src/backend/database/backups/` to GitHub.
- Never paste the shared admin password or Railway credentials into code, README files, issues, or pull requests.
- Do not connect your local development MySQL configuration to the production Railway database.
