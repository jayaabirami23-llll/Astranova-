import { useState, type FormEvent } from 'react';
import { Code2, LineChart, ShieldCheck, Sparkles, Target } from 'lucide-react';
import { api, setStoredToken } from '../api';
import type { StudentProfile } from '../types';

interface AuthViewProps {
  onSuccess: (student: StudentProfile) => void;
}

export function AuthView({ onSuccess }: AuthViewProps) {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('demo@placementprep.dev');
  const [password, setPassword] = useState('Demo@123');
  const [name, setName] = useState('');
  const [college, setCollege] = useState('');
  const [branch, setBranch] = useState('Computer Science & Engineering');
  const [graduationYear, setGraduationYear] = useState(2027);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res =
        mode === 'login'
          ? await api.login(email, password)
          : await api.register({
              name,
              email,
              password,
              college,
              branch,
              graduation_year: graduationYear,
            });
      setStoredToken(res.access_token);
      onSuccess(res.student);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  }

  async function handleDemoLogin() {
    setError('');
    setLoading(true);
    try {
      const res = await api.login('demo@placementprep.dev', 'Demo@123');
      setStoredToken(res.access_token);
      onSuccess(res.student);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Demo sign-in failed.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-hero">
        <span className="badge badge-primary">
          <Sparkles size={13} /> Campus Placement Readiness Hub
        </span>
        <h1>All your coding profiles & placement prep in one command center.</h1>
        <p>
          Integrate your solved problems and ratings from <strong>LeetCode, HackerRank, Codeforces, and GitHub</strong>,
          track topic-wise DSA mastery, manage technical projects, log mock interviews & aptitude tests, and spot
          weak areas before placement drives begin.
        </p>

        <div className="feature-pills">
          <span className="feature-pill">
            <Code2 size={15} color="#a5b4fc" /> Live Profile Sync
          </span>
          <span className="feature-pill">
            <LineChart size={15} color="#34d399" /> Readiness Analytics
          </span>
          <span className="feature-pill">
            <Target size={15} color="#fbbf24" /> Weak-Area Detection
          </span>
          <span className="feature-pill">
            <ShieldCheck size={15} color="#22d3ee" /> Mock & Aptitude Logs
          </span>
        </div>
      </div>

      <div className="auth-card">
        <div className="row-between" style={{ marginBottom: '1.25rem' }}>
          <div>
            <h2 style={{ margin: 0, fontSize: '1.3rem' }}>
              {mode === 'login' ? 'Welcome back' : 'Create student account'}
            </h2>
            <p className="card-sub" style={{ marginTop: '0.2rem' }}>
              {mode === 'login'
                ? 'Sign in or launch the pre-seeded demo student.'
                : 'Start tracking your campus placement journey.'}
            </p>
          </div>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => {
              setMode(mode === 'login' ? 'register' : 'login');
              setError('');
            }}
          >
            {mode === 'login' ? 'Register' : 'Sign In'}
          </button>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        <form onSubmit={handleSubmit}>
          {mode === 'register' && (
            <>
              <div className="field">
                <label>Full Name</label>
                <input
                  className="input"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Karthik Raja"
                />
              </div>
              <div className="grid grid-2">
                <div className="field">
                  <label>College</label>
                  <input
                    className="input"
                    value={college}
                    onChange={(e) => setCollege(e.target.value)}
                    placeholder="College name"
                  />
                </div>
                <div className="field">
                  <label>Graduation Year</label>
                  <input
                    className="input"
                    type="number"
                    value={graduationYear}
                    onChange={(e) => setGraduationYear(Number(e.target.value))}
                  />
                </div>
              </div>
              <div className="field">
                <label>Branch / Department</label>
                <input
                  className="input"
                  value={branch}
                  onChange={(e) => setBranch(e.target.value)}
                />
              </div>
            </>
          )}

          <div className="field">
            <label>Email</label>
            <input
              className="input"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="student@college.edu"
            />
          </div>

          <div className="field">
            <label>Password</label>
            <input
              className="input"
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 6 characters"
            />
          </div>

          <button className="btn btn-primary" style={{ width: '100%', marginTop: '0.35rem' }} disabled={loading}>
            {loading ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>

        {mode === 'login' && (
          <div style={{ marginTop: '1rem', paddingTop: '1rem', borderTop: '1px solid var(--border)' }}>
            <button
              type="button"
              className="btn btn-emerald"
              style={{ width: '100%' }}
              disabled={loading}
              onClick={handleDemoLogin}
            >
              Launch Demo Student (Aarav Sharma)
            </button>
            <p className="card-sub" style={{ textAlign: 'center', marginTop: '0.5rem', fontSize: '0.78rem' }}>
              Demo credentials: <span className="mono">demo@placementprep.dev</span> / <span className="mono">Demo@123</span>
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
