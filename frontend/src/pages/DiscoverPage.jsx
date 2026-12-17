import { useEffect, useState } from 'react';
import {
  Bookmark,
  Compass,
  ExternalLink,
  RefreshCw,
  Search,
} from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { EmptyState } from '../components/ui/EmptyState';
import { LoadingState } from '../components/ui/LoadingState';
import { api } from '../services/api';

const SOURCE_BADGE = {
  Active: 'success',
  Limited: 'warning',
  'Manual Link': 'neutral',
  Unavailable: 'danger',
};

export function DiscoverPage() {
  const [jobs, setJobs] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const [stats, setStats] = useState(null);
  const [sources, setSources] = useState([]);
  const [filtersMeta, setFiltersMeta] = useState({
    sources: [],
    employment_types: [],
    experience_levels: [],
    work_modes: [],
  });

  const [query, setQuery] = useState('');
  const [location, setLocation] = useState('');
  const [sourceFilter, setSourceFilter] = useState('');
  const [employmentFilter, setEmploymentFilter] = useState('');
  const [experienceFilter, setExperienceFilter] = useState('');
  const [workModeFilter, setWorkModeFilter] = useState('');

  const [loading, setLoading] = useState(true);
  const [discovering, setDiscovering] = useState(false);
  const [selectedJob, setSelectedJob] = useState(null);
  const [feedback, setFeedback] = useState({ type: '', message: '' });

  async function loadJobs(targetPage = page) {
    setLoading(true);
    try {
      const [jobsRes, statsRes, sourcesRes, filtersRes] = await Promise.all([
        api.listJobs({
          q: query,
          location,
          source: sourceFilter,
          employment_type: employmentFilter,
          experience_level: experienceFilter,
          work_mode: workModeFilter,
          page: targetPage,
          page_size: 20,
        }),
        api.getJobStats(),
        api.getJobSources(),
        api.getJobFilters(),
      ]);
      setJobs(jobsRes.items);
      setTotal(jobsRes.total);
      setPage(jobsRes.page);
      setTotalPages(jobsRes.total_pages);
      setStats(statsRes);
      setSources(sourcesRes.sources || []);
      setFiltersMeta(filtersRes);
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to load jobs.' });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadJobs(1);
  }, [sourceFilter, employmentFilter, experienceFilter, workModeFilter]);

  async function handleDiscover() {
    setDiscovering(true);
    setFeedback({ type: '', message: '' });
    try {
      const res = await api.discoverJobs({
        query: query || null,
        location: location || null,
      });
      const failed = res.results.filter((r) => r.status === 'failed');
      setFeedback({
        type: failed.length > 0 ? 'warning' : 'success',
        message: `Discovery complete: ${res.total_fetched} fetched (${res.total_created} new, ${res.total_updated} updated).${
          failed.length > 0 ? ` ${failed.length} source(s) failed.` : ''
        }`,
      });
      await loadJobs(1);
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Discovery failed.' });
    } finally {
      setDiscovering(false);
    }
  }

  async function toggleSave(job) {
    try {
      if (job.is_saved) {
        await api.unsaveJob(job.id);
      } else {
        await api.saveJob(job.id);
      }
      await loadJobs(page);
      if (selectedJob?.id === job.id) {
        setSelectedJob({ ...selectedJob, is_saved: !job.is_saved });
      }
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Could not update bookmark.' });
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Discover Jobs</h1>
          <p className="mt-1 text-sm text-slate-500">
            Multi-source job discovery across ATS boards and permitted public sources.
          </p>
        </div>
        <button
          type="button"
          onClick={handleDiscover}
          disabled={discovering}
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
        >
          <RefreshCw className={`h-4 w-4 ${discovering ? 'animate-spin' : ''}`} />
          {discovering ? 'Discovering...' : 'Run Discovery'}
        </button>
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

      {stats && (
        <div className="grid gap-4 sm:grid-cols-4">
          <Card>
            <p className="text-xs font-medium text-slate-500">Total Discovered</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">{stats.total_jobs}</p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-slate-500">Active Jobs</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">{stats.active_jobs}</p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-slate-500">Saved Jobs</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">{stats.saved_jobs}</p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-slate-500">Last Refreshed</p>
            <p className="mt-1 text-sm font-medium text-slate-800">
              {stats.last_refreshed_at
                ? new Date(stats.last_refreshed_at).toLocaleString()
                : 'Never'}
            </p>
          </Card>
        </div>
      )}

      <Card>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            loadJobs(1);
          }}
          className="grid gap-3 md:grid-cols-6"
        >
          <div className="md:col-span-2">
            <input
              type="text"
              placeholder="Search title, skills, company..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <input
              type="text"
              placeholder="Location (e.g. India, Remote)"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <select
            value={employmentFilter}
            onChange={(e) => setEmploymentFilter(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">All Employment Types</option>
            {filtersMeta.employment_types.map((t) => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>
          <select
            value={workModeFilter}
            onChange={(e) => setWorkModeFilter(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">All Work Modes</option>
            {filtersMeta.work_modes.map((m) => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <Search className="h-4 w-4" />
            Search
          </button>
        </form>

        <div className="mt-3 flex flex-wrap gap-3">
          <select
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value)}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs"
          >
            <option value="">All Sources</option>
            {filtersMeta.sources.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <select
            value={experienceFilter}
            onChange={(e) => setExperienceFilter(e.target.value)}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs"
          >
            <option value="">All Experience Levels</option>
            {filtersMeta.experience_levels.map((lvl) => (
              <option key={lvl} value={lvl}>{lvl}</option>
            ))}
          </select>
        </div>
      </Card>

      {loading ? (
        <LoadingState label="Loading discovered jobs..." />
      ) : jobs.length === 0 ? (
        <EmptyState
          icon={Compass}
          title="No Jobs Found"
          description="Click Run Discovery to fetch live opportunities from configured Greenhouse, Lever, Ashby, and SmartRecruiters boards."
        />
      ) : (
        <div className="grid gap-4">
          {jobs.map((job) => (
            <Card key={job.id}>
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="min-w-0 flex-1 space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setSelectedJob(job)}
                      className="text-left text-base font-semibold text-slate-900 hover:text-indigo-600"
                    >
                      {job.title}
                    </button>
                    <Badge variant="primary">{job.source_name}</Badge>
                    {job.employment_type && <Badge>{job.employment_type}</Badge>}
                    {job.work_mode && <Badge>{job.work_mode}</Badge>}
                  </div>
                  <p className="text-sm text-slate-600">
                    {job.company_name} · {job.location || 'Location not specified'}
                  </p>
                  {job.required_skills?.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {job.required_skills.slice(0, 6).map((skill) => (
                        <Badge key={skill} variant="neutral">{skill}</Badge>
                      ))}
                    </div>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => toggleSave(job)}
                    className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium ${
                      job.is_saved
                        ? 'border-indigo-200 bg-indigo-50 text-indigo-700'
                        : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                    }`}
                  >
                    <Bookmark className="h-3.5 w-3.5" />
                    {job.is_saved ? 'Saved' : 'Save'}
                  </button>
                  <a
                    href={job.application_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
                  >
                    Apply
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>
            </Card>
          ))}

          {totalPages > 1 && (
            <div className="flex items-center justify-between text-sm text-slate-600">
              <span>
                Page {page} of {totalPages} ({total} jobs)
              </span>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => loadJobs(page - 1)}
                  className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs disabled:opacity-50"
                >
                  Previous
                </button>
                <button
                  type="button"
                  disabled={page >= totalPages}
                  onClick={() => loadJobs(page + 1)}
                  className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs disabled:opacity-50"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {selectedJob && (
        <Card
          title={selectedJob.title}
          description={`${selectedJob.company_name} · ${selectedJob.location || 'Unspecified'}`}
          action={
            <button
              type="button"
              onClick={() => setSelectedJob(null)}
              className="text-xs font-medium text-slate-500 hover:text-slate-800"
            >
              Close
            </button>
          }
        >
          <div className="space-y-4 text-sm text-slate-700">
            <p className="whitespace-pre-line">
              {selectedJob.description || 'No description provided by source.'}
            </p>
            <a
              href={selectedJob.application_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-medium text-white hover:bg-indigo-700"
            >
              Open Original Application
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>
        </Card>
      )}

      <Card title="Source Status" description="Honest integration status for all configured sources">
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {sources.map((s) => (
            <div
              key={s.key}
              className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs"
            >
              <span className="font-medium text-slate-800">{s.name}</span>
              <Badge variant={SOURCE_BADGE[s.status] || 'neutral'}>{s.status}</Badge>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
