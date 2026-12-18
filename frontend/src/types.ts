export interface StudentProfile {
  id: number;
  name: string;
  email: string;
  college: string;
  branch: string;
  graduation_year: number;
  cgpa: number;
  target_roles: string[];
  target_companies: string[];
  leetcode_username: string;
  hackerrank_username: string;
  codeforces_username: string;
  github_username: string;
  codechef_username: string;
  gfg_username: string;
  bio: string;
  created_at: string;
}

export interface PlatformProfile {
  id: number;
  platform: 'leetcode' | 'hackerrank' | 'codeforces' | 'github' | 'codechef' | 'gfg';
  username: string;
  status: 'synced' | 'partial' | 'error' | 'manual';
  status_message: string;
  total_solved: number;
  easy_solved: number;
  medium_solved: number;
  hard_solved: number;
  rating: number;
  rank_label: string;
  badges_count: number;
  raw_data: {
    realName?: string;
    avatarUrl?: string;
    streak?: number;
    totalActiveDays?: number;
    topics?: Array<{ topic: string; solved: number }>;
    recentSubmissions?: Array<{
      title: string;
      titleSlug?: string;
      timestamp?: string;
      rating?: number;
      tags?: string[];
      category?: string;
      url?: string;
    }>;
    badges?: Array<{ name: string; stars: number; solved?: number }>;
    topLanguages?: Array<{ language: string; repos: number }>;
    repos?: Array<{
      name: string;
      description: string;
      language: string;
      stars: number;
      url: string;
      homepage?: string;
    }>;
    note?: string;
  };
  last_synced_at: string;
}

export interface DsaProblem {
  id: number;
  title: string;
  platform: string;
  topic: string;
  difficulty: 'Easy' | 'Medium' | 'Hard';
  status: 'Solved' | 'Revisit' | 'In Progress';
  problem_url: string;
  notes: string;
  time_spent_min: number;
  solved_at: string;
}

export interface ProjectItem {
  id: number;
  title: string;
  description: string;
  tech_stack: string[];
  github_url: string;
  live_url: string;
  status: 'Completed' | 'In Progress' | 'Planned';
  highlights: string;
  source: string;
  stars: number;
  updated_at: string;
}

export interface SkillItem {
  id: number;
  name: string;
  category: string;
  proficiency: number;
  target_proficiency: number;
  verified_via: string;
}

export interface MockInterview {
  id: number;
  title: string;
  round_type: string;
  company_target: string;
  interviewer: string;
  score: number;
  max_score: number;
  communication_score: number;
  problem_solving_score: number;
  strengths: string;
  areas_to_improve: string;
  interview_date: string;
}

export interface AptitudeLog {
  id: number;
  title: string;
  category: string;
  score: number;
  total_questions: number;
  correct_answers: number;
  time_taken_min: number;
  test_date: string;
}

export interface GoalDailyLog {
  completed: boolean;
  notes: string;
}

export interface GoalItem {
  id: number;
  title: string;
  category: string;
  platform: string;
  topic: string;
  daily_task: string;
  duration_days: number;
  start_date: string;
  end_date: string;
  reminder_enabled: boolean;
  target_value: number;
  current_value: number;
  unit: string;
  deadline: string;
  status: 'Active' | 'Completed' | 'Paused';
  auto_metric: string;
  progress_pct: number;
  completed_days: number;
  missed_days: number;
  current_streak: number;
  longest_streak: number;
  today_completed: boolean;
  reminder_message: string;
  daily_logs: Record<string, GoalDailyLog>;
}

export interface AnalyticsData {
  readiness_score: number;
  readiness_breakdown: {
    coding_volume: number;
    topic_coverage: number;
    projects_and_skills: number;
    mock_interviews: number;
    aptitude: number;
  };
  summary: {
    synced_problems_total: number;
    synced_easy: number;
    synced_medium: number;
    synced_hard: number;
    logged_dsa_total: number;
    logged_dsa_solved: number;
    revisit_count: number;
    github_repos: number;
    projects_total: number;
    projects_completed: number;
    avg_skill_proficiency: number;
    mock_count: number;
    avg_mock_score: number;
    aptitude_count: number;
    avg_aptitude_score: number;
    active_goals: number;
    completed_goals: number;
  };
  platforms: Array<{
    platform: string;
    username: string;
    status: string;
    total_solved: number;
    easy_solved: number;
    medium_solved: number;
    hard_solved: number;
    rating: number;
    rank_label: string;
    badges_count: number;
    last_synced_at: string;
  }>;
  topic_progress: Array<{
    topic: string;
    synced_count: number;
    logged_count: number;
    total_count: number;
    benchmark: number;
    mastery_pct: number;
    revisit_count: number;
    needs_attention: boolean;
  }>;
  weak_skills: Array<{
    name: string;
    category: string;
    proficiency: number;
    target: number;
    gap: number;
  }>;
  mock_trend: Array<{
    label: string;
    title: string;
    round_type: string;
    score: number;
    communication: number;
    problem_solving: number;
  }>;
  aptitude_categories: Array<{
    category: string;
    avg_score: number;
    attempts: number;
  }>;
  aptitude_trend: Array<{
    label: string;
    title: string;
    category: string;
    score: number;
  }>;
  recommendations: Array<{
    area: string;
    severity: 'high' | 'medium';
    detail: string;
    action: string;
  }>;
  platform_benchmarks?: {
    interview_benchmarks: Array<{
      platform: string;
      label: string;
      username: string;
      score: number;
      problem_solving_score: number;
      round_type: string;
      basis: string;
    }>;
    aptitude_benchmarks: Array<{
      platform: string;
      label: string;
      username: string;
      category: string;
      score: number;
      basis: string;
    }>;
  };
  goal_reminders?: Array<{
    goal_id: number;
    title: string;
    platform: string;
    topic: string;
    current_streak: number;
    missed_days: number;
    message: string;
  }>;
}
