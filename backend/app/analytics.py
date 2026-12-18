"""Analytics and placement readiness computation engine."""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from datetime import date, timedelta
from typing import Any, Dict, List

TOPIC_BENCHMARKS: Dict[str, int] = {
    "Arrays & Hashing": 150,
    "Strings": 100,
    "Two Pointers": 60,
    "Sliding Window": 45,
    "Stack & Queue": 55,
    "Binary Search": 60,
    "Linked List": 45,
    "Trees": 80,
    "Graphs": 75,
    "Dynamic Programming": 90,
    "Greedy": 70,
    "Backtracking": 45,
    "Bit Manipulation": 40,
    "Math & Number Theory": 80,
    "Sorting": 70,
    "Heap / Priority Queue": 45,
    "SQL": 60,
}
DEFAULT_TOPIC_BENCHMARK = 60


def compute_platform_benchmarks(platforms: List[sqlite3.Row]) -> Dict[str, Any]:
    """Derive mock interview & aptitude performance benchmarks from LeetCode, CodeChef, and GFG."""
    by_plat = {row["platform"]: row for row in platforms}
    interview_benchmarks: List[Dict[str, Any]] = []
    aptitude_benchmarks: List[Dict[str, Any]] = []

    lc = by_plat.get("leetcode")
    if lc and int(lc["total_solved"] or 0) > 0:
        raw_lc = json.loads(lc["raw_json"] or "{}")
        easy = int(lc["easy_solved"] or 0)
        medium = int(lc["medium_solved"] or 0)
        hard = int(lc["hard_solved"] or 0)
        total = int(lc["total_solved"] or 0)
        rating = int(lc["rating"] or 0)
        streak = int(raw_lc.get("streak") or 0)

        depth_pts = min(65.0, easy * 0.14 + medium * 0.45 + hard * 1.15)
        contest_pts = min(25.0, max(0, rating - 1200) / 30.0) if rating > 0 else min(15.0, total * 0.08)
        streak_pts = min(10.0, streak * 0.45)
        lc_score = min(98, max(25, round(depth_pts + contest_pts + streak_pts)))

        interview_benchmarks.append(
            {
                "platform": "leetcode",
                "label": "LeetCode DSA Interview Readiness",
                "username": lc["username"],
                "score": lc_score,
                "problem_solving_score": min(99, lc_score + 2),
                "round_type": "DSA",
                "basis": f"{total} solved ({medium} Med, {hard} Hard)"
                + (f", Contest Rating {rating}" if rating > 0 else ""),
            }
        )

    gfg = by_plat.get("gfg")
    if gfg and int(gfg["total_solved"] or 0) > 0:
        raw_gfg = json.loads(gfg["raw_json"] or "{}")
        total = int(gfg["total_solved"] or 0)
        easy = int(gfg["easy_solved"] or 0)
        medium = int(gfg["medium_solved"] or 0)
        hard = int(gfg["hard_solved"] or 0)
        coding_score = int(raw_gfg.get("codingScore") or gfg["rating"] or 0)
        pod_streak = int(raw_gfg.get("podStreak") or 0)

        gfg_interview_score = min(
            98,
            max(
                25,
                round(min(55.0, total * 0.32) + min(25.0, coding_score / 25.0) + min(18.0, medium * 0.28 + hard * 0.7)),
            ),
        )
        gfg_aptitude_score = min(
            98,
            max(
                30,
                round(min(50.0, easy * 0.45 + medium * 0.35) + min(30.0, coding_score / 20.0) + min(15.0, pod_streak * 0.5)),
            ),
        )

        interview_benchmarks.append(
            {
                "platform": "gfg",
                "label": "GeeksforGeeks Coding Round Readiness",
                "username": gfg["username"],
                "score": gfg_interview_score,
                "problem_solving_score": gfg_interview_score,
                "round_type": "Core CS",
                "basis": f"{total} solved, Coding Score {coding_score}"
                + (f", POTD Streak {pod_streak}d" if pod_streak > 0 else ""),
            }
        )
        aptitude_benchmarks.append(
            {
                "platform": "gfg",
                "label": "GeeksforGeeks Coding & Fundamentals Aptitude",
                "username": gfg["username"],
                "category": "Quantitative",
                "score": gfg_aptitude_score,
                "basis": f"{easy} Easy/Basic + {medium} Medium solved on GFG",
            }
        )

    cc = by_plat.get("codechef")
    if cc and (int(cc["total_solved"] or 0) > 0 or int(cc["rating"] or 0) > 0):
        raw_cc = json.loads(cc["raw_json"] or "{}")
        total = int(cc["total_solved"] or 0)
        rating = int(cc["rating"] or 0)
        contests = int(raw_cc.get("contestsAttended") or 0)

        cc_apt_score = min(
            98,
            max(
                28,
                round(
                    min(50.0, max(0, rating - 1000) / 22.0)
                    + min(30.0, total * 0.28)
                    + min(18.0, contests * 1.4)
                ),
            ),
        )
        aptitude_benchmarks.append(
            {
                "platform": "codechef",
                "label": "CodeChef Contest Speed & Logical Aptitude",
                "username": cc["username"],
                "category": "Logical Reasoning",
                "score": cc_apt_score,
                "basis": f"Rating {rating} ({cc['rank_label']}), {total} solved, {contests} contests",
            }
        )

    return {
        "interview_benchmarks": interview_benchmarks,
        "aptitude_benchmarks": aptitude_benchmarks,
    }


def compute_goal_streak_and_logs(conn: sqlite3.Connection, goal_row: sqlite3.Row) -> Dict[str, Any]:
    """Compute daily calendar logs, current/longest streak, missed days, and reminder alerts for a goal."""
    today = date.today()
    raw_start = (goal_row["start_date"] or "").strip() if "start_date" in goal_row.keys() else ""
    try:
        start_dt = date.fromisoformat(raw_start) if raw_start else today
    except ValueError:
        start_dt = today

    duration_days = max(1, int(goal_row["duration_days"] or 30)) if "duration_days" in goal_row.keys() else 30
    end_dt = start_dt + timedelta(days=duration_days - 1)

    rows = conn.execute(
        "SELECT log_date, completed, notes FROM goal_daily_logs WHERE goal_id = ? ORDER BY log_date ASC",
        (goal_row["id"],),
    ).fetchall()

    daily_logs: Dict[str, Dict[str, Any]] = {}
    completed_dates = set()
    for r in rows:
        is_done = bool(r["completed"])
        daily_logs[r["log_date"]] = {"completed": is_done, "notes": r["notes"] or ""}
        if is_done:
            try:
                completed_dates.add(date.fromisoformat(r["log_date"]))
            except ValueError:
                pass

    today_completed = today in completed_dates

    # Current streak: consecutive days ending today or yesterday
    current_streak = 0
    cursor = today if today in completed_dates else (today - timedelta(days=1))
    while cursor in completed_dates:
        current_streak += 1
        cursor -= timedelta(days=1)

    # Longest streak
    longest_streak = 0
    if completed_dates:
        sorted_dates = sorted(completed_dates)
        run = 1
        longest_streak = 1
        for idx in range(1, len(sorted_dates)):
            if sorted_dates[idx] == sorted_dates[idx - 1] + timedelta(days=1):
                run += 1
                if run > longest_streak:
                    longest_streak = run
            else:
                run = 1

    # Missed days strictly before today within [start_dt, end_dt]
    missed_days = 0
    check_end = min(today - timedelta(days=1), end_dt)
    if start_dt <= check_end:
        d = start_dt
        while d <= check_end:
            if d not in completed_dates:
                missed_days += 1
            d += timedelta(days=1)

    reminder_enabled = bool(goal_row["reminder_enabled"]) if "reminder_enabled" in goal_row.keys() else True
    platform = goal_row["platform"] if "platform" in goal_row.keys() else "Any"
    topic = goal_row["topic"] if "topic" in goal_row.keys() else "General"
    daily_task = goal_row["daily_task"] if "daily_task" in goal_row.keys() else ""

    reminder_message = ""
    if goal_row["status"] == "Active" and reminder_enabled and start_dt <= today <= end_dt and not today_completed:
        context_label = f"{platform} ({topic})" if platform != "Any" else topic
        task_hint = f" — \"{daily_task}\"" if daily_task else ""
        if current_streak > 0:
            reminder_message = (
                f"Reminder: Today's {context_label} task{task_hint} is pending. "
                f"Complete it today to maintain your {current_streak}-day streak!"
            )
        elif missed_days > 0:
            reminder_message = (
                f"Reminder: {missed_days} missed day(s) on {context_label}{task_hint}. "
                "Complete today's task to rebuild your streak!"
            )
        else:
            reminder_message = f"Daily Reminder: Today's {context_label} task{task_hint} is waiting."

    return {
        "start_date": start_dt.isoformat(),
        "end_date": end_dt.isoformat(),
        "duration_days": duration_days,
        "completed_days": len(completed_dates),
        "missed_days": missed_days,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "today_completed": today_completed,
        "reminder_enabled": reminder_enabled,
        "reminder_message": reminder_message,
        "daily_logs": daily_logs,
    }


def compute_analytics(conn: sqlite3.Connection, student_id: int) -> Dict[str, Any]:
    """Aggregate external platform profiles, DSA logs, projects, skills, mocks, and aptitude."""
    platforms = conn.execute(
        "SELECT * FROM platform_profiles WHERE student_id = ? ORDER BY platform",
        (student_id,),
    ).fetchall()
    dsa_logs = conn.execute(
        "SELECT * FROM dsa_problems WHERE student_id = ? ORDER BY solved_at DESC, id DESC",
        (student_id,),
    ).fetchall()
    projects = conn.execute(
        "SELECT * FROM projects WHERE student_id = ?", (student_id,)
    ).fetchall()
    skills = conn.execute(
        "SELECT * FROM skills WHERE student_id = ?", (student_id,)
    ).fetchall()
    mocks = conn.execute(
        "SELECT * FROM mock_interviews WHERE student_id = ? ORDER BY interview_date ASC, id ASC",
        (student_id,),
    ).fetchall()
    aptitude = conn.execute(
        "SELECT * FROM aptitude_logs WHERE student_id = ? ORDER BY test_date ASC, id ASC",
        (student_id,),
    ).fetchall()
    goals = conn.execute(
        "SELECT * FROM goals WHERE student_id = ? ORDER BY id DESC", (student_id,)
    ).fetchall()

    # 1. External Coding Platforms Aggregation (exclude GitHub from coding problem totals)
    coding_easy = coding_medium = coding_hard = coding_total = 0
    platform_breakdown: List[Dict[str, Any]] = []
    topic_from_platforms: Dict[str, int] = defaultdict(int)
    github_repos_count = 0

    for row in platforms:
        raw = json.loads(row["raw_json"] or "{}")
        plat = row["platform"]
        if plat == "github":
            github_repos_count = int(row["total_solved"] or 0)
        else:
            coding_total += int(row["total_solved"] or 0)
            coding_easy += int(row["easy_solved"] or 0)
            coding_medium += int(row["medium_solved"] or 0)
            coding_hard += int(row["hard_solved"] or 0)
            for item in raw.get("topics") or []:
                t_name = item.get("topic")
                if t_name:
                    topic_from_platforms[t_name] += int(item.get("solved") or 0)

        platform_breakdown.append(
            {
                "platform": plat,
                "username": row["username"],
                "status": row["status"],
                "total_solved": int(row["total_solved"] or 0),
                "easy_solved": int(row["easy_solved"] or 0),
                "medium_solved": int(row["medium_solved"] or 0),
                "hard_solved": int(row["hard_solved"] or 0),
                "rating": int(row["rating"] or 0),
                "rank_label": row["rank_label"],
                "badges_count": int(row["badges_count"] or 0),
                "last_synced_at": row["last_synced_at"],
            }
        )

    # 2. Local DSA Logs Aggregation (separate manual logs from platform-imported rows to avoid double counting)
    local_solved = 0
    revisit_count = 0
    local_easy = local_medium = local_hard = 0
    topic_manual_local: Dict[str, int] = defaultdict(int)
    topic_imported_local: Dict[str, int] = defaultdict(int)
    topic_revisit: Dict[str, int] = defaultdict(int)

    for p in dsa_logs:
        topic = p["topic"]
        is_imported = bool((p["external_key"] or "").strip())
        if p["status"] == "Solved":
            local_solved += 1
            if is_imported:
                topic_imported_local[topic] += 1
            else:
                topic_manual_local[topic] += 1
            if p["difficulty"] == "Easy":
                local_easy += 1
            elif p["difficulty"] == "Medium":
                local_medium += 1
            else:
                local_hard += 1
        elif p["status"] == "Revisit":
            revisit_count += 1
            topic_revisit[topic] += 1

    # Unified Topic Mastery (platforms + custom logged focus, without double-counting imported rows)
    all_topics = (
        set(TOPIC_BENCHMARKS.keys())
        | set(topic_from_platforms.keys())
        | set(topic_manual_local.keys())
        | set(topic_imported_local.keys())
    )
    topic_progress: List[Dict[str, Any]] = []
    for topic in sorted(all_topics):
        plat_cnt = topic_from_platforms.get(topic, 0)
        manual_cnt = topic_manual_local.get(topic, 0)
        imported_cnt = topic_imported_local.get(topic, 0)
        combined = max(plat_cnt, imported_cnt) + manual_cnt
        benchmark = TOPIC_BENCHMARKS.get(topic, DEFAULT_TOPIC_BENCHMARK)
        mastery_pct = min(100, round((combined / benchmark) * 100)) if benchmark else 0
        rev_cnt = topic_revisit.get(topic, 0)
        topic_progress.append(
            {
                "topic": topic,
                "synced_count": plat_cnt,
                "logged_count": manual_cnt + imported_cnt,
                "total_count": combined,
                "benchmark": benchmark,
                "mastery_pct": mastery_pct,
                "revisit_count": rev_cnt,
                "needs_attention": mastery_pct < 35 or rev_cnt > 0,
            }
        )
    topic_progress.sort(key=lambda t: (t["mastery_pct"], t["total_count"]), reverse=True)

    # 3. Projects & Skills
    projects_completed = sum(1 for pr in projects if pr["status"] == "Completed")
    projects_in_progress = sum(1 for pr in projects if pr["status"] == "In Progress")
    avg_skill_proficiency = (
        round(sum(s["proficiency"] for s in skills) / len(skills), 1) if skills else 0.0
    )
    weak_skills = [
        {
            "name": s["name"],
            "category": s["category"],
            "proficiency": s["proficiency"],
            "target": s["target_proficiency"],
            "gap": max(0, s["target_proficiency"] - s["proficiency"]),
        }
        for s in skills
        if s["proficiency"] < s["target_proficiency"] - 10
    ]
    weak_skills.sort(key=lambda x: x["gap"], reverse=True)

    # 4. Mock Interviews
    mock_scores = [round((m["score"] / m["max_score"]) * 100, 1) for m in mocks if m["max_score"] > 0]
    avg_mock_score = round(sum(mock_scores) / len(mock_scores), 1) if mock_scores else 0.0
    mock_trend = [
        {
            "label": m["interview_date"],
            "title": m["title"],
            "round_type": m["round_type"],
            "score": round((m["score"] / m["max_score"]) * 100, 1),
            "communication": round(m["communication_score"], 1),
            "problem_solving": round(m["problem_solving_score"], 1),
        }
        for m in mocks
    ]

    # 5. Aptitude Performance
    apt_scores = [round(a["score"], 1) for a in aptitude]
    avg_aptitude_score = round(sum(apt_scores) / len(apt_scores), 1) if apt_scores else 0.0
    apt_by_cat: Dict[str, List[float]] = defaultdict(list)
    for a in aptitude:
        apt_by_cat[a["category"]].append(float(a["score"]))
    aptitude_categories = [
        {
            "category": cat,
            "avg_score": round(sum(vals) / len(vals), 1),
            "attempts": len(vals),
        }
        for cat, vals in apt_by_cat.items()
    ]
    aptitude_categories.sort(key=lambda x: x["avg_score"])

    # 6. Placement Readiness Score (0 - 100)
    combined_coding_total = coding_total if coding_total > 0 else local_solved
    dsa_volume_score = min(100.0, (combined_coding_total / 300.0) * 100.0)
    core_topics = [t for t in topic_progress if t["topic"] in TOPIC_BENCHMARKS]
    topic_coverage_score = (
        sum(t["mastery_pct"] for t in core_topics) / len(core_topics)
        if core_topics
        else 0.0
    )
    project_score = min(100.0, projects_completed * 30.0 + projects_in_progress * 12.0)
    portfolio_score = (project_score * 0.55) + (avg_skill_proficiency * 0.45)

    readiness_score = round(
        (dsa_volume_score * 0.35)
        + (topic_coverage_score * 0.15)
        + (portfolio_score * 0.20)
        + (avg_mock_score * 0.15)
        + (avg_aptitude_score * 0.15),
        1,
    )

    # 7. Weak Areas & Actionable Recommendations
    recommendations: List[Dict[str, str]] = []

    weak_topics = [t for t in topic_progress if t["topic"] in TOPIC_BENCHMARKS and t["mastery_pct"] < 55]
    weak_topics.sort(key=lambda t: t["mastery_pct"])
    if weak_topics:
        top_w = weak_topics[0]
        recommendations.append(
            {
                "area": f"DSA Topic: {top_w['topic']}",
                "severity": "high" if top_w["mastery_pct"] < 35 else "medium",
                "detail": f"Currently at {top_w['mastery_pct']}% of target ({top_w['total_count']}/{top_w['benchmark']} problems).",
                "action": f"Solve 5 focused {top_w['topic']} medium problems this week.",
            }
        )

    if revisit_count > 0:
        recommendations.append(
            {
                "area": "DSA Revisit Queue",
                "severity": "medium",
                "detail": f"You have {revisit_count} problem(s) flagged as 'Revisit' in your tracker.",
                "action": "Re-solve flagged problems without looking at solutions to lock in patterns.",
            }
        )

    if aptitude_categories and aptitude_categories[0]["avg_score"] < 75:
        weak_apt = aptitude_categories[0]
        recommendations.append(
            {
                "area": f"Aptitude: {weak_apt['category']}",
                "severity": "high" if weak_apt["avg_score"] < 65 else "medium",
                "detail": f"Average score is {weak_apt['avg_score']}% across {weak_apt['attempts']} test(s).",
                "action": f"Take 2 timed {weak_apt['category']} drills targeting >80% accuracy.",
            }
        )

    if weak_skills:
        ws = weak_skills[0]
        recommendations.append(
            {
                "area": f"Skill Gap: {ws['name']}",
                "severity": "medium",
                "detail": f"Self-rated at {ws['proficiency']}% vs your {ws['target']}% target.",
                "action": f"Schedule focused revision or build a mini-artifact using {ws['name']}.",
            }
        )

    if not mocks or avg_mock_score < 75:
        recommendations.append(
            {
                "area": "Mock Interview Readiness",
                "severity": "medium",
                "detail": (
                    "No mock interviews logged yet."
                    if not mocks
                    else f"Mock interview average is {avg_mock_score}% across {len(mocks)} session(s)."
                ),
                "action": "Book a peer/mentor mock round and record structured improvement notes.",
            }
        )

    # 8. Goals summary with live auto-metrics & daily streak reminders
    active_goals = 0
    completed_goals = 0
    goal_reminders: List[Dict[str, Any]] = []
    for g in goals:
        streak_info = compute_goal_streak_and_logs(conn, g)
        val = float(g["current_value"])
        am = g["auto_metric"]
        if am == "dsa_total":
            val = float(combined_coding_total)
        elif am == "mock_count":
            val = float(len(mocks))
        elif am == "aptitude_avg":
            val = float(avg_aptitude_score)
        elif am == "projects_completed":
            val = float(projects_completed)
        elif am == "daily_checkins":
            val = float(streak_info["completed_days"])

        if g["status"] == "Completed" or val >= float(g["target_value"]):
            completed_goals += 1
        elif g["status"] == "Active":
            active_goals += 1
            if streak_info["reminder_message"]:
                goal_reminders.append(
                    {
                        "goal_id": g["id"],
                        "title": g["title"],
                        "platform": g["platform"] if "platform" in g.keys() else "Any",
                        "topic": g["topic"] if "topic" in g.keys() else "General",
                        "current_streak": streak_info["current_streak"],
                        "missed_days": streak_info["missed_days"],
                        "message": streak_info["reminder_message"],
                    }
                )

    platform_benchmarks = compute_platform_benchmarks(platforms)

    return {
        "readiness_score": readiness_score,
        "readiness_breakdown": {
            "coding_volume": round(dsa_volume_score, 1),
            "topic_coverage": round(topic_coverage_score, 1),
            "projects_and_skills": round(portfolio_score, 1),
            "mock_interviews": round(avg_mock_score, 1),
            "aptitude": round(avg_aptitude_score, 1),
        },
        "summary": {
            "synced_problems_total": coding_total,
            "synced_easy": coding_easy,
            "synced_medium": coding_medium,
            "synced_hard": coding_hard,
            "logged_dsa_total": len(dsa_logs),
            "logged_dsa_solved": local_solved,
            "revisit_count": revisit_count,
            "github_repos": github_repos_count,
            "projects_total": len(projects),
            "projects_completed": projects_completed,
            "avg_skill_proficiency": avg_skill_proficiency,
            "mock_count": len(mocks),
            "avg_mock_score": avg_mock_score,
            "aptitude_count": len(aptitude),
            "avg_aptitude_score": avg_aptitude_score,
            "active_goals": active_goals,
            "completed_goals": completed_goals,
        },
        "platforms": platform_breakdown,
        "topic_progress": topic_progress,
        "weak_skills": weak_skills,
        "mock_trend": mock_trend,
        "aptitude_categories": aptitude_categories,
        "aptitude_trend": [
            {"label": a["test_date"], "title": a["title"], "category": a["category"], "score": round(a["score"], 1)}
            for a in aptitude
        ],
        "recommendations": recommendations[:5],
        "platform_benchmarks": platform_benchmarks,
        "goal_reminders": goal_reminders,
    }
