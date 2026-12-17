import { useEffect, useState } from 'react';
import { ExternalLink, RefreshCw, Sparkles } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { EmptyState } from '../components/ui/EmptyState';
import { LoadingState } from '../components/ui/LoadingState';
import { api } from '../services/api';

const ELIGIBILITY_BADGE = {
  Eligible: 'success',
  'Potentially Eligible': 'primary',
  'Not Eligible': 'danger',
  'Unknown / Insufficient Information': 'warning',
};

export function MatchesPage() {
  const [matches, setMatches] = useState([]);
  const [stats, setStats] = useState(null);
  const [minScore, setMinScore] = useState('');
  const [eligibility, setEligibility] = useState('');
  const [workMode, setWorkMode] = useState('');
  const [selectedMatch, setSelectedMatch] = useState(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [feedback, setFeedback] = useState({ type: '', message: '' });

  async function loadMatches() {
    setLoading(true);
    try {
      const [listRes, statsRes] = await Promise.all([
        api.listMatches({
          min_score: minScore || undefined,
          eligibility_status: eligibility || undefined,
          work_mode: workMode || undefined,
          page: 1,
          page_size: 30,
        }),
        api.getMatchStats(),
      ]);
      setMatches(listRes.items);
      setStats(statsRes);
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to load matches.' });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadMatches();
  }, [minScore, eligibility, workMode]);

  async function handleGenerate() {
    setGenerating(true);
    setFeedback({ type: '', message: '' });
    try {
      const res = await api.generateMatches();
      setFeedback({
        type: 'success',
        message: `Evaluated ${res.evaluated_count} job(s) (${res.created_count} new, ${res.updated_count} updated).`,
      });
      await loadMatches();
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Match generation failed.' });
    } finally {
      setGenerating(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">AI Matches</h1>
          <p className="mt-1 text-sm text-slate-500">
            Explainable weighted match scores and separate eligibility evaluation.
          </p>
        </div>
        <button
          type="button"
          onClick={handleGenerate}
          disabled={generating}
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
        >
          <RefreshCw className={`h-4 w-4 ${generating ? 'animate-spin' : ''}`} />
          {generating ? 'Evaluating...' : 'Evaluate / Refresh Matches'}
        </button>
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
        <div className="grid gap-4 sm:grid-cols-4">
          <Card>
            <p className="text-xs font-medium text-slate-500">Total Matched</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">{stats.total_matched_jobs}</p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-slate-500">High Match (70%+)</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">{stats.highly_matched_jobs}</p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-slate-500">Eligible</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">{stats.eligible_jobs}</p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-slate-500">Potentially Eligible</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">{stats.potentially_eligible_jobs}</p>
          </Card>
        </div>
      )}

      <Card>
        <div className="flex flex-wrap gap-3">
          <select
            value={minScore}
            onChange={(e) => setMinScore(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Any Match Score</option>
            <option value="50">50%+</option>
            <option value="70">70%+</option>
            <option value="85">85%+</option>
          </select>
          <select
            value={eligibility}
            onChange={(e) => setEligibility(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">All Eligibility Statuses</option>
            <option value="Eligible">Eligible</option>
            <option value="Potentially Eligible">Potentially Eligible</option>
            <option value="Unknown / Insufficient Information">Unknown / Insufficient Information</option>
            <option value="Not Eligible">Not Eligible</option>
          </select>
          <select
            value={workMode}
            onChange={(e) => setWorkMode(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">All Work Modes</option>
            <option value="Remote">Remote</option>
            <option value="Hybrid">Hybrid</option>
            <option value="Onsite">Onsite</option>
          </select>
        </div>
      </Card>

      {loading ? (
        <LoadingState label="Loading AI matches..." />
      ) : matches.length === 0 ? (
        <EmptyState
          icon={Sparkles}
          title="No Evaluated Matches Yet"
          description="Discover jobs first, then click Evaluate / Refresh Matches to score them against your verified profile."
        />
      ) : (
        <div className="grid gap-4">
          {matches.map((m) => (
            <Card key={m.id}>
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="min-w-0 flex-1 space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setSelectedMatch(m)}
                      className="text-left text-base font-semibold text-slate-900 hover:text-indigo-600"
                    >
                      {m.job_title}
                    </button>
                    <Badge variant="primary">{m.overall_score}% Match</Badge>
                    <Badge variant={ELIGIBILITY_BADGE[m.eligibility_status] || 'neutral'}>
                      {m.eligibility_status}
                    </Badge>
                  </div>
                  <p className="text-sm text-slate-600">
                    {m.company_name} · {m.location || 'Unspecified'} · {m.source_name}
                  </p>
                  <p className="text-xs text-slate-600">{m.matching_explanation}</p>
                  <div className="flex flex-wrap gap-1.5">
                    {m.matched_skills.slice(0, 6).map((s) => (
                      <Badge key={s} variant="success">{s}</Badge>
                    ))}
                    {m.missing_skills.slice(0, 4).map((s) => (
                      <Badge key={s} variant="danger">Missing: {s}</Badge>
                    ))}
                  </div>
                </div>
                <a
                  href={m.application_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
                >
                  Apply
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
            </Card>
          ))}
        </div>
      )}

      {selectedMatch && (
        <Card
          title={`Match Analysis: ${selectedMatch.job_title}`}
          description={`${selectedMatch.company_name} · Method: ${selectedMatch.matching_method}`}
          action={
            <button
              type="button"
              onClick={() => setSelectedMatch(null)}
              className="text-xs font-medium text-slate-500 hover:text-slate-800"
            >
              Close
            </button>
          }
        >
          <div className="grid gap-4 md:grid-cols-2 text-sm">
            <div>
              <h3 className="font-semibold text-slate-800">Score Breakdown</h3>
              <ul className="mt-2 space-y-1 text-xs text-slate-600">
                {Object.entries(selectedMatch.score_breakdown || {}).map(([k, v]) => (
                  <li key={k} className="flex justify-between">
                    <span className="capitalize">{k}</span>
                    <span className="font-medium text-slate-900">{v}%</span>
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <h3 className="font-semibold text-slate-800">Eligibility Evaluation</h3>
              <ul className="mt-2 space-y-1 text-xs text-slate-600">
                {(selectedMatch.eligibility_reasons || []).map((r, idx) => (
                  <li key={idx}>
                    <strong>{r.criterion}:</strong> {r.detail}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
