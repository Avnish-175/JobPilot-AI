import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bell, CheckCheck, RefreshCw, Trash2 } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { EmptyState } from '../components/ui/EmptyState';
import { LoadingState } from '../components/ui/LoadingState';
import { api } from '../services/api';

export function NotificationsPage() {
  const [notifications, setNotifications] = useState([]);
  const [prefs, setPrefs] = useState(null);
  const [categoryFilter, setCategoryFilter] = useState('');
  const [readFilter, setReadFilter] = useState('');
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState({ type: '', message: '' });

  async function loadAll() {
    setLoading(true);
    try {
      const [listRes, prefRes, unreadRes] = await Promise.all([
        api.listNotifications({
          category: categoryFilter || undefined,
          is_read: readFilter === '' ? undefined : readFilter === 'read',
        }),
        api.getNotificationPreferences(),
        api.getUnreadCount(),
      ]);
      setNotifications(listRes || []);
      setPrefs(prefRes);
      setUnreadCount(unreadRes?.unread_count || 0);
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to load notifications.' });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAll();
  }, [categoryFilter, readFilter]);

  async function savePreference(payload) {
    try {
      const updated = await api.updateNotificationPreferences(payload);
      setPrefs(updated);
      setFeedback({ type: 'success', message: 'Notification preferences saved.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Could not save preferences.' });
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Notifications</h1>
          <p className="mt-1 text-sm text-slate-500">
            {unreadCount} unread · Job alerts, reminders, and application updates.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={async () => {
              try {
                const res = await api.generateNotifications();
                setFeedback({ type: 'success', message: `Generated ${res.created_count} new notification(s).` });
                await loadAll();
              } catch (err) {
                setFeedback({ type: 'error', message: err.message || 'Could not check alerts.' });
              }
            }}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-indigo-700"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Check Alerts
          </button>
          <button
            type="button"
            onClick={async () => {
              try {
                await api.markAllNotificationsRead();
                await loadAll();
              } catch (err) {
                setFeedback({ type: 'error', message: err.message || 'Could not mark notifications read.' });
              }
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <CheckCheck className="h-3.5 w-3.5" /> Mark All Read
          </button>
        </div>
      </div>

      {feedback.message && (
        <div className={`rounded-xl border px-4 py-3 text-sm ${feedback.type === 'error' ? 'border-rose-200 bg-rose-50 text-rose-800' : 'border-emerald-200 bg-emerald-50 text-emerald-800'}`}>
          {feedback.message}
        </div>
      )}

      {prefs && (
        <Card title="Notification Preferences">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
            {[
              ['job_alerts_enabled', 'Job Alerts'],
              ['application_reminders_enabled', 'Follow-up Reminders'],
              ['interview_reminders_enabled', 'Interview Reminders'],
              ['status_changes_enabled', 'Status Changes'],
            ].map(([key, label]) => (
              <label key={key} className="flex items-center gap-2 font-medium text-slate-700">
                <input
                  type="checkbox"
                  checked={Boolean(prefs[key])}
                  onChange={(e) => savePreference({ [key]: e.target.checked })}
                />
                {label}
              </label>
            ))}
          </div>
          <div className="mt-4 grid gap-4 sm:grid-cols-3">
            <label className="text-xs font-medium text-slate-600">
              Minimum match score: {prefs.min_match_score}%
              <input
                type="range"
                min="0"
                max="100"
                value={prefs.min_match_score}
                onChange={(e) => setPrefs((current) => ({ ...current, min_match_score: Number(e.target.value) }))}
                onMouseUp={(e) => savePreference({ min_match_score: Number(e.currentTarget.value) })}
                onTouchEnd={(e) => savePreference({ min_match_score: Number(e.currentTarget.value) })}
                className="mt-2 w-full"
              />
            </label>
            <label className="text-xs font-medium text-slate-600">
              Reminder lead time
              <select
                value={prefs.reminder_lead_hours}
                onChange={(e) => savePreference({ reminder_lead_hours: Number(e.target.value) })}
                className="mt-2 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
              >
                <option value="1">1 hour</option>
                <option value="6">6 hours</option>
                <option value="12">12 hours</option>
                <option value="24">24 hours</option>
                <option value="48">48 hours</option>
                <option value="72">72 hours</option>
              </select>
            </label>
            <label className="text-xs font-medium text-slate-600">
              Timezone (IANA)
              <input
                value={prefs.timezone}
                onChange={(e) => setPrefs((current) => ({ ...current, timezone: e.target.value }))}
                onBlur={() => savePreference({ timezone: prefs.timezone })}
                placeholder="Asia/Kolkata"
                className="mt-2 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
              />
            </label>
          </div>
          <p className="mt-3 text-xs text-slate-500">
            Job discovery is still started manually; the discovery-frequency preference does not currently trigger automatic searches.
          </p>
        </Card>
      )}

      <div className="flex flex-wrap gap-3">
        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Categories</option>
          <option value="High-match job alerts">High-match job alerts</option>
          <option value="Application status changes">Application status changes</option>
          <option value="Application follow-up reminders">Application follow-up reminders</option>
          <option value="Upcoming interviews">Upcoming interviews</option>
        </select>
        <select
          value={readFilter}
          onChange={(e) => setReadFilter(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Read States</option>
          <option value="unread">Unread</option>
          <option value="read">Read</option>
        </select>
      </div>

      {loading ? (
        <LoadingState label="Loading notifications..." />
      ) : notifications.length === 0 ? (
        <EmptyState
          icon={Bell}
          title="No Notifications"
          description="No notifications match your current filters."
        />
      ) : (
        <div className="space-y-3">
          {notifications.map((n) => (
            <Card key={n.id} className={n.is_read ? 'opacity-75' : 'border-indigo-200'}>
              <div className="flex items-start justify-between gap-4">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-semibold text-slate-900">{n.title}</span>
                    {!n.is_read && <Badge variant="primary">Unread</Badge>}
                    <Badge>{n.category}</Badge>
                  </div>
                  <p className="text-xs text-slate-600">{n.message}</p>
                  {n.action_url && (
                    <Link to={n.action_url} className="inline-block text-xs font-medium text-indigo-600 hover:underline">
                      View Details →
                    </Link>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  {!n.is_read && (
                    <button
                      type="button"
                      onClick={async () => {
                        await api.markNotificationRead(n.id);
                        await loadAll();
                      }}
                      className="rounded border border-slate-200 px-2.5 py-1 text-xs text-slate-700 hover:bg-slate-50"
                    >
                      Mark Read
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={async () => {
                      await api.deleteNotification(n.id);
                      await loadAll();
                    }}
                    className="rounded border border-rose-200 p-1.5 text-rose-600 hover:bg-rose-50"
                    aria-label="Delete notification"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
