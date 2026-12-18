"""FastAPI application for the Placement Preparation & Progress Tracking Platform."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import httpx
import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware

from .analytics import compute_analytics, compute_goal_streak_and_logs, compute_platform_benchmarks
from .db import get_db, init_db
from .platform_sync import SYNC_HANDLERS, fetch_leetcode_question_meta, normalize_topic, pick_primary_topic
from .schemas import (
    AptitudeLogCreate,
    DsaProblemCreate,
    DsaProblemUpdate,
    GoalCheckinRequest,
    GoalCreate,
    GoalUpdate,
    ImportGithubReposRequest,
    LoginRequest,
    MockInterviewCreate,
    PlatformManualUpdate,
    PlatformSyncRequest,
    ProfileUpdate,
    ProjectCreate,
    ProjectUpdate,
    RegisterRequest,
    SkillCreate,
    SkillUpdate,
)
from .security import create_access_token, decode_access_token, hash_password, verify_password

HANDLE_COLUMN_BY_PLATFORM = {
    "leetcode": "leetcode_username",
    "hackerrank": "hackerrank_username",
    "codeforces": "codeforces_username",
    "github": "github_username",
    "codechef": "codechef_username",
    "gfg": "gfg_username",
}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="PrepPulse — Placement Preparation & Progress Tracking API",
    version="1.0.0",
    lifespan=lifespan,
)

extra_origins = [
    o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        *extra_origins,
    ],
    allow_origin_regex=r"https://.*\.onrender\.com",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _serialize_student(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "college": row["college"],
        "branch": row["branch"],
        "graduation_year": row["graduation_year"],
        "cgpa": row["cgpa"],
        "target_roles": json.loads(row["target_roles"] or "[]"),
        "target_companies": json.loads(row["target_companies"] or "[]"),
        "leetcode_username": row["leetcode_username"],
        "hackerrank_username": row["hackerrank_username"],
        "codeforces_username": row["codeforces_username"],
        "github_username": row["github_username"],
        "codechef_username": row["codechef_username"],
        "gfg_username": row["gfg_username"],
        "bio": row["bio"],
        "created_at": row["created_at"],
    }


def _serialize_platform(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "platform": row["platform"],
        "username": row["username"],
        "status": row["status"],
        "status_message": row["status_message"],
        "total_solved": row["total_solved"],
        "easy_solved": row["easy_solved"],
        "medium_solved": row["medium_solved"],
        "hard_solved": row["hard_solved"],
        "rating": row["rating"],
        "rank_label": row["rank_label"],
        "badges_count": row["badges_count"],
        "raw_data": json.loads(row["raw_json"] or "{}"),
        "last_synced_at": row["last_synced_at"],
    }


def get_current_student_id(authorization: Optional[str] = Header(default=None)) -> int:
    """Validate Bearer JWT token and return the authenticated student ID."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authentication token.")
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_access_token(token)
        student_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token.")

    with get_db() as conn:
        row = conn.execute("SELECT id FROM students WHERE id = ?", (student_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Student account not found.")
    return student_id


@app.get("/api/health")
def health_check() -> Dict[str, str]:
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Authentication & Student Profile
# ---------------------------------------------------------------------------


@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register_student(body: RegisterRequest) -> Dict[str, Any]:
    email_norm = body.email.strip().lower()
    now_iso = datetime.now(timezone.utc).isoformat()
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM students WHERE email = ?", (email_norm,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail="An account with this email already exists.")
        cur = conn.execute(
            """
            INSERT INTO students (name, email, password_hash, college, branch, graduation_year, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                body.name.strip(),
                email_norm,
                hash_password(body.password),
                body.college.strip(),
                body.branch.strip(),
                body.graduation_year,
                now_iso,
            ),
        )
        student_id = cur.lastrowid
        row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()

    token = create_access_token(student_id, email_norm)
    return {"access_token": token, "student": _serialize_student(row)}


@app.post("/api/auth/login")
def login_student(body: LoginRequest) -> Dict[str, Any]:
    email_norm = body.email.strip().lower()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM students WHERE email = ?", (email_norm,)).fetchone()
        if not row or not verify_password(body.password, row["password_hash"]):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    token = create_access_token(row["id"], row["email"])
    return {"access_token": token, "student": _serialize_student(row)}


@app.get("/api/profile")
def get_profile(student_id: int = Depends(get_current_student_id)) -> Dict[str, Any]:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        return _serialize_student(row)


@app.put("/api/profile")
def update_profile(body: ProfileUpdate, student_id: int = Depends(get_current_student_id)) -> Dict[str, Any]:
    updates = body.model_dump(exclude_unset=True)
    if not updates:
        return get_profile(student_id)

    db_fields: Dict[str, Any] = {}
    for key, val in updates.items():
        if key in ("target_roles", "target_companies"):
            db_fields[key] = json.dumps(val or [])
        elif isinstance(val, str):
            db_fields[key] = val.strip()
        else:
            db_fields[key] = val

    assignments = ", ".join(f"{col} = ?" for col in db_fields.keys())
    params = list(db_fields.values()) + [student_id]
    with get_db() as conn:
        conn.execute(f"UPDATE students SET {assignments} WHERE id = ?", params)
        row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        return _serialize_student(row)


# ---------------------------------------------------------------------------
# External Platform Sync (LeetCode, HackerRank, Codeforces, GitHub)
# ---------------------------------------------------------------------------


@app.get("/api/platforms")
def list_platforms(student_id: int = Depends(get_current_student_id)) -> List[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM platform_profiles WHERE student_id = ? ORDER BY platform",
            (student_id,),
        ).fetchall()
        return [_serialize_platform(r) for r in rows]


def _upsert_platform_snapshot(conn: sqlite3.Connection, student_id: int, snapshot: Dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO platform_profiles (
            student_id, platform, username, status, status_message,
            total_solved, easy_solved, medium_solved, hard_solved,
            rating, rank_label, badges_count, raw_json, last_synced_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(student_id, platform) DO UPDATE SET
            username = excluded.username,
            status = excluded.status,
            status_message = excluded.status_message,
            total_solved = excluded.total_solved,
            easy_solved = excluded.easy_solved,
            medium_solved = excluded.medium_solved,
            hard_solved = excluded.hard_solved,
            rating = excluded.rating,
            rank_label = excluded.rank_label,
            badges_count = excluded.badges_count,
            raw_json = excluded.raw_json,
            last_synced_at = excluded.last_synced_at
        """,
        (
            student_id,
            snapshot["platform"],
            snapshot["username"],
            snapshot["status"],
            snapshot["status_message"],
            snapshot["total_solved"],
            snapshot["easy_solved"],
            snapshot["medium_solved"],
            snapshot["hard_solved"],
            snapshot["rating"],
            snapshot["rank_label"],
            snapshot["badges_count"],
            json.dumps(snapshot.get("raw_data") or {}),
            snapshot["last_synced_at"],
        ),
    )


@app.post("/api/platforms/sync")
async def sync_platforms(
    body: PlatformSyncRequest,
    student_id: int = Depends(get_current_student_id),
) -> Dict[str, Any]:
    with get_db() as conn:
        student = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        handles = {
            "leetcode": student["leetcode_username"],
            "hackerrank": student["hackerrank_username"],
            "codeforces": student["codeforces_username"],
            "github": student["github_username"],
            "codechef": student["codechef_username"],
            "gfg": student["gfg_username"],
        }

        if body.platform != "all" and body.username is not None:
            clean_handle = body.username.strip()
            handles[body.platform] = clean_handle
            col = HANDLE_COLUMN_BY_PLATFORM[body.platform]
            conn.execute(f"UPDATE students SET {col} = ? WHERE id = ?", (clean_handle, student_id))

    targets = (
        [p for p, u in handles.items() if u]
        if body.platform == "all"
        else [body.platform]
    )
    if not targets:
        raise HTTPException(
            status_code=400,
            detail="Add at least one platform username in your profile before syncing.",
        )

    results: List[Dict[str, Any]] = []
    errors: Dict[str, str] = {}

    async with httpx.AsyncClient() as client:
        for plat in targets:
            username = (handles.get(plat) or "").strip()
            if not username:
                errors[plat] = f"No {plat} username configured."
                continue
            handler = SYNC_HANDLERS[plat]
            try:
                snapshot = await handler(username, client)
                with get_db() as conn:
                    _upsert_platform_snapshot(conn, student_id, snapshot)
                    row = conn.execute(
                        "SELECT * FROM platform_profiles WHERE student_id = ? AND platform = ?",
                        (student_id, plat),
                    ).fetchone()
                    results.append(_serialize_platform(row))
            except Exception as exc:
                err_msg = str(exc) or f"Failed to sync {plat}."
                errors[plat] = err_msg
                with get_db() as conn:
                    existing = conn.execute(
                        "SELECT * FROM platform_profiles WHERE student_id = ? AND platform = ?",
                        (student_id, plat),
                    ).fetchone()
                    if existing:
                        conn.execute(
                            "UPDATE platform_profiles SET status = ?, status_message = ?, last_synced_at = ? WHERE id = ?",
                            ("error", err_msg, datetime.now(timezone.utc).isoformat(), existing["id"]),
                        )
                        updated = conn.execute(
                            "SELECT * FROM platform_profiles WHERE id = ?", (existing["id"],)
                        ).fetchone()
                        results.append(_serialize_platform(updated))

    return {"synced": results, "errors": errors}


@app.put("/api/platforms/{platform}/manual")
def update_platform_manual(
    platform: str,
    body: PlatformManualUpdate,
    student_id: int = Depends(get_current_student_id),
) -> Dict[str, Any]:
    if platform not in HANDLE_COLUMN_BY_PLATFORM:
        raise HTTPException(status_code=404, detail="Unsupported platform.")

    now_iso = datetime.now(timezone.utc).isoformat()
    with get_db() as conn:
        existing = conn.execute(
            "SELECT * FROM platform_profiles WHERE student_id = ? AND platform = ?",
            (student_id, platform),
        ).fetchone()
        raw_data = json.loads(existing["raw_json"] or "{}") if existing else {}
        if body.notes:
            raw_data["note"] = body.notes

        username = body.username.strip() or (existing["username"] if existing else "")
        if username:
            col = HANDLE_COLUMN_BY_PLATFORM[platform]
            conn.execute(f"UPDATE students SET {col} = ? WHERE id = ?", (username, student_id))

        snapshot = {
            "platform": platform,
            "username": username or "manual_entry",
            "status": "manual",
            "status_message": "Updated manually by student",
            "total_solved": body.total_solved,
            "easy_solved": body.easy_solved,
            "medium_solved": body.medium_solved,
            "hard_solved": body.hard_solved,
            "rating": body.rating,
            "rank_label": body.rank_label,
            "badges_count": body.badges_count,
            "raw_data": raw_data,
            "last_synced_at": now_iso,
        }
        _upsert_platform_snapshot(conn, student_id, snapshot)
        row = conn.execute(
            "SELECT * FROM platform_profiles WHERE student_id = ? AND platform = ?",
            (student_id, platform),
        ).fetchone()
        return _serialize_platform(row)


@app.post("/api/platforms/github/import")
def import_github_repos(
    body: ImportGithubReposRequest,
    student_id: int = Depends(get_current_student_id),
) -> Dict[str, Any]:
    with get_db() as conn:
        gh = conn.execute(
            "SELECT raw_json FROM platform_profiles WHERE student_id = ? AND platform = 'github'",
            (student_id,),
        ).fetchone()
        if not gh:
            raise HTTPException(status_code=404, detail="Sync your GitHub profile first.")
        raw = json.loads(gh["raw_json"] or "{}")
        repos = raw.get("repos") or []
        wanted = set(body.repo_names) if body.repo_names else {r.get("name") for r in repos}

        existing_titles = {
            r["title"].lower()
            for r in conn.execute("SELECT title FROM projects WHERE student_id = ?", (student_id,)).fetchall()
        }
        imported = 0
        for repo in repos:
            name = repo.get("name")
            if not name or name not in wanted or name.lower() in existing_titles:
                continue
            lang = repo.get("language")
            stack = [lang] if lang and lang != "Other" else []
            conn.execute(
                """
                INSERT INTO projects (
                    student_id, title, description, tech_stack, github_url, live_url,
                    status, highlights, source, stars, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    student_id,
                    name,
                    repo.get("description") or "Imported from GitHub profile.",
                    json.dumps(stack),
                    repo.get("url") or "",
                    repo.get("homepage") or "",
                    "Completed",
                    f"Synced from GitHub ({repo.get('stars', 0)} stars).",
                    "github",
                    int(repo.get("stars") or 0),
                    date.today().isoformat(),
                ),
            )
            imported += 1
        return {"imported_count": imported}


@app.post("/api/platforms/sync-interview-aptitude")
def sync_interview_aptitude_from_platforms(
    student_id: int = Depends(get_current_student_id),
) -> Dict[str, Any]:
    """Derive and upsert mock interview & aptitude entries from LeetCode, CodeChef, and GFG."""
    today_iso = date.today().isoformat()
    with get_db() as conn:
        platforms = conn.execute(
            "SELECT * FROM platform_profiles WHERE student_id = ?", (student_id,)
        ).fetchall()
        benchmarks = compute_platform_benchmarks(platforms)
        iv_list = benchmarks["interview_benchmarks"]
        apt_list = benchmarks["aptitude_benchmarks"]
        if not iv_list and not apt_list:
            raise HTTPException(
                status_code=400,
                detail="Sync at least one of LeetCode, CodeChef, or GeeksforGeeks first.",
            )

        synced_mocks = 0
        for item in iv_list:
            title = f"[Platform Sync] {item['label']}"
            existing = conn.execute(
                "SELECT id FROM mock_interviews WHERE student_id = ? AND title = ?",
                (student_id, title),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE mock_interviews
                    SET score = ?, problem_solving_score = ?, strengths = ?, interview_date = ?
                    WHERE id = ?
                    """,
                    (item["score"], item["problem_solving_score"], item["basis"], today_iso, existing["id"]),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO mock_interviews (
                        student_id, title, round_type, company_target, interviewer,
                        score, max_score, communication_score, problem_solving_score,
                        strengths, areas_to_improve, interview_date
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        student_id,
                        title,
                        item["round_type"],
                        item["platform"].upper(),
                        f"{item['platform'].upper()} Auto-Benchmark",
                        item["score"],
                        100,
                        max(60, item["score"] - 4),
                        item["problem_solving_score"],
                        item["basis"],
                        "Keep practicing timed medium/hard rounds to push score higher.",
                        today_iso,
                    ),
                )
            synced_mocks += 1

        synced_apt = 0
        for item in apt_list:
            title = f"[Platform Sync] {item['label']}"
            score_val = float(item["score"])
            correct_est = round((score_val / 100.0) * 25)
            existing = conn.execute(
                "SELECT id FROM aptitude_logs WHERE student_id = ? AND title = ?",
                (student_id, title),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE aptitude_logs
                    SET score = ?, correct_answers = ?, test_date = ?
                    WHERE id = ?
                    """,
                    (score_val, correct_est, today_iso, existing["id"]),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO aptitude_logs (
                        student_id, title, category, score, total_questions,
                        correct_answers, time_taken_min, test_date
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        student_id,
                        title,
                        item["category"],
                        score_val,
                        25,
                        correct_est,
                        30,
                        today_iso,
                    ),
                )
            synced_apt += 1

        return {
            "synced_mocks": synced_mocks,
            "synced_aptitude": synced_apt,
            "benchmarks": benchmarks,
        }


@app.post("/api/platforms/{platform}/import-recent")
async def import_recent_problems(
    platform: str,
    student_id: int = Depends(get_current_student_id),
) -> Dict[str, Any]:
    if platform not in ("leetcode", "codeforces", "hackerrank", "gfg"):
        raise HTTPException(status_code=400, detail="Platform does not have problems to import.")

    display_platform = {
        "leetcode": "LeetCode",
        "codeforces": "Codeforces",
        "hackerrank": "HackerRank",
        "gfg": "GFG",
    }[platform]
    with get_db() as conn:
        prof = conn.execute(
            "SELECT raw_json FROM platform_profiles WHERE student_id = ? AND platform = ?",
            (student_id, platform),
        ).fetchone()
        if not prof:
            raise HTTPException(status_code=404, detail=f"Sync your {display_platform} profile first.")
        raw = json.loads(prof["raw_json"] or "{}")
        recent = raw.get("recentSubmissions") or []

    # Backfill real difficulty & tags for LeetCode items if missing in stored snapshot
    if platform == "leetcode" and recent:
        async with httpx.AsyncClient() as client:
            for item in recent:
                slug = item.get("titleSlug") or ""
                if slug and (not item.get("difficulty") or not item.get("tags")):
                    meta = await fetch_leetcode_question_meta(slug, client)
                    if meta.get("difficulty"):
                        item["difficulty"] = meta["difficulty"]
                    if meta.get("tags"):
                        item["tags"] = meta["tags"]
        with get_db() as conn:
            conn.execute(
                "UPDATE platform_profiles SET raw_json = ? WHERE student_id = ? AND platform = 'leetcode'",
                (json.dumps(raw), student_id),
            )

    with get_db() as conn:
        existing_by_key = {
            r["external_key"]: r["id"]
            for r in conn.execute(
                "SELECT id, external_key FROM dsa_problems WHERE student_id = ? AND external_key != ''",
                (student_id,),
            ).fetchall()
        }
        existing_titles = {
            r["title"].lower()
            for r in conn.execute("SELECT title FROM dsa_problems WHERE student_id = ?", (student_id,)).fetchall()
        }

        imported = 0
        updated = 0
        for item in recent:
            title = (item.get("title") or "").strip()
            if not title:
                continue
            ext_key = f"{platform}:{item.get('titleSlug') or title.lower()}"

            tags = item.get("tags") or []
            topic = pick_primary_topic(tags, fallback=item.get("category") or "Arrays & Hashing")
            rating = item.get("rating")
            if item.get("difficulty") in ("Easy", "Medium", "Hard"):
                difficulty = item["difficulty"]
            elif isinstance(rating, int):
                difficulty = "Easy" if rating <= 1100 else ("Medium" if rating <= 1500 else "Hard")
            else:
                difficulty = "Medium"

            if ext_key in existing_by_key:
                conn.execute(
                    "UPDATE dsa_problems SET topic = ?, difficulty = ? WHERE id = ? AND student_id = ?",
                    (topic, difficulty, existing_by_key[ext_key], student_id),
                )
                updated += 1
                continue
            if title.lower() in existing_titles:
                continue

            url = item.get("url") or ""
            if not url and platform == "leetcode" and item.get("titleSlug"):
                url = f"https://leetcode.com/problems/{item['titleSlug']}/"

            ts = item.get("timestamp")
            solved_day = date.today().isoformat()
            if ts and str(ts).isdigit():
                solved_day = datetime.fromtimestamp(int(ts), tz=timezone.utc).date().isoformat()

            conn.execute(
                """
                INSERT INTO dsa_problems (
                    student_id, title, platform, topic, difficulty, status,
                    problem_url, notes, time_spent_min, external_key, solved_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    student_id,
                    title,
                    display_platform,
                    topic,
                    difficulty,
                    "Solved",
                    url,
                    f"Imported from recent {display_platform} submissions.",
                    25,
                    ext_key,
                    solved_day,
                ),
            )
            existing_titles.add(title.lower())
            imported += 1

        return {"imported_count": imported, "updated_count": updated}


@app.post("/api/platforms/sync-interview-aptitude")
def sync_interview_aptitude_from_platforms(
    student_id: int = Depends(get_current_student_id),
) -> Dict[str, Any]:
    """Derive and upsert mock interview & aptitude entries from LeetCode, CodeChef, and GFG."""
    today_iso = date.today().isoformat()
    with get_db() as conn:
        platforms = conn.execute(
            "SELECT * FROM platform_profiles WHERE student_id = ?", (student_id,)
        ).fetchall()
        benchmarks = compute_platform_benchmarks(platforms)
        iv_list = benchmarks["interview_benchmarks"]
        apt_list = benchmarks["aptitude_benchmarks"]
        if not iv_list and not apt_list:
            raise HTTPException(
                status_code=400,
                detail="Sync at least one of LeetCode, CodeChef, or GeeksforGeeks first.",
            )

        synced_mocks = 0
        for item in iv_list:
            title = f"[Platform Sync] {item['label']}"
            existing = conn.execute(
                "SELECT id FROM mock_interviews WHERE student_id = ? AND title = ?",
                (student_id, title),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE mock_interviews
                    SET score = ?, problem_solving_score = ?, strengths = ?, interview_date = ?
                    WHERE id = ?
                    """,
                    (item["score"], item["problem_solving_score"], item["basis"], today_iso, existing["id"]),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO mock_interviews (
                        student_id, title, round_type, company_target, interviewer,
                        score, max_score, communication_score, problem_solving_score,
                        strengths, areas_to_improve, interview_date
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        student_id,
                        title,
                        item["round_type"],
                        item["platform"].upper(),
                        f"{item['platform'].upper()} Auto-Benchmark",
                        item["score"],
                        100,
                        max(60, item["score"] - 4),
                        item["problem_solving_score"],
                        item["basis"],
                        "Keep practicing timed medium/hard rounds to push score higher.",
                        today_iso,
                    ),
                )
            synced_mocks += 1

        synced_apt = 0
        for item in apt_list:
            title = f"[Platform Sync] {item['label']}"
            score_val = float(item["score"])
            correct_est = round((score_val / 100.0) * 25)
            existing = conn.execute(
                "SELECT id FROM aptitude_logs WHERE student_id = ? AND title = ?",
                (student_id, title),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE aptitude_logs
                    SET score = ?, correct_answers = ?, test_date = ?
                    WHERE id = ?
                    """,
                    (score_val, correct_est, today_iso, existing["id"]),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO aptitude_logs (
                        student_id, title, category, score, total_questions,
                        correct_answers, time_taken_min, test_date
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        student_id,
                        title,
                        item["category"],
                        score_val,
                        25,
                        correct_est,
                        30,
                        today_iso,
                    ),
                )
            synced_apt += 1

        return {
            "synced_mocks": synced_mocks,
            "synced_aptitude": synced_apt,
            "benchmarks": benchmarks,
        }


# ---------------------------------------------------------------------------
# DSA Problem Tracker
# ---------------------------------------------------------------------------


@app.get("/api/dsa")
def list_dsa_problems(
    topic: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    problem_status: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    student_id: int = Depends(get_current_student_id),
) -> List[Dict[str, Any]]:
    clauses = ["student_id = ?"]
    params: List[Any] = [student_id]
    if topic and topic != "All":
        clauses.append("topic = ?")
        params.append(topic)
    if difficulty and difficulty != "All":
        clauses.append("difficulty = ?")
        params.append(difficulty)
    if problem_status and problem_status != "All":
        clauses.append("status = ?")
        params.append(problem_status)
    if search:
        clauses.append("(LOWER(title) LIKE ? OR LOWER(notes) LIKE ?)")
        like = f"%{search.strip().lower()}%"
        params.extend([like, like])

    sql = f"SELECT * FROM dsa_problems WHERE {' AND '.join(clauses)} ORDER BY solved_at DESC, id DESC"
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


@app.post("/api/dsa", status_code=status.HTTP_201_CREATED)
def create_dsa_problem(body: DsaProblemCreate, student_id: int = Depends(get_current_student_id)) -> Dict[str, Any]:
    solved_at = body.solved_at or date.today().isoformat()
    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO dsa_problems (
                student_id, title, platform, topic, difficulty, status,
                problem_url, notes, time_spent_min, solved_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                body.title.strip(),
                body.platform.strip(),
                body.topic.strip(),
                body.difficulty,
                body.status,
                body.problem_url.strip(),
                body.notes.strip(),
                body.time_spent_min,
                solved_at,
            ),
        )
        row = conn.execute("SELECT * FROM dsa_problems WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


@app.put("/api/dsa/{problem_id}")
def update_dsa_problem(
    problem_id: int,
    body: DsaProblemUpdate,
    student_id: int = Depends(get_current_student_id),
) -> Dict[str, Any]:
    updates = body.model_dump(exclude_unset=True)
    with get_db() as conn:
        existing = conn.execute(
            "SELECT * FROM dsa_problems WHERE id = ? AND student_id = ?", (problem_id, student_id)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Problem not found.")
        if updates:
            assignments = ", ".join(f"{k} = ?" for k in updates.keys())
            conn.execute(
                f"UPDATE dsa_problems SET {assignments} WHERE id = ? AND student_id = ?",
                list(updates.values()) + [problem_id, student_id],
            )
        row = conn.execute("SELECT * FROM dsa_problems WHERE id = ?", (problem_id,)).fetchone()
        return dict(row)


@app.delete("/api/dsa/{problem_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dsa_problem(problem_id: int, student_id: int = Depends(get_current_student_id)) -> None:
    with get_db() as conn:
        cur = conn.execute(
            "DELETE FROM dsa_problems WHERE id = ? AND student_id = ?", (problem_id, student_id)
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Problem not found.")


# ---------------------------------------------------------------------------
# Projects & Technical Skills
# ---------------------------------------------------------------------------


def _serialize_project(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    d["tech_stack"] = json.loads(d.get("tech_stack") or "[]")
    return d


@app.get("/api/projects")
def list_projects(student_id: int = Depends(get_current_student_id)) -> List[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM projects WHERE student_id = ? ORDER BY updated_at DESC, id DESC",
            (student_id,),
        ).fetchall()
        return [_serialize_project(r) for r in rows]


@app.post("/api/projects", status_code=status.HTTP_201_CREATED)
def create_project(body: ProjectCreate, student_id: int = Depends(get_current_student_id)) -> Dict[str, Any]:
    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO projects (
                student_id, title, description, tech_stack, github_url, live_url,
                status, highlights, source, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'manual', ?)
            """,
            (
                student_id,
                body.title.strip(),
                body.description.strip(),
                json.dumps(body.tech_stack),
                body.github_url.strip(),
                body.live_url.strip(),
                body.status,
                body.highlights.strip(),
                date.today().isoformat(),
            ),
        )
        row = conn.execute("SELECT * FROM projects WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _serialize_project(row)


@app.put("/api/projects/{project_id}")
def update_project(
    project_id: int,
    body: ProjectUpdate,
    student_id: int = Depends(get_current_student_id),
) -> Dict[str, Any]:
    updates = body.model_dump(exclude_unset=True)
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM projects WHERE id = ? AND student_id = ?", (project_id, student_id)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Project not found.")
        if "tech_stack" in updates:
            updates["tech_stack"] = json.dumps(updates["tech_stack"] or [])
        updates["updated_at"] = date.today().isoformat()
        assignments = ", ".join(f"{k} = ?" for k in updates.keys())
        conn.execute(
            f"UPDATE projects SET {assignments} WHERE id = ? AND student_id = ?",
            list(updates.values()) + [project_id, student_id],
        )
        row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        return _serialize_project(row)


@app.delete("/api/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, student_id: int = Depends(get_current_student_id)) -> None:
    with get_db() as conn:
        cur = conn.execute("DELETE FROM projects WHERE id = ? AND student_id = ?", (project_id, student_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Project not found.")


@app.get("/api/skills")
def list_skills(student_id: int = Depends(get_current_student_id)) -> List[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM skills WHERE student_id = ? ORDER BY proficiency DESC, id DESC",
            (student_id,),
        ).fetchall()
        return [dict(r) for r in rows]


@app.post("/api/skills", status_code=status.HTTP_201_CREATED)
def create_skill(body: SkillCreate, student_id: int = Depends(get_current_student_id)) -> Dict[str, Any]:
    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO skills (student_id, name, category, proficiency, target_proficiency, verified_via)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                body.name.strip(),
                body.category.strip(),
                body.proficiency,
                body.target_proficiency,
                body.verified_via.strip(),
            ),
        )
        row = conn.execute("SELECT * FROM skills WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


@app.put("/api/skills/{skill_id}")
def update_skill(
    skill_id: int,
    body: SkillUpdate,
    student_id: int = Depends(get_current_student_id),
) -> Dict[str, Any]:
    updates = body.model_dump(exclude_unset=True)
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM skills WHERE id = ? AND student_id = ?", (skill_id, student_id)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Skill not found.")
        if updates:
            assignments = ", ".join(f"{k} = ?" for k in updates.keys())
            conn.execute(
                f"UPDATE skills SET {assignments} WHERE id = ? AND student_id = ?",
                list(updates.values()) + [skill_id, student_id],
            )
        row = conn.execute("SELECT * FROM skills WHERE id = ?", (skill_id,)).fetchone()
        return dict(row)


@app.delete("/api/skills/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_skill(skill_id: int, student_id: int = Depends(get_current_student_id)) -> None:
    with get_db() as conn:
        cur = conn.execute("DELETE FROM skills WHERE id = ? AND student_id = ?", (skill_id, student_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Skill not found.")


# ---------------------------------------------------------------------------
# Mock Interviews & Aptitude Logs
# ---------------------------------------------------------------------------


@app.get("/api/mocks")
def list_mocks(student_id: int = Depends(get_current_student_id)) -> List[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM mock_interviews WHERE student_id = ? ORDER BY interview_date DESC, id DESC",
            (student_id,),
        ).fetchall()
        return [dict(r) for r in rows]


@app.post("/api/mocks", status_code=status.HTTP_201_CREATED)
def create_mock(body: MockInterviewCreate, student_id: int = Depends(get_current_student_id)) -> Dict[str, Any]:
    interview_date = body.interview_date or date.today().isoformat()
    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO mock_interviews (
                student_id, title, round_type, company_target, interviewer,
                score, max_score, communication_score, problem_solving_score,
                strengths, areas_to_improve, interview_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                body.title.strip(),
                body.round_type.strip(),
                body.company_target.strip(),
                body.interviewer.strip(),
                body.score,
                body.max_score,
                body.communication_score,
                body.problem_solving_score,
                body.strengths.strip(),
                body.areas_to_improve.strip(),
                interview_date,
            ),
        )
        row = conn.execute("SELECT * FROM mock_interviews WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


@app.delete("/api/mocks/{mock_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_mock(mock_id: int, student_id: int = Depends(get_current_student_id)) -> None:
    with get_db() as conn:
        cur = conn.execute(
            "DELETE FROM mock_interviews WHERE id = ? AND student_id = ?", (mock_id, student_id)
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Mock interview not found.")


@app.get("/api/aptitude")
def list_aptitude(student_id: int = Depends(get_current_student_id)) -> List[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM aptitude_logs WHERE student_id = ? ORDER BY test_date DESC, id DESC",
            (student_id,),
        ).fetchall()
        return [dict(r) for r in rows]


@app.post("/api/aptitude", status_code=status.HTTP_201_CREATED)
def create_aptitude(body: AptitudeLogCreate, student_id: int = Depends(get_current_student_id)) -> Dict[str, Any]:
    if body.correct_answers > body.total_questions:
        raise HTTPException(status_code=400, detail="Correct answers cannot exceed total questions.")
    computed_score = (
        body.score
        if body.score is not None
        else round((body.correct_answers / body.total_questions) * 100.0, 1)
    )
    test_date = body.test_date or date.today().isoformat()
    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO aptitude_logs (
                student_id, title, category, score, total_questions,
                correct_answers, time_taken_min, test_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                body.title.strip(),
                body.category.strip(),
                computed_score,
                body.total_questions,
                body.correct_answers,
                body.time_taken_min,
                test_date,
            ),
        )
        row = conn.execute("SELECT * FROM aptitude_logs WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


@app.delete("/api/aptitude/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_aptitude(log_id: int, student_id: int = Depends(get_current_student_id)) -> None:
    with get_db() as conn:
        cur = conn.execute(
            "DELETE FROM aptitude_logs WHERE id = ? AND student_id = ?", (log_id, student_id)
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Aptitude record not found.")


# ---------------------------------------------------------------------------
# Personal Goals & Unified Analytics
# ---------------------------------------------------------------------------


def _enrich_goal(conn: sqlite3.Connection, row: sqlite3.Row, summary: Dict[str, Any]) -> Dict[str, Any]:
    g = dict(row)
    streak_info = compute_goal_streak_and_logs(conn, row)
    g.update(streak_info)

    am = g.get("auto_metric") or ""
    if am == "dsa_total":
        g["current_value"] = summary["synced_problems_total"] or summary["logged_dsa_solved"]
    elif am == "mock_count":
        g["current_value"] = summary["mock_count"]
    elif am == "aptitude_avg":
        g["current_value"] = summary["avg_aptitude_score"]
    elif am == "projects_completed":
        g["current_value"] = summary["projects_completed"]
    elif am == "daily_checkins":
        g["current_value"] = streak_info["completed_days"]

    tv = float(g["target_value"] or 1)
    cv = float(g["current_value"] or 0)
    g["progress_pct"] = min(100, round((cv / tv) * 100))
    if cv >= tv and g["status"] == "Active":
        g["status"] = "Completed"
    return g


@app.get("/api/goals")
def list_goals(student_id: int = Depends(get_current_student_id)) -> List[Dict[str, Any]]:
    with get_db() as conn:
        analytics = compute_analytics(conn, student_id)
        summary = analytics["summary"]
        rows = conn.execute(
            "SELECT * FROM goals WHERE student_id = ? ORDER BY id DESC", (student_id,)
        ).fetchall()
        return [_enrich_goal(conn, r, summary) for r in rows]


@app.post("/api/goals", status_code=status.HTTP_201_CREATED)
def create_goal(body: GoalCreate, student_id: int = Depends(get_current_student_id)) -> Dict[str, Any]:
    start_str = body.start_date.strip() or date.today().isoformat()
    try:
        start_dt = date.fromisoformat(start_str)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid start_date format. Use YYYY-MM-DD.")
    deadline_str = body.deadline.strip() or (start_dt + timedelta(days=body.duration_days - 1)).isoformat()

    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO goals (
                student_id, title, category, platform, topic, daily_task,
                duration_days, start_date, reminder_enabled, target_value,
                current_value, unit, deadline, status, auto_metric
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                body.title.strip(),
                body.category.strip(),
                body.platform.strip() or "Any",
                body.topic.strip() or "General",
                body.daily_task.strip(),
                body.duration_days,
                start_dt.isoformat(),
                1 if body.reminder_enabled else 0,
                body.target_value,
                body.current_value,
                body.unit.strip(),
                deadline_str,
                body.status,
                body.auto_metric.strip(),
            ),
        )
        analytics = compute_analytics(conn, student_id)
        row = conn.execute("SELECT * FROM goals WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _enrich_goal(conn, row, analytics["summary"])


@app.put("/api/goals/{goal_id}")
def update_goal(
    goal_id: int,
    body: GoalUpdate,
    student_id: int = Depends(get_current_student_id),
) -> Dict[str, Any]:
    updates = body.model_dump(exclude_unset=True)
    if "reminder_enabled" in updates:
        updates["reminder_enabled"] = 1 if updates["reminder_enabled"] else 0
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM goals WHERE id = ? AND student_id = ?", (goal_id, student_id)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Goal not found.")
        if updates:
            assignments = ", ".join(f"{k} = ?" for k in updates.keys())
            conn.execute(
                f"UPDATE goals SET {assignments} WHERE id = ? AND student_id = ?",
                list(updates.values()) + [goal_id, student_id],
            )
        analytics = compute_analytics(conn, student_id)
        row = conn.execute("SELECT * FROM goals WHERE id = ?", (goal_id,)).fetchone()
        return _enrich_goal(conn, row, analytics["summary"])


@app.post("/api/goals/{goal_id}/checkin")
def checkin_goal_day(
    goal_id: int,
    body: GoalCheckinRequest,
    student_id: int = Depends(get_current_student_id),
) -> Dict[str, Any]:
    target_date = (body.log_date or date.today().isoformat()).strip()
    try:
        date.fromisoformat(target_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid log_date format. Use YYYY-MM-DD.")

    with get_db() as conn:
        existing = conn.execute(
            "SELECT * FROM goals WHERE id = ? AND student_id = ?", (goal_id, student_id)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Goal not found.")

        conn.execute(
            """
            INSERT INTO goal_daily_logs (goal_id, student_id, log_date, completed, notes)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(goal_id, log_date) DO UPDATE SET
                completed = excluded.completed,
                notes = excluded.notes
            """,
            (goal_id, student_id, target_date, 1 if body.completed else 0, body.notes.strip()),
        )

        # Keep current_value synced for daily check-in goals
        if existing["auto_metric"] == "daily_checkins" or existing["unit"] == "days":
            done_cnt = conn.execute(
                "SELECT COUNT(*) AS cnt FROM goal_daily_logs WHERE goal_id = ? AND completed = 1",
                (goal_id,),
            ).fetchone()["cnt"]
            next_status = "Completed" if done_cnt >= float(existing["target_value"]) else "Active"
            conn.execute(
                "UPDATE goals SET current_value = ?, status = ? WHERE id = ?",
                (done_cnt, next_status, goal_id),
            )

        analytics = compute_analytics(conn, student_id)
        row = conn.execute("SELECT * FROM goals WHERE id = ?", (goal_id,)).fetchone()
        return _enrich_goal(conn, row, analytics["summary"])


@app.delete("/api/goals/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal(goal_id: int, student_id: int = Depends(get_current_student_id)) -> None:
    with get_db() as conn:
        cur = conn.execute("DELETE FROM goals WHERE id = ? AND student_id = ?", (goal_id, student_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Goal not found.")


@app.get("/api/analytics")
def get_analytics(student_id: int = Depends(get_current_student_id)) -> Dict[str, Any]:
    with get_db() as conn:
        return compute_analytics(conn, student_id)
