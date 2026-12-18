"""API and platform sync integration tests for PrepPulse backend."""

from __future__ import annotations

import asyncio
import os
import tempfile
from pathlib import Path
from typing import Any, Dict

import httpx
import pytest

# Point tests to an isolated temporary SQLite database
_TMP_DIR = tempfile.TemporaryDirectory()
os.environ["PLACEMENT_DB_PATH"] = str(Path(_TMP_DIR.name) / "test_placement.db")

from app import platform_sync  # noqa: E402
from app.db import init_db  # noqa: E402
from app.main import app  # noqa: E402

init_db()


def _auth_headers(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _run(coro: Any) -> Any:
    return asyncio.run(coro)


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


def test_demo_login_and_analytics() -> None:
    async def scenario() -> None:
        async with _client() as client:
            res = await client.post(
                "/api/auth/login",
                json={"email": "demo@placementprep.dev", "password": "Demo@123"},
            )
            assert res.status_code == 200
            data = res.json()
            assert "access_token" in data
            assert data["student"]["name"] == "Aarav Sharma"

            headers = _auth_headers(data["access_token"])
            ana = await client.get("/api/analytics", headers=headers)
            assert ana.status_code == 200
            payload = ana.json()
            assert payload["readiness_score"] > 50
            assert payload["summary"]["synced_problems_total"] > 0
            assert len(payload["topic_progress"]) >= 10
            assert len(payload["platforms"]) == 6
            assert len(payload["platform_benchmarks"]["interview_benchmarks"]) == 2
            assert len(payload["platform_benchmarks"]["aptitude_benchmarks"]) == 2

    _run(scenario())


def test_register_new_student_and_crud_flows() -> None:
    async def scenario() -> None:
        async with _client() as client:
            reg = await client.post(
                "/api/auth/register",
                json={
                    "name": "Priya Nair",
                    "email": "priya@example.com",
                    "password": "Password123",
                    "college": "Anna University",
                    "branch": "CSE",
                    "graduation_year": 2027,
                },
            )
            assert reg.status_code == 201
            token = reg.json()["access_token"]
            headers = _auth_headers(token)

            prof = await client.put(
                "/api/profile",
                headers=headers,
                json={
                    "cgpa": 9.1,
                    "leetcode_username": "priya_lc",
                    "target_roles": ["SDE-1"],
                    "target_companies": ["Google", "Flipkart"],
                },
            )
            assert prof.status_code == 200
            assert prof.json()["cgpa"] == 9.1
            assert prof.json()["leetcode_username"] == "priya_lc"

            dsa_create = await client.post(
                "/api/dsa",
                headers=headers,
                json={
                    "title": "Binary Tree Level Order Traversal",
                    "platform": "LeetCode",
                    "topic": "Trees",
                    "difficulty": "Medium",
                    "status": "Solved",
                    "time_spent_min": 22,
                },
            )
            assert dsa_create.status_code == 201
            prob_id = dsa_create.json()["id"]

            dsa_list = await client.get("/api/dsa?topic=Trees", headers=headers)
            assert dsa_list.status_code == 200
            assert len(dsa_list.json()) == 1

            dsa_upd = await client.put(
                f"/api/dsa/{prob_id}", headers=headers, json={"status": "Revisit"}
            )
            assert dsa_upd.status_code == 200
            assert dsa_upd.json()["status"] == "Revisit"

            proj = await client.post(
                "/api/projects",
                headers=headers,
                json={
                    "title": "Campus Placement Portal",
                    "description": "Centralized prep tracker",
                    "tech_stack": ["React", "FastAPI"],
                    "status": "Completed",
                },
            )
            assert proj.status_code == 201

            sk = await client.post(
                "/api/skills",
                headers=headers,
                json={
                    "name": "FastAPI",
                    "category": "Framework",
                    "proficiency": 82,
                    "target_proficiency": 90,
                },
            )
            assert sk.status_code == 201

            mk = await client.post(
                "/api/mocks",
                headers=headers,
                json={
                    "title": "DSA Mock #1",
                    "round_type": "DSA",
                    "company_target": "Google",
                    "score": 84,
                    "communication_score": 88,
                    "problem_solving_score": 82,
                },
            )
            assert mk.status_code == 201

            apt = await client.post(
                "/api/aptitude",
                headers=headers,
                json={
                    "title": "Quant Drill",
                    "category": "Quantitative",
                    "total_questions": 20,
                    "correct_answers": 16,
                    "time_taken_min": 25,
                },
            )
            assert apt.status_code == 201
            assert apt.json()["score"] == 80.0

            goal = await client.post(
                "/api/goals",
                headers=headers,
                json={
                    "title": "Complete 2 Mocks",
                    "category": "Mock Interview",
                    "target_value": 2,
                    "unit": "interviews",
                    "auto_metric": "mock_count",
                },
            )
            assert goal.status_code == 201
            assert goal.json()["current_value"] == 1
            assert goal.json()["progress_pct"] == 50

            streak_goal = await client.post(
                "/api/goals",
                headers=headers,
                json={
                    "title": "30-Day LeetCode Trees Streak",
                    "category": "DSA",
                    "platform": "LeetCode",
                    "topic": "Trees",
                    "daily_task": "Solve 2 Tree problems",
                    "duration_days": 30,
                    "reminder_enabled": True,
                    "target_value": 30,
                    "unit": "days",
                    "auto_metric": "daily_checkins",
                },
            )
            assert streak_goal.status_code == 201
            sg_data = streak_goal.json()
            assert sg_data["platform"] == "LeetCode"
            assert sg_data["topic"] == "Trees"
            assert sg_data["today_completed"] is False
            assert "Reminder" in sg_data["reminder_message"]

            checkin = await client.post(
                f"/api/goals/{sg_data['id']}/checkin",
                headers=headers,
                json={"completed": True, "notes": "Solved 2 medium tree problems"},
            )
            assert checkin.status_code == 200
            chk_data = checkin.json()
            assert chk_data["today_completed"] is True
            assert chk_data["current_streak"] == 1
            assert chk_data["completed_days"] == 1
            assert chk_data["reminder_message"] == ""

            hr_manual = await client.put(
                "/api/platforms/hackerrank/manual",
                headers=headers,
                json={
                    "username": "priya_hr",
                    "total_solved": 45,
                    "easy_solved": 30,
                    "medium_solved": 15,
                    "hard_solved": 0,
                    "badges_count": 4,
                    "rank_label": "5★ Python",
                },
            )
            assert hr_manual.status_code == 200
            assert hr_manual.json()["status"] == "manual"
            assert hr_manual.json()["total_solved"] == 45

    _run(scenario())


def test_platform_sync_and_imports(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_lc(username: str, _client: Any) -> Dict[str, Any]:
        return {
            "platform": "leetcode",
            "username": username,
            "status": "synced",
            "status_message": "Mocked LeetCode sync",
            "total_solved": 120,
            "easy_solved": 60,
            "medium_solved": 48,
            "hard_solved": 12,
            "rating": 1620,
            "rank_label": "Global #88,120",
            "badges_count": 3,
            "raw_data": {
                "topics": [{"topic": "Graphs", "solved": 14}],
                "recentSubmissions": [
                    {
                        "title": "Number of Islands",
                        "titleSlug": "number-of-islands",
                        "timestamp": "1734480000",
                    }
                ],
            },
            "last_synced_at": "2026-12-18T04:00:00+00:00",
        }

    async def fake_gh(username: str, _client: Any) -> Dict[str, Any]:
        return {
            "platform": "github",
            "username": username,
            "status": "synced",
            "status_message": "Mocked GitHub sync",
            "total_solved": 5,
            "easy_solved": 0,
            "medium_solved": 0,
            "hard_solved": 0,
            "rating": 12,
            "rank_label": "5 Public Repos",
            "badges_count": 2,
            "raw_data": {
                "repos": [
                    {
                        "name": "dsa-visualizer",
                        "description": "Pathfinding visualizer",
                        "language": "TypeScript",
                        "stars": 12,
                        "url": "https://github.com/priya/dsa-visualizer",
                        "homepage": "",
                    }
                ]
            },
            "last_synced_at": "2026-12-18T04:00:00+00:00",
        }

    monkeypatch.setitem(platform_sync.SYNC_HANDLERS, "leetcode", fake_lc)
    monkeypatch.setitem(platform_sync.SYNC_HANDLERS, "github", fake_gh)

    async def scenario() -> None:
        async with _client() as client:
            login = await client.post(
                "/api/auth/login",
                json={"email": "priya@example.com", "password": "Password123"},
            )
            headers = _auth_headers(login.json()["access_token"])

            sync_lc_res = await client.post(
                "/api/platforms/sync",
                headers=headers,
                json={"platform": "leetcode", "username": "priya_lc"},
            )
            assert sync_lc_res.status_code == 200
            assert sync_lc_res.json()["synced"][0]["total_solved"] == 120

            imp_dsa = await client.post("/api/platforms/leetcode/import-recent", headers=headers)
            assert imp_dsa.status_code == 200
            assert imp_dsa.json()["imported_count"] == 1

            sync_gh_res = await client.post(
                "/api/platforms/sync",
                headers=headers,
                json={"platform": "github", "username": "priya_gh"},
            )
            assert sync_gh_res.status_code == 200

            imp_gh = await client.post(
                "/api/platforms/github/import",
                headers=headers,
                json={"repo_names": ["dsa-visualizer"]},
            )
            assert imp_gh.status_code == 200
            assert imp_gh.json()["imported_count"] == 1

            # Test CodeChef & GFG manual/sync + derived mock interview & aptitude sync
            cc_res = await client.put(
                "/api/platforms/codechef/manual",
                headers=headers,
                json={
                    "username": "priya_cc",
                    "total_solved": 80,
                    "easy_solved": 40,
                    "medium_solved": 30,
                    "hard_solved": 10,
                    "rating": 1620,
                    "rank_label": "3★ Coder",
                    "badges_count": 3,
                },
            )
            assert cc_res.status_code == 200

            gfg_res = await client.put(
                "/api/platforms/gfg/manual",
                headers=headers,
                json={
                    "username": "priya_gfg",
                    "total_solved": 95,
                    "easy_solved": 50,
                    "medium_solved": 35,
                    "hard_solved": 10,
                    "rating": 320,
                    "rank_label": "Coding Score 320",
                    "badges_count": 1,
                },
            )
            assert gfg_res.status_code == 200

            bench_res = await client.post("/api/platforms/sync-interview-aptitude", headers=headers)
            assert bench_res.status_code == 200
            assert bench_res.json()["synced_mocks"] == 2
            assert bench_res.json()["synced_aptitude"] == 2

    _run(scenario())
