import { useState, type FormEvent } from 'react';
import { ExternalLink, Plus, Search, Trash2 } from 'lucide-react';
import { api } from '../api';
import type { AnalyticsData, DsaProblem } from '../types';

interface DsaTrackerViewProps {
  problems: DsaProblem[];
  analytics: AnalyticsData;
  onRefresh: () => Promise<void>;
}

const TOPICS = [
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
];

export function DsaTrackerView({ problems, analytics, onRefresh }: DsaTrackerViewProps) {
  const [search, setSearch] = useState('');
  const [topicFilter, setTopicFilter] = useState('All');
  const [diffFilter, setDiffFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState('All');
  const [sortBy, setSortBy] = useState<'date' | 'level_asc' | 'level_desc' | 'title'>('date');
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({
    title: '',
    platform: 'LeetCode',
    topic: 'Arrays & Hashing',
    difficulty: 'Medium' as DsaProblem['difficulty'],
    status: 'Solved' as DsaProblem['status'],
    problem_url: '',
    notes: '',
    time_spent_min: 25,
    solved_at: new Date().toISOString().slice(0, 10),
  });

  const topicOptions = Array.from(new Set([...TOPICS, ...problems.map((p) => p.topic)]));

  const DIFF_RANK: Record<string, number> = { easy: 1, medium: 2, hard: 3 };
  const levelCounts = {
    All: problems.length,
    Easy: problems.filter((p) => p.difficulty.trim().toLowerCase() === 'easy').length,
    Medium: problems.filter((p) => p.difficulty.trim().toLowerCase() === 'medium').length,
    Hard: problems.filter((p) => p.difficulty.trim().toLowerCase() === 'hard').length,
  };

  const filtered = problems
    .filter((p) => {
      if (topicFilter !== 'All' && p.topic !== topicFilter) return false;
      if (diffFilter !== 'All' && p.difficulty.trim().toLowerCase() !== diffFilter.toLowerCase()) return false;
      if (statusFilter !== 'All' && p.status !== statusFilter) return false;
      if (search.trim()) {
        const q = search.toLowerCase();
        if (!p.title.toLowerCase().includes(q) && !p.notes.toLowerCase().includes(q)) return false;
      }
      return true;
    })
    .sort((a, b) => {
      if (sortBy === 'level_asc') {
        return (DIFF_RANK[a.difficulty.toLowerCase()] || 9) - (DIFF_RANK[b.difficulty.toLowerCase()] || 9);
      }
      if (sortBy === 'level_desc') {
        return (DIFF_RANK[b.difficulty.toLowerCase()] || 0) - (DIFF_RANK[a.difficulty.toLowerCase()] || 0);
      }
      if (sortBy === 'title') {
        return a.title.localeCompare(b.title);
      }
      return b.solved_at.localeCompare(a.solved_at) || b.id - a.id;
    });

  const hasActiveFilter =
    topicFilter !== 'All' || diffFilter !== 'All' || statusFilter !== 'All' || search.trim() !== '';

  async function handleAdd(e: FormEvent) {
    e.preventDefault();
    await api.createDsa(form);
    setShowModal(false);
    setForm({
      title: '',
      platform: 'LeetCode',
      topic: 'Arrays & Hashing',
      difficulty: 'Medium',
      status: 'Solved',
      problem_url: '',
      notes: '',
      time_spent_min: 25,
      solved_at: new Date().toISOString().slice(0, 10),
    });
    await onRefresh();
  }

  async function handleCycleStatus(problem: DsaProblem) {
    const order: DsaProblem['status'][] = ['Solved', 'Revisit', 'In Progress'];
    const next = order[(order.indexOf(problem.status) + 1) % order.length];
    await api.updateDsa(problem.id, { status: next });
    await onRefresh();
  }

  async function handleDelete(id: number) {
    await api.deleteDsa(id);
    await onRefresh();
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>DSA Problem-Solving & Topic Mastery</h2>
          <p>Topic-wise progress combines synced platform counts with your personal revision log.</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowModal(true)}>
          <Plus size={16} /> Log DSA Problem
        </button>
      </div>

      {/* Topic-Wise Mastery Grid */}
      <div className="card" style={{ marginBottom: '1.25rem' }}>
        <h3 className="card-title">Topic-Wise Coding Progress</h3>
        <p className="card-sub" style={{ marginBottom: '1rem' }}>
          Click any topic to filter your problem log below. Percentages are calculated against placement topic
          targets (40–150 problems per topic). Topics below 35% or with revisit flags are highlighted.
        </p>
        <div className="grid grid-3">
          {analytics.topic_progress.slice(0, 12).map((t) => (
            <div
              key={t.topic}
              onClick={() => setTopicFilter(topicFilter === t.topic ? 'All' : t.topic)}
              style={{
                cursor: 'pointer',
                background: topicFilter === t.topic ? 'var(--primary-soft)' : 'var(--bg)',
                border: `1px solid ${topicFilter === t.topic ? 'var(--primary)' : 'var(--border)'}`,
                borderRadius: 10,
                padding: '0.8rem',
              }}
            >
              <div className="row-between" style={{ marginBottom: '0.35rem' }}>
                <strong style={{ fontSize: '0.86rem' }}>{t.topic}</strong>
                <span className={`badge ${t.needs_attention ? 'badge-amber' : 'badge-emerald'}`}>
                  {t.mastery_pct}%
                </span>
              </div>
              <div className="progress-track" style={{ marginBottom: '0.4rem' }}>
                <div className="progress-fill" style={{ width: `${t.mastery_pct}%` }} />
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>
                {t.total_count}/{t.benchmark} solved ({t.synced_count} synced + {t.logged_count} logged)
                {t.revisit_count > 0 ? ` · ${t.revisit_count} revisit` : ''}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Filters + Problem Log */}
      <div className="card">
        <div className="row-between" style={{ marginBottom: '0.85rem', flexWrap: 'wrap' }}>
          <div className="row-wrap" style={{ gap: '0.45rem' }}>
            {(['All', 'Easy', 'Medium', 'Hard'] as const).map((lvl) => (
              <button
                key={lvl}
                type="button"
                className={`btn btn-sm ${diffFilter === lvl ? 'btn-primary' : ''}`}
                onClick={() => setDiffFilter(lvl)}
              >
                {lvl} ({levelCounts[lvl]})
              </button>
            ))}
          </div>
          {hasActiveFilter && (
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setTopicFilter('All');
                setDiffFilter('All');
                setStatusFilter('All');
                setSearch('');
              }}
            >
              Reset Filters
            </button>
          )}
        </div>

        <div className="row-wrap" style={{ marginBottom: '1rem' }}>
          <div style={{ position: 'relative', flex: 1, minWidth: 200 }}>
            <Search
              size={15}
              style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-dim)' }}
            />
            <input
              className="input"
              style={{ paddingLeft: '2rem' }}
              placeholder="Search problem title or revision notes..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select className="select" style={{ width: 170 }} value={topicFilter} onChange={(e) => setTopicFilter(e.target.value)}>
            <option value="All">All Topics</option>
            {topicOptions.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
          <select className="select" style={{ width: 135 }} value={diffFilter} onChange={(e) => setDiffFilter(e.target.value)}>
            <option value="All">All Levels</option>
            <option value="Easy">Easy</option>
            <option value="Medium">Medium</option>
            <option value="Hard">Hard</option>
          </select>
          <select className="select" style={{ width: 140 }} value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="All">All Statuses</option>
            <option value="Solved">Solved</option>
            <option value="Revisit">Revisit</option>
            <option value="In Progress">In Progress</option>
          </select>
          <select
            className="select"
            style={{ width: 175 }}
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as 'date' | 'level_asc' | 'level_desc' | 'title')}
          >
            <option value="date">Sort: Newest First</option>
            <option value="level_asc">Sort: Easy → Hard</option>
            <option value="level_desc">Sort: Hard → Easy</option>
            <option value="title">Sort: Title A → Z</option>
          </select>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Problem</th>
                <th>Platform</th>
                <th>Topic</th>
                <th>Difficulty</th>
                <th>Status</th>
                <th>Notes</th>
                <th>Date</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((p) => (
                <tr key={p.id}>
                  <td>
                    <div style={{ fontWeight: 600 }}>
                      {p.problem_url ? (
                        <a href={p.problem_url} target="_blank" rel="noreferrer" className="row-wrap" style={{ gap: '0.3rem', color: '#a5b4fc' }}>
                          {p.title} <ExternalLink size={12} />
                        </a>
                      ) : (
                        p.title
                      )}
                    </div>
                    <div style={{ fontSize: '0.74rem', color: 'var(--text-dim)' }}>{p.time_spent_min} min</div>
                  </td>
                  <td>{p.platform}</td>
                  <td>{p.topic}</td>
                  <td>
                    <span
                      className={`badge ${
                        p.difficulty === 'Easy' ? 'badge-emerald' : p.difficulty === 'Medium' ? 'badge-amber' : 'badge-rose'
                      }`}
                    >
                      {p.difficulty}
                    </span>
                  </td>
                  <td>
                    <button
                      type="button"
                      className={`badge ${
                        p.status === 'Solved' ? 'badge-emerald' : p.status === 'Revisit' ? 'badge-amber' : 'badge-cyan'
                      }`}
                      style={{ cursor: 'pointer' }}
                      title="Click to cycle status"
                      onClick={() => handleCycleStatus(p)}
                    >
                      {p.status}
                    </button>
                  </td>
                  <td style={{ maxWidth: 260, color: 'var(--text-muted)' }}>{p.notes || '—'}</td>
                  <td className="mono" style={{ fontSize: '0.78rem', color: 'var(--text-dim)' }}>
                    {p.solved_at}
                  </td>
                  <td>
                    <button className="btn btn-danger btn-sm" onClick={() => handleDelete(p.id)} title="Delete">
                      <Trash2 size={13} />
                    </button>
                  </td>
                </tr>
              ))}
              {filtered.length === 0 && (
                <tr>
                  <td colSpan={8} style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '1.5rem' }}>
                    No problems match your filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {showModal && (
        <div className="modal-backdrop" onClick={() => setShowModal(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 style={{ marginTop: 0 }}>Log DSA Problem</h3>
            <form onSubmit={handleAdd}>
              <div className="field">
                <label>Problem Title</label>
                <input
                  className="input"
                  required
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  placeholder="e.g. Subarray Sum Equals K"
                />
              </div>
              <div className="grid grid-2">
                <div className="field">
                  <label>Platform</label>
                  <select className="select" value={form.platform} onChange={(e) => setForm({ ...form, platform: e.target.value })}>
                    <option value="LeetCode">LeetCode</option>
                    <option value="CodeChef">CodeChef</option>
                    <option value="GFG">GeeksforGeeks</option>
                    <option value="HackerRank">HackerRank</option>
                    <option value="Codeforces">Codeforces</option>
                    <option value="Custom">Custom</option>
                  </select>
                </div>
                <div className="field">
                  <label>Topic</label>
                  <select className="select" value={form.topic} onChange={(e) => setForm({ ...form, topic: e.target.value })}>
                    {TOPICS.map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="grid grid-3">
                <div className="field">
                  <label>Difficulty</label>
                  <select
                    className="select"
                    value={form.difficulty}
                    onChange={(e) => setForm({ ...form, difficulty: e.target.value as DsaProblem['difficulty'] })}
                  >
                    <option value="Easy">Easy</option>
                    <option value="Medium">Medium</option>
                    <option value="Hard">Hard</option>
                  </select>
                </div>
                <div className="field">
                  <label>Status</label>
                  <select
                    className="select"
                    value={form.status}
                    onChange={(e) => setForm({ ...form, status: e.target.value as DsaProblem['status'] })}
                  >
                    <option value="Solved">Solved</option>
                    <option value="Revisit">Revisit</option>
                    <option value="In Progress">In Progress</option>
                  </select>
                </div>
                <div className="field">
                  <label>Minutes</label>
                  <input
                    className="input"
                    type="number"
                    value={form.time_spent_min}
                    onChange={(e) => setForm({ ...form, time_spent_min: Number(e.target.value) })}
                  />
                </div>
              </div>
              <div className="field">
                <label>Problem URL (optional)</label>
                <input
                  className="input"
                  value={form.problem_url}
                  onChange={(e) => setForm({ ...form, problem_url: e.target.value })}
                  placeholder="https://leetcode.com/problems/..."
                />
              </div>
              <div className="field">
                <label>Approach / Revision Notes</label>
                <textarea
                  className="textarea"
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                  placeholder="Key pattern, time/space complexity, edge cases..."
                />
              </div>
              <div className="row-wrap" style={{ justifyContent: 'flex-end' }}>
                <button type="button" className="btn" onClick={() => setShowModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Problem
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
