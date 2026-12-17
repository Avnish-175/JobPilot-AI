import { useEffect, useState } from 'react';
import { Copy, ExternalLink, MessageSquare, Plus, Search, Trash2, Users } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { EmptyState } from '../components/ui/EmptyState';
import { LoadingState } from '../components/ui/LoadingState';
import { api } from '../services/api';

const OUTREACH_STATUSES = ['Draft', 'Ready to Send', 'Sent', 'Replied', 'No Response', 'Closed'];

export function ReferralsPage() {
  const [contacts, setContacts] = useState([]);
  const [companyFilter, setCompanyFilter] = useState('');
  const [discoverCompany, setDiscoverCompany] = useState('');
  const [discoverUrl, setDiscoverUrl] = useState('');
  const [selectedContact, setSelectedContact] = useState(null);
  const [outreaches, setOutreaches] = useState([]);
  const [draftChannel, setDraftChannel] = useState('linkedin_message');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState({ type: '', message: '' });

  async function loadContacts() {
    setLoading(true);
    try {
      const data = await api.listReferralContacts({ company_name: companyFilter });
      setContacts(data);
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Failed to load contacts.' });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadContacts();
  }, [companyFilter]);

  async function handleDiscover(e) {
    e.preventDefault();
    if (!discoverCompany || !discoverUrl) return;
    setBusy(true);
    setFeedback({ type: '', message: '' });
    try {
      const created = await api.discoverReferralContacts({
        company_name: discoverCompany,
        public_team_url: discoverUrl,
      });
      setFeedback({
        type: 'success',
        message: `Discovered ${created.length} public contact(s) from ${discoverUrl}.`,
      });
      await loadContacts();
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Discovery failed.' });
    } finally {
      setBusy(false);
    }
  }

  async function selectContact(contact) {
    setSelectedContact(contact);
    try {
      const list = await api.listOutreaches(contact.id);
      setOutreaches(list);
    } catch {
      setOutreaches([]);
    }
  }

  async function handleDraftOutreach() {
    if (!selectedContact) return;
    setBusy(true);
    try {
      await api.draftOutreach({
        contact_id: selectedContact.id,
        channel: draftChannel,
      });
      const list = await api.listOutreaches(selectedContact.id);
      setOutreaches(list);
      setFeedback({ type: 'success', message: 'Outreach draft created.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Could not create draft.' });
    } finally {
      setBusy(false);
    }
  }

  async function handleUpdateOutreach(outreachId, message, status) {
    try {
      await api.updateOutreach(outreachId, { message, status });
      const list = await api.listOutreaches(selectedContact.id);
      setOutreaches(list);
      setFeedback({ type: 'success', message: 'Outreach updated.' });
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Update failed.' });
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Referral Intelligence</h1>
        <p className="mt-1 text-sm text-slate-500">
          Discover publicly listed team members from official company pages and draft manual outreach.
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

      <Card
        title="Discover from Public Company Page"
        description="Provide an official company team/about page URL (no private LinkedIn scraping)."
      >
        <form onSubmit={handleDiscover} className="grid gap-3 md:grid-cols-4">
          <input
            type="text"
            required
            placeholder="Company name (e.g. Stripe)"
            value={discoverCompany}
            onChange={(e) => setDiscoverCompany(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="url"
            required
            placeholder="https://company.com/about"
            value={discoverUrl}
            onChange={(e) => setDiscoverUrl(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm md:col-span-2"
          />
          <button
            type="submit"
            disabled={busy}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <Search className="h-4 w-4" />
            Discover Contacts
          </button>
        </form>
      </Card>

      <div className="flex items-center gap-3">
        <input
          type="text"
          placeholder="Filter by company..."
          value={companyFilter}
          onChange={(e) => setCompanyFilter(e.target.value)}
          className="w-full max-w-xs rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        />
      </div>

      {loading ? (
        <LoadingState label="Loading referral contacts..." />
      ) : contacts.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No Referral Contacts Yet"
          description="Discover publicly listed team members from an official company page above."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {contacts.map((c) => (
            <Card key={c.id}>
              <div className="flex items-start justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => selectContact(c)}
                      className="text-sm font-semibold text-slate-900 hover:text-indigo-600"
                    >
                      {c.full_name}
                    </button>
                    <Badge variant="primary">{c.relevance_score}%</Badge>
                    <Badge>{c.verification_status}</Badge>
                  </div>
                  <p className="text-xs text-slate-600">
                    {c.company_name} {c.title ? `· ${c.title}` : ''}
                  </p>
                  <div className="flex gap-3 pt-1 text-xs">
                    <a
                      href={c.profile_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-indigo-600 hover:underline"
                    >
                      Profile <ExternalLink className="h-3 w-3" />
                    </a>
                    <a
                      href={c.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-slate-500 hover:underline"
                    >
                      Source <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    await api.deleteReferralContact(c.id);
                    if (selectedContact?.id === c.id) setSelectedContact(null);
                    await loadContacts();
                  }}
                  className="rounded-lg border border-rose-200 p-1.5 text-rose-600 hover:bg-rose-50"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {selectedContact && (
        <Card
          title={`Outreach: ${selectedContact.full_name} (${selectedContact.company_name})`}
          description={selectedContact.relevance_explanation}
          action={
            <div className="flex items-center gap-2">
              <select
                value={draftChannel}
                onChange={(e) => setDraftChannel(e.target.value)}
                className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
              >
                <option value="linkedin_message">LinkedIn Message</option>
                <option value="linkedin_connection">LinkedIn Connection</option>
                <option value="email">Email (Verified Only)</option>
              </select>
              <button
                type="button"
                onClick={handleDraftOutreach}
                disabled={busy}
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
              >
                <Plus className="h-3.5 w-3.5" />
                Draft Message
              </button>
            </div>
          }
        >
          {outreaches.length === 0 ? (
            <p className="text-sm text-slate-500">No outreach drafts yet for this contact.</p>
          ) : (
            <div className="space-y-4">
              {outreaches.map((o) => (
                <div key={o.id} className="space-y-2 rounded-lg border border-slate-200 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <Badge variant="neutral">{o.channel}</Badge>
                    <div className="flex items-center gap-2">
                      <select
                        value={o.status}
                        onChange={(e) => handleUpdateOutreach(o.id, o.message, e.target.value)}
                        className="rounded-lg border border-slate-300 px-2 py-1 text-xs"
                      >
                        {OUTREACH_STATUSES.map((st) => (
                          <option key={st} value={st}>{st}</option>
                        ))}
                      </select>
                      <button
                        type="button"
                        onClick={() => navigator.clipboard.writeText(o.message)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs text-slate-700 hover:bg-slate-50"
                      >
                        <Copy className="h-3 w-3" /> Copy
                      </button>
                    </div>
                  </div>
                  <textarea
                    rows={4}
                    defaultValue={o.message}
                    onBlur={(e) => {
                      if (e.target.value !== o.message) {
                        handleUpdateOutreach(o.id, e.target.value, o.status);
                      }
                    }}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  />
                </div>
              ))}
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
