import { useState, type FormEvent } from 'react';
import { ExternalLink, FolderGit2, Layers, Plus, Star, Trash2 } from 'lucide-react';
import { api } from '../api';
import type { ProjectItem, SkillItem } from '../types';

interface PortfolioViewProps {
  projects: ProjectItem[];
  skills: SkillItem[];
  onRefresh: () => Promise<void>;
}

export function PortfolioView({ projects, skills, onRefresh }: PortfolioViewProps) {
  const [showProjModal, setShowProjModal] = useState(false);
  const [showSkillModal, setShowSkillModal] = useState(false);
  const [projForm, setProjForm] = useState({
    title: '',
    description: '',
    tech_stack_text: '',
    github_url: '',
    live_url: '',
    status: 'In Progress' as ProjectItem['status'],
    highlights: '',
  });
  const [skillForm, setSkillForm] = useState({
    name: '',
    category: 'Language',
    proficiency: 70,
    target_proficiency: 85,
    verified_via: '',
  });

  async function handleAddProject(e: FormEvent) {
    e.preventDefault();
    await api.createProject({
      title: projForm.title,
      description: projForm.description,
      tech_stack: projForm.tech_stack_text
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      github_url: projForm.github_url,
      live_url: projForm.live_url,
      status: projForm.status,
      highlights: projForm.highlights,
    });
    setShowProjModal(false);
    setProjForm({
      title: '',
      description: '',
      tech_stack_text: '',
      github_url: '',
      live_url: '',
      status: 'In Progress',
      highlights: '',
    });
    await onRefresh();
  }

  async function handleToggleProjectStatus(proj: ProjectItem) {
    const order: ProjectItem['status'][] = ['Planned', 'In Progress', 'Completed'];
    const next = order[(order.indexOf(proj.status) + 1) % order.length];
    await api.updateProject(proj.id, { status: next });
    await onRefresh();
  }

  async function handleAddSkill(e: FormEvent) {
    e.preventDefault();
    await api.createSkill(skillForm);
    setShowSkillModal(false);
    setSkillForm({
      name: '',
      category: 'Language',
      proficiency: 70,
      target_proficiency: 85,
      verified_via: '',
    });
    await onRefresh();
  }

  async function handleBumpSkill(skill: SkillItem, delta: number) {
    const next = Math.max(0, Math.min(100, skill.proficiency + delta));
    await api.updateSkill(skill.id, { proficiency: next });
    await onRefresh();
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Projects & Technical Skills</h2>
          <p>Manage resume-ready software projects (or import from GitHub) and track CS/tech skill proficiency.</p>
        </div>
        <div className="row-wrap">
          <button className="btn" onClick={() => setShowSkillModal(true)}>
            <Plus size={16} /> Add Skill
          </button>
          <button className="btn btn-primary" onClick={() => setShowProjModal(true)}>
            <Plus size={16} /> Add Project
          </button>
        </div>
      </div>

      {/* Projects Section */}
      <div style={{ marginBottom: '1.5rem' }}>
        <div className="row-wrap" style={{ marginBottom: '0.75rem' }}>
          <FolderGit2 size={18} color="#a5b4fc" />
          <h3 style={{ margin: 0 }}>Technical Projects ({projects.length})</h3>
        </div>

        <div className="grid grid-3">
          {projects.map((p) => (
            <div key={p.id} className="card" style={{ display: 'flex', flexDirection: 'column', gap: '0.7rem' }}>
              <div className="row-between">
                <strong style={{ fontSize: '1rem' }}>{p.title}</strong>
                <button
                  type="button"
                  className={`badge ${
                    p.status === 'Completed' ? 'badge-emerald' : p.status === 'In Progress' ? 'badge-amber' : 'badge-cyan'
                  }`}
                  style={{ cursor: 'pointer' }}
                  title="Click to cycle status"
                  onClick={() => handleToggleProjectStatus(p)}
                >
                  {p.status}
                </button>
              </div>
              <p className="card-sub" style={{ lineHeight: 1.5 }}>
                {p.description || 'No description added.'}
              </p>
              {p.highlights && (
                <div style={{ fontSize: '0.8rem', color: '#34d399' }}>Impact: {p.highlights}</div>
              )}
              <div className="row-wrap">
                {p.tech_stack.map((tech) => (
                  <span key={tech} className="badge badge-primary">
                    {tech}
                  </span>
                ))}
                {p.stars > 0 && (
                  <span className="badge badge-amber">
                    <Star size={11} /> {p.stars}
                  </span>
                )}
              </div>
              <div className="row-between" style={{ marginTop: 'auto', paddingTop: '0.6rem', borderTop: '1px solid var(--border)' }}>
                <div className="row-wrap">
                  {p.github_url && (
                    <a href={p.github_url} target="_blank" rel="noreferrer" className="btn btn-sm">
                      GitHub <ExternalLink size={12} />
                    </a>
                  )}
                  {p.live_url && (
                    <a href={p.live_url} target="_blank" rel="noreferrer" className="btn btn-sm">
                      Live <ExternalLink size={12} />
                    </a>
                  )}
                </div>
                <button
                  className="btn btn-danger btn-sm"
                  onClick={async () => {
                    await api.deleteProject(p.id);
                    await onRefresh();
                  }}
                >
                  <Trash2 size={13} />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Technical Skills Section */}
      <div className="card">
        <div className="row-between" style={{ marginBottom: '1rem' }}>
          <div className="row-wrap">
            <Layers size={18} color="#34d399" />
            <h3 className="card-title" style={{ margin: 0 }}>
              Technical & CS Core Skills ({skills.length})
            </h3>
          </div>
        </div>

        <div className="grid grid-3">
          {skills.map((s) => {
            const gap = s.target_proficiency - s.proficiency;
            return (
              <div
                key={s.id}
                style={{
                  background: 'var(--bg)',
                  border: '1px solid var(--border)',
                  borderRadius: 10,
                  padding: '0.85rem',
                }}
              >
                <div className="row-between" style={{ marginBottom: '0.35rem' }}>
                  <div>
                    <strong style={{ fontSize: '0.92rem' }}>{s.name}</strong>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>{s.category}</div>
                  </div>
                  <span className={`badge ${gap > 10 ? 'badge-amber' : 'badge-emerald'}`}>
                    {s.proficiency}% / {s.target_proficiency}%
                  </span>
                </div>
                <div className="progress-track" style={{ margin: '0.5rem 0' }}>
                  <div className="progress-fill" style={{ width: `${s.proficiency}%` }} />
                </div>
                <div className="row-between" style={{ marginTop: '0.5rem' }}>
                  <span style={{ fontSize: '0.74rem', color: 'var(--text-muted)' }}>
                    {s.verified_via || 'Self-tracked'}
                  </span>
                  <div className="row-wrap" style={{ gap: '0.3rem' }}>
                    <button className="btn btn-sm" onClick={() => handleBumpSkill(s, -5)}>
                      -5%
                    </button>
                    <button className="btn btn-sm" onClick={() => handleBumpSkill(s, 5)}>
                      +5%
                    </button>
                    <button
                      className="btn btn-danger btn-sm"
                      onClick={async () => {
                        await api.deleteSkill(s.id);
                        await onRefresh();
                      }}
                    >
                      <Trash2 size={12} />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {showProjModal && (
        <div className="modal-backdrop" onClick={() => setShowProjModal(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 style={{ marginTop: 0 }}>Add Project</h3>
            <form onSubmit={handleAddProject}>
              <div className="field">
                <label>Project Title</label>
                <input
                  className="input"
                  required
                  value={projForm.title}
                  onChange={(e) => setProjForm({ ...projForm, title: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Description</label>
                <textarea
                  className="textarea"
                  value={projForm.description}
                  onChange={(e) => setProjForm({ ...projForm, description: e.target.value })}
                />
              </div>
              <div className="grid grid-2">
                <div className="field">
                  <label>Tech Stack (comma separated)</label>
                  <input
                    className="input"
                    value={projForm.tech_stack_text}
                    onChange={(e) => setProjForm({ ...projForm, tech_stack_text: e.target.value })}
                    placeholder="React, FastAPI, PostgreSQL"
                  />
                </div>
                <div className="field">
                  <label>Status</label>
                  <select
                    className="select"
                    value={projForm.status}
                    onChange={(e) => setProjForm({ ...projForm, status: e.target.value as ProjectItem['status'] })}
                  >
                    <option value="Planned">Planned</option>
                    <option value="In Progress">In Progress</option>
                    <option value="Completed">Completed</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-2">
                <div className="field">
                  <label>GitHub URL</label>
                  <input
                    className="input"
                    value={projForm.github_url}
                    onChange={(e) => setProjForm({ ...projForm, github_url: e.target.value })}
                  />
                </div>
                <div className="field">
                  <label>Live Demo URL</label>
                  <input
                    className="input"
                    value={projForm.live_url}
                    onChange={(e) => setProjForm({ ...projForm, live_url: e.target.value })}
                  />
                </div>
              </div>
              <div className="field">
                <label>Resume Impact / Highlights</label>
                <input
                  className="input"
                  value={projForm.highlights}
                  onChange={(e) => setProjForm({ ...projForm, highlights: e.target.value })}
                  placeholder="e.g. Reduced query latency by 40%"
                />
              </div>
              <div className="row-wrap" style={{ justifyContent: 'flex-end' }}>
                <button type="button" className="btn" onClick={() => setShowProjModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Project
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {showSkillModal && (
        <div className="modal-backdrop" onClick={() => setShowSkillModal(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 style={{ marginTop: 0 }}>Add Technical Skill</h3>
            <form onSubmit={handleAddSkill}>
              <div className="grid grid-2">
                <div className="field">
                  <label>Skill Name</label>
                  <input
                    className="input"
                    required
                    value={skillForm.name}
                    onChange={(e) => setSkillForm({ ...skillForm, name: e.target.value })}
                    placeholder="e.g. Operating Systems"
                  />
                </div>
                <div className="field">
                  <label>Category</label>
                  <select
                    className="select"
                    value={skillForm.category}
                    onChange={(e) => setSkillForm({ ...skillForm, category: e.target.value })}
                  >
                    <option value="Language">Language</option>
                    <option value="Framework">Framework</option>
                    <option value="Database">Database</option>
                    <option value="CS Core">CS Core</option>
                    <option value="Tools">Tools</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-2">
                <div className="field">
                  <label>Current Proficiency (%)</label>
                  <input
                    className="input"
                    type="number"
                    min={0}
                    max={100}
                    value={skillForm.proficiency}
                    onChange={(e) => setSkillForm({ ...skillForm, proficiency: Number(e.target.value) })}
                  />
                </div>
                <div className="field">
                  <label>Target Proficiency (%)</label>
                  <input
                    className="input"
                    type="number"
                    min={0}
                    max={100}
                    value={skillForm.target_proficiency}
                    onChange={(e) => setSkillForm({ ...skillForm, target_proficiency: Number(e.target.value) })}
                  />
                </div>
              </div>
              <div className="field">
                <label>Verified Via</label>
                <input
                  className="input"
                  value={skillForm.verified_via}
                  onChange={(e) => setSkillForm({ ...skillForm, verified_via: e.target.value })}
                  placeholder="e.g. HackerRank 5★, Mock Interview"
                />
              </div>
              <div className="row-wrap" style={{ justifyContent: 'flex-end' }}>
                <button type="button" className="btn" onClick={() => setShowSkillModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Skill
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
