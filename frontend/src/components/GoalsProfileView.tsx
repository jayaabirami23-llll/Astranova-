import { useState, type FormEvent } from 'react';
import {
  Bell,
  CalendarDays,
  Check,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Flame,
  Plus,
  Target,
  Trash2,
  UserCheck,
  X,
} from 'lucide-react';
import { api } from '../api';
import type { GoalItem, StudentProfile } from '../types';

interface GoalsProfileViewProps {
  profile: StudentProfile;
  goals: GoalItem[];
  onRefresh: () => Promise<void>;
}

const PLATFORMS = ['LeetCode', 'CodeChef', 'GeeksforGeeks', 'HackerRank', 'Codeforces', 'GitHub', 'Any'];
const TOPICS = [
  'General',
  'Arrays & Hashing',
  'Strings',
  'Two Pointers',
  'Sliding Window',
  'Stack & Queue',
  'Binary Search',
  'Linked List',
  'Trees',
  'Graphs',
  'Dynamic Programming',
  'Greedy',
  'Backtracking',
  'Bit Manipulation',
  'SQL',
  'Quantitative',
  'Logical Reasoning',
  'Verbal Ability',
  'System Design',
  'Core CS',
];

function GoalCalendar({
  goal,
  onToggleDate,
}: {
  goal: GoalItem;
  onToggleDate: (goalId: number, dateStr: string, nextCompleted: boolean) => Promise<void>;
}) {
  const todayStr = new Date().toISOString().slice(0, 10);
  const initialDate = goal.start_date || todayStr;
  const [viewMonth, setViewMonth] = useState(() => {
    const [y, m] = initialDate.split('-').map(Number);
    return { year: y || new Date().getFullYear(), month: (m || new Date().getMonth() + 1) - 1 };
  });

  const firstOfMonth = new Date(viewMonth.year, viewMonth.month, 1);
  const daysInMonth = new Date(viewMonth.year, viewMonth.month + 1, 0).getDate();
  const startWeekday = firstOfMonth.getDay();
  const monthLabel = firstOfMonth.toLocaleString('en-US', { month: 'long', year: 'numeric' });

  const cells: Array<string | null> = [];
  for (let i = 0; i < startWeekday; i++) cells.push(null);
  for (let d = 1; d <= daysInMonth; d++) {
    const mm = String(viewMonth.month + 1).padStart(2, '0');
    const dd = String(d).padStart(2, '0');
    cells.push(`${viewMonth.year}-${mm}-${dd}`);
  }

  function shiftMonth(delta: number) {
    const next = new Date(viewMonth.year, viewMonth.month + delta, 1);
    setViewMonth({ year: next.getFullYear(), month: next.getMonth() });
  }

  return (
    <div
      style={{
        marginTop: '0.75rem',
        padding: '0.75rem',
        borderRadius: 10,
        background: 'rgba(15, 23, 42, 0.72)',
        border: '1px solid var(--border)',
      }}
    >
      <div className="row-between" style={{ marginBottom: '0.55rem' }}>
        <div className="row-wrap" style={{ gap: '0.4rem', fontSize: '0.8rem', fontWeight: 600 }}>
          <CalendarDays size={14} color="#a5b4fc" />
          <span>{monthLabel}</span>
          <span style={{ color: 'var(--text-dim)', fontWeight: 400 }}>
            ({goal.start_date} → {goal.end_date})
          </span>
        </div>
        <div className="row-wrap" style={{ gap: '0.25rem' }}>
          <button type="button" className="btn btn-sm" style={{ padding: '0.2rem 0.45rem' }} onClick={() => shiftMonth(-1)}>
            <ChevronLeft size={13} />
          </button>
          <button type="button" className="btn btn-sm" style={{ padding: '0.2rem 0.45rem' }} onClick={() => shiftMonth(1)}>
            <ChevronRight size={13} />
          </button>
        </div>
      </div>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(7, minmax(0, 1fr))',
          gap: '0.28rem',
          textAlign: 'center',
          fontSize: '0.7rem',
          color: 'var(--text-dim)',
          marginBottom: '0.28rem',
        }}
      >
        {['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map((d) => (
          <div key={d}>{d}</div>
        ))}
      </div>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(7, minmax(0, 1fr))',
          gap: '0.28rem',
        }}
      >
        {cells.map((dateStr, idx) => {
          if (!dateStr) {
            return <div key={`empty-${idx}`} />;
          }
          const dayNum = Number(dateStr.slice(8, 10));
          const inRange =
            (!goal.start_date || dateStr >= goal.start_date) &&
            (!goal.end_date || dateStr <= goal.end_date);
          const isCompleted = Boolean(goal.daily_logs?.[dateStr]?.completed);
          const isToday = dateStr === todayStr;
          const isPast = dateStr < todayStr;
          const isFuture = dateStr > todayStr;
          const canClick = inRange && !isFuture;

          let bg = 'rgba(30, 41, 59, 0.4)';
          let borderColor = 'transparent';
          let textColor = 'var(--text-dim)';

          if (inRange) {
            textColor = 'var(--text)';
            borderColor = 'var(--border)';
            if (isCompleted) {
              bg = 'rgba(16, 185, 129, 0.2)';
              borderColor = 'rgba(16, 185, 129, 0.55)';
              textColor = '#6ee7b7';
            } else if (isToday) {
              bg = 'rgba(245, 158, 11, 0.16)';
              borderColor = 'rgba(245, 158, 11, 0.65)';
              textColor = '#fcd34d';
            } else if (isPast) {
              bg = 'rgba(244, 63, 94, 0.12)';
              borderColor = 'rgba(244, 63, 94, 0.35)';
              textColor = '#fda4af';
            }
          }

          return (
            <button
              key={dateStr}
              type="button"
              disabled={!canClick}
              onClick={() => canClick && onToggleDate(goal.id, dateStr, !isCompleted)}
              title={
                !inRange
                  ? `${dateStr} (outside goal window)`
                  : isFuture
                  ? `${dateStr} (upcoming)`
                  : isCompleted
                  ? `${dateStr}: Completed ✓ (click to undo)`
                  : `${dateStr}: Pending (click to mark complete)`
              }
              style={{
                borderRadius: 7,
                border: `1px solid ${borderColor}`,
                background: bg,
                color: textColor,
                padding: '0.32rem 0.15rem',
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '0.1rem',
                minHeight: 38,
                cursor: canClick ? 'pointer' : 'default',
                opacity: inRange ? (isFuture ? 0.55 : 1) : 0.28,
                fontSize: '0.73rem',
                fontWeight: isToday ? 800 : 600,
              }}
            >
              <span>{dayNum}</span>
              <span style={{ height: 12, display: 'inline-flex', alignItems: 'center' }}>
                {isCompleted ? (
                  <Check size={11} strokeWidth={3} color="#34d399" />
                ) : inRange && isPast ? (
                  <X size={10} color="#fb7185" />
                ) : isToday && inRange ? (
                  <span style={{ fontSize: '0.62rem' }}>•</span>
                ) : null}
              </span>
            </button>
          );
        })}
      </div>

      <div className="row-wrap" style={{ marginTop: '0.55rem', fontSize: '0.71rem', color: 'var(--text-dim)' }}>
        <span style={{ color: '#34d399' }}>✓ Completed</span>
        <span>·</span>
        <span style={{ color: '#fbbf24' }}>• Today Pending</span>
        <span>·</span>
        <span style={{ color: '#fb7185' }}>✕ Missed</span>
        <span style={{ marginLeft: 'auto' }}>Click any day to tick/untick</span>
      </div>
    </div>
  );
}

export function GoalsProfileView({ profile, goals, onRefresh }: GoalsProfileViewProps) {
  const [showGoalModal, setShowGoalModal] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');
  const [expandedCalendars, setExpandedCalendars] = useState<Record<number, boolean>>({});
  const [profForm, setProfForm] = useState({
    name: profile.name,
    college: profile.college,
    branch: profile.branch,
    graduation_year: profile.graduation_year,
    cgpa: profile.cgpa,
    target_roles_text: profile.target_roles.join(', '),
    target_companies_text: profile.target_companies.join(', '),
    leetcode_username: profile.leetcode_username,
    hackerrank_username: profile.hackerrank_username,
    codeforces_username: profile.codeforces_username,
    github_username: profile.github_username,
    codechef_username: profile.codechef_username,
    gfg_username: profile.gfg_username,
    bio: profile.bio,
  });

  const todayIso = new Date().toISOString().slice(0, 10);
  const [goalForm, setGoalForm] = useState({
    title: '',
    category: 'DSA',
    platform: 'LeetCode',
    topic: 'Dynamic Programming',
    daily_task: 'Solve 2 problems daily',
    duration_days: 30,
    start_date: todayIso,
    reminder_enabled: true,
    target_value: 30,
    current_value: 0,
    unit: 'days',
    deadline: '',
    status: 'Active' as GoalItem['status'],
    auto_metric: 'daily_checkins',
  });

  const pendingReminders = goals.filter((g) => Boolean(g.reminder_message));

  async function handleSaveProfile(e: FormEvent) {
    e.preventDefault();
    setSavedMsg('');
    await api.updateProfile({
      name: profForm.name,
      college: profForm.college,
      branch: profForm.branch,
      graduation_year: profForm.graduation_year,
      cgpa: profForm.cgpa,
      target_roles: profForm.target_roles_text
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      target_companies: profForm.target_companies_text
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      leetcode_username: profForm.leetcode_username,
      hackerrank_username: profForm.hackerrank_username,
      codeforces_username: profForm.codeforces_username,
      github_username: profForm.github_username,
      codechef_username: profForm.codechef_username,
      gfg_username: profForm.gfg_username,
      bio: profForm.bio,
    });
    await onRefresh();
    setSavedMsg('Student profile updated successfully.');
  }

  async function handleAddGoal(e: FormEvent) {
    e.preventDefault();
    await api.createGoal(goalForm);
    setShowGoalModal(false);
    setGoalForm({
      title: '',
      category: 'DSA',
      platform: 'LeetCode',
      topic: 'Dynamic Programming',
      daily_task: 'Solve 2 problems daily',
      duration_days: 30,
      start_date: todayIso,
      reminder_enabled: true,
      target_value: 30,
      current_value: 0,
      unit: 'days',
      deadline: '',
      status: 'Active',
      auto_metric: 'daily_checkins',
    });
    await onRefresh();
  }

  async function handleToggleCalendarDate(goalId: number, dateStr: string, nextCompleted: boolean) {
    await api.checkinGoal(goalId, { log_date: dateStr, completed: nextCompleted });
    await onRefresh();
  }

  async function handleIncrementGoal(g: GoalItem, delta: number) {
    const nextVal = Math.max(0, g.current_value + delta);
    const nextStatus = nextVal >= g.target_value ? 'Completed' : 'Active';
    await api.updateGoal(g.id, { current_value: nextVal, status: nextStatus });
    await onRefresh();
  }

  function applyDurationPreset(days: number) {
    setGoalForm((prev) => ({
      ...prev,
      duration_days: days,
      target_value: prev.auto_metric === 'daily_checkins' ? days : prev.target_value,
    }));
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Personal Goals, Streaks & Student Profile</h2>
          <p>
            Set platform & topic-specific daily goals for 1–2 months, maintain streaks with reminders, and
            tick off tasks on the calendar below each goal.
          </p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowGoalModal(true)}>
          <Plus size={16} /> New Goal
        </button>
      </div>

      {/* Daily Reminders & Streak Alerts */}
      {pendingReminders.length > 0 && (
        <div
          className="card"
          style={{
            marginBottom: '1.25rem',
            borderColor: 'rgba(245, 158, 11, 0.45)',
            background: 'rgba(245, 158, 11, 0.08)',
          }}
        >
          <div className="row-wrap" style={{ marginBottom: '0.65rem' }}>
            <Bell size={18} color="#fbbf24" />
            <strong style={{ color: '#fcd34d' }}>
              Daily Goal Reminders ({pendingReminders.length} pending today)
            </strong>
          </div>
          <div className="grid" style={{ gap: '0.55rem' }}>
            {pendingReminders.map((g) => (
              <div
                key={`rem-${g.id}`}
                className="row-between"
                style={{
                  background: 'rgba(15, 23, 42, 0.75)',
                  border: '1px solid var(--border)',
                  borderRadius: 9,
                  padding: '0.65rem 0.85rem',
                }}
              >
                <div>
                  <div style={{ fontSize: '0.86rem', fontWeight: 600 }}>{g.title}</div>
                  <div style={{ fontSize: '0.8rem', color: '#fcd34d' }}>{g.reminder_message}</div>
                </div>
                <button
                  className="btn btn-emerald btn-sm"
                  onClick={() => handleToggleCalendarDate(g.id, todayIso, true)}
                >
                  <Check size={14} /> Mark Today Done
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-2">
        {/* Goals Column */}
        <div className="card">
          <div className="row-between" style={{ marginBottom: '1rem' }}>
            <div className="row-wrap">
              <Target size={18} color="#fbbf24" />
              <h3 className="card-title" style={{ margin: 0 }}>
                Placement Goals & Daily Calendars ({goals.length})
              </h3>
            </div>
          </div>

          <div className="grid" style={{ gap: '1rem' }}>
            {goals.map((g) => {
              const showCalendar = expandedCalendars[g.id] ?? true;
              return (
                <div
                  key={g.id}
                  style={{
                    background: 'var(--bg)',
                    border: '1px solid var(--border)',
                    borderRadius: 12,
                    padding: '0.95rem',
                  }}
                >
                  <div className="row-between" style={{ marginBottom: '0.4rem' }}>
                    <strong>{g.title}</strong>
                    <span className={`badge ${g.status === 'Completed' ? 'badge-emerald' : 'badge-primary'}`}>
                      {g.status === 'Completed' && <CheckCircle2 size={12} />}
                      {g.status}
                    </span>
                  </div>

                  <div className="row-wrap" style={{ marginBottom: '0.5rem', gap: '0.4rem' }}>
                    <span className="badge badge-cyan">{g.platform || 'Any'}</span>
                    <span className="badge badge-primary">
                      {g.category} · {g.topic || 'General'}
                    </span>
                    <span className="badge badge-amber">
                      <Flame size={12} /> Streak: {g.current_streak}d (Best {g.longest_streak}d)
                    </span>
                    {g.missed_days > 0 && (
                      <span className="badge badge-rose">Missed: {g.missed_days}d</span>
                    )}
                  </div>

                  {g.daily_task && (
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: '0.45rem' }}>
                      Daily Task: <strong style={{ color: 'var(--text)' }}>{g.daily_task}</strong> ({g.duration_days} days)
                    </div>
                  )}

                  <div className="row-between" style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '0.4rem' }}>
                    <span>
                      {g.auto_metric === 'daily_checkins'
                        ? `${g.completed_days}/${g.duration_days} days ticked`
                        : g.auto_metric
                        ? 'Auto-tracked'
                        : 'Manual target'}
                    </span>
                    <span className="mono">
                      {g.current_value} / {g.target_value} {g.unit} ({g.progress_pct}%)
                    </span>
                  </div>
                  <div className="progress-track" style={{ marginBottom: '0.6rem' }}>
                    <div className="progress-fill" style={{ width: `${g.progress_pct}%` }} />
                  </div>

                  <div className="row-between">
                    <div className="row-wrap" style={{ gap: '0.35rem' }}>
                      <button
                        type="button"
                        className={`btn btn-sm ${g.today_completed ? 'btn-emerald' : 'btn-primary'}`}
                        onClick={() => handleToggleCalendarDate(g.id, todayIso, !g.today_completed)}
                      >
                        <Check size={13} />
                        {g.today_completed ? 'Today Done ✓' : 'Tick Today'}
                      </button>
                      <button
                        type="button"
                        className="btn btn-sm"
                        onClick={() =>
                          setExpandedCalendars((prev) => ({ ...prev, [g.id]: !showCalendar }))
                        }
                      >
                        <CalendarDays size={13} /> {showCalendar ? 'Hide Calendar' : 'Show Calendar'}
                      </button>
                    </div>
                    <div className="row-wrap" style={{ gap: '0.35rem' }}>
                      {!g.auto_metric && (
                        <>
                          <button className="btn btn-sm" onClick={() => handleIncrementGoal(g, 1)}>
                            +1
                          </button>
                          <button className="btn btn-sm" onClick={() => handleIncrementGoal(g, 5)}>
                            +5
                          </button>
                        </>
                      )}
                      <button
                        className="btn btn-danger btn-sm"
                        onClick={async () => {
                          await api.deleteGoal(g.id);
                          await onRefresh();
                        }}
                      >
                        <Trash2 size={12} />
                      </button>
                    </div>
                  </div>

                  {showCalendar && <GoalCalendar goal={g} onToggleDate={handleToggleCalendarDate} />}
                </div>
              );
            })}
          </div>
        </div>

        {/* Profile Form Column */}
        <div className="card" style={{ alignSelf: 'start' }}>
          <div className="row-wrap" style={{ marginBottom: '0.9rem' }}>
            <UserCheck size={18} color="#a5b4fc" />
            <h3 className="card-title" style={{ margin: 0 }}>
              Student Profile Management
            </h3>
          </div>

          {savedMsg && <div className="alert alert-success">{savedMsg}</div>}

          <form onSubmit={handleSaveProfile}>
            <div className="grid grid-2">
              <div className="field">
                <label>Full Name</label>
                <input
                  className="input"
                  value={profForm.name}
                  onChange={(e) => setProfForm({ ...profForm, name: e.target.value })}
                />
              </div>
              <div className="field">
                <label>CGPA</label>
                <input
                  className="input"
                  type="number"
                  step="0.01"
                  min={0}
                  max={10}
                  value={profForm.cgpa}
                  onChange={(e) => setProfForm({ ...profForm, cgpa: Number(e.target.value) })}
                />
              </div>
            </div>

            <div className="grid grid-2">
              <div className="field">
                <label>College</label>
                <input
                  className="input"
                  value={profForm.college}
                  onChange={(e) => setProfForm({ ...profForm, college: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Graduation Year</label>
                <input
                  className="input"
                  type="number"
                  value={profForm.graduation_year}
                  onChange={(e) => setProfForm({ ...profForm, graduation_year: Number(e.target.value) })}
                />
              </div>
            </div>

            <div className="field">
              <label>Branch / Department</label>
              <input
                className="input"
                value={profForm.branch}
                onChange={(e) => setProfForm({ ...profForm, branch: e.target.value })}
              />
            </div>

            <div className="grid grid-2">
              <div className="field">
                <label>Target Roles (comma separated)</label>
                <input
                  className="input"
                  value={profForm.target_roles_text}
                  onChange={(e) => setProfForm({ ...profForm, target_roles_text: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Target Companies</label>
                <input
                  className="input"
                  value={profForm.target_companies_text}
                  onChange={(e) => setProfForm({ ...profForm, target_companies_text: e.target.value })}
                />
              </div>
            </div>

            <div className="grid grid-2">
              <div className="field">
                <label>LeetCode Username</label>
                <input
                  className="input"
                  value={profForm.leetcode_username}
                  onChange={(e) => setProfForm({ ...profForm, leetcode_username: e.target.value })}
                />
              </div>
              <div className="field">
                <label>HackerRank Username</label>
                <input
                  className="input"
                  value={profForm.hackerrank_username}
                  onChange={(e) => setProfForm({ ...profForm, hackerrank_username: e.target.value })}
                />
              </div>
            </div>

            <div className="grid grid-2">
              <div className="field">
                <label>Codeforces Handle</label>
                <input
                  className="input"
                  value={profForm.codeforces_username}
                  onChange={(e) => setProfForm({ ...profForm, codeforces_username: e.target.value })}
                />
              </div>
              <div className="field">
                <label>GitHub Username</label>
                <input
                  className="input"
                  value={profForm.github_username}
                  onChange={(e) => setProfForm({ ...profForm, github_username: e.target.value })}
                />
              </div>
            </div>

            <div className="grid grid-2">
              <div className="field">
                <label>CodeChef Username</label>
                <input
                  className="input"
                  value={profForm.codechef_username}
                  onChange={(e) => setProfForm({ ...profForm, codechef_username: e.target.value })}
                />
              </div>
              <div className="field">
                <label>GeeksforGeeks (GFG) Username</label>
                <input
                  className="input"
                  value={profForm.gfg_username}
                  onChange={(e) => setProfForm({ ...profForm, gfg_username: e.target.value })}
                />
              </div>
            </div>

            <div className="field">
              <label>Bio / Placement Focus</label>
              <textarea
                className="textarea"
                value={profForm.bio}
                onChange={(e) => setProfForm({ ...profForm, bio: e.target.value })}
              />
            </div>

            <button type="submit" className="btn btn-primary">
              Save Profile Changes
            </button>
          </form>
        </div>
      </div>

      {showGoalModal && (
        <div className="modal-backdrop" onClick={() => setShowGoalModal(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 style={{ marginTop: 0 }}>Create Daily Streak & Placement Goal</h3>
            <form onSubmit={handleAddGoal}>
              <div className="field">
                <label>Goal Title</label>
                <input
                  className="input"
                  required
                  value={goalForm.title}
                  onChange={(e) => setGoalForm({ ...goalForm, title: e.target.value })}
                  placeholder="e.g. 30-Day LeetCode Graphs & DP Streak"
                />
              </div>

              <div className="grid grid-3">
                <div className="field">
                  <label>Platform</label>
                  <select
                    className="select"
                    value={goalForm.platform}
                    onChange={(e) => setGoalForm({ ...goalForm, platform: e.target.value })}
                  >
                    {PLATFORMS.map((p) => (
                      <option key={p} value={p}>
                        {p}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label>Category</label>
                  <select
                    className="select"
                    value={goalForm.category}
                    onChange={(e) => setGoalForm({ ...goalForm, category: e.target.value })}
                  >
                    <option value="DSA">DSA</option>
                    <option value="Aptitude">Aptitude</option>
                    <option value="Mock Interview">Mock Interview</option>
                    <option value="Projects">Projects</option>
                    <option value="CS Core">CS Core</option>
                  </select>
                </div>
                <div className="field">
                  <label>Topic / Focus</label>
                  <select
                    className="select"
                    value={goalForm.topic}
                    onChange={(e) => setGoalForm({ ...goalForm, topic: e.target.value })}
                  >
                    {TOPICS.map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="field">
                <label>Each Day Task</label>
                <input
                  className="input"
                  required
                  value={goalForm.daily_task}
                  onChange={(e) => setGoalForm({ ...goalForm, daily_task: e.target.value })}
                  placeholder="e.g. Solve 2 Medium problems + review notes"
                />
              </div>

              <div className="field">
                <label>Duration Preset</label>
                <div className="row-wrap">
                  {[
                    { label: '2 Weeks (14d)', days: 14 },
                    { label: '1 Month (30d)', days: 30 },
                    { label: '2 Months (60d)', days: 60 },
                  ].map((preset) => (
                    <button
                      key={preset.days}
                      type="button"
                      className={`btn btn-sm ${goalForm.duration_days === preset.days ? 'btn-primary' : ''}`}
                      onClick={() => applyDurationPreset(preset.days)}
                    >
                      {preset.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid grid-2">
                <div className="field">
                  <label>Start Date</label>
                  <input
                    className="input"
                    type="date"
                    value={goalForm.start_date}
                    onChange={(e) => setGoalForm({ ...goalForm, start_date: e.target.value })}
                  />
                </div>
                <div className="field">
                  <label>Duration (Days)</label>
                  <input
                    className="input"
                    type="number"
                    min={1}
                    max={365}
                    value={goalForm.duration_days}
                    onChange={(e) => applyDurationPreset(Number(e.target.value) || 30)}
                  />
                </div>
              </div>

              <div className="grid grid-3">
                <div className="field">
                  <label>Tracking Mode</label>
                  <select
                    className="select"
                    value={goalForm.auto_metric}
                    onChange={(e) => {
                      const mode = e.target.value;
                      setGoalForm((prev) => ({
                        ...prev,
                        auto_metric: mode,
                        unit: mode === 'daily_checkins' ? 'days' : prev.unit,
                        target_value: mode === 'daily_checkins' ? prev.duration_days : prev.target_value,
                      }));
                    }}
                  >
                    <option value="daily_checkins">Daily Calendar Streak</option>
                    <option value="">Manual Counter</option>
                    <option value="dsa_total">Total Synced Problems</option>
                    <option value="mock_count">Mock Interviews Completed</option>
                    <option value="aptitude_avg">Aptitude Average %</option>
                    <option value="projects_completed">Projects Completed</option>
                  </select>
                </div>
                <div className="field">
                  <label>Target Value</label>
                  <input
                    className="input"
                    type="number"
                    min={1}
                    value={goalForm.target_value}
                    onChange={(e) => setGoalForm({ ...goalForm, target_value: Number(e.target.value) })}
                  />
                </div>
                <div className="field">
                  <label>Unit</label>
                  <input
                    className="input"
                    value={goalForm.unit}
                    onChange={(e) => setGoalForm({ ...goalForm, unit: e.target.value })}
                  />
                </div>
              </div>

              <label className="row-wrap" style={{ fontSize: '0.84rem', marginBottom: '1rem', cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={goalForm.reminder_enabled}
                  onChange={(e) => setGoalForm({ ...goalForm, reminder_enabled: e.target.checked })}
                />
                <span>Show daily streak reminder if today&apos;s task isn&apos;t completed</span>
              </label>

              <div className="row-wrap" style={{ justifyContent: 'flex-end' }}>
                <button type="button" className="btn" onClick={() => setShowGoalModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Create Goal & Calendar
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
