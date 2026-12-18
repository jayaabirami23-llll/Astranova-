import {
  AlertTriangle,
  Award,
  Bell,
  Code2,
  FolderGit2,
  RefreshCw,
  Target,
  TrendingUp,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { AnalyticsData } from '../types';

interface DashboardViewProps {
  analytics: AnalyticsData;
  syncingAll: boolean;
  onSyncAll: () => void;
  onNavigate: (tab: string) => void;
}

const PLATFORM_LABELS: Record<string, string> = {
  leetcode: 'LeetCode',
  codechef: 'CodeChef',
  gfg: 'GeeksforGeeks',
  hackerrank: 'HackerRank',
  codeforces: 'Codeforces',
  github: 'GitHub',
};

export function DashboardView({ analytics, syncingAll, onSyncAll, onNavigate }: DashboardViewProps) {
  const {
    summary,
    readiness_score,
    readiness_breakdown,
    platforms,
    topic_progress,
    mock_trend,
    aptitude_categories,
    recommendations,
    goal_reminders = [],
  } = analytics;

  const topTopics = topic_progress.slice(0, 8);
  const scoreColor =
    readiness_score >= 75 ? '#10b981' : readiness_score >= 55 ? '#f59e0b' : '#f43f5e';

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Placement Readiness Overview</h2>
          <p>Unified view across coding platforms, topic mastery, projects, mocks, and aptitude.</p>
        </div>
        <div className="row-wrap">
          <button className="btn" onClick={() => onNavigate('platforms')}>
            <Code2 size={16} /> Configure Handles
          </button>
          <button className="btn btn-primary" disabled={syncingAll} onClick={onSyncAll}>
            <RefreshCw size={16} className={syncingAll ? 'spin' : ''} />
            {syncingAll ? 'Syncing Profiles...' : 'Sync All Profiles'}
          </button>
        </div>
      </div>

      {goal_reminders.length > 0 && (
        <div
          className="card"
          style={{
            marginBottom: '1.2rem',
            borderColor: 'rgba(245, 158, 11, 0.45)',
            background: 'rgba(245, 158, 11, 0.08)',
          }}
        >
          <div className="row-between">
            <div className="row-wrap" style={{ gap: '0.6rem' }}>
              <Bell size={18} color="#fbbf24" />
              <div>
                <strong style={{ color: '#fcd34d', fontSize: '0.92rem' }}>
                  {goal_reminders.length} Daily Goal Reminder(s) Pending Today
                </strong>
                <div style={{ fontSize: '0.81rem', color: 'var(--text-muted)', marginTop: '0.15rem' }}>
                  {goal_reminders[0].message}
                </div>
              </div>
            </div>
            <button className="btn btn-sm" onClick={() => onNavigate('goals')}>
              Open Goals & Calendar
            </button>
          </div>
        </div>
      )}

      {/* Top KPI Row */}
      <div className="grid grid-4" style={{ marginBottom: '1.2rem' }}>
        <div className="stat-card">
          <div className="stat-top">
            <span>Readiness Score</span>
            <Award size={16} color={scoreColor} />
          </div>
          <div className="stat-value" style={{ color: scoreColor }}>
            {readiness_score}%
          </div>
          <div className="progress-track">
            <div className="progress-fill" style={{ width: `${Math.min(100, readiness_score)}%` }} />
          </div>
          <span className="stat-hint">Weighted across DSA, projects, mocks & aptitude</span>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>Synced Solved Problems</span>
            <Code2 size={16} color="#a5b4fc" />
          </div>
          <div className="stat-value">{summary.synced_problems_total}</div>
          <div className="row-wrap" style={{ gap: '0.35rem' }}>
            <span className="badge badge-emerald">E: {summary.synced_easy}</span>
            <span className="badge badge-amber">M: {summary.synced_medium}</span>
            <span className="badge badge-rose">H: {summary.synced_hard}</span>
          </div>
          <span className="stat-hint">+{summary.logged_dsa_total} custom tracked logs</span>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>Mock Interview Avg</span>
            <TrendingUp size={16} color="#22d3ee" />
          </div>
          <div className="stat-value">{summary.avg_mock_score}%</div>
          <span className="stat-hint">
            {summary.mock_count} mock round(s) · Aptitude avg {summary.avg_aptitude_score}%
          </span>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>Portfolio & Goals</span>
            <FolderGit2 size={16} color="#34d399" />
          </div>
          <div className="stat-value">
            {summary.projects_completed}/{summary.projects_total}
          </div>
          <span className="stat-hint">
            Projects done · {summary.active_goals} active goal(s) · {summary.github_repos} GitHub repos
          </span>
        </div>
      </div>

      {/* Connected Platform Cards */}
      <div className="card" style={{ marginBottom: '1.2rem' }}>
        <div className="row-between" style={{ marginBottom: '0.9rem' }}>
          <div>
            <h3 className="card-title">Connected Coding & Developer Profiles</h3>
            <p className="card-sub">Snapshot from LeetCode, CodeChef, GeeksforGeeks, HackerRank, Codeforces, and GitHub.</p>
          </div>
          <button className="btn btn-sm" onClick={() => onNavigate('platforms')}>
            Manage & Import
          </button>
        </div>
        <div className="grid grid-3">
          {platforms.map((p) => (
            <div
              key={p.platform}
              style={{
                background: 'var(--bg)',
                border: '1px solid var(--border)',
                borderRadius: '11px',
                padding: '0.9rem',
              }}
            >
              <div className="row-between" style={{ marginBottom: '0.45rem' }}>
                <strong style={{ fontSize: '0.94rem' }}>{PLATFORM_LABELS[p.platform] || p.platform}</strong>
                <span className={`badge ${p.status === 'synced' ? 'badge-emerald' : p.status === 'error' ? 'badge-rose' : 'badge-amber'}`}>
                  {p.status}
                </span>
              </div>
              <div className="mono" style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '0.55rem' }}>
                @{p.username}
              </div>
              <div style={{ fontSize: '1.4rem', fontWeight: 800 }}>
                {p.total_solved}{' '}
                <span style={{ fontSize: '0.78rem', fontWeight: 500, color: 'var(--text-muted)' }}>
                  {p.platform === 'github' ? 'repos' : 'solved'}
                </span>
              </div>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-dim)', marginTop: '0.25rem' }}>
                {p.rank_label || 'Active'} {p.rating > 0 ? `· ${p.platform === 'github' ? `${p.rating} ★` : `Rating ${p.rating}`}` : ''}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-2" style={{ marginBottom: '1.2rem' }}>
        <div className="card">
          <h3 className="card-title">Topic-Wise Coding Progress (%)</h3>
          <p className="card-sub" style={{ marginBottom: '1rem' }}>
            Combined synced platform tags + custom DSA tracker logs vs placement targets.
          </p>
          <div style={{ width: '100%', height: 270 }}>
            <ResponsiveContainer>
              <BarChart data={topTopics} layout="vertical" margin={{ left: 10, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#243047" />
                <XAxis type="number" domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
                <YAxis type="category" dataKey="topic" width={130} stroke="#94a3b8" fontSize={11} />
                <Tooltip
                  contentStyle={{ background: '#111827', border: '1px solid #324261', borderRadius: 10 }}
                />
                <Bar dataKey="mastery_pct" name="Mastery %" fill="#6366f1" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <h3 className="card-title">Mock Interview Score Trajectory</h3>
          <p className="card-sub" style={{ marginBottom: '1rem' }}>
            Overall %, communication, and problem-solving progression over recent mocks.
          </p>
          <div style={{ width: '100%', height: 270 }}>
            {mock_trend.length > 0 ? (
              <ResponsiveContainer>
                <AreaChart data={mock_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#243047" />
                  <XAxis dataKey="label" stroke="#94a3b8" fontSize={11} />
                  <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
                  <Tooltip
                    contentStyle={{ background: '#111827', border: '1px solid #324261', borderRadius: 10 }}
                  />
                  <Area
                    type="monotone"
                    dataKey="score"
                    name="Overall %"
                    stroke="#10b981"
                    fill="rgba(16, 185, 129, 0.2)"
                    strokeWidth={2.5}
                  />
                  <Area
                    type="monotone"
                    dataKey="problem_solving"
                    name="Problem Solving %"
                    stroke="#6366f1"
                    fill="rgba(99, 102, 241, 0.1)"
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <p className="card-sub">Log your first mock interview to see score trends.</p>
            )}
          </div>
        </div>
      </div>

      {/* Bottom Row: Readiness Breakdown + Recommendations + Aptitude */}
      <div className="grid grid-2">
        <div className="card">
          <div className="row-between" style={{ marginBottom: '0.75rem' }}>
            <div>
              <h3 className="card-title">Areas Requiring Improvement</h3>
              <p className="card-sub">Automatically flagged weak topics, skill gaps, and test scores.</p>
            </div>
            <AlertTriangle size={18} color="#fbbf24" />
          </div>

          {recommendations.length === 0 ? (
            <p className="card-sub">Great work! Keep logging practice to maintain placement readiness.</p>
          ) : (
            <div className="grid" style={{ gap: '0.7rem' }}>
              {recommendations.map((rec, idx) => (
                <div
                  key={idx}
                  style={{
                    background: 'var(--bg)',
                    border: '1px solid var(--border)',
                    borderRadius: 10,
                    padding: '0.85rem',
                  }}
                >
                  <div className="row-between" style={{ marginBottom: '0.25rem' }}>
                    <strong style={{ fontSize: '0.9rem' }}>{rec.area}</strong>
                    <span className={`badge ${rec.severity === 'high' ? 'badge-rose' : 'badge-amber'}`}>
                      {rec.severity === 'high' ? 'Priority' : 'Focus'}
                    </span>
                  </div>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{rec.detail}</div>
                  <div style={{ fontSize: '0.81rem', color: '#34d399', marginTop: '0.35rem' }}>
                    Next step: {rec.action}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div className="row-between" style={{ marginBottom: '0.75rem' }}>
            <div>
              <h3 className="card-title">Readiness Pillars & Aptitude</h3>
              <p className="card-sub">Score distribution across all 5 placement preparation pillars.</p>
            </div>
            <Target size={18} color="#a5b4fc" />
          </div>

          <div className="grid" style={{ gap: '0.75rem', marginBottom: '1rem' }}>
            {[
              { label: 'Coding Volume (35%)', value: readiness_breakdown.coding_volume },
              { label: 'Topic Coverage (15%)', value: readiness_breakdown.topic_coverage },
              { label: 'Projects & Skills (20%)', value: readiness_breakdown.projects_and_skills },
              { label: 'Mock Interviews (15%)', value: readiness_breakdown.mock_interviews },
              { label: 'Aptitude Tests (15%)', value: readiness_breakdown.aptitude },
            ].map((item) => (
              <div key={item.label}>
                <div className="row-between" style={{ fontSize: '0.83rem', marginBottom: '0.3rem' }}>
                  <span>{item.label}</span>
                  <span className="mono">{item.value}%</span>
                </div>
                <div className="progress-track">
                  <div className="progress-fill" style={{ width: `${Math.min(100, item.value)}%` }} />
                </div>
              </div>
            ))}
          </div>

          {aptitude_categories.length > 0 && (
            <div style={{ borderTop: '1px solid var(--border)', paddingTop: '0.85rem' }}>
              <div style={{ fontSize: '0.82rem', fontWeight: 600, marginBottom: '0.5rem', color: 'var(--text-muted)' }}>
                Aptitude Category Averages
              </div>
              <div className="row-wrap">
                {aptitude_categories.map((cat) => (
                  <span
                    key={cat.category}
                    className={`badge ${cat.avg_score >= 75 ? 'badge-emerald' : 'badge-amber'}`}
                  >
                    {cat.category}: {cat.avg_score}%
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
