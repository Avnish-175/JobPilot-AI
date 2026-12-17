import { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Eye,
  FileText,
  Play,
  Star,
  Trash2,
  Upload,
} from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { EmptyState } from '../components/ui/EmptyState';
import { LoadingState } from '../components/ui/LoadingState';
import { api } from '../services/api';

const STATUS_BADGE = {
  uploaded: 'neutral',
  processing: 'warning',
  parsed: 'success',
  needs_review: 'primary',
  failed: 'danger',
};

export function ResumesPage() {
  const fileInputRef = useRef(null);
  const [resumes, setResumes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [feedback, setFeedback] = useState({ type: '', message: '' });

  const [reviewData, setReviewData] = useState(null);
  const [confirming, setConfirming] = useState(false);

  async function loadResumes() {
    try {
      const data = await api.listResumes();
      setResumes(data);
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to load resumes.' });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadResumes();
  }, []);

  async function handleFileUpload(file) {
    if (!file) return;
    setUploading(true);
    setFeedback({ type: '', message: '' });
    try {
      const created = await api.uploadResume(file);
      setFeedback({
        type: 'success',
        message: `Uploaded "${created.original_filename}". Click Parse to extract structured information.`,
      });
      await loadResumes();
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Upload failed.' });
    } finally {
      setUploading(false);
    }
  }

  async function handleParse(resumeId) {
    setFeedback({ type: '', message: '' });
    try {
      await api.parseResume(resumeId);
      await loadResumes();
      const parsed = await api.getParsedData(resumeId);
      setReviewData(parsed);
      setFeedback({
        type: 'success',
        message: 'Resume parsed. Review extracted fields before confirming.',
      });
    } catch (err) {
      await loadResumes();
      setFeedback({ type: 'error', message: err.message || 'Parsing failed.' });
    }
  }

  async function handleViewParsed(resumeId) {
    try {
      const parsed = await api.getParsedData(resumeId);
      setReviewData(parsed);
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Could not load parsed data.' });
    }
  }

  async function handleSetPrimary(resumeId) {
    try {
      await api.setPrimaryResume(resumeId);
      await loadResumes();
      setFeedback({ type: 'success', message: 'Primary resume updated.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to set primary resume.' });
    }
  }

  async function handleDelete(resumeId) {
    try {
      await api.deleteResume(resumeId);
      if (reviewData?.id === resumeId) {
        setReviewData(null);
      }
      await loadResumes();
      setFeedback({ type: 'success', message: 'Resume deleted.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to delete resume.' });
    }
  }

  async function handleConfirmToProfile() {
    if (!reviewData?.parsed_data) return;
    setConfirming(true);
    setFeedback({ type: '', message: '' });
    const pd = reviewData.parsed_data;

    // These PUT endpoints replace a whole collection, so merge before saving.
    // This prevents a resume import from deleting existing verified profile data.
    const mergeBy = (existing, incoming, keyOf) => {
      const merged = [...existing];
      const seen = new Set(existing.map(keyOf));
      for (const item of incoming) {
        const key = keyOf(item);
        if (key && !seen.has(key)) {
          merged.push({ ...item, is_verified: true });
          seen.add(key);
        }
      }
      return merged;
    };

    try {
      if (pd.personal) {
        const current = await api.getProfile();
        await api.updateProfile({
          full_name: current.full_name || pd.personal.full_name || '',
          email: current.email || pd.personal.email || null,
          phone: current.phone || pd.personal.phone || null,
          linkedin_url: current.linkedin_url || pd.personal.linkedin_url || null,
          github_url: current.github_url || pd.personal.github_url || null,
          portfolio_url: current.portfolio_url || pd.personal.portfolio_url || null,
        });
      }

      const [skills, education, projects, experience, certifications] = await Promise.all([
        api.getSkills(),
        api.getEducation(),
        api.getProjects(),
        api.getExperience(),
        api.getCertifications(),
      ]);

      if (pd.skills?.length) {
        await api.updateSkills(mergeBy(skills, pd.skills, (x) => x.name?.trim().toLowerCase()));
      }
      if (pd.education?.length) {
        const additions = pd.education.filter((x) => x.institution && x.degree);
        await api.updateEducation(mergeBy(education, additions,
          (x) => `${x.institution?.trim().toLowerCase()}|${x.degree?.trim().toLowerCase()}`));
      }
      if (pd.projects?.length) {
        const additions = pd.projects.filter((x) => x.name);
        await api.updateProjects(mergeBy(projects, additions, (x) => x.name?.trim().toLowerCase()));
      }
      if (pd.experience?.length) {
        const additions = pd.experience.filter((x) => x.organization && x.job_title);
        await api.updateExperience(mergeBy(experience, additions,
          (x) => `${x.organization?.trim().toLowerCase()}|${x.job_title?.trim().toLowerCase()}`));
      }
      if (pd.certifications?.length) {
        const additions = pd.certifications.filter((x) => x.name);
        await api.updateCertifications(mergeBy(certifications, additions,
          (x) => `${x.name?.trim().toLowerCase()}|${x.issuing_organization?.trim().toLowerCase() || ''}`));
      }

      setFeedback({
        type: 'success',
        message: 'Extracted information merged into your profile. Existing verified entries were preserved; review the details in Settings.',
      });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to save confirmed profile data.' });
    } finally {
      setConfirming(false);
    }
  }

  if (loading) {
    return <LoadingState label="Loading your resumes..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">My Resumes</h1>
          <p className="mt-1 text-sm text-slate-500">
            Upload PDF or DOCX resumes, extract structured data, and verify before saving.
          </p>
        </div>
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading}
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
        >
          <Upload className="h-4 w-4" />
          {uploading ? 'Uploading...' : 'Upload Resume'}
        </button>
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx"
          className="hidden"
          onChange={(e) => {
            handleFileUpload(e.target.files?.[0]);
            e.target.value = '';
          }}
        />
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

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragActive(false);
          handleFileUpload(e.dataTransfer.files?.[0]);
        }}
        className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-8 text-center transition-colors ${
          dragActive
            ? 'border-indigo-500 bg-indigo-50/50'
            : 'border-slate-300 bg-white'
        }`}
      >
        <Upload className="mb-2 h-6 w-6 text-slate-400" />
        <p className="text-sm font-medium text-slate-700">
          Drag and drop your resume here, or{' '}
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="text-indigo-600 hover:underline"
          >
            browse files
          </button>
        </p>
        <p className="mt-1 text-xs text-slate-500">
          Supported formats: PDF, DOCX · Max size: 10 MB · Stored locally in{' '}
          <code>storage/resumes/</code>
        </p>
      </div>

      {resumes.length === 0 ? (
        <EmptyState
          icon={FileText}
          title="No Resumes Uploaded Yet"
          description="Upload your first PDF or DOCX resume to extract education, skills, projects, and experience."
        />
      ) : (
        <Card title="Uploaded Versions" description="Only one resume can be marked primary.">
          <div className="divide-y divide-slate-100">
            {resumes.map((resume) => (
              <div
                key={resume.id}
                className="flex flex-wrap items-center justify-between gap-4 py-3.5 first:pt-0 last:pb-0"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="truncate text-sm font-medium text-slate-900">
                      {resume.original_filename}
                    </span>
                    {resume.is_primary && <Badge variant="primary">Primary</Badge>}
                    <Badge variant={STATUS_BADGE[resume.parsing_status] || 'neutral'}>
                      {resume.parsing_status}
                    </Badge>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Uploaded {new Date(resume.created_at).toLocaleString()} ·{' '}
                    {(resume.file_size / 1024).toFixed(1)} KB
                  </p>
                  {resume.error_message && (
                    <p className="mt-1 text-xs text-rose-600">{resume.error_message}</p>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleParse(resume.id)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    <Play className="h-3.5 w-3.5" />
                    Parse
                  </button>
                  {resume.parsed_at && (
                    <button
                      type="button"
                      onClick={() => handleViewParsed(resume.id)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    >
                      <Eye className="h-3.5 w-3.5" />
                      Review
                    </button>
                  )}
                  {!resume.is_primary && (
                    <button
                      type="button"
                      onClick={() => handleSetPrimary(resume.id)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    >
                      <Star className="h-3.5 w-3.5" />
                      Set Primary
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => handleDelete(resume.id)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-white px-3 py-1.5 text-xs font-medium text-rose-600 hover:bg-rose-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {reviewData && (
        <Card
          title={`Review Extracted Data: ${reviewData.original_filename}`}
          description="Unconfirmed extraction results. Verify before saving to your Candidate Profile."
          action={
            <button
              type="button"
              onClick={handleConfirmToProfile}
              disabled={confirming || !reviewData.parsed_data}
              className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-emerald-700 disabled:opacity-60"
            >
              <CheckCircle2 className="h-4 w-4" />
              {confirming ? 'Saving...' : 'Confirm & Save to Profile'}
            </button>
          }
        >
          <div className="space-y-4 text-sm">
            {reviewData.extraction_warnings?.length > 0 && (
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-amber-800">
                <div className="flex items-center gap-2 font-medium">
                  <AlertTriangle className="h-4 w-4" />
                  <span>Needs Review</span>
                </div>
                <ul className="mt-1 list-disc pl-5 text-xs">
                  {reviewData.extraction_warnings.map((w, idx) => (
                    <li key={idx}>{w}</li>
                  ))}
                </ul>
              </div>
            )}

            {reviewData.parsed_data && (
              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-lg border border-slate-200 p-3">
                  <h3 className="font-semibold text-slate-800">Personal Info</h3>
                  <pre className="mt-2 whitespace-pre-wrap text-xs text-slate-600">
                    {JSON.stringify(reviewData.parsed_data.personal, null, 2)}
                  </pre>
                </div>
                <div className="rounded-lg border border-slate-200 p-3">
                  <h3 className="font-semibold text-slate-800">
                    Detected Skills ({reviewData.parsed_data.skills?.length || 0})
                  </h3>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {(reviewData.parsed_data.skills || []).map((s) => (
                      <Badge key={s.name} variant="primary">
                        {s.name}
                      </Badge>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </Card>
      )}
    </div>
  );
}
