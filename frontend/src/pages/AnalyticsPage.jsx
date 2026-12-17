import { useEffect, useState } from 'react';
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { BarChart3 } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { LoadingState } from '../components/ui/LoadingState';
import { api } from '../services/api';

export function AnalyticsPage() {
  const [range, setRange] = useState('all');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api
      .getAnalyticsOverview(range)
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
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
            Real database-backed discovery, matching, and application metrics.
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

      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <p className="text-xs text-slate-500">Jobs Discovered</p>
          <p className="mt-1 text-2xl font-semibold text-slate-900">{data.jobs.total_jobs}</p>
        </Card>
        <Card>
          <p className="text-xs text-slate-500">Evaluated Matches</p>
          <p className="mt-1 text-2xl font-semibold text-slate-900">{data.matches.total_matches}</p>
        </Card>
        <Card>
          <p className="text-xs text-slate-500">Average Match Score</p>
          <p className="mt-1 text-2xl font-semibold text-slate-900">
            {data.matches.average_score !== null ? `${data.matches.average_score}%` : 'N/A'}
          </p>
        </Card>
        <Card>
          <p className="text-xs text-slate-500">Total Applications</p>
          <p className="mt-1 text-2xl font-semibold text-slate-900">{data.applications.total_applications}</p>
        </Card>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card title="Jobs by Source">
          {data.jobs.by_source.length === 0 ? (
            <p className="text-sm text-slate-500">No job data in this range.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.jobs.by_source}>
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card title="Applications by Status">
          {data.applications.by_status.length === 0 ? (
            <p className="text-sm text-slate-500">No application data in this range.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.applications.by_status}>
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#059669" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
