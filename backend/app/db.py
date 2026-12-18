"""SQLite database initialization, connection management, and demo seeding."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

from .security import hash_password

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "placement_prep.db"


def get_db_path() -> Path:
    """Return the configured SQLite database path."""
    env_path = os.environ.get("PLACEMENT_DB_PATH")
    return Path(env_path) if env_path else DEFAULT_DB_PATH


def connect_db(db_path: Path | None = None) -> sqlite3.Connection:
    """Create a SQLite connection with row factory and foreign keys enabled."""
    target = db_path or get_db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def get_db(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager yielding a SQLite connection that commits or rolls back."""
    conn = connect_db(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    college TEXT DEFAULT '',
    branch TEXT DEFAULT '',
    graduation_year INTEGER DEFAULT 2027,
    cgpa REAL DEFAULT 0.0,
    target_roles TEXT DEFAULT '[]',
    target_companies TEXT DEFAULT '[]',
    leetcode_username TEXT DEFAULT '',
    hackerrank_username TEXT DEFAULT '',
    codeforces_username TEXT DEFAULT '',
    github_username TEXT DEFAULT '',
    codechef_username TEXT DEFAULT '',
    gfg_username TEXT DEFAULT '',
    bio TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS platform_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    platform TEXT NOT NULL,
    username TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'synced',
    status_message TEXT DEFAULT '',
    total_solved INTEGER NOT NULL DEFAULT 0,
    easy_solved INTEGER NOT NULL DEFAULT 0,
    medium_solved INTEGER NOT NULL DEFAULT 0,
    hard_solved INTEGER NOT NULL DEFAULT 0,
    rating INTEGER NOT NULL DEFAULT 0,
    rank_label TEXT DEFAULT '',
    badges_count INTEGER NOT NULL DEFAULT 0,
    raw_json TEXT DEFAULT '{}',
    last_synced_at TEXT NOT NULL,
    UNIQUE(student_id, platform)
);

CREATE TABLE IF NOT EXISTS dsa_problems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    platform TEXT NOT NULL,
    topic TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Solved',
    problem_url TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    time_spent_min INTEGER NOT NULL DEFAULT 0,
    external_key TEXT DEFAULT '',
    solved_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    tech_stack TEXT DEFAULT '[]',
    github_url TEXT DEFAULT '',
    live_url TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'In Progress',
    highlights TEXT DEFAULT '',
    source TEXT NOT NULL DEFAULT 'manual',
    stars INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    proficiency INTEGER NOT NULL DEFAULT 50,
    target_proficiency INTEGER NOT NULL DEFAULT 85,
    verified_via TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS mock_interviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    round_type TEXT NOT NULL,
    company_target TEXT DEFAULT '',
    interviewer TEXT DEFAULT '',
    score REAL NOT NULL,
    max_score REAL NOT NULL DEFAULT 100,
    communication_score REAL NOT NULL DEFAULT 0,
    problem_solving_score REAL NOT NULL DEFAULT 0,
    strengths TEXT DEFAULT '',
    areas_to_improve TEXT DEFAULT '',
    interview_date TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS aptitude_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    score REAL NOT NULL,
    total_questions INTEGER NOT NULL,
    correct_answers INTEGER NOT NULL,
    time_taken_min INTEGER NOT NULL DEFAULT 0,
    test_date TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    platform TEXT NOT NULL DEFAULT 'Any',
    topic TEXT NOT NULL DEFAULT 'General',
    daily_task TEXT NOT NULL DEFAULT '',
    duration_days INTEGER NOT NULL DEFAULT 30,
    start_date TEXT NOT NULL DEFAULT '',
    reminder_enabled INTEGER NOT NULL DEFAULT 1,
    target_value REAL NOT NULL,
    current_value REAL NOT NULL DEFAULT 0,
    unit TEXT NOT NULL,
    deadline TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Active',
    auto_metric TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS goal_daily_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    goal_id INTEGER NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    log_date TEXT NOT NULL,
    completed INTEGER NOT NULL DEFAULT 1,
    notes TEXT DEFAULT '',
    UNIQUE(goal_id, log_date)
);
"""


def _ensure_migrations(conn: sqlite3.Connection) -> None:
    """Safely add new columns to existing SQLite databases without losing data."""
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(students)").fetchall()}
    if "codechef_username" not in cols:
        conn.execute("ALTER TABLE students ADD COLUMN codechef_username TEXT DEFAULT ''")
    if "gfg_username" not in cols:
        conn.execute("ALTER TABLE students ADD COLUMN gfg_username TEXT DEFAULT ''")

    goal_cols = {row["name"] for row in conn.execute("PRAGMA table_info(goals)").fetchall()}
    if "platform" not in goal_cols:
        conn.execute("ALTER TABLE goals ADD COLUMN platform TEXT NOT NULL DEFAULT 'Any'")
    if "topic" not in goal_cols:
        conn.execute("ALTER TABLE goals ADD COLUMN topic TEXT NOT NULL DEFAULT 'General'")
    if "daily_task" not in goal_cols:
        conn.execute("ALTER TABLE goals ADD COLUMN daily_task TEXT NOT NULL DEFAULT ''")
    if "duration_days" not in goal_cols:
        conn.execute("ALTER TABLE goals ADD COLUMN duration_days INTEGER NOT NULL DEFAULT 30")
    if "start_date" not in goal_cols:
        conn.execute("ALTER TABLE goals ADD COLUMN start_date TEXT NOT NULL DEFAULT ''")
    if "reminder_enabled" not in goal_cols:
        conn.execute("ALTER TABLE goals ADD COLUMN reminder_enabled INTEGER NOT NULL DEFAULT 1")


def init_db(db_path: Path | None = None) -> None:
    """Create database tables if needed and seed the demo student."""
    with get_db(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        _ensure_migrations(conn)
        seed_demo_student(conn)


def _ensure_demo_extra_platforms(conn: sqlite3.Connection, student_id: int) -> None:
    """Seed demo snapshots for CodeChef and GeeksforGeeks if missing."""
    now_iso = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        UPDATE students
        SET codechef_username = CASE WHEN codechef_username = '' THEN 'iceknight1093' ELSE codechef_username END,
            gfg_username = CASE WHEN gfg_username = '' THEN 'striver' ELSE gfg_username END
        WHERE id = ?
        """,
        (student_id,),
    )
    extras = [
        (
            "codechef",
            "iceknight1093",
            "manual",
            "Demo snapshot (click Sync Live for real CodeChef profile)",
            112,
            54,
            42,
            16,
            1645,
            "3★ Coder",
            3,
            json.dumps(
                {
                    "highestRating": 1692,
                    "contestsAttended": 18,
                    "stars": 3,
                    "topics": [
                        {"topic": "Greedy", "solved": 24},
                        {"topic": "Math & Number Theory", "solved": 21},
                        {"topic": "Binary Search", "solved": 15},
                    ],
                    "recentSubmissions": [
                        {"title": "Starters 160 — Div 2 Rank #412", "rating": 1645},
                        {"title": "Cook-Off — Problem C Solved", "rating": 1612},
                    ],
                }
            ),
        ),
        (
            "gfg",
            "striver",
            "manual",
            "Demo snapshot (click Sync Live for real GeeksforGeeks profile)",
            148,
            72,
            58,
            18,
            485,
            "Coding Score 485",
            4,
            json.dumps(
                {
                    "codingScore": 485,
                    "monthlyScore": 65,
                    "podStreak": 14,
                    "topics": [
                        {"topic": "Arrays & Hashing", "solved": 36},
                        {"topic": "Trees", "solved": 22},
                        {"topic": "Dynamic Programming", "solved": 16},
                        {"topic": "SQL", "solved": 14},
                    ],
                    "recentSubmissions": [
                        {"title": "Kadane's Algorithm", "difficulty": "Medium", "url": "https://www.geeksforgeeks.org/problems/kadanes-algorithm-1587115620/1"},
                        {"title": "Detect Loop in linked list", "difficulty": "Easy", "url": "https://www.geeksforgeeks.org/problems/detect-loop-in-linked-list/1"},
                    ],
                }
            ),
        ),
    ]
    for plat, uname, st, msg, tot, ez, med, hrd, rat, rlbl, bdg, rj in extras:
        exists = conn.execute(
            "SELECT id FROM platform_profiles WHERE student_id = ? AND platform = ?",
            (student_id, plat),
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO platform_profiles (
                    student_id, platform, username, status, status_message,
                    total_solved, easy_solved, medium_solved, hard_solved,
                    rating, rank_label, badges_count, raw_json, last_synced_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (student_id, plat, uname, st, msg, tot, ez, med, hrd, rat, rlbl, bdg, rj, now_iso),
            )


def seed_demo_student(conn: sqlite3.Connection) -> None:
    """Insert a realistic pre-seeded demo student if not already present."""
    existing = conn.execute(
        "SELECT id FROM students WHERE email = ?", ("demo@placementprep.dev",)
    ).fetchone()
    if existing:
        _ensure_demo_extra_platforms(conn, existing["id"])
        return

    now_iso = datetime.now(timezone.utc).isoformat()
    today = date.today()

    cur = conn.execute(
        """
        INSERT INTO students (
            name, email, password_hash, college, branch, graduation_year, cgpa,
            target_roles, target_companies, leetcode_username, hackerrank_username,
            codeforces_username, github_username, codechef_username, gfg_username, bio, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "Aarav Sharma",
            "demo@placementprep.dev",
            hash_password("Demo@123"),
            "National Institute of Technology",
            "Computer Science & Engineering",
            2027,
            8.74,
            json.dumps(["Software Development Engineer", "Backend Engineer"]),
            json.dumps(["Google", "Microsoft", "Atlassian", "Razorpay"]),
            "neal_wu",
            "aarav_sharma_cs",
            "tourist",
            "torvalds",
            "iceknight1093",
            "striver",
            "Final-year CSE student preparing for SDE campus placements. Focused on Graphs, DP, Distributed Systems, and full-stack projects.",
            now_iso,
        ),
    )
    student_id = cur.lastrowid

    # Pre-seeded external platform snapshots (student can also click Sync Live anytime)
    leetcode_raw = {
        "realName": "Demo Profile Snapshot",
        "streak": 18,
        "totalActiveDays": 94,
        "contestRanking": {"rating": 1742, "globalRanking": 42150, "attendedContestsCount": 14},
        "topics": [
            {"topic": "Arrays & Hashing", "solved": 52},
            {"topic": "Two Pointers", "solved": 24},
            {"topic": "Sliding Window", "solved": 16},
            {"topic": "Stack & Queue", "solved": 21},
            {"topic": "Binary Search", "solved": 23},
            {"topic": "Linked List", "solved": 17},
            {"topic": "Trees", "solved": 29},
            {"topic": "Graphs", "solved": 19},
            {"topic": "Dynamic Programming", "solved": 14},
            {"topic": "Greedy", "solved": 18},
            {"topic": "Backtracking", "solved": 11},
            {"topic": "Bit Manipulation", "solved": 9},
        ],
        "recentSubmissions": [
            {"title": "Course Schedule II", "titleSlug": "course-schedule-ii", "timestamp": str(int(datetime.now(timezone.utc).timestamp()) - 3600 * 5)},
            {"title": "LRU Cache", "titleSlug": "lru-cache", "timestamp": str(int(datetime.now(timezone.utc).timestamp()) - 3600 * 26)},
            {"title": "Word Break", "titleSlug": "word-break", "timestamp": str(int(datetime.now(timezone.utc).timestamp()) - 3600 * 52)},
        ],
        "note": "Sample snapshot loaded. Click 'Sync Live' with any real LeetCode username to fetch live GraphQL data.",
    }
    hackerrank_raw = {
        "badges": [
            {"name": "Problem Solving", "stars": 5},
            {"name": "Python", "stars": 5},
            {"name": "SQL", "stars": 4},
            {"name": "C++", "stars": 4},
        ],
        "topics": [
            {"topic": "SQL", "solved": 28},
            {"topic": "Arrays & Hashing", "solved": 18},
            {"topic": "Strings", "solved": 14},
            {"topic": "Trees", "solved": 9},
        ],
        "recentSubmissions": [
            {"title": "Weather Observation Station 18", "category": "SQL"},
            {"title": "Balanced Brackets", "category": "Stacks"},
        ],
        "note": "Sample snapshot loaded. Live HackerRank sync attempts public REST endpoints with manual fallback.",
    }
    codeforces_raw = {
        "handle": "demo_cf",
        "maxRating": 1468,
        "maxRank": "Specialist",
        "topics": [
            {"topic": "Greedy", "solved": 26},
            {"topic": "Binary Search", "solved": 14},
            {"topic": "Graphs", "solved": 11},
            {"topic": "Dynamic Programming", "solved": 8},
        ],
        "recentSubmissions": [
            {"title": "B. Two Buttons", "rating": 1400, "tags": ["graphs", "shortest paths"]},
            {"title": "C. K-th Not Divisible by n", "rating": 1200, "tags": ["binary search", "math"]},
        ],
    }
    github_raw = {
        "publicRepos": 16,
        "followers": 24,
        "topLanguages": [
            {"language": "TypeScript", "repos": 6},
            {"language": "Python", "repos": 5},
            {"language": "SQL", "repos": 3},
            {"language": "C++", "repos": 2},
        ],
        "repos": [
            {
                "name": "campus-placement-tracker",
                "description": "Full-stack placement preparation tracker with coding profile sync",
                "language": "TypeScript",
                "stars": 14,
                "url": "https://github.com/example/campus-placement-tracker",
            },
            {
                "name": "distributed-rate-limiter",
                "description": "Sliding window and token bucket rate limiter in Python & Redis",
                "language": "Python",
                "stars": 19,
                "url": "https://github.com/example/distributed-rate-limiter",
            },
            {
                "name": "query-plan-visualizer",
                "description": "Interactive PostgreSQL EXPLAIN ANALYZE tree visualizer",
                "language": "TypeScript",
                "stars": 9,
                "url": "https://github.com/example/query-plan-visualizer",
            },
        ],
    }

    platforms = [
        ("leetcode", "neal_wu", "manual", "Demo snapshot (click Sync Live for real profile data)", 253, 108, 114, 31, 1742, "Knight", 6, json.dumps(leetcode_raw)),
        ("hackerrank", "aarav_sharma_cs", "manual", "Demo snapshot (click Sync Live or update manually)", 69, 41, 22, 6, 1520, "5★ Problem Solving", 4, json.dumps(hackerrank_raw)),
        ("codeforces", "tourist", "manual", "Demo snapshot (click Sync Live for real Codeforces data)", 78, 34, 31, 13, 1468, "Specialist", 2, json.dumps(codeforces_raw)),
        ("github", "torvalds", "manual", "Demo snapshot (click Sync Live for real GitHub repos)", 16, 0, 0, 0, 42, "16 Public Repos", 3, json.dumps(github_raw)),
    ]
    for plat, uname, st, msg, tot, ez, med, hrd, rat, rlbl, bdg, rj in platforms:
        conn.execute(
            """
            INSERT INTO platform_profiles (
                student_id, platform, username, status, status_message,
                total_solved, easy_solved, medium_solved, hard_solved,
                rating, rank_label, badges_count, raw_json, last_synced_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (student_id, plat, uname, st, msg, tot, ez, med, hrd, rat, rlbl, bdg, rj, now_iso),
        )
    _ensure_demo_extra_platforms(conn, student_id)

    dsa_rows = [
        ("Two Sum", "LeetCode", "Arrays & Hashing", "Easy", "Solved", "https://leetcode.com/problems/two-sum/", "HashMap complement lookup in O(n).", 12, 18),
        ("Group Anagrams", "LeetCode", "Arrays & Hashing", "Medium", "Solved", "https://leetcode.com/problems/group-anagrams/", "Use sorted key or 26-char count tuple.", 20, 16),
        ("Longest Substring Without Repeating Characters", "LeetCode", "Sliding Window", "Medium", "Solved", "https://leetcode.com/problems/longest-substring-without-repeating-characters/", "Maintain last-seen index map.", 28, 15),
        ("Valid Parentheses", "HackerRank", "Stack & Queue", "Easy", "Solved", "https://www.hackerrank.com/challenges/balanced-brackets", "Classic stack matching.", 10, 14),
        ("Search in Rotated Sorted Array", "LeetCode", "Binary Search", "Medium", "Solved", "https://leetcode.com/problems/search-in-rotated-sorted-array/", "Check which half is sorted at each step.", 32, 12),
        ("LRU Cache", "LeetCode", "Linked List", "Medium", "Solved", "https://leetcode.com/problems/lru-cache/", "Doubly linked list + hashmap.", 45, 10),
        ("Lowest Common Ancestor of a Binary Tree", "LeetCode", "Trees", "Medium", "Solved", "https://leetcode.com/problems/lowest-common-ancestor-of-a-binary-tree/", "Post-order recursion.", 25, 9),
        ("Course Schedule II", "LeetCode", "Graphs", "Medium", "Solved", "https://leetcode.com/problems/course-schedule-ii/", "Kahn's BFS topological sort.", 35, 7),
        ("Network Delay Time", "LeetCode", "Graphs", "Medium", "Revisit", "https://leetcode.com/problems/network-delay-time/", "Dijkstra with min-heap; review edge relaxation.", 40, 5),
        ("Coin Change", "LeetCode", "Dynamic Programming", "Medium", "Solved", "https://leetcode.com/problems/coin-change/", "1D bottom-up DP.", 30, 4),
        ("Edit Distance", "LeetCode", "Dynamic Programming", "Medium", "Revisit", "https://leetcode.com/problems/edit-distance/", "2D DP table; need faster space optimization.", 50, 3),
        ("Word Ladder", "LeetCode", "Graphs", "Hard", "In Progress", "https://leetcode.com/problems/word-ladder/", "Bidirectional BFS.", 55, 2),
        ("Merge K Sorted Lists", "LeetCode", "Linked List", "Hard", "Solved", "https://leetcode.com/problems/merge-k-sorted-lists/", "Min-heap of k list heads.", 42, 1),
        ("Top Travellers", "HackerRank", "SQL", "Easy", "Solved", "", "COALESCE + LEFT JOIN + ORDER BY.", 14, 1),
    ]
    for title, plat, topic, diff, st, url, notes, mins, days_ago in dsa_rows:
        conn.execute(
            """
            INSERT INTO dsa_problems (
                student_id, title, platform, topic, difficulty, status,
                problem_url, notes, time_spent_min, solved_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (student_id, title, plat, topic, diff, st, url, notes, mins, (today - timedelta(days=days_ago)).isoformat()),
        )

    projects = [
        (
            "Distributed Rate Limiter Service",
            "High-throughput API gateway middleware supporting sliding window log and token bucket algorithms with Redis Lua scripts.",
            json.dumps(["Python", "FastAPI", "Redis", "Docker"]),
            "https://github.com/example/distributed-rate-limiter",
            "https://ratelimiter-demo.example.com",
            "Completed",
            "Benchmarked 14k req/s locally with p99 < 4ms.",
            "manual",
            19,
        ),
        (
            "Query Plan Visualizer",
            "Web tool that parses PostgreSQL EXPLAIN ANALYZE JSON into an interactive execution cost tree to spot sequential scans.",
            json.dumps(["React", "TypeScript", "PostgreSQL", "Tailwind"]),
            "https://github.com/example/query-plan-visualizer",
            "",
            "Completed",
            "Used by 30+ peers during DBMS lab prep.",
            "manual",
            9,
        ),
        (
            "AI Resume & JD Matcher",
            "Extracts skill gaps between student resumes and campus job descriptions using TF-IDF and structured scoring.",
            json.dumps(["Python", "React", "SQLite"]),
            "https://github.com/example/resume-jd-matcher",
            "",
            "In Progress",
            "Adding PDF parsing and ATS keyword heatmaps.",
            "manual",
            4,
        ),
    ]
    for title, desc, stack, gh, live, st, hl, src, stars in projects:
        conn.execute(
            """
            INSERT INTO projects (
                student_id, title, description, tech_stack, github_url, live_url,
                status, highlights, source, stars, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (student_id, title, desc, stack, gh, live, st, hl, src, stars, today.isoformat()),
        )

    skills = [
        ("Python", "Language", 88, 90, "Projects + HackerRank 5★"),
        ("C++ / STL", "Language", 84, 90, "LeetCode + Codeforces"),
        ("TypeScript / React", "Framework", 78, 85, "2 Full-stack Projects"),
        ("FastAPI", "Framework", 80, 85, "Backend Projects"),
        ("SQL & PostgreSQL", "Database", 74, 85, "HackerRank SQL 4★"),
        ("Operating Systems", "CS Core", 68, 85, "Mock Interviews"),
        ("Computer Networks", "CS Core", 62, 80, "Self Study"),
        ("System Design (LLD/HLD)", "CS Core", 58, 80, "Mock Interviews"),
        ("Git & Docker", "Tools", 76, 85, "GitHub Workflows"),
    ]
    for name, cat, prof, targ, ver in skills:
        conn.execute(
            """
            INSERT INTO skills (student_id, name, category, proficiency, target_proficiency, verified_via)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (student_id, name, cat, prof, targ, ver),
        )

    mocks = [
        ("DSA Round 1 — Arrays & Trees", "DSA", "Atlassian", "Senior Peer Mentor", 74, 100, 80, 72, "Clear dry-runs and edge case checks.", "Optimize recursive tree space complexity faster.", 24),
        ("Core CS — OS & DBMS Deep Dive", "Core CS", "Microsoft", "Placement Cell Alumni", 66, 100, 75, 64, "Good ACID & indexing fundamentals.", "Revise virtual memory paging & deadlock avoidance.", 18),
        ("DSA Round 2 — Graphs & DP", "DSA", "Google", "Pramp Peer", 79, 100, 84, 78, "Quickly spotted topological sort structure.", "Practice state transition formulation in 2D DP.", 11),
        ("System Design — URL Shortener + Cache", "System Design", "Razorpay", "Industry Mentor", 71, 100, 82, 68, "Strong API schema & hashing explanation.", "Dive deeper into cache eviction & replication lag.", 6),
        ("HR & Behavioral STAR Round", "HR / Behavioral", "Microsoft", "Career Coach", 88, 100, 91, 84, "Structured STAR stories with clear metrics.", "Keep answers under 2 minutes.", 2),
    ]
    for title, rtype, comp, inter, sc, msc, comm, ps, strg, imp, d_ago in mocks:
        conn.execute(
            """
            INSERT INTO mock_interviews (
                student_id, title, round_type, company_target, interviewer,
                score, max_score, communication_score, problem_solving_score,
                strengths, areas_to_improve, interview_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (student_id, title, rtype, comp, inter, sc, msc, comm, ps, strg, imp, (today - timedelta(days=d_ago)).isoformat()),
        )

    aptitude_rows = [
        ("Permutations, Probability & PnC Drill", "Quantitative", 76, 25, 19, 32, 20),
        ("Seating Arrangement & Syllogisms", "Logical Reasoning", 84, 25, 21, 28, 15),
        ("Reading Comprehension & Para Jumbles", "Verbal Ability", 88, 25, 22, 22, 12),
        ("Charts, Tables & Caselets Set", "Data Interpretation", 64, 25, 16, 35, 8),
        ("TCS NQT / AMCAT Full Mock #1", "Mixed Mock", 78, 50, 39, 55, 3),
    ]
    for title, cat, sc, totq, corr, mins, d_ago in aptitude_rows:
        conn.execute(
            """
            INSERT INTO aptitude_logs (
                student_id, title, category, score, total_questions, correct_answers, time_taken_min, test_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (student_id, title, cat, sc, totq, corr, mins, (today - timedelta(days=d_ago)).isoformat()),
        )

    goals = [
        ("30-Day LeetCode DP Streak Challenge", "DSA", "LeetCode", "Dynamic Programming", "Solve 1 Medium DP problem daily", 30, (today - timedelta(days=10)).isoformat(), 1, 30, 9, "days", (today + timedelta(days=19)).isoformat(), "Active", "daily_checkins"),
        ("60-Day CodeChef Speed & Logic Prep", "Aptitude", "CodeChef", "Logical Reasoning", "Solve 2 timed CodeChef practice problems", 60, (today - timedelta(days=6)).isoformat(), 1, 60, 5, "days", (today + timedelta(days=53)).isoformat(), "Active", "daily_checkins"),
        ("Solve 300 Total DSA Problems (Synced + Logged)", "DSA", "Any", "General", "Solve 3 DSA problems across platforms", 30, (today - timedelta(days=5)).isoformat(), 1, 300, 253, "problems", (today + timedelta(days=25)).isoformat(), "Active", ""),
        ("Complete 8 Mock Interviews Before Drives", "Mock Interview", "LeetCode", "System Design", "Review 1 mock question daily", 30, today.isoformat(), 1, 8, 5, "interviews", (today + timedelta(days=30)).isoformat(), "Active", "mock_count"),
        ("Reach 85% Average in Aptitude Tests", "Aptitude", "CodeChef", "Quantitative", "Practice 10 aptitude Qs daily", 30, today.isoformat(), 1, 85, 78, "%", (today + timedelta(days=20)).isoformat(), "Active", "aptitude_avg"),
        ("Ship 3 Portfolio Projects with Live Demos", "Projects", "GitHub", "General", "Push 1 meaningful commit daily", 30, today.isoformat(), 1, 3, 2, "projects", (today + timedelta(days=14)).isoformat(), "Active", "projects_completed"),
    ]
    goal_ids = []
    for title, cat, plat, topic, dtask, dur, sdate, rem, tv, cv, unit, dl, st, auto_m in goals:
        g_cur = conn.execute(
            """
            INSERT INTO goals (
                student_id, title, category, platform, topic, daily_task,
                duration_days, start_date, reminder_enabled, target_value,
                current_value, unit, deadline, status, auto_metric
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (student_id, title, cat, plat, topic, dtask, dur, sdate, rem, tv, cv, unit, dl, st, auto_m),
        )
        goal_ids.append(g_cur.lastrowid)

    # Seed daily calendar ticks for the first two streak challenge goals (leave today unticked to show reminder!)
    if len(goal_ids) >= 2:
        for d_ago in range(1, 11):
            if d_ago == 4:
                continue  # 1 missed day to demonstrate missed-day marker
            conn.execute(
                """
                INSERT INTO goal_daily_logs (goal_id, student_id, log_date, completed, notes)
                VALUES (?, ?, ?, 1, ?)
                """,
                (goal_ids[0], student_id, (today - timedelta(days=d_ago)).isoformat(), "Completed daily DP task"),
            )
        for d_ago in range(1, 7):
            if d_ago == 3:
                continue
            conn.execute(
                """
                INSERT INTO goal_daily_logs (goal_id, student_id, log_date, completed, notes)
                VALUES (?, ?, ?, 1, ?)
                """,
                (goal_ids[1], student_id, (today - timedelta(days=d_ago)).isoformat(), "Completed CodeChef timed drill"),
            )
