import type {
  AnalyticsData,
  AptitudeLog,
  DsaProblem,
  GoalItem,
  MockInterview,
  PlatformProfile,
  ProjectItem,
  SkillItem,
  StudentProfile,
} from './types';

const TOKEN_KEY = 'preppulse_token';
const API_BASE = ((import.meta.env.VITE_API_BASE_URL as string | undefined) || '').replace(/\/$/, '');

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (!headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const res = await fetch(`${API_BASE}/api${path}`, { ...options, headers });
  if (res.status === 204) {
    return undefined as T;
  }
  const text = await res.text();
  let data: { detail?: string } = {};
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = {};
    }
  }
  if (!res.ok) {
    if (res.status >= 500 && !data.detail) {
      throw new Error(
        `Backend API is unreachable or returned ${res.status}. Make sure FastAPI is running on port 8000.`,
      );
    }
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data as T;
}

export const api = {
  login: (email: string, password: string) =>
    request<{ access_token: string; student: StudentProfile }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  register: (payload: {
    name: string;
    email: string;
    password: string;
    college: string;
    branch: string;
    graduation_year: number;
  }) =>
    request<{ access_token: string; student: StudentProfile }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getProfile: () => request<StudentProfile>('/profile'),
  updateProfile: (payload: Partial<StudentProfile>) =>
    request<StudentProfile>('/profile', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  getAnalytics: () => request<AnalyticsData>('/analytics'),

  getPlatforms: () => request<PlatformProfile[]>('/platforms'),
  syncPlatform: (
    platform: 'leetcode' | 'hackerrank' | 'codeforces' | 'github' | 'codechef' | 'gfg' | 'all',
    username?: string,
  ) =>
    request<{ synced: PlatformProfile[]; errors: Record<string, string> }>('/platforms/sync', {
      method: 'POST',
      body: JSON.stringify({ platform, username }),
    }),
  syncInterviewAptitudeFromPlatforms: () =>
    request<{ synced_mocks: number; synced_aptitude: number }>('/platforms/sync-interview-aptitude', {
      method: 'POST',
    }),
  updatePlatformManual: (
    platform: string,
    payload: {
      username: string;
      total_solved: number;
      easy_solved: number;
      medium_solved: number;
      hard_solved: number;
      rating: number;
      rank_label: string;
      badges_count: number;
      notes?: string;
    },
  ) =>
    request<PlatformProfile>(`/platforms/${platform}/manual`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  importGithubRepos: (repo_names: string[] = []) =>
    request<{ imported_count: number }>('/platforms/github/import', {
      method: 'POST',
      body: JSON.stringify({ repo_names }),
    }),
  importRecentProblems: (platform: string) =>
    request<{ imported_count: number; updated_count?: number }>(`/platforms/${platform}/import-recent`, {
      method: 'POST',
    }),

  listDsa: (params?: { topic?: string; difficulty?: string; status?: string; search?: string }) => {
    const qs = new URLSearchParams();
    if (params?.topic && params.topic !== 'All') qs.set('topic', params.topic);
    if (params?.difficulty && params.difficulty !== 'All') qs.set('difficulty', params.difficulty);
    if (params?.status && params.status !== 'All') qs.set('status', params.status);
    if (params?.search) qs.set('search', params.search);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<DsaProblem[]>(`/dsa${suffix}`);
  },
  createDsa: (payload: Omit<DsaProblem, 'id'>) =>
    request<DsaProblem>('/dsa', { method: 'POST', body: JSON.stringify(payload) }),
  updateDsa: (id: number, payload: Partial<DsaProblem>) =>
    request<DsaProblem>(`/dsa/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteDsa: (id: number) => request<void>(`/dsa/${id}`, { method: 'DELETE' }),

  listProjects: () => request<ProjectItem[]>('/projects'),
  createProject: (payload: Omit<ProjectItem, 'id' | 'source' | 'stars' | 'updated_at'>) =>
    request<ProjectItem>('/projects', { method: 'POST', body: JSON.stringify(payload) }),
  updateProject: (id: number, payload: Partial<ProjectItem>) =>
    request<ProjectItem>(`/projects/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteProject: (id: number) => request<void>(`/projects/${id}`, { method: 'DELETE' }),

  listSkills: () => request<SkillItem[]>('/skills'),
  createSkill: (payload: Omit<SkillItem, 'id'>) =>
    request<SkillItem>('/skills', { method: 'POST', body: JSON.stringify(payload) }),
  updateSkill: (id: number, payload: Partial<SkillItem>) =>
    request<SkillItem>(`/skills/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteSkill: (id: number) => request<void>(`/skills/${id}`, { method: 'DELETE' }),

  listMocks: () => request<MockInterview[]>('/mocks'),
  createMock: (payload: Omit<MockInterview, 'id'>) =>
    request<MockInterview>('/mocks', { method: 'POST', body: JSON.stringify(payload) }),
  deleteMock: (id: number) => request<void>(`/mocks/${id}`, { method: 'DELETE' }),

  listAptitude: () => request<AptitudeLog[]>('/aptitude'),
  createAptitude: (payload: {
    title: string;
    category: string;
    total_questions: number;
    correct_answers: number;
    time_taken_min: number;
    test_date?: string;
  }) => request<AptitudeLog>('/aptitude', { method: 'POST', body: JSON.stringify(payload) }),
  deleteAptitude: (id: number) => request<void>(`/aptitude/${id}`, { method: 'DELETE' }),

  listGoals: () => request<GoalItem[]>('/goals'),
  createGoal: (payload: {
    title: string;
    category: string;
    platform: string;
    topic: string;
    daily_task: string;
    duration_days: number;
    start_date: string;
    reminder_enabled: boolean;
    target_value: number;
    current_value: number;
    unit: string;
    deadline: string;
    status: 'Active' | 'Completed' | 'Paused';
    auto_metric: string;
  }) => request<GoalItem>('/goals', { method: 'POST', body: JSON.stringify(payload) }),
  updateGoal: (id: number, payload: Partial<GoalItem>) =>
    request<GoalItem>(`/goals/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  checkinGoal: (id: number, payload: { log_date?: string; completed: boolean; notes?: string }) =>
    request<GoalItem>(`/goals/${id}/checkin`, { method: 'POST', body: JSON.stringify(payload) }),
  deleteGoal: (id: number) => request<void>(`/goals/${id}`, { method: 'DELETE' }),
};
