import { useEffect, useState } from 'react';
import { Briefcase, Download, ExternalLink, Plus, Trash2, Upload } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { EmptyState } from '../components/ui/EmptyState';
import { LoadingState } from '../components/ui/LoadingState';
import { api } from '../services/api';

const TRANSITIONS = {
  Preparing: ['Ready for Review', 'Failed', 'Withdrawn', 'Expired'],
  'Ready for Review': ['Unconfirmed', 'Applied', 'Failed', 'Withdrawn', 'Expired'],
  Unconfirmed: ['Applied', 'Assessment', 'Interview', 'Rejected', 'Withdrawn', 'Expired'],
  Applied: ['Assessment', 'Interview', 'Offer', 'Rejected', 'Withdrawn', 'Expired'],
  Assessment: ['Interview', 'Offer', 'Rejected', 'Withdrawn', 'Expired'],
  Interview: ['Offer', 'Rejected', 'Withdrawn', 'Expired'],
  Offer: ['Rejected', 'Withdrawn'],
  Rejected: [], Withdrawn: [], Expired: [], Failed: ['Preparing', 'Withdrawn'],
};

function displayStatus(value) {
  const normalized = (value || '').toLowerCase();
  const aliases = {
    preparing: 'Preparing',
    ready_for_review: 'Ready for Review',
    paused: 'Ready for Review',
    submitted: 'Unconfirmed',
    ready: 'Ready for Review',
  };
  return aliases[normalized] || value;
}

const LIFECYCLE_STATUSES = [
  'Preparing',
  'Ready for Review',
  'Applied',
  'Assessment',
  'Interview',
  'Offer',
  'Rejected',
  'Withdrawn',
  'Unconfirmed',
  'Expired',
  'Failed',
];

export function ApplicationTrackerPage() {
  const [apps, setApps] = useState([]);
  const [stats, setStats] = useState(null);
  const [statusFilter, setStatusFilter] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [selected, setSelected] = useState(null);
  const [newNote, setNewNote] = useState('');
  const [followUpDate, setFollowUpDate] = useState('');
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState({ type: '', message: '' });

  async function loadData() {
    setLoading(true);
    try {
      const [listRes, statsRes] = await Promise.all([
        api.listApplications(),
        api.getApplicationStats(),
      ]);
      setApps(listRes || []);
      setStats(statsRes);
      if (selected) {
        const refreshed = (listRes || []).find((a) => a.id === selected.id);
        setSelected(refreshed || null);
      }
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to load applications.' });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const filtered = apps.filter((app) => {
    const statusMatches = !statusFilter || displayStatus(app.status) === statusFilter;
    const search = searchTerm.trim().toLowerCase();
    const textMatches = !search || [app.job_title, app.company_name, app.application_url, String(app.job_id)]
      .some((value) => (value || '').toLowerCase().includes(search));
    const created = new Date(app.created_at);
    const fromMatches = !dateFrom || created >= new Date(dateFrom);
    const toMatches = !dateTo || created < new Date(new Date(dateTo).getTime() + 86400000);
    return statusMatches && textMatches && fromMatches && toMatches;
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Application Tracker</h1>
        <p className="mt-1 text-sm text-slate-500">
          Track application statuses, timelines, notes, follow-ups, and supporting evidence.
        </p>
      </div>

      {feedback.message && (
        <div
          className={`rounded-xl border px-4 py-3 text-sm ${
            feedback.type === 'success'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
              : 'border-rose-200 bg-rose-50 text-rose-800'
          }`}
        >
          {feedback.message}
        </div>
      )}

      {stats && (
        <div className="grid gap-3 sm:grid-cols-4 lg:grid-cols-8">
          {[
            ['Total', stats.total],
            ['Preparing', stats.preparing],
            ['Applied', stats.applied],
            ['Assessment', stats.assessment],
            ['Interview', stats.interview],
            ['Offer', stats.offer],
            ['Rejected', stats.rejected],
            ['Unconfirmed', stats.unconfirmed],
          ].map(([label, val]) => (
            <Card key={label}>
              <p className="text-xs text-slate-500">{label}</p>
              <p className="mt-1 text-xl font-semibold text-slate-900">{val}</p>
            </Card>
          ))}
        </div>
      )}

      <div className="flex flex-wrap gap-3">
        <input type="search" value={searchTerm} onChange={(e) => setSearchTerm(e.target.value)} placeholder="Search company, role, or URL" className="min-w-56 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm" />
        <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} aria-label="Applications from date" className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm" />
        <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} aria-label="Applications to date" className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm" />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Statuses</option>
          {LIFECYCLE_STATUSES.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
      </div>

      {loading ? (
        <LoadingState label="Loading application tracker..." />
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={Briefcase}
          title="No Applications Found"
          description="Prepare an application in the Automation Center to start tracking its lifecycle."
        />
      ) : (
        <div className="grid gap-4">
          {filtered.map((app) => (
            <Card key={app.id}>
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <button
                    type="button"
                    onClick={() => {
                      setSelected(app);
                      setFollowUpDate(app.next_follow_up_at ? app.next_follow_up_at.slice(0, 10) : '');
                    }}
                    className="text-sm font-semibold text-slate-900 hover:text-indigo-600"
                  >
                    {app.job_title || `Job #${app.job_id}`} · {app.company_name || 'Company not available'}
                  </button>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Updated {new Date(app.updated_at).toLocaleString()}
                    {app.next_follow_up_at
                      ? ` · Follow-up: ${new Date(app.next_follow_up_at).toLocaleDateString()}`
                      : ''}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="primary">{displayStatus(app.status)}</Badge>
                  <a
                    href={app.application_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs text-slate-700 hover:bg-slate-50"
                  >
                    Link <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {selected && (
        <Card
          title={`${selected.job_title || `Application #${selected.id}`} · ${selected.company_name || 'Company not available'}`}
          description={selected.application_url}
          action={
            <select
              value={displayStatus(selected.status)}
              onChange={async (e) => {
                try {
                  await api.updateApplicationStatus(selected.id, { status: e.target.value });
                  setFeedback({ type: 'success', message: 'Application status updated.' });
                  await loadData();
                } catch (err) {
                  setFeedback({ type: 'error', message: err.message || 'Could not update status.' });
                }
              }}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
            >
              <option value={displayStatus(selected.status)}>{displayStatus(selected.status)}</option>
              {(TRANSITIONS[displayStatus(selected.status)] || []).map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          }
        >
          <div className="grid gap-6 md:grid-cols-2 text-xs">
            <div className="space-y-4">
              <div>
                <h3 className="font-semibold text-slate-800">Follow-up Date</h3>
                <div className="mt-1.5 flex gap-2">
                  <input
                    type="date"
                    value={followUpDate}
                    onChange={(e) => setFollowUpDate(e.target.value)}
                    className="rounded-lg border border-slate-300 px-2.5 py-1.5"
                  />
                  <button
                    type="button"
                    onClick={async () => {
                      await api.updateApplicationFollowUp(selected.id, {
                        next_follow_up_at: followUpDate ? new Date(followUpDate).toISOString() : null,
                      });
                      await loadData();
                    }}
                    className="rounded-lg bg-indigo-600 px-3 py-1.5 font-medium text-white hover:bg-indigo-700"
                  >
                    Save
                  </button>
                </div>
              </div>

              <div>
                <h3 className="font-semibold text-slate-800">Notes</h3>
                <div className="mt-1.5 flex gap-2">
                  <input
                    type="text"
                    placeholder="Add a note..."
                    value={newNote}
                    onChange={(e) => setNewNote(e.target.value)}
                    className="flex-1 rounded-lg border border-slate-300 px-2.5 py-1.5"
                  />
                  <button
                    type="button"
                    onClick={async () => {
                      if (!newNote.trim()) return;
                      await api.addApplicationNote(selected.id, newNote);
                      setNewNote('');
                      await loadData();
                    }}
                    className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-3 py-1.5 text-white"
                  >
                    <Plus className="h-3.5 w-3.5" /> Add
                  </button>
                </div>
                <ul className="mt-2 space-y-1.5">
                  {(selected.notes || []).map((n) => (
                    <li key={n.id} className="flex items-center justify-between rounded border border-slate-200 p-2">
                      <span>{n.content}</span>
                      <button
                        type="button"
                        onClick={async () => {
                          await api.deleteApplicationNote(selected.id, n.id);
                          await loadData();
                        }}
                        className="text-rose-600"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="space-y-4">
              <div>
                <h3 className="font-semibold text-slate-800">Supporting Evidence</h3>
                <label className="mt-1.5 inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 font-medium text-slate-700 hover:bg-slate-50">
                  <Upload className="h-3.5 w-3.5" /> Upload Proof (PNG/JPG/PDF)
                  <input
                    type="file"
                    accept=".png,.jpg,.jpeg,.pdf,.webp"
                    className="hidden"
                    onChange={async (e) => {
                      const f = e.target.files?.[0];
                      if (f) {
                        await api.uploadApplicationProof(selected.id, f);
                        await loadData();
                      }
                      e.target.value = '';
                    }}
                  />
                </label>
                <ul className="mt-2 space-y-1">
                  {(selected.proofs || []).map((p) => (
                    <li key={p.id} className="flex items-center justify-between">
                      <span>{p.original_filename || p.proof_type}</span>
                      <a
                        href={api.getProofDownloadUrl(p.id)}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-indigo-600 hover:underline"
                      >
                        <Download className="h-3 w-3" /> Download
                      </a>
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <h3 className="font-semibold text-slate-800">Activity Timeline</h3>
                <ul className="mt-1.5 space-y-1.5">
                  {(selected.events || []).map((ev) => (
                    <li key={ev.id} className="rounded border border-slate-100 bg-slate-50 p-2">
                      <span className="font-medium">{ev.previous_status || 'New'} → {ev.new_status}</span>
                      <span className="ml-2 text-slate-500">({new Date(ev.created_at).toLocaleString()})</span>
                      {ev.note && <p className="mt-0.5 text-slate-600">{ev.note}</p>}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
