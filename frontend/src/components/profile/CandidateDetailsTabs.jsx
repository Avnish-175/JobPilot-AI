import { useEffect, useState } from 'react';
import { Plus, Save, Trash2 } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { api } from '../services/api';

const SKILL_CATEGORIES = [
  'Programming languages',
  'Backend technologies',
  'Frontend technologies',
  'Databases',
  'AI and machine learning',
  'Deep learning',
  'NLP and GenAI',
  'Developer tools',
  'Other technical skills',
];

const TABS = [
  { key: 'education', label: 'Education' },
  { key: 'skills', label: 'Skills' },
  { key: 'projects', label: 'Projects' },
  { key: 'experience', label: 'Experience' },
  { key: 'certifications', label: 'Certifications' },
];

export function CandidateDetailsTabs() {
  const [activeTab, setActiveTab] = useState('education');
  const [education, setEducation] = useState([]);
  const [skills, setSkills] = useState([]);
  const [projects, setProjects] = useState([]);
  const [experience, setExperience] = useState([]);
  const [certifications, setCertifications] = useState([]);
  const [saving, setSaving] = useState(false);
  const [status, setStatus] = useState({ type: '', message: '' });

  useEffect(() => {
    async function loadAll() {
      try {
        const [ed, sk, pr, ex, ce] = await Promise.all([
          api.getEducation(),
          api.getSkills(),
          api.getProjects(),
          api.getExperience(),
          api.getCertifications(),
        ]);
        setEducation(ed);
        setSkills(sk);
        setProjects(pr);
        setExperience(ex);
        setCertifications(ce);
      } catch {
        // Handled by parent SettingsPage if backend is offline
      }
    }
    loadAll();
  }, []);

  async function saveActiveTab() {
    setSaving(true);
    setStatus({ type: '', message: '' });
    try {
      if (activeTab === 'education') {
        setEducation(await api.updateEducation(education));
      } else if (activeTab === 'skills') {
        setSkills(await api.updateSkills(skills));
      } else if (activeTab === 'projects') {
        setProjects(await api.updateProjects(projects));
      } else if (activeTab === 'experience') {
        setExperience(await api.updateExperience(experience));
      } else if (activeTab === 'certifications') {
        setCertifications(await api.updateCertifications(certifications));
      }
      setStatus({ type: 'success', message: `Saved ${activeTab} records.` });
    } catch (err) {
      setStatus({ type: 'error', message: err.message || `Failed to save ${activeTab}.` });
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card
      title="Verified Candidate Details"
      description="Manage structured education, skills, projects, experience, and certifications."
      action={
        <button
          type="button"
          onClick={saveActiveTab}
          disabled={saving}
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
        >
          <Save className="h-3.5 w-3.5" />
          {saving ? 'Saving...' : 'Save Section'}
        </button>
      }
    >
      <div className="mb-4 flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => {
              setActiveTab(tab.key);
              setStatus({ type: '', message: '' });
            }}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
              activeTab === tab.key
                ? 'bg-indigo-50 text-indigo-700'
                : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {status.message && (
        <div
          className={`mb-4 rounded-lg border px-3 py-2 text-xs ${
            status.type === 'success'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
              : 'border-rose-200 bg-rose-50 text-rose-800'
          }`}
        >
          {status.message}
        </div>
      )}

      {activeTab === 'education' && (
        <div className="space-y-3">
          {education.map((item, idx) => (
            <div key={idx} className="grid gap-3 rounded-lg border border-slate-200 p-3 sm:grid-cols-3">
              <input
                type="text"
                placeholder="Institution"
                value={item.institution}
                onChange={(e) => {
                  const next = [...education];
                  next[idx] = { ...item, institution: e.target.value };
                  setEducation(next);
                }}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
              <input
                type="text"
                placeholder="Degree"
                value={item.degree}
                onChange={(e) => {
                  const next = [...education];
                  next[idx] = { ...item, degree: e.target.value };
                  setEducation(next);
                }}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="CGPA / %"
                  value={item.grade || ''}
                  onChange={(e) => {
                    const next = [...education];
                    next[idx] = { ...item, grade: e.target.value };
                    setEducation(next);
                  }}
                  className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
                <button
                  type="button"
                  onClick={() => setEducation(education.filter((_, i) => i !== idx))}
                  className="rounded-lg border border-rose-200 p-2 text-rose-600 hover:bg-rose-50"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
          <button
            type="button"
            onClick={() =>
              setEducation([
                ...education,
                { institution: '', degree: '', branch: '', grade: '', coursework: [], is_verified: true },
              ])
            }
            className="inline-flex items-center gap-1.5 text-xs font-medium text-indigo-600 hover:underline"
          >
            <Plus className="h-3.5 w-3.5" /> Add Education
          </button>
        </div>
      )}

      {activeTab === 'skills' && (
        <div className="space-y-3">
          {skills.map((item, idx) => (
            <div key={idx} className="grid gap-3 rounded-lg border border-slate-200 p-3 sm:grid-cols-3">
              <input
                type="text"
                placeholder="Skill name"
                value={item.name}
                onChange={(e) => {
                  const next = [...skills];
                  next[idx] = { ...item, name: e.target.value };
                  setSkills(next);
                }}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
              <select
                value={item.category}
                onChange={(e) => {
                  const next = [...skills];
                  next[idx] = { ...item, category: e.target.value };
                  setSkills(next);
                }}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              >
                {SKILL_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="Proficiency (optional)"
                  value={item.proficiency_level || ''}
                  onChange={(e) => {
                    const next = [...skills];
                    next[idx] = { ...item, proficiency_level: e.target.value || null };
                    setSkills(next);
                  }}
                  className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
                <button
                  type="button"
                  onClick={() => setSkills(skills.filter((_, i) => i !== idx))}
                  className="rounded-lg border border-rose-200 p-2 text-rose-600 hover:bg-rose-50"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
          <button
            type="button"
            onClick={() =>
              setSkills([
                ...skills,
                { name: '', category: SKILL_CATEGORIES[0], proficiency_level: null, years_of_experience: null, is_verified: true },
              ])
            }
            className="inline-flex items-center gap-1.5 text-xs font-medium text-indigo-600 hover:underline"
          >
            <Plus className="h-3.5 w-3.5" /> Add Skill
          </button>
        </div>
      )}

      {activeTab === 'projects' && (
        <div className="space-y-3">
          {projects.map((item, idx) => (
            <div key={idx} className="space-y-2 rounded-lg border border-slate-200 p-3">
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="Project name"
                  value={item.name}
                  onChange={(e) => {
                    const next = [...projects];
                    next[idx] = { ...item, name: e.target.value };
                    setProjects(next);
                  }}
                  className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
                <button
                  type="button"
                  onClick={() => setProjects(projects.filter((_, i) => i !== idx))}
                  className="rounded-lg border border-rose-200 p-2 text-rose-600 hover:bg-rose-50"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
              <textarea
                rows={2}
                placeholder="Description"
                value={item.description || ''}
                onChange={(e) => {
                  const next = [...projects];
                  next[idx] = { ...item, description: e.target.value };
                  setProjects(next);
                }}
                className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
          ))}
          <button
            type="button"
            onClick={() =>
              setProjects([
                ...projects,
                { name: '', description: '', technologies: [], contributions: [], achievements: [], is_verified: true },
              ])
            }
            className="inline-flex items-center gap-1.5 text-xs font-medium text-indigo-600 hover:underline"
          >
            <Plus className="h-3.5 w-3.5" /> Add Project
          </button>
        </div>
      )}

      {activeTab === 'experience' && (
        <div className="space-y-3">
          {experience.map((item, idx) => (
            <div key={idx} className="grid gap-3 rounded-lg border border-slate-200 p-3 sm:grid-cols-3">
              <input
                type="text"
                placeholder="Organization"
                value={item.organization}
                onChange={(e) => {
                  const next = [...experience];
                  next[idx] = { ...item, organization: e.target.value };
                  setExperience(next);
                }}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
              <input
                type="text"
                placeholder="Job Title"
                value={item.job_title}
                onChange={(e) => {
                  const next = [...experience];
                  next[idx] = { ...item, job_title: e.target.value };
                  setExperience(next);
                }}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="Employment Type"
                  value={item.employment_type || ''}
                  onChange={(e) => {
                    const next = [...experience];
                    next[idx] = { ...item, employment_type: e.target.value };
                    setExperience(next);
                  }}
                  className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
                <button
                  type="button"
                  onClick={() => setExperience(experience.filter((_, i) => i !== idx))}
                  className="rounded-lg border border-rose-200 p-2 text-rose-600 hover:bg-rose-50"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
          <button
            type="button"
            onClick={() =>
              setExperience([
                ...experience,
                { organization: '', job_title: '', employment_type: '', technologies: [], is_verified: true },
              ])
            }
            className="inline-flex items-center gap-1.5 text-xs font-medium text-indigo-600 hover:underline"
          >
            <Plus className="h-3.5 w-3.5" /> Add Experience
          </button>
        </div>
      )}

      {activeTab === 'certifications' && (
        <div className="space-y-3">
          {certifications.map((item, idx) => (
            <div key={idx} className="grid gap-3 rounded-lg border border-slate-200 p-3 sm:grid-cols-3">
              <input
                type="text"
                placeholder="Certification Name"
                value={item.name}
                onChange={(e) => {
                  const next = [...certifications];
                  next[idx] = { ...item, name: e.target.value };
                  setCertifications(next);
                }}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
              <input
                type="text"
                placeholder="Issuing Organization"
                value={item.issuing_organization || ''}
                onChange={(e) => {
                  const next = [...certifications];
                  next[idx] = { ...item, issuing_organization: e.target.value };
                  setCertifications(next);
                }}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="Issue Date"
                  value={item.issue_date || ''}
                  onChange={(e) => {
                    const next = [...certifications];
                    next[idx] = { ...item, issue_date: e.target.value };
                    setCertifications(next);
                  }}
                  className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
                <button
                  type="button"
                  onClick={() => setCertifications(certifications.filter((_, i) => i !== idx))}
                  className="rounded-lg border border-rose-200 p-2 text-rose-600 hover:bg-rose-50"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
          <button
            type="button"
            onClick={() =>
              setCertifications([
                ...certifications,
                { name: '', issuing_organization: '', issue_date: '', credential_url: '', is_verified: true },
              ])
            }
            className="inline-flex items-center gap-1.5 text-xs font-medium text-indigo-600 hover:underline"
          >
            <Plus className="h-3.5 w-3.5" /> Add Certification
          </button>
        </div>
      )}
    </Card>
  );
}
