import { useState, type FormEvent } from 'react';
import { Brain, Mic, Plus, RefreshCw, Sparkles, Trash2 } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api';
import type { AnalyticsData, AptitudeLog, MockInterview } from '../types';

interface InterviewsAptitudeViewProps {
  mocks: MockInterview[];
  aptitude: AptitudeLog[];
  analytics: AnalyticsData;
  onRefresh: () => Promise<void>;
}

export function InterviewsAptitudeView({
  mocks,
  aptitude,
  analytics,
  onRefresh,
}: InterviewsAptitudeViewProps) {
  const [showMockModal, setShowMockModal] = useState(false);
  const [showAptModal, setShowAptModal] = useState(false);
  const [syncingBenchmarks, setSyncingBenchmarks] = useState(false);
  const [syncMessage, setSyncMessage] = useState('');

  const [mockForm, setMockForm] = useState({
    title: '',
    round_type: 'DSA',
    company_target: '',
    interviewer: '',
    score: 75,
    max_score: 100,
    communication_score: 80,
    problem_solving_score: 75,
    strengths: '',
    areas_to_improve: '',
    interview_date: new Date().toISOString().slice(0, 10),
  });

  const [aptForm, setAptForm] = useState({
    title: '',
    category: 'Quantitative',
    total_questions: 25,
    correct_answers: 20,
    time_taken_min: 30,
    test_date: new Date().toISOString().slice(0, 10),
  });

  async function handleAddMock(e: FormEvent) {
    e.preventDefault();
    await api.createMock(mockForm);
    setShowMockModal(false);
    setMockForm({
      title: '',
      round_type: 'DSA',
      company_target: '',
      interviewer: '',
      score: 75,
      max_score: 100,
      communication_score: 80,
      problem_solving_score: 75,
      strengths: '',
      areas_to_improve: '',
      interview_date: new Date().toISOString().slice(0, 10),
    });
    await onRefresh();
  }

  async function handleAddApt(e: FormEvent) {
    e.preventDefault();
    await api.createAptitude(aptForm);
    setShowAptModal(false);
    setAptForm({
      title: '',
      category: 'Quantitative',
      total_questions: 25,
      correct_answers: 20,
      time_taken_min: 30,
      test_date: new Date().toISOString().slice(0, 10),
    });
    await onRefresh();
  }

  async function handleSyncBenchmarks() {
    setSyncingBenchmarks(true);
    setSyncMessage('');
    try {
      const res = await api.syncInterviewAptitudeFromPlatforms();
      await onRefresh();
      setSyncMessage(
        `Synced ${res.synced_mocks} interview benchmark(s) from LeetCode/GFG and ${res.synced_aptitude} aptitude benchmark(s) from CodeChef/GFG into your logs!`,
      );
    } catch (err) {
      setSyncMessage(err instanceof Error ? err.message : 'Unable to sync platform benchmarks.');
    } finally {
      setSyncingBenchmarks(false);
    }
  }

  const interviewBenchmarks = analytics.platform_benchmarks?.interview_benchmarks || [];
  const aptitudeBenchmarks = analytics.platform_benchmarks?.aptitude_benchmarks || [];

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Mock Interviews & Aptitude Performance</h2>
          <p>
            Track mock interview scores & aptitude drills manually, or derive live benchmarks from LeetCode,
            CodeChef, and GeeksforGeeks.
          </p>
        </div>
        <div className="row-wrap">
          <button className="btn btn-emerald" disabled={syncingBenchmarks} onClick={handleSyncBenchmarks}>
            <RefreshCw size={15} className={syncingBenchmarks ? 'spin' : ''} />
            {syncingBenchmarks ? 'Syncing Scores...' : 'Sync Scores from LC / CC / GFG'}
          </button>
          <button className="btn" onClick={() => setShowAptModal(true)}>
            <Plus size={16} /> Log Aptitude Test
          </button>
          <button className="btn btn-primary" onClick={() => setShowMockModal(true)}>
            <Plus size={16} /> Log Mock Interview
          </button>
        </div>
      </div>

      {syncMessage && <div className="alert alert-success">{syncMessage}</div>}

      {(interviewBenchmarks.length > 0 || aptitudeBenchmarks.length > 0) && (
        <div className="card" style={{ marginBottom: '1.25rem' }}>
          <div className="row-between" style={{ marginBottom: '0.85rem' }}>
            <div className="row-wrap">
              <Sparkles size={18} color="#a5b4fc" />
              <div>
                <h3 className="card-title" style={{ margin: 0 }}>
                  Platform-Derived Interview & Aptitude Benchmarks
                </h3>
                <p className="card-sub">
                  Computed from your synced LeetCode (Interview), CodeChef (Aptitude/Speed), and GeeksforGeeks profiles.
                </p>
              </div>
            </div>
          </div>
          <div className="grid grid-2">
            {interviewBenchmarks.map((b) => (
              <div
                key={`iv-${b.platform}`}
                style={{
                  background: 'var(--bg)',
                  border: '1px solid var(--border)',
                  borderRadius: 10,
                  padding: '0.85rem',
                }}
              >
                <div className="row-between" style={{ marginBottom: '0.25rem' }}>
                  <strong style={{ fontSize: '0.9rem' }}>{b.label}</strong>
                  <span className="badge badge-emerald">{b.score}%</span>
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                  @{b.username} · {b.basis}
                </div>
              </div>
            ))}
            {aptitudeBenchmarks.map((b) => (
              <div
                key={`apt-${b.platform}`}
                style={{
                  background: 'var(--bg)',
                  border: '1px solid var(--border)',
                  borderRadius: 10,
                  padding: '0.85rem',
                }}
              >
                <div className="row-between" style={{ marginBottom: '0.25rem' }}>
                  <strong style={{ fontSize: '0.9rem' }}>{b.label}</strong>
                  <span className="badge badge-cyan">{b.score}%</span>
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                  @{b.username} · {b.category} · {b.basis}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Aptitude Category Breakdown Chart */}
      <div className="card" style={{ marginBottom: '1.25rem' }}>
        <div className="row-between" style={{ marginBottom: '0.75rem' }}>
          <div className="row-wrap">
            <Brain size={18} color="#22d3ee" />
            <div>
              <h3 className="card-title" style={{ margin: 0 }}>
                Aptitude Category Performance
              </h3>
              <p className="card-sub">Average accuracy % by Online Assessment section.</p>
            </div>
          </div>
          <span className="badge badge-cyan">Overall Avg: {analytics.summary.avg_aptitude_score}%</span>
        </div>

        <div style={{ width: '100%', height: 220 }}>
          {analytics.aptitude_categories.length > 0 ? (
            <ResponsiveContainer>
              <BarChart data={analytics.aptitude_categories}>
                <CartesianGrid strokeDasharray="3 3" stroke="#243047" />
                <XAxis dataKey="category" stroke="#94a3b8" fontSize={12} />
                <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
                <Tooltip contentStyle={{ background: '#111827', border: '1px solid #324261', borderRadius: 10 }} />
                <Bar dataKey="avg_score" name="Average %" fill="#06b6d4" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="card-sub">No aptitude logs yet.</p>
          )}
        </div>
      </div>

      <div className="grid grid-2">
        {/* Mock Interviews List */}
        <div className="card">
          <div className="row-between" style={{ marginBottom: '0.9rem' }}>
            <div className="row-wrap">
              <Mic size={18} color="#34d399" />
              <h3 className="card-title" style={{ margin: 0 }}>
                Mock Interviews ({mocks.length})
              </h3>
            </div>
            <span className="badge badge-emerald">Avg: {analytics.summary.avg_mock_score}%</span>
          </div>

          <div className="grid" style={{ gap: '0.85rem' }}>
            {mocks.map((m) => (
              <div
                key={m.id}
                style={{
                  background: 'var(--bg)',
                  border: '1px solid var(--border)',
                  borderRadius: 11,
                  padding: '0.9rem',
                }}
              >
                <div className="row-between" style={{ marginBottom: '0.35rem' }}>
                  <strong>{m.title}</strong>
                  <span className={`badge ${m.score >= 75 ? 'badge-emerald' : 'badge-amber'}`}>
                    {m.score}/{m.max_score}
                  </span>
                </div>
                <div className="row-wrap" style={{ fontSize: '0.77rem', color: 'var(--text-dim)', marginBottom: '0.5rem' }}>
                  <span className="badge badge-primary">{m.round_type}</span>
                  {m.company_target && <span>Target: {m.company_target}</span>}
                  <span>{m.interview_date}</span>
                </div>
                <div className="row-wrap" style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginBottom: '0.45rem' }}>
                  <span>Problem Solving: {m.problem_solving_score}%</span>
                  <span>·</span>
                  <span>Communication: {m.communication_score}%</span>
                </div>
                {m.strengths && (
                  <div style={{ fontSize: '0.8rem', color: '#6ee7b7' }}>Strengths: {m.strengths}</div>
                )}
                {m.areas_to_improve && (
                  <div style={{ fontSize: '0.8rem', color: '#fbbf24', marginTop: '0.2rem' }}>
                    Improve: {m.areas_to_improve}
                  </div>
                )}
                <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '0.5rem' }}>
                  <button
                    className="btn btn-danger btn-sm"
                    onClick={async () => {
                      await api.deleteMock(m.id);
                      await onRefresh();
                    }}
                  >
                    <Trash2 size={12} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Aptitude Logs List */}
        <div className="card">
          <div className="row-between" style={{ marginBottom: '0.9rem' }}>
            <h3 className="card-title" style={{ margin: 0 }}>
              Aptitude Test Logs ({aptitude.length})
            </h3>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Test</th>
                  <th>Section</th>
                  <th>Score</th>
                  <th>Accuracy</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {aptitude.map((a) => (
                  <tr key={a.id}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{a.title}</div>
                      <div style={{ fontSize: '0.74rem', color: 'var(--text-dim)' }}>
                        {a.test_date} · {a.time_taken_min} min
                      </div>
                    </td>
                    <td>
                      <span className="badge badge-primary">{a.category}</span>
                    </td>
                    <td>
                      <span className={`badge ${a.score >= 75 ? 'badge-emerald' : 'badge-amber'}`}>
                        {a.score}%
                      </span>
                    </td>
                    <td className="mono">
                      {a.correct_answers}/{a.total_questions}
                    </td>
                    <td>
                      <button
                        className="btn btn-danger btn-sm"
                        onClick={async () => {
                          await api.deleteAptitude(a.id);
                          await onRefresh();
                        }}
                      >
                        <Trash2 size={12} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {showMockModal && (
        <div className="modal-backdrop" onClick={() => setShowMockModal(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 style={{ marginTop: 0 }}>Log Mock Interview</h3>
            <form onSubmit={handleAddMock}>
              <div className="field">
                <label>Session Title</label>
                <input
                  className="input"
                  required
                  value={mockForm.title}
                  onChange={(e) => setMockForm({ ...mockForm, title: e.target.value })}
                  placeholder="e.g. DSA Round — Trees & Graphs"
                />
              </div>
              <div className="grid grid-2">
                <div className="field">
                  <label>Round Type</label>
                  <select
                    className="select"
                    value={mockForm.round_type}
                    onChange={(e) => setMockForm({ ...mockForm, round_type: e.target.value })}
                  >
                    <option value="DSA">DSA</option>
                    <option value="System Design">System Design</option>
                    <option value="Core CS">Core CS</option>
                    <option value="HR / Behavioral">HR / Behavioral</option>
                    <option value="Full Loop">Full Loop</option>
                  </select>
                </div>
                <div className="field">
                  <label>Target Company</label>
                  <input
                    className="input"
                    value={mockForm.company_target}
                    onChange={(e) => setMockForm({ ...mockForm, company_target: e.target.value })}
                    placeholder="e.g. Microsoft"
                  />
                </div>
              </div>
              <div className="grid grid-3">
                <div className="field">
                  <label>Overall Score (%)</label>
                  <input
                    className="input"
                    type="number"
                    min={0}
                    max={100}
                    value={mockForm.score}
                    onChange={(e) => setMockForm({ ...mockForm, score: Number(e.target.value) })}
                  />
                </div>
                <div className="field">
                  <label>Problem Solving %</label>
                  <input
                    className="input"
                    type="number"
                    min={0}
                    max={100}
                    value={mockForm.problem_solving_score}
                    onChange={(e) => setMockForm({ ...mockForm, problem_solving_score: Number(e.target.value) })}
                  />
                </div>
                <div className="field">
                  <label>Communication %</label>
                  <input
                    className="input"
                    type="number"
                    min={0}
                    max={100}
                    value={mockForm.communication_score}
                    onChange={(e) => setMockForm({ ...mockForm, communication_score: Number(e.target.value) })}
                  />
                </div>
              </div>
              <div className="field">
                <label>Strengths</label>
                <input
                  className="input"
                  value={mockForm.strengths}
                  onChange={(e) => setMockForm({ ...mockForm, strengths: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Areas to Improve</label>
                <textarea
                  className="textarea"
                  value={mockForm.areas_to_improve}
                  onChange={(e) => setMockForm({ ...mockForm, areas_to_improve: e.target.value })}
                />
              </div>
              <div className="row-wrap" style={{ justifyContent: 'flex-end' }}>
                <button type="button" className="btn" onClick={() => setShowMockModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Mock
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {showAptModal && (
        <div className="modal-backdrop" onClick={() => setShowAptModal(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 style={{ marginTop: 0 }}>Log Aptitude Test</h3>
            <form onSubmit={handleAddApt}>
              <div className="field">
                <label>Test / Drill Name</label>
                <input
                  className="input"
                  required
                  value={aptForm.title}
                  onChange={(e) => setAptForm({ ...aptForm, title: e.target.value })}
                  placeholder="e.g. Time, Speed & Distance Set #2"
                />
              </div>
              <div className="grid grid-2">
                <div className="field">
                  <label>Category</label>
                  <select
                    className="select"
                    value={aptForm.category}
                    onChange={(e) => setAptForm({ ...aptForm, category: e.target.value })}
                  >
                    <option value="Quantitative">Quantitative</option>
                    <option value="Logical Reasoning">Logical Reasoning</option>
                    <option value="Verbal Ability">Verbal Ability</option>
                    <option value="Data Interpretation">Data Interpretation</option>
                    <option value="Mixed Mock">Mixed Mock</option>
                  </select>
                </div>
                <div className="field">
                  <label>Test Date</label>
                  <input
                    className="input"
                    type="date"
                    value={aptForm.test_date}
                    onChange={(e) => setAptForm({ ...aptForm, test_date: e.target.value })}
                  />
                </div>
              </div>
              <div className="grid grid-3">
                <div className="field">
                  <label>Total Questions</label>
                  <input
                    className="input"
                    type="number"
                    min={1}
                    value={aptForm.total_questions}
                    onChange={(e) => setAptForm({ ...aptForm, total_questions: Number(e.target.value) })}
                  />
                </div>
                <div className="field">
                  <label>Correct Answers</label>
                  <input
                    className="input"
                    type="number"
                    min={0}
                    max={aptForm.total_questions}
                    value={aptForm.correct_answers}
                    onChange={(e) => setAptForm({ ...aptForm, correct_answers: Number(e.target.value) })}
                  />
                </div>
                <div className="field">
                  <label>Time (min)</label>
                  <input
                    className="input"
                    type="number"
                    min={1}
                    value={aptForm.time_taken_min}
                    onChange={(e) => setAptForm({ ...aptForm, time_taken_min: Number(e.target.value) })}
                  />
                </div>
              </div>
              <div className="row-wrap" style={{ justifyContent: 'flex-end' }}>
                <button type="button" className="btn" onClick={() => setShowAptModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Test
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
