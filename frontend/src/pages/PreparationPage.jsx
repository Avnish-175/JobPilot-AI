import { useEffect, useState } from 'react';
import { Download, ExternalLink, FileText, Save, Sparkles } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { EmptyState } from '../components/ui/EmptyState';
import { LoadingState } from '../components/ui/LoadingState';
import { api } from '../services/api';

export function PreparationPage() {
  const [jobs, setJobs] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [selectedJobId, setSelectedJobId] = useState('');
  const [selectedResumeId, setSelectedResumeId] = useState('');

  const [matchInfo, setMatchInfo] = useState(null);
  const [tailored, setTailored] = useState(null);
  const [summaryText, setSummaryText] = useState('');
  const [coverLetter, setCoverLetter] = useState(null);
  const [coverLetterText, setCoverLetterText] = useState('');

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState({ type: '', message: '' });

  useEffect(() => {
    async function init() {
      try {
        const [jobsRes, resumesRes] = await Promise.all([
          api.listJobs({ page: 1, page_size: 50 }),
          api.listResumes(),
        ]);
        setJobs(jobsRes.items || []);
        setResumes(resumesRes || []);
        if (jobsRes.items?.length) {
          setSelectedJobId(String(jobsRes.items[0].id));
        }
        const primary = resumesRes?.find((r) => r.is_primary) || resumesRes?.[0];
        if (primary) {
          setSelectedResumeId(String(primary.id));
        }
      } catch (err) {
        setFeedback({ type: 'error', message: err.message || 'Failed to load data.' });
      } finally {
        setLoading(false);
      }
    }
    init();
  }, []);

  useEffect(() => {
    if (!selectedJobId) return;
    async function loadJobContext() {
      setMatchInfo(null);
      try {
        const [m, trList, clList] = await Promise.all([
          api.getJobMatch(selectedJobId).catch(() => null),
          api.listTailoredResumes(selectedJobId),
          api.listCoverLetters(selectedJobId),
        ]);
        setMatchInfo(m);
        const latestTr = trList?.[0] || null;
        setTailored(latestTr);
        setSummaryText(latestTr?.content_json?.summary || '');
        const latestCl = clList?.[0] || null;
        setCoverLetter(latestCl);
        setCoverLetterText(latestCl?.content || '');
      } catch {
        // Ignore missing match
      }
    }
    loadJobContext();
  }, [selectedJobId]);

  const selectedJob = jobs.find((j) => String(j.id) === String(selectedJobId));

  async function handleGenerateResume() {
    if (!selectedJobId) return;
    setBusy(true);
    setFeedback({ type: '', message: '' });
    try {
      const res = await api.generateTailoredResume({
        job_id: Number(selectedJobId),
        original_resume_id: selectedResumeId ? Number(selectedResumeId) : null,
      });
      setTailored(res);
      setSummaryText(res.content_json?.summary || '');
      setFeedback({ type: 'success', message: `Generated tailored resume v${res.version_number}.` });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to tailor resume.' });
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveResumeEdits() {
    if (!tailored) return;
    setBusy(true);
    try {
      const updated = await api.updateTailoredResume(tailored.id, {
        ...tailored.content_json,
        summary: summaryText,
      });
      setTailored(updated);
      setFeedback({ type: 'success', message: 'Tailored resume changes saved.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to save changes.' });
    } finally {
      setBusy(false);
    }
  }

  async function handleExportResume(format) {
    if (!tailored) return;
    try {
      const doc = await api.exportTailoredResume(tailored.id, format);
      window.open(api.getDocumentDownloadUrl(doc.id), '_blank');
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Export failed.' });
    }
  }

  async function handleGenerateCoverLetter() {
    if (!selectedJobId) return;
    setBusy(true);
    try {
      const res = await api.generateCoverLetter(Number(selectedJobId));
      setCoverLetter(res);
      setCoverLetterText(res.content);
      setFeedback({ type: 'success', message: `Generated cover letter v${res.version_number}.` });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to generate cover letter.' });
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveCoverLetter() {
    if (!coverLetter) return;
    setBusy(true);
    try {
      const updated = await api.updateCoverLetter(coverLetter.id, coverLetterText);
      setCoverLetter(updated);
      setFeedback({ type: 'success', message: 'Cover letter saved.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to save cover letter.' });
    } finally {
      setBusy(false);
    }
  }

  async function handleExportCoverLetter(format) {
    if (!coverLetter) return;
    try {
      const doc = await api.exportCoverLetter(coverLetter.id, format);
      window.open(api.getDocumentDownloadUrl(doc.id), '_blank');
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Export failed.' });
    }
  }

  if (loading) {
    return <LoadingState label="Loading Application Preparation workspace..." />;
  }

  if (jobs.length === 0) {
    return (
      <EmptyState
        icon={FileText}
        title="No Discovered Jobs Available"
        description="Discover jobs first in the Discover Jobs page, then return here to tailor your resume and prepare your application."
      />
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">
          Application Preparation
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Tailor your resume and cover letter from verified profile data without modifying your original resume.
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

      <Card title="1. Select Target Job & Reference Resume">
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-xs font-medium text-slate-600">Target Job</label>
            <select
              value={selectedJobId}
              onChange={(e) => setSelectedJobId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title} — {j.company_name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600">Reference Resume</label>
            <select
              value={selectedResumeId}
              onChange={(e) => setSelectedResumeId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">No reference resume selected</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.original_filename} {r.is_primary ? '(Primary)' : ''}
                </option>
              ))}
            </select>
          </div>
        </div>

        {selectedJob && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3 text-xs">
            <div className="flex flex-wrap items-center gap-2">
              {matchInfo && (
                <>
                  <Badge variant="primary">{matchInfo.overall_score}% Match</Badge>
                  <Badge variant="neutral">{matchInfo.eligibility_status}</Badge>
                </>
              )}
              <span className="text-slate-500">
                {selectedJob.location || 'Unspecified'} · {selectedJob.source_name}
              </span>
            </div>
            <a
              href={selectedJob.application_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 font-medium text-indigo-600 hover:underline"
            >
              Original Application Link
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>
        )}
      </Card>

      <Card
        title="2. Tailored Resume"
        description="Prioritizes verified skills and projects matching the job description."
        action={
          <button
            type="button"
            onClick={handleGenerateResume}
            disabled={busy}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Generate Tailored Resume
          </button>
        }
      >
        {tailored ? (
          <div className="space-y-4">
            <div className="flex flex-wrap gap-1.5">
              {tailored.added_keywords.map((kw) => (
                <Badge key={kw} variant="success">Matched: {kw}</Badge>
              ))}
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600">
                Editable Summary (v{tailored.version_number} · {tailored.generation_method})
              </label>
              <textarea
                rows={4}
                value={summaryText}
                onChange={(e) => setSummaryText(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handleSaveResumeEdits}
                disabled={busy}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                <Save className="h-3.5 w-3.5" />
                Save Edits
              </button>
              <button
                type="button"
                onClick={() => handleExportResume('pdf')}
                className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-900"
              >
                <Download className="h-3.5 w-3.5" />
                Download PDF
              </button>
              <button
                type="button"
                onClick={() => handleExportResume('docx')}
                className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-900"
              >
                <Download className="h-3.5 w-3.5" />
                Download DOCX
              </button>
            </div>
          </div>
        ) : (
          <p className="text-sm text-slate-500">
            Click Generate Tailored Resume to create a job-specific version.
          </p>
        )}
      </Card>

      <Card
        title="3. Cover Letter"
        description="Generated from verified candidate data without fabricated company claims."
        action={
          <button
            type="button"
            onClick={handleGenerateCoverLetter}
            disabled={busy}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Generate Cover Letter
          </button>
        }
      >
        {coverLetter ? (
          <div className="space-y-4">
            <textarea
              rows={8}
              value={coverLetterText}
              onChange={(e) => setCoverLetterText(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handleSaveCoverLetter}
                disabled={busy}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                <Save className="h-3.5 w-3.5" />
                Save Edits
              </button>
              <button
                type="button"
                onClick={() => handleExportCoverLetter('pdf')}
                className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-900"
              >
                <Download className="h-3.5 w-3.5" />
                Download PDF
              </button>
              <button
                type="button"
                onClick={() => handleExportCoverLetter('docx')}
                className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-900"
              >
                <Download className="h-3.5 w-3.5" />
                Download DOCX
              </button>
            </div>
          </div>
        ) : (
          <p className="text-sm text-slate-500">
            Click Generate Cover Letter to draft a job-specific letter.
          </p>
        )}
      </Card>
    </div>
  );
}
