import { useState } from 'react';
import {
  CheckCircle2,
  Download,
  Edit3,
  ExternalLink,
  RefreshCw,
  Terminal,
  AlertCircle,
} from 'lucide-react';
import { api } from '../api';
import type { PlatformProfile, StudentProfile } from '../types';

interface PlatformsViewProps {
  profile: StudentProfile;
  platforms: PlatformProfile[];
  onRefresh: () => Promise<void>;
}

type PlatformKey = 'leetcode' | 'codechef' | 'gfg' | 'hackerrank' | 'codeforces' | 'github';

const PLATFORM_META: Array<{
  key: PlatformKey;
  title: string;
  subtitle: string;
  placeholder: string;
  supportsImportProblems: boolean;
}> = [
  {
    key: 'leetcode',
    title: 'LeetCode',
    subtitle: 'GraphQL live sync: Easy/Medium/Hard counts, topic tags, contest rating & recent ACs',
    placeholder: 'e.g. neal_wu',
    supportsImportProblems: true,
  },
  {
    key: 'codechef',
    title: 'CodeChef',
    subtitle: 'Public profile sync: rating, star level, contests & aptitude/speed benchmark',
    placeholder: 'e.g. iceknight1093',
    supportsImportProblems: false,
  },
  {
    key: 'gfg',
    title: 'GeeksforGeeks (GFG)',
    subtitle: 'Practice API sync: School/Basic/Easy/Medium/Hard counts, Coding Score & recent problems',
    placeholder: 'e.g. striver',
    supportsImportProblems: true,
  },
  {
    key: 'hackerrank',
    title: 'HackerRank',
    subtitle: 'Public profile & badges sync with instant manual override fallback',
    placeholder: 'e.g. your_hackerrank_id',
    supportsImportProblems: true,
  },
  {
    key: 'codeforces',
    title: 'Codeforces',
    subtitle: 'Official REST API: rating, rank, difficulty buckets & solved tags',
    placeholder: 'e.g. tourist',
    supportsImportProblems: true,
  },
  {
    key: 'github',
    title: 'GitHub',
    subtitle: 'REST API: public repositories, stars, top languages & one-click project import',
    placeholder: 'e.g. torvalds',
    supportsImportProblems: false,
  },
];

export function PlatformsView({ profile, platforms, onRefresh }: PlatformsViewProps) {
  const [handles, setHandles] = useState<Record<PlatformKey, string>>({
    leetcode: profile.leetcode_username || '',
    codechef: profile.codechef_username || '',
    gfg: profile.gfg_username || '',
    hackerrank: profile.hackerrank_username || '',
    codeforces: profile.codeforces_username || '',
    github: profile.github_username || '',
  });
  const [syncing, setSyncing] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [manualModal, setManualModal] = useState<PlatformKey | null>(null);
  const [manualForm, setManualForm] = useState({
    username: '',
    total_solved: 0,
    easy_solved: 0,
    medium_solved: 0,
    hard_solved: 0,
    rating: 0,
    rank_label: '',
    badges_count: 0,
    notes: '',
  });

  const byKey = Object.fromEntries(platforms.map((p) => [p.platform, p])) as Partial<
    Record<PlatformKey, PlatformProfile>
  >;

  async function handleSync(platform: PlatformKey | 'all') {
    setNotice(null);
    setSyncing(platform);
    try {
      if (platform === 'all') {
        await api.updateProfile({
          leetcode_username: handles.leetcode,
          codechef_username: handles.codechef,
          gfg_username: handles.gfg,
          hackerrank_username: handles.hackerrank,
          codeforces_username: handles.codeforces,
          github_username: handles.github,
        });
        const res = await api.syncPlatform('all');
        const errEntries = Object.entries(res.errors || {});
        if (errEntries.length > 0) {
          setNotice({
            type: 'error',
            text: `Synced ${res.synced.length} profile(s). Issues: ${errEntries
              .map(([k, v]) => `${k}: ${v}`)
              .join(' | ')}`,
          });
        } else {
          setNotice({ type: 'success', text: 'All configured coding profiles synced live!' });
        }
      } else {
        const res = await api.syncPlatform(platform, handles[platform]);
        const err = res.errors?.[platform];
        if (err) {
          setNotice({ type: 'error', text: `${platform}: ${err}` });
        } else {
          setNotice({ type: 'success', text: `${platform.toUpperCase()} synced successfully!` });
        }
      }
      await onRefresh();
    } catch (err) {
      setNotice({ type: 'error', text: err instanceof Error ? err.message : 'Sync failed.' });
    } finally {
      setSyncing(null);
    }
  }

  function openManualModal(key: PlatformKey) {
    const existing = byKey[key];
    setManualForm({
      username: handles[key] || existing?.username || '',
      total_solved: existing?.total_solved || 0,
      easy_solved: existing?.easy_solved || 0,
      medium_solved: existing?.medium_solved || 0,
      hard_solved: existing?.hard_solved || 0,
      rating: existing?.rating || 0,
      rank_label: existing?.rank_label || '',
      badges_count: existing?.badges_count || 0,
      notes: existing?.raw_data?.note || '',
    });
    setManualModal(key);
  }

  async function submitManual() {
    if (!manualModal) return;
    setNotice(null);
    try {
      await api.updatePlatformManual(manualModal, manualForm);
      setHandles((prev) => ({ ...prev, [manualModal]: manualForm.username }));
      setManualModal(null);
      await onRefresh();
      setNotice({ type: 'success', text: `Updated ${manualModal} stats.` });
    } catch (err) {
      setNotice({ type: 'error', text: err instanceof Error ? err.message : 'Update failed.' });
    }
  }

  async function handleImportRecent(platform: PlatformKey) {
    setNotice(null);
    try {
      const res = await api.importRecentProblems(platform);
      await onRefresh();
      setNotice({
        type: 'success',
        text: `Imported ${res.imported_count} new problem(s) and updated ${res.updated_count || 0} existing problem(s) with real topics & difficulties from ${platform}.`,
      });
    } catch (err) {
      setNotice({ type: 'error', text: err instanceof Error ? err.message : 'Import failed.' });
    }
  }

  async function handleImportRepos() {
    setNotice(null);
    try {
      const res = await api.importGithubRepos([]);
      await onRefresh();
      setNotice({
        type: 'success',
        text: `Imported ${res.imported_count} GitHub repo(s) into Projects & Skills.`,
      });
    } catch (err) {
      setNotice({ type: 'error', text: err instanceof Error ? err.message : 'Import failed.' });
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Coding Profiles Integration Hub</h2>
          <p>
            Connect your LeetCode, CodeChef, GeeksforGeeks, HackerRank, Codeforces, and GitHub handles to pull
            solved counts, topic breakdowns, and interview/aptitude benchmarks.
          </p>
        </div>
        <button className="btn btn-primary" disabled={syncing !== null} onClick={() => handleSync('all')}>
          <RefreshCw size={16} className={syncing === 'all' ? 'spin' : ''} />
          {syncing === 'all' ? 'Syncing All...' : 'Sync All Platforms'}
        </button>
      </div>

      {notice && (
        <div className={`alert ${notice.type === 'success' ? 'alert-success' : 'alert-error'}`}>
          {notice.text}
        </div>
      )}

      <div className="grid grid-2">
        {PLATFORM_META.map((meta) => {
          const snap = byKey[meta.key];
          const topics = snap?.raw_data?.topics || [];
          const recent = snap?.raw_data?.recentSubmissions || [];
          const repos = snap?.raw_data?.repos || [];

          return (
            <div key={meta.key} className="card" style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
              <div className="row-between">
                <div>
                  <div className="row-wrap" style={{ gap: '0.5rem' }}>
                    <Terminal size={17} color="#a5b4fc" />
                    <h3 className="card-title" style={{ margin: 0 }}>
                      {meta.title}
                    </h3>
                    {snap && (
                      <span
                        className={`badge ${
                          snap.status === 'synced'
                            ? 'badge-emerald'
                            : snap.status === 'error'
                            ? 'badge-rose'
                            : 'badge-amber'
                        }`}
                      >
                        {snap.status === 'synced' ? <CheckCircle2 size={12} /> : <AlertCircle size={12} />}
                        {snap.status}
                      </span>
                    )}
                  </div>
                  <p className="card-sub" style={{ marginTop: '0.25rem' }}>
                    {meta.subtitle}
                  </p>
                </div>
              </div>

              {/* Handle input + Sync */}
              <div className="row-wrap">
                <input
                  className="input"
                  style={{ flex: 1, minWidth: 160 }}
                  placeholder={meta.placeholder}
                  value={handles[meta.key]}
                  onChange={(e) => setHandles((prev) => ({ ...prev, [meta.key]: e.target.value }))}
                />
                <button
                  className="btn btn-primary btn-sm"
                  disabled={syncing !== null || !handles[meta.key].trim()}
                  onClick={() => handleSync(meta.key)}
                >
                  <RefreshCw size={14} className={syncing === meta.key ? 'spin' : ''} />
                  {syncing === meta.key ? 'Syncing...' : 'Sync Live'}
                </button>
                <button className="btn btn-sm" onClick={() => openManualModal(meta.key)}>
                  <Edit3 size={14} /> Manual
                </button>
              </div>

              {snap ? (
                <>
                  <div
                    style={{
                      display: 'grid',
                      gridTemplateColumns: 'repeat(3, minmax(0, 1fr))',
                      gap: '0.6rem',
                      background: 'var(--bg)',
                      border: '1px solid var(--border)',
                      borderRadius: 10,
                      padding: '0.75rem',
                    }}
                  >
                    <div>
                      <div style={{ fontSize: '0.73rem', color: 'var(--text-dim)' }}>
                        {meta.key === 'github' ? 'Public Repos' : 'Total Solved'}
                      </div>
                      <div style={{ fontSize: '1.35rem', fontWeight: 800 }}>{snap.total_solved}</div>
                    </div>
                    <div>
                      <div style={{ fontSize: '0.73rem', color: 'var(--text-dim)' }}>
                        {meta.key === 'github' ? 'Total Stars' : 'Rating / Level'}
                      </div>
                      <div style={{ fontSize: '1.2rem', fontWeight: 700 }}>{snap.rating || '—'}</div>
                    </div>
                    <div>
                      <div style={{ fontSize: '0.73rem', color: 'var(--text-dim)' }}>Rank / Badge</div>
                      <div style={{ fontSize: '0.88rem', fontWeight: 600, marginTop: '0.2rem' }}>
                        {snap.rank_label || `${snap.badges_count} badges`}
                      </div>
                    </div>
                  </div>

                  {meta.key !== 'github' && (
                    <div className="row-wrap">
                      <span className="badge badge-emerald">Easy: {snap.easy_solved}</span>
                      <span className="badge badge-amber">Medium: {snap.medium_solved}</span>
                      <span className="badge badge-rose">Hard: {snap.hard_solved}</span>
                      {snap.raw_data?.streak ? (
                        <span className="badge badge-cyan">Streak: {snap.raw_data.streak}d</span>
                      ) : null}
                    </div>
                  )}

                  {topics.length > 0 && (
                    <div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginBottom: '0.4rem', fontWeight: 600 }}>
                        Top Synced Topics
                      </div>
                      <div className="row-wrap">
                        {topics.slice(0, 7).map((t) => (
                          <span key={t.topic} className="badge badge-primary">
                            {t.topic}: {t.solved}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {meta.supportsImportProblems && recent.length > 0 && (
                    <div style={{ borderTop: '1px solid var(--border)', paddingTop: '0.75rem' }}>
                      <div className="row-between" style={{ marginBottom: '0.45rem' }}>
                        <span style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-muted)' }}>
                          Recent Submissions ({recent.length})
                        </span>
                        <button className="btn btn-emerald btn-sm" onClick={() => handleImportRecent(meta.key)}>
                          <Download size={13} /> Import to DSA Tracker
                        </button>
                      </div>
                      <div className="grid" style={{ gap: '0.35rem' }}>
                        {recent.slice(0, 3).map((item, i) => (
                          <div key={i} style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                            • {item.title}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {meta.key === 'github' && repos.length > 0 && (
                    <div style={{ borderTop: '1px solid var(--border)', paddingTop: '0.75rem' }}>
                      <div className="row-between" style={{ marginBottom: '0.45rem' }}>
                        <span style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-muted)' }}>
                          Synced Repositories ({repos.length})
                        </span>
                        <button className="btn btn-emerald btn-sm" onClick={handleImportRepos}>
                          <Download size={13} /> Import Repos to Projects
                        </button>
                      </div>
                      <div className="grid" style={{ gap: '0.4rem' }}>
                        {repos.slice(0, 3).map((repo) => (
                          <div key={repo.name} className="row-between" style={{ fontSize: '0.82rem' }}>
                            <a href={repo.url} target="_blank" rel="noreferrer" className="row-wrap" style={{ gap: '0.3rem', color: '#a5b4fc' }}>
                              {repo.name} <ExternalLink size={12} />
                            </a>
                            <span style={{ color: 'var(--text-dim)' }}>
                              {repo.language} · ★ {repo.stars}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <div style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>
                    {snap.status_message} · Last updated {new Date(snap.last_synced_at).toLocaleString()}
                  </div>
                </>
              ) : (
                <p className="card-sub">No snapshot yet. Enter your {meta.title} username and click Sync Live.</p>
              )}
            </div>
          );
        })}
      </div>

      {manualModal && (
        <div className="modal-backdrop" onClick={() => setManualModal(null)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 style={{ marginTop: 0 }}>Manual Stats Update — {manualModal.toUpperCase()}</h3>
            <p className="card-sub" style={{ marginBottom: '1rem' }}>
              Useful when a platform blocks automated scraping or when combining private/college contest counts.
            </p>
            <div className="field">
              <label>Username / Handle</label>
              <input
                className="input"
                value={manualForm.username}
                onChange={(e) => setManualForm({ ...manualForm, username: e.target.value })}
              />
            </div>
            <div className="grid grid-2">
              <div className="field">
                <label>Total Solved / Repos</label>
                <input
                  className="input"
                  type="number"
                  value={manualForm.total_solved}
                  onChange={(e) => setManualForm({ ...manualForm, total_solved: Number(e.target.value) })}
                />
              </div>
              <div className="field">
                <label>Rating / Level</label>
                <input
                  className="input"
                  type="number"
                  value={manualForm.rating}
                  onChange={(e) => setManualForm({ ...manualForm, rating: Number(e.target.value) })}
                />
              </div>
            </div>
            <div className="grid grid-3">
              <div className="field">
                <label>Easy</label>
                <input
                  className="input"
                  type="number"
                  value={manualForm.easy_solved}
                  onChange={(e) => setManualForm({ ...manualForm, easy_solved: Number(e.target.value) })}
                />
              </div>
              <div className="field">
                <label>Medium</label>
                <input
                  className="input"
                  type="number"
                  value={manualForm.medium_solved}
                  onChange={(e) => setManualForm({ ...manualForm, medium_solved: Number(e.target.value) })}
                />
              </div>
              <div className="field">
                <label>Hard</label>
                <input
                  className="input"
                  type="number"
                  value={manualForm.hard_solved}
                  onChange={(e) => setManualForm({ ...manualForm, hard_solved: Number(e.target.value) })}
                />
              </div>
            </div>
            <div className="grid grid-2">
              <div className="field">
                <label>Rank / Star Label</label>
                <input
                  className="input"
                  value={manualForm.rank_label}
                  onChange={(e) => setManualForm({ ...manualForm, rank_label: e.target.value })}
                  placeholder="e.g. 5★ Problem Solving"
                />
              </div>
              <div className="field">
                <label>Badges Count</label>
                <input
                  className="input"
                  type="number"
                  value={manualForm.badges_count}
                  onChange={(e) => setManualForm({ ...manualForm, badges_count: Number(e.target.value) })}
                />
              </div>
            </div>
            <div className="row-wrap" style={{ justifyContent: 'flex-end', marginTop: '0.5rem' }}>
              <button className="btn" onClick={() => setManualModal(null)}>
                Cancel
              </button>
              <button className="btn btn-primary" onClick={submitManual}>
                Save Stats
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
