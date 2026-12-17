import { useEffect, useState } from 'react';
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { BarChart3 } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { LoadingState } from '../components/ui/LoadingState';
import { api } from '../services/api';

function MetricCard({ label, value, suffix = '' }) {
  return (
    <Card>
      <p className="text-xs text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-900">
        {value ?? 'N/A'}{value !== null && value !== undefined ? suffix : ''}
      </p>
    </Card>
  );
}

function DistributionChart({ title, rows, emptyText = 'No data in this date range.' }) {
  return (
    <Card title={title}>
      {!rows?.length ? (
        <p className="text-sm text-slate-500">{emptyText}</p>
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={rows} margin={{ bottom: 12 }}>
              <XAxis dataKey="name" tick={{ fontSize: 11 }} interval={0} angle={-12} textAnchor="end" />
              <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  );
}

export function AnalyticsPage() {
  const [range, setRange] = useState('all');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .getAnalyticsOverview(range)
      .then((result) => { if (active) setData(result); })
      .catch(() => { if (active) setData(null); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [range]);

  if (loading) return <LoadingState label="Loading analytics..." />;
  if (!data) {
    return (
      <EmptyState
        icon={BarChart3}
        title="Analytics Unavailable"
        description="Connect the backend to view discovery, matching, and application analytics."
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Analytics</h1>
          <p className="mt-1 text-sm text-slate-500">
            Database-backed discovery, matching, and application metrics.
          </p>
        </div>
        <select
          value={range}
          onChange={(e) => setRange(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="7d">Last 7 days</option>
          <option value="30d">Last 30 days</option>
          <option value="90d">Last 90 days</option>
          <option value="all">All time</option>
        </select>
      </div>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Discovery</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <MetricCard label="Jobs Discovered" value={data.jobs.total_jobs} />
          <MetricCard label="Saved Jobs" value={data.jobs.saved_jobs} />
        </div>
        <div className="grid gap-6 md:grid-cols-2">
          <DistributionChart title="Jobs by Source" rows={data.jobs.by_source} />
          <DistributionChart title="Jobs by Employment Type" rows={data.jobs.by_employment_type} />
          <DistributionChart title="Jobs by Work Mode" rows={data.jobs.by_work_mode} />
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">AI Matching</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <MetricCard label="Evaluated Matches" value={data.matches.total_matches} />
          <MetricCard label="Average Match Score" value={data.matches.average_score} suffix="%" />
          <MetricCard label="High Matches (70%+)" value={data.matches.high_matches} />
        </div>
        <DistributionChart title="Eligibility Distribution" rows={data.matches.eligibility_distribution} />
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Applications</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <MetricCard label="Total Applications" value={data.applications.total_applications} />
          <MetricCard label="Scheduled Follow-ups" value={data.applications.upcoming_follow_ups} />
        </div>
        <DistributionChart title="Applications by Status" rows={data.applications.by_status} />
      </section>
    </div>
  );
}
