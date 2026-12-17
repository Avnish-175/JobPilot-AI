import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Settings } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { LoadingState } from '../components/ui/LoadingState';
import { api } from '../services/api';

export function DashboardPage() {
  const [health, setHealth] = useState(null);
  const [profile, setProfile] = useState(null);
  const [summary, setSummary] = useState(null);
  const [matchStats, setMatchStats] = useState(null);
  const [applicationStats, setApplicationStats] = useState(null);
  const [recentApplications, setRecentApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [healthRes, profileRes, summaryRes, matchStatsRes, appStatsRes, appsRes] = await Promise.all([
          api.getHealth(),
          api.getProfile(),
          api.getProfileSummary(),
          api.getMatchStats(),
          api.getApplicationStats(),
          api.listApplications(),
        ]);
        if (active) {
          setHealth(healthRes);
          setProfile(profileRes);
          setSummary(summaryRes);
          setMatchStats(matchStatsRes);
          setApplicationStats(appStatsRes);
          setRecentApplications((appsRes || []).slice(0, 5));
        }
      } catch (err) {
        if (active) {
          setError(err.message || 'Backend is not reachable yet.');
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return <LoadingState label="Checking local backend and loading profile..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Dashboard</h1>
          <p className="mt-1 text-sm text-slate-500">
            Local-first workspace overview and system status.
          </p>
        </div>
        <Link
          to="/settings"
          className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          <Settings className="h-4 w-4" />
          Edit Candidate Preferences
        </Link>
      </div>

      {error && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          Could not connect to the local API ({error}). Start the FastAPI server and
          PostgreSQL to load live profile data.
        </div>
      )}

      {summary && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <Card>
            <p className="text-xs font-medium text-slate-500">Uploaded Resumes</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">
              {summary.uploaded_resumes_count}
            </p>
            <p className="mt-1 truncate text-xs text-slate-500">
              {summary.primary_resume_filename
                ? `Primary: ${summary.primary_resume_filename}`
                : 'No primary resume'}
            </p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-slate-500">Profile Completion</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">
              {summary.profile_completion_percentage}%
            </p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-slate-500">Verified Skills</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">
              {summary.verified_skills_count}
            </p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-slate-500">Projects</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">
              {summary.projects_count}
            </p>
          </Card>
          <Card>
            <p className="text-xs font-medium text-slate-500">Experience</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">
              {summary.experience_count}
            </p>
          </Card>
        </div>
      )}

      <div className="grid gap-6 md:grid-cols-2">
        <Card
          title="System Status"
          description="Local API and PostgreSQL connectivity"
        >
          {health ? (
            <div className="space-y-3 text-sm">
              <div className="flex items-center justify-between">
                <span className="text-slate-600">API Service</span>
                <Badge variant={health.status === 'ok' ? 'success' : 'warning'}>
                  {health.status}
                </Badge>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-600">PostgreSQL</span>
                <Badge
                  variant={health.database === 'connected' ? 'success' : 'danger'}
                >
                  {health.database}
                </Badge>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-600">Environment</span>
                <span className="font-medium text-slate-800">
                  {health.environment}
                </span>
              </div>
            </div>
          ) : (
            <p className="text-sm text-slate-500">No health data available.</p>
          )}
        </Card>

        <Card
          title="Candidate Preferences"
          description="Stored in PostgreSQL and editable in Settings"
        >
          {profile ? (
            <div className="space-y-2.5 text-sm">
              <div>
                <span className="text-slate-500">Education: </span>
                <span className="font-medium text-slate-900">
                  {profile.education} ({profile.graduation_year})
                </span>
              </div>
              <div>
                <span className="text-slate-500">Experience: </span>
                <span className="font-medium text-slate-900">
                  {profile.experience_level}
                </span>
              </div>
              <div>
                <span className="text-slate-500">Location &amp; Salary: </span>
                <span className="font-medium text-slate-900">
                  {profile.preferred_location} · {profile.expected_salary}
                </span>
              </div>
              <div className="flex flex-wrap gap-1.5 pt-1">
                {profile.target_roles.map((role) => (
                  <Badge key={role} variant="primary">
                    {role}
                  </Badge>
                ))}
              </div>
            </div>
          ) : (
            <p className="text-sm text-slate-500">
              Connect the backend to view your saved preferences.
            </p>
          )}
        </Card>
      </div>


      <Card title="Application Tracking" description="Your current application pipeline">
        {applicationStats ? (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">
              {[
                ['Total', applicationStats.total],
                ['Preparing', applicationStats.preparing],
                ['Applied', applicationStats.applied],
                ['Interviews', applicationStats.interview],
                ['Offers', applicationStats.offer],
                ['Unconfirmed', applicationStats.unconfirmed],
              ].map(([label, value]) => (
                <div key={label}>
                  <p className="text-xs font-medium text-slate-500">{label}</p>
                  <p className="mt-1 text-xl font-semibold text-slate-900">{value}</p>
                </div>
              ))}
            </div>
            {recentApplications.length > 0 ? (
              <div className="divide-y divide-slate-100">
                {recentApplications.map((app) => (
                  <div key={app.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                    <span className="font-medium text-slate-800">{app.job_title || `Job #${app.job_id}`} · {app.company_name || 'Company not available'}</span>
                    <Badge variant="primary">{app.status}</Badge>
                  </div>
                ))}
              </div>
            ) : <p className="text-sm text-slate-500">No applications tracked yet.</p>}
            <Link to="/tracker" className="text-sm font-medium text-indigo-600 hover:text-indigo-700">Open application tracker</Link>
          </div>
        ) : <p className="text-sm text-slate-500">Application statistics are not available yet.</p>}
      </Card>

      <Card title="AI Job Matching" description="Your latest match and eligibility results">
        {matchStats ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {[
              ['Matched Jobs', matchStats.total_matched_jobs],
              ['High Matches', matchStats.highly_matched_jobs],
              ['Eligible', matchStats.eligible_jobs],
              ['Potentially Eligible', matchStats.potentially_eligible_jobs],
              ['Needs Review', matchStats.unknown_eligibility_jobs],
            ].map(([label, value]) => (
              <div key={label}>
                <p className="text-xs font-medium text-slate-500">{label}</p>
                <p className="mt-1 text-2xl font-semibold text-slate-900">{value}</p>
              </div>
            ))}
            <Link to="/matches" className="text-sm font-medium text-indigo-600 hover:text-indigo-700">
              View matched jobs
            </Link>
          </div>
        ) : (
          <p className="text-sm text-slate-500">Matching statistics are not available yet.</p>
        )}
      </Card>

    </div>
  );
}
