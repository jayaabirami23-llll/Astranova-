import { useCallback, useEffect, useState } from 'react';
import {
  BarChart3,
  Code2,
  FolderGit2,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Mic,
  Target,
} from 'lucide-react';
import { api, getStoredToken, setStoredToken } from './api';
import { AuthView } from './components/AuthView';
import { DashboardView } from './components/DashboardView';
import { DsaTrackerView } from './components/DsaTrackerView';
import { GoalsProfileView } from './components/GoalsProfileView';
import { InterviewsAptitudeView } from './components/InterviewsAptitudeView';
import { PlatformsView } from './components/PlatformsView';
import { PortfolioView } from './components/PortfolioView';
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

type TabKey = 'dashboard' | 'platforms' | 'dsa' | 'portfolio' | 'interviews' | 'goals';

const NAV_ITEMS: Array<{ key: TabKey; label: string; icon: typeof LayoutDashboard }> = [
  { key: 'dashboard', label: 'Analytics Dashboard', icon: LayoutDashboard },
  { key: 'platforms', label: 'Coding Profiles Sync', icon: Code2 },
  { key: 'dsa', label: 'DSA & Topics', icon: BarChart3 },
  { key: 'portfolio', label: 'Projects & Skills', icon: FolderGit2 },
  { key: 'interviews', label: 'Mocks & Aptitude', icon: Mic },
  { key: 'goals', label: 'Goals & Profile', icon: Target },
];

export function App() {
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null);
  const [platforms, setPlatforms] = useState<PlatformProfile[]>([]);
  const [dsa, setDsa] = useState<DsaProblem[]>([]);
  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [skills, setSkills] = useState<SkillItem[]>([]);
  const [mocks, setMocks] = useState<MockInterview[]>([]);
  const [aptitude, setAptitude] = useState<AptitudeLog[]>([]);
  const [goals, setGoals] = useState<GoalItem[]>([]);

  const [tab, setTab] = useState<TabKey>('dashboard');
  const [loading, setLoading] = useState(true);
  const [syncingAll, setSyncingAll] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    const [prof, ana, plats, probs, projs, sks, mks, apts, gls] = await Promise.all([
      api.getProfile(),
      api.getAnalytics(),
      api.getPlatforms(),
      api.listDsa(),
      api.listProjects(),
      api.listSkills(),
      api.listMocks(),
      api.listAptitude(),
      api.listGoals(),
    ]);
    setProfile(prof);
    setAnalytics(ana);
    setPlatforms(plats);
    setDsa(probs);
    setProjects(projs);
    setSkills(sks);
    setMocks(mks);
    setAptitude(apts);
    setGoals(gls);
  }, []);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setLoading(false);
      return;
    }
    loadAll()
      .catch(() => {
        setStoredToken(null);
        setProfile(null);
      })
      .finally(() => setLoading(false));
  }, [loadAll]);

  async function handleLoginSuccess(student: StudentProfile) {
    setProfile(student);
    setLoading(true);
    try {
      await loadAll();
    } finally {
      setLoading(false);
    }
  }

  function handleLogout() {
    setStoredToken(null);
    setProfile(null);
    setAnalytics(null);
  }

  async function handleSyncAllFromDashboard() {
    setSyncingAll(true);
    setBanner(null);
    try {
      const res = await api.syncPlatform('all');
      await loadAll();
      const errCount = Object.keys(res.errors || {}).length;
      if (errCount > 0) {
        setBanner(
          `Synced ${res.synced.length} profile(s) with ${errCount} warning(s). Open Coding Profiles Sync for details.`,
        );
      } else {
        setBanner('All linked coding profiles synced live!');
      }
    } catch (err) {
      setBanner(err instanceof Error ? err.message : 'Sync failed.');
    } finally {
      setSyncingAll(false);
    }
  }

  if (loading) {
    return (
      <div style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', color: 'var(--text-muted)' }}>
        Loading PrepPulse workspace...
      </div>
    );
  }

  if (!profile || !analytics) {
    return <AuthView onSuccess={handleLoginSuccess} />;
  }

  const initials = profile.name
    .split(' ')
    .map((p) => p[0])
    .slice(0, 2)
    .join('')
    .toUpperCase();

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-badge">
            <GraduationCap size={20} />
          </div>
          <div>
            <div className="brand-title">PrepPulse</div>
            <div className="brand-sub">Placement Readiness Hub</div>
          </div>
        </div>

        <nav className="nav-list">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.key}
                className={`nav-btn ${tab === item.key ? 'active' : ''}`}
                onClick={() => setTab(item.key)}
              >
                <Icon size={17} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <div className="student-chip">
            <div className="avatar-circle">{initials || 'ST'}</div>
            <div style={{ minWidth: 0 }}>
              <div style={{ fontSize: '0.86rem', fontWeight: 600, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                {profile.name}
              </div>
              <div style={{ fontSize: '0.73rem', color: 'var(--text-dim)' }}>
                Readiness: {analytics.readiness_score}%
              </div>
            </div>
          </div>
          <button className="btn btn-sm" onClick={handleLogout}>
            <LogOut size={14} /> Sign Out
          </button>
        </div>
      </aside>

      <main className="main-content">
        {banner && (
          <div className="alert alert-success row-between">
            <span>{banner}</span>
            <button className="btn btn-sm" onClick={() => setBanner(null)}>
              Dismiss
            </button>
          </div>
        )}

        {tab === 'dashboard' && (
          <DashboardView
            analytics={analytics}
            syncingAll={syncingAll}
            onSyncAll={handleSyncAllFromDashboard}
            onNavigate={(next) => setTab(next as TabKey)}
          />
        )}
        {tab === 'platforms' && (
          <PlatformsView profile={profile} platforms={platforms} onRefresh={loadAll} />
        )}
        {tab === 'dsa' && <DsaTrackerView problems={dsa} analytics={analytics} onRefresh={loadAll} />}
        {tab === 'portfolio' && <PortfolioView projects={projects} skills={skills} onRefresh={loadAll} />}
        {tab === 'interviews' && (
          <InterviewsAptitudeView mocks={mocks} aptitude={aptitude} analytics={analytics} onRefresh={loadAll} />
        )}
        {tab === 'goals' && <GoalsProfileView profile={profile} goals={goals} onRefresh={loadAll} />}
      </main>
    </div>
  );
}

export default App;
