# PrepPulse — Placement Preparation & Progress Tracking Platform

A full-stack campus placement preparation and coding-profile aggregation platform built with **React (Vite + TypeScript)**, **FastAPI (Python)**, and **SQLite**.

## Features Implemented
- **Student Authentication & Profile Management**: Register/login with JWT auth, or sign in with the pre-seeded demo account (`demo@placementprep.dev` / `Demo@123`). Manage academic details (college, branch, CGPA, graduation year), target roles/companies, and coding handles.
- **Coding Profiles Integration Hub**:
  - **LeetCode** (live GraphQL API sync for Easy/Medium/Hard solved counts, topic tags, contest rating, streak, and recent accepted submissions)
  - **Codeforces** (official REST API sync for rating, rank, difficulty breakdown, topic tags, and recent solved problems)
  - **GitHub** (REST API sync for public repositories, stars, top languages, and one-click import into Projects)
  - **HackerRank** (public profile/badges endpoint sync with instant manual override fallback)
  - One-click import of recent solved problems into the DSA tracker.
- **DSA Problem-Solving & Topic-Wise Progress**: Combined topic mastery (synced platform counts + custom logged problems), search & filters, and `Solved` / `Revisit` / `In Progress` tracking.
- **Projects & Technical Skills Manager**: Track projects with tech stacks, GitHub/live URLs, status cycling, and skill proficiency vs target levels.
- **Mock Interviews & Aptitude Performance**: Log mock rounds (DSA, System Design, Core CS, HR) with communication & problem-solving scores, plus aptitude drills (Quantitative, Logical, Verbal, Data Interpretation, Mixed Mock).
- **Personal Goal Setting**: Create goals with manual increments or auto-tracked live metrics (`dsa_total`, `mock_count`, `aptitude_avg`, `projects_completed`).
- **Analytics & Visual Dashboard**: Overall Placement Readiness Score, 5-pillar breakdown, topic mastery bar chart, mock interview score trajectory, and automated **Areas Requiring Improvement** recommendations.

## Running Locally

### 1. Start the FastAPI Backend (port 8000)
```powershell
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 2. Start the React Frontend (port 5173)
```powershell
cd frontend
npm.cmd run dev
```

Open `http://localhost:5173` in your browser. Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

## Running Backend Tests
```powershell
cd backend
.venv\Scripts\python.exe -m pytest -v
```
