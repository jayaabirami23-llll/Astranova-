"""Pydantic request and response schemas for the Placement Prep API."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=4, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)
    college: str = ""
    branch: str = ""
    graduation_year: int = 2027


class LoginRequest(BaseModel):
    email: str
    password: str


class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    college: Optional[str] = None
    branch: Optional[str] = None
    graduation_year: Optional[int] = None
    cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    target_roles: Optional[List[str]] = None
    target_companies: Optional[List[str]] = None
    leetcode_username: Optional[str] = None
    hackerrank_username: Optional[str] = None
    codeforces_username: Optional[str] = None
    github_username: Optional[str] = None
    codechef_username: Optional[str] = None
    gfg_username: Optional[str] = None
    bio: Optional[str] = None


class PlatformSyncRequest(BaseModel):
    platform: str = Field(..., pattern="^(leetcode|hackerrank|codeforces|github|codechef|gfg|all)$")
    username: Optional[str] = None


class PlatformManualUpdate(BaseModel):
    username: str = ""
    total_solved: int = Field(default=0, ge=0)
    easy_solved: int = Field(default=0, ge=0)
    medium_solved: int = Field(default=0, ge=0)
    hard_solved: int = Field(default=0, ge=0)
    rating: int = Field(default=0, ge=0)
    rank_label: str = ""
    badges_count: int = Field(default=0, ge=0)
    notes: str = ""


class ImportGithubReposRequest(BaseModel):
    repo_names: List[str] = Field(default_factory=list)


class DsaProblemCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    platform: str = "LeetCode"
    topic: str = "Arrays & Hashing"
    difficulty: str = Field(default="Medium", pattern="^(Easy|Medium|Hard)$")
    status: str = Field(default="Solved", pattern="^(Solved|Revisit|In Progress)$")
    problem_url: str = ""
    notes: str = ""
    time_spent_min: int = Field(default=20, ge=0)
    solved_at: Optional[str] = None


class DsaProblemUpdate(BaseModel):
    title: Optional[str] = None
    platform: Optional[str] = None
    topic: Optional[str] = None
    difficulty: Optional[str] = None
    status: Optional[str] = None
    problem_url: Optional[str] = None
    notes: Optional[str] = None
    time_spent_min: Optional[int] = None
    solved_at: Optional[str] = None


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=180)
    description: str = ""
    tech_stack: List[str] = Field(default_factory=list)
    github_url: str = ""
    live_url: str = ""
    status: str = Field(default="In Progress", pattern="^(Completed|In Progress|Planned)$")
    highlights: str = ""


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tech_stack: Optional[List[str]] = None
    github_url: Optional[str] = None
    live_url: Optional[str] = None
    status: Optional[str] = None
    highlights: Optional[str] = None


class SkillCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    category: str = "Language"
    proficiency: int = Field(default=60, ge=0, le=100)
    target_proficiency: int = Field(default=85, ge=0, le=100)
    verified_via: str = ""


class SkillUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    proficiency: Optional[int] = Field(default=None, ge=0, le=100)
    target_proficiency: Optional[int] = Field(default=None, ge=0, le=100)
    verified_via: Optional[str] = None


class MockInterviewCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=180)
    round_type: str = "DSA"
    company_target: str = ""
    interviewer: str = ""
    score: float = Field(..., ge=0, le=100)
    max_score: float = Field(default=100, gt=0)
    communication_score: float = Field(default=75, ge=0, le=100)
    problem_solving_score: float = Field(default=75, ge=0, le=100)
    strengths: str = ""
    areas_to_improve: str = ""
    interview_date: Optional[str] = None


class AptitudeLogCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=180)
    category: str = "Quantitative"
    total_questions: int = Field(..., gt=0)
    correct_answers: int = Field(..., ge=0)
    time_taken_min: int = Field(default=30, ge=0)
    score: Optional[float] = Field(default=None, ge=0, le=100)
    test_date: Optional[str] = None


class GoalCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    category: str = "DSA"
    platform: str = "Any"
    topic: str = "General"
    daily_task: str = ""
    duration_days: int = Field(default=30, ge=1, le=365)
    start_date: str = ""
    reminder_enabled: bool = True
    target_value: float = Field(..., gt=0)
    current_value: float = Field(default=0, ge=0)
    unit: str = "days"
    deadline: str = ""
    status: str = Field(default="Active", pattern="^(Active|Completed|Paused)$")
    auto_metric: str = ""


class GoalUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    platform: Optional[str] = None
    topic: Optional[str] = None
    daily_task: Optional[str] = None
    duration_days: Optional[int] = Field(default=None, ge=1, le=365)
    start_date: Optional[str] = None
    reminder_enabled: Optional[bool] = None
    target_value: Optional[float] = Field(default=None, gt=0)
    current_value: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = None
    deadline: Optional[str] = None
    status: Optional[str] = None
    auto_metric: Optional[str] = None


class GoalCheckinRequest(BaseModel):
    log_date: Optional[str] = None
    completed: bool = True
    notes: str = ""
