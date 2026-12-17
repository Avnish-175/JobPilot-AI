import { useEffect, useState } from 'react';
import { Save } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { LoadingState } from '../components/ui/LoadingState';
import { CandidateDetailsTabs } from '../components/profile/CandidateDetailsTabs';
import { api } from '../services/api';

export function SettingsPage() {
  const [form, setForm] = useState(null);
  const [targetRolesText, setTargetRolesText] = useState('');
  const [employmentTypesText, setEmploymentTypesText] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [status, setStatus] = useState({ type: '', message: '' });

  useEffect(() => {
    let active = true;
    async function loadProfile() {
      try {
        const data = await api.getProfile();
        if (active) {
          setForm(data);
          setTargetRolesText((data.target_roles || []).join(', '));
          setEmploymentTypesText((data.employment_types || []).join(', '));
        }
      } catch (err) {
        if (active) {
          setStatus({
            type: 'error',
            message: err.message || 'Failed to load candidate profile.',
          });
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }
    loadProfile();
    return () => {
      active = false;
    };
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    if (!form) return;

    setSaving(true);
    setStatus({ type: '', message: '' });

    const payload = {
      full_name: form.full_name,
      email: form.email || null,
      phone: form.phone || null,
      location: form.location || null,
      linkedin_url: form.linkedin_url || null,
      github_url: form.github_url || null,
      portfolio_url: form.portfolio_url || null,
      education: form.education,
      graduation_year: Number(form.graduation_year),
      experience_level: form.experience_level,
      target_roles: targetRolesText
        .split(',')
        .map((item) => item.trim())
        .filter(Boolean),
      employment_types: employmentTypesText
        .split(',')
        .map((item) => item.trim())
        .filter(Boolean),
      preferred_location: form.preferred_location,
      expected_salary: form.expected_salary,
      joining_timeline: form.joining_timeline,
      notes: form.notes || null,
    };

    try {
      const updated = await api.updateProfile(payload);
      setForm(updated);
      setStatus({ type: 'success', message: 'Candidate preferences saved.' });
    } catch (err) {
      setStatus({
        type: 'error',
        message: err.message || 'Failed to save preferences.',
      });
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <LoadingState label="Loading candidate preferences..." />;
  }

  if (!form) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
        {status.message || 'Unable to load settings. Ensure the backend is running.'}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Settings</h1>
        <p className="mt-1 text-sm text-slate-500">
          Manage your candidate profile and job-search preferences.
        </p>
      </div>

      {status.message && (
        <div
          className={`rounded-xl border px-4 py-3 text-sm ${
            status.type === 'success'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
              : 'border-rose-200 bg-rose-50 text-rose-800'
          }`}
        >
          {status.message}
        </div>
      )}

      <Card
        title="Candidate Profile & Preferences"
        description="Stored locally in PostgreSQL and used across discovery and matching."
      >
        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label className="block text-sm font-medium text-slate-700">
                Full Name
              </label>
              <input
                type="text"
                value={form.full_name || ''}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                placeholder="Your name"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">
                Email
              </label>
              <input
                type="email"
                value={form.email || ''}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                placeholder="you@example.com"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">
                Phone
              </label>
              <input
                type="text"
                value={form.phone || ''}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                placeholder="+91 ..."
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-sm font-medium text-slate-700">Current Location</label>
              <input
                type="text"
                value={form.location || ''}
                onChange={(e) => setForm({ ...form, location: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                placeholder="City, State, Country"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">LinkedIn URL</label>
              <input
                type="url"
                value={form.linkedin_url || ''}
                onChange={(e) => setForm({ ...form, linkedin_url: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                placeholder="https://linkedin.com/in/..."
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">GitHub URL</label>
              <input
                type="url"
                value={form.github_url || ''}
                onChange={(e) => setForm({ ...form, github_url: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                placeholder="https://github.com/..."
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">Portfolio URL</label>
              <input
                type="url"
                value={form.portfolio_url || ''}
                onChange={(e) => setForm({ ...form, portfolio_url: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                placeholder="https://..."
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div className="sm:col-span-2">
              <label className="block text-sm font-medium text-slate-700">
                Education
              </label>
              <input
                type="text"
                required
                value={form.education}
                onChange={(e) => setForm({ ...form, education: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">
                Graduation Year
              </label>
              <input
                type="number"
                required
                value={form.graduation_year}
                onChange={(e) =>
                  setForm({ ...form, graduation_year: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-sm font-medium text-slate-700">
                Experience Level
              </label>
              <input
                type="text"
                required
                value={form.experience_level}
                onChange={(e) =>
                  setForm({ ...form, experience_level: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">
                Preferred Location
              </label>
              <input
                type="text"
                required
                value={form.preferred_location}
                onChange={(e) =>
                  setForm({ ...form, preferred_location: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-sm font-medium text-slate-700">
                Expected Salary
              </label>
              <input
                type="text"
                required
                value={form.expected_salary}
                onChange={(e) =>
                  setForm({ ...form, expected_salary: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">
                Joining Timeline
              </label>
              <input
                type="text"
                required
                value={form.joining_timeline}
                onChange={(e) =>
                  setForm({ ...form, joining_timeline: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">
              Target Roles (comma-separated)
            </label>
            <input
              type="text"
              value={targetRolesText}
              onChange={(e) => setTargetRolesText(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">
              Employment Types (comma-separated)
            </label>
            <input
              type="text"
              value={employmentTypesText}
              onChange={(e) => setEmploymentTypesText(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">
              Notes
            </label>
            <textarea
              rows={3}
              value={form.notes || ''}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              placeholder="Optional preferences or constraints..."
            />
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              <Save className="h-4 w-4" />
              {saving ? 'Saving...' : 'Save Preferences'}
            </button>
          </div>
        </form>
      </Card>

      <CandidateDetailsTabs />
    </div>
  );
}
