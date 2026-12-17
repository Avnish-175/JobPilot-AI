import { useEffect, useState } from 'react';
import { Bot, CheckCircle2, ExternalLink, Play, Save } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { EmptyState } from '../components/ui/EmptyState';
import { LoadingState } from '../components/ui/LoadingState';
import { api } from '../services/api';

const STATUS_BADGE = {
  preparing: 'neutral',
  ready_for_review: 'primary',
  paused: 'warning',
  submitted: 'success',
  unconfirmed: 'warning',
  failed: 'danger',
};

export function AutomationCenterPage() {
  const [jobs, setJobs] = useState([]);
  const [applications, setApplications] = useState([]);
  const [generatedDocuments, setGeneratedDocuments] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState('');
  const [selectedCoverLetterId, setSelectedCoverLetterId] = useState('');
  const [browserSession, setBrowserSession] = useState({ active: false, url: null, message: '' });
  const [selectedJobId, setSelectedJobId] = useState('');
  const [activeApp, setActiveApp] = useState(null);
  const [confirmationRef, setConfirmationRef] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState({ type: '', message: '' });

  async function loadAll() {
    try {
      const [jobsRes, appsRes] = await Promise.all([
        api.listJobs({ page: 1, page_size: 50 }),
        api.listApplications(),
      ]);
      setJobs(jobsRes.items || []);
      setApplications(appsRes || []);
      if (jobsRes.items?.length && !selectedJobId) {
        setSelectedJobId(String(jobsRes.items[0].id));
      }
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to load automation data.' });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAll();
  }, []);

  useEffect(() => {
    if (!activeApp?.job_id) {
      setGeneratedDocuments([]);
      return;
    }
    let cancelled = false;
    api.listGeneratedDocuments(activeApp.job_id)
      .then((items) => { if (!cancelled) setGeneratedDocuments(items || []); })
      .catch(() => { if (!cancelled) setGeneratedDocuments([]); });
    setSelectedResumeId(activeApp.tailored_resume_id ? String(activeApp.tailored_resume_id) : '');
    setSelectedCoverLetterId(activeApp.cover_letter_id ? String(activeApp.cover_letter_id) : '');
    api.getApplicationBrowserSession(activeApp.id)
      .then((session) => { if (!cancelled) setBrowserSession(session); })
      .catch(() => { if (!cancelled) setBrowserSession({ active: false, url: null, message: '' }); });
    return () => { cancelled = true; };
  }, [activeApp?.id, activeApp?.job_id]);

  async function handleStartSession() {
    if (!selectedJobId) return;
    setBusy(true);
    setFeedback({ type: '', message: '' });
    try {
      const app = await api.createApplication({ job_id: Number(selectedJobId) });
      setActiveApp(app);
      await loadAll();
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Could not start session.' });
    } finally {
      setBusy(false);
    }
  }

  async function handleInspect() {
    if (!activeApp) return;
    setBusy(true);
    setFeedback({ type: '', message: '' });
    try {
      const updated = await api.inspectApplication(activeApp.id);
      setActiveApp(updated);
      await loadAll();
      if (updated.status === 'paused') {
        setFeedback({
          type: 'warning',
          message: updated.runs?.[updated.runs.length - 1]?.pause_reason || 'Automation paused for manual intervention.',
        });
      } else {
        setFeedback({ type: 'success', message: 'Form fields detected and mapped.' });
      }
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Inspection failed.' });
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveFields() {
    if (!activeApp) return;
    setBusy(true);
    try {
      const updates = activeApp.fields.map((f) => ({ id: f.id, mapped_value: f.mapped_value }));
      const updated = await api.updateApplicationFields(activeApp.id, updates);
      setActiveApp(updated);
      setFeedback({ type: 'success', message: 'Field answers saved.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to save fields.' });
    } finally {
      setBusy(false);
    }
  }

  async function handleApproveSubmit() {
    if (!activeApp) return;
    setBusy(true);
    try {
      const updated = await api.submitApplication(activeApp.id, {
        approved: true,
        confirmation_reference: confirmationRef || null,
      });
      setActiveApp(updated);
      await loadAll();
      setFeedback({
        type: 'success',
        message: `Manual submission attempt recorded as ${updated.status}; JobPilot has not verified or submitted the form.`,
      });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Submission check failed.' });
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return <LoadingState label="Loading Automation Center..." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Automation Center</h1>
        <p className="mt-1 text-sm text-slate-500">
          Prepare supported public forms in a visible browser for your review. JobPilot never clicks the final submit button; CAPTCHA, MFA, and login gates require manual handling.
        </p>
      </div>

      {feedback.message && (
        <div
          className={`rounded-xl border px-4 py-3 text-sm ${
            feedback.type === 'success'
              ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
              : feedback.type === 'warning'
              ? 'border-amber-200 bg-amber-50 text-amber-800'
              : 'border-rose-200 bg-rose-50 text-rose-800'
          }`}
        >
          {feedback.message}
        </div>
      )}

      <Card title="Start Application Session">
        <div className="flex flex-wrap gap-3">
          <select
            value={selectedJobId}
            onChange={(e) => setSelectedJobId(e.target.value)}
            className="min-w-[260px] flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>
                {j.title} — {j.company_name}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={handleStartSession}
            disabled={busy || !selectedJobId}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <Bot className="h-4 w-4" />
            Prepare Application
          </button>
        </div>
      </Card>

      {activeApp && (
        <Card
          title={`Application #${activeApp.id}`}
          description={activeApp.application_url}
          action={<Badge variant={STATUS_BADGE[activeApp.status] || 'neutral'}>{activeApp.status}</Badge>}
        >
          <div className="space-y-4">
            {browserSession.active && (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-emerald-200 bg-emerald-50 p-3">
                <div className="text-xs text-emerald-900">
                  <p className="font-semibold">Live application browser is open</p>
                  <p>{browserSession.message} Review or correct the actual form in the separate browser window.</p>
                  <p className="mt-1 break-all text-emerald-700">{browserSession.url}</p>
                </div>
                <button
                  type="button"
                  disabled={busy}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      const updated = await api.syncApplicationBrowserForm(activeApp.id);
                      setActiveApp(updated);
                      setFeedback({ type: 'success', message: 'Candidate-reviewed form values saved to this application.' });
                    } catch (err) {
                      setFeedback({ type: 'error', message: err.message || 'Could not save browser form changes.' });
                    } finally {
                      setBusy(false);
                    }
                  }}
                  className="rounded-lg border border-emerald-300 bg-white px-3 py-2 text-xs font-medium text-emerald-800"
                >
                  Save Browser Changes
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={async () => {
                    setBusy(true);
                    try {
                      const result = await api.closeApplicationBrowserSession(activeApp.id);
                      setBrowserSession(result);
                      setFeedback({ type: 'success', message: result.message });
                    } catch (err) {
                      setFeedback({ type: 'error', message: err.message || 'Could not close browser session.' });
                    } finally {
                      setBusy(false);
                    }
                  }}
                  className="rounded-lg border border-emerald-300 bg-white px-3 py-2 text-xs font-medium text-emerald-800"
                >
                  Close Browser Session
                </button>
              </div>
            )}
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handleInspect}
                disabled={busy}
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-indigo-700"
              >
                <Play className="h-3.5 w-3.5" />
                Inspect Form &amp; Map Fields
              </button>
              <button
                type="button"
                onClick={async () => {
                  setBusy(true);
                  try {
                    const updated = await api.fillApplication(
                      activeApp.id,
                      selectedResumeId || null,
                      selectedCoverLetterId || null
                    );
                    setActiveApp(updated);
                    const session = await api.getApplicationBrowserSession(activeApp.id);
                    setBrowserSession(session);
                    await loadAll();
                    setFeedback({
                      type: updated.status === 'paused' ? 'warning' : 'success',
                      message:
                        updated.status === 'paused'
                          ? updated.runs?.[updated.runs.length - 1]?.pause_reason || 'Paused for manual intervention.'
                          : (updated.runs?.[updated.runs.length - 1]?.pause_reason
                              ? `Form prepared with review warnings: ${updated.runs[updated.runs.length - 1].pause_reason}`
                              : 'Supported fields filled & selected documents attached. Ready for review.'),
                    });
                  } catch (err) {
                    setFeedback({ type: 'error', message: err.message || 'Fill failed.' });
                  } finally {
                    setBusy(false);
                  }
                }}
                disabled={busy || browserSession.active}
                className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-900"
              >
                <Bot className="h-3.5 w-3.5" />
                Fill Form &amp; Attach Docs
              </button>
              <a
                href={activeApp.application_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                Open Original Form <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>

            <div className="grid gap-3 rounded-lg border border-slate-200 p-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium text-slate-600">Tailored resume file</label>
                <select value={selectedResumeId} onChange={(e) => setSelectedResumeId(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs">
                  <option value="">Do not attach a resume</option>
                  {[...new Map(generatedDocuments.filter((d) => d.document_type === 'tailored_resume').map((d) => [d.source_record_id, d])).values()].map((d) => (
                    <option key={d.id} value={d.source_record_id}>{d.stored_filename}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600">Cover letter file</label>
                <select value={selectedCoverLetterId} onChange={(e) => setSelectedCoverLetterId(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs">
                  <option value="">Do not attach a cover letter</option>
                  {[...new Map(generatedDocuments.filter((d) => d.document_type === 'cover_letter').map((d) => [d.source_record_id, d])).values()].map((d) => (
                    <option key={d.id} value={d.source_record_id}>{d.stored_filename}</option>
                  ))}
                </select>
              </div>
              <p className="text-xs text-slate-500 sm:col-span-2">Only exported PDF/DOCX files for this job are selectable. Export documents first from Application Preparation.</p>
            </div>

            {activeApp.fields?.length > 0 && (
              <div className="space-y-2">
                <h3 className="text-sm font-semibold text-slate-800">Detected Fields</h3>
                {activeApp.fields.map((f, idx) => (
                  <div key={f.id} className="grid gap-2 rounded-lg border border-slate-200 p-2.5 sm:grid-cols-3">
                    <div className="text-xs">
                      <span className="font-medium text-slate-800">{f.field_label}</span>
                      {f.is_required && <span className="ml-1 text-rose-600">*</span>}
                      <p className="text-slate-500">{f.value_source}</p>
                    </div>
                    <input
                      type="text"
                      value={f.mapped_value || ''}
                      onChange={(e) => {
                        const next = [...activeApp.fields];
                        next[idx] = { ...f, mapped_value: e.target.value };
                        setActiveApp({ ...activeApp, fields: next });
                      }}
                      placeholder={f.needs_manual_input ? 'Manual input required' : ''}
                      className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs sm:col-span-2"
                    />
                  </div>
                ))}
                <button
                  type="button"
                  onClick={handleSaveFields}
                  disabled={busy}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <Save className="h-3.5 w-3.5" /> Save Field Answers
                </button>
              </div>
            )}

            <div className="border-t border-slate-100 pt-4 space-y-2">
              <h3 className="text-sm font-semibold text-slate-800">Manual Submission Record</h3>
              <div className="flex flex-wrap gap-2">
                <input
                  type="text"
                  placeholder="Optional confirmation reference (not independently verified)"
                  value={confirmationRef}
                  onChange={(e) => setConfirmationRef(e.target.value)}
                  className="min-w-[240px] flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                />
                <button
                  type="button"
                  onClick={handleApproveSubmit}
                  disabled={busy}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-emerald-700"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  I Submitted Manually — Record Attempt
                </button>
              </div>
            </div>
          </div>
        </Card>
      )}

      {applications.length === 0 ? (
        <EmptyState
          icon={Bot}
          title="No Application Sessions Yet"
          description="Select a job above and click Prepare Application to inspect its form."
        />
      ) : (
        <Card title="Application History">
          <div className="divide-y divide-slate-100">
            {applications.map((a) => (
              <div key={a.id} className="flex items-center justify-between py-2.5 text-xs">
                <button
                  type="button"
                  onClick={() => setActiveApp(a)}
                  className="font-medium text-slate-900 hover:text-indigo-600"
                >
                  Application #{a.id} — Job #{a.job_id}
                </button>
                <Badge variant={STATUS_BADGE[a.status] || 'neutral'}>{a.status}</Badge>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
