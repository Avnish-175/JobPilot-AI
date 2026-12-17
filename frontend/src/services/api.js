const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';

async function request(path, options = {}) {
  const isFormData = options.body instanceof FormData;
  const headers = isFormData
    ? { ...(options.headers || {}) }
    : { 'Content-Type': 'application/json', ...(options.headers || {}) };

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) {
        message = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // Ignore JSON parse errors on non-JSON responses
    }
    throw new Error(message);
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}

export const api = {
  getHealth: () => request('/health'),
  getSources: () => request('/sources'),

  // Candidate Profile
  getProfile: () => request('/profile'),
  updateProfile: (payload) =>
    request('/profile', { method: 'PUT', body: JSON.stringify(payload) }),
  getProfileSummary: () => request('/profile/summary'),

  getEducation: () => request('/profile/education'),
  updateEducation: (items) =>
    request('/profile/education', { method: 'PUT', body: JSON.stringify(items) }),

  getSkills: () => request('/profile/skills'),
  updateSkills: (items) =>
    request('/profile/skills', { method: 'PUT', body: JSON.stringify(items) }),

  getProjects: () => request('/profile/projects'),
  updateProjects: (items) =>
    request('/profile/projects', { method: 'PUT', body: JSON.stringify(items) }),

  getExperience: () => request('/profile/experience'),
  updateExperience: (items) =>
    request('/profile/experience', { method: 'PUT', body: JSON.stringify(items) }),

  getCertifications: () => request('/profile/certifications'),
  updateCertifications: (items) =>
    request('/profile/certifications', { method: 'PUT', body: JSON.stringify(items) }),

  // Resumes
  listResumes: () => request('/resumes'),
  uploadResume: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return request('/resumes/upload', { method: 'POST', body: formData });
  },
  deleteResume: (id) => request(`/resumes/${id}`, { method: 'DELETE' }),
  parseResume: (id) => request(`/resumes/${id}/parse`, { method: 'POST' }),
  getParsedData: (id) => request(`/resumes/${id}/parsed-data`),
  setPrimaryResume: (id) => request(`/resumes/${id}/set-primary`, { method: 'PUT' }),

  // Jobs Discovery
  listJobs: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') {
        qs.set(k, String(v));
      }
    });
    const query = qs.toString();
    return request(`/jobs${query ? `?${query}` : ''}`);
  },
  getJob: (id) => request(`/jobs/${id}`),
  discoverJobs: (payload) =>
    request('/jobs/discover', { method: 'POST', body: JSON.stringify(payload) }),
  getJobSources: () => request('/jobs/sources'),
  getJobStats: () => request('/jobs/stats'),
  getJobFilters: () => request('/jobs/filters'),
  saveJob: (id) => request(`/jobs/${id}/save`, { method: 'POST' }),
  unsaveJob: (id) => request(`/jobs/${id}/save`, { method: 'DELETE' }),
  listSavedJobs: () => request('/jobs/saved'),

  // AI Matches (Phase 3)
  generateMatches: () => request('/matches/generate', { method: 'POST' }),
  refreshMatches: () => request('/matches/refresh', { method: 'POST' }),
  listMatches: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') {
        qs.set(k, String(v));
      }
    });
    const query = qs.toString();
    return request(`/matches${query ? `?${query}` : ''}`);
  },
  getMatchStats: () => request('/matches/stats'),
  getJobMatch: (jobId) => request(`/matches/${jobId}`),

  // Application Preparation (Phase 4)
  generateTailoredResume: (payload) =>
    request('/preparation/tailored-resumes', { method: 'POST', body: JSON.stringify(payload) }),
  listTailoredResumes: (jobId) =>
    request(`/preparation/tailored-resumes${jobId ? `?job_id=${jobId}` : ''}`),
  updateTailoredResume: (id, content_json) =>
    request(`/preparation/tailored-resumes/${id}`, {
      method: 'PUT',
      body: JSON.stringify({ content_json }),
    }),
  exportTailoredResume: (id, fileFormat = 'pdf') =>
    request(`/preparation/tailored-resumes/${id}/export?file_format=${fileFormat}`, {
      method: 'POST',
    }),
  generateCoverLetter: (jobId) =>
    request('/preparation/cover-letters', {
      method: 'POST',
      body: JSON.stringify({ job_id: jobId }),
    }),
  listCoverLetters: (jobId) =>
    request(`/preparation/cover-letters${jobId ? `?job_id=${jobId}` : ''}`),
  updateCoverLetter: (id, content) =>
    request(`/preparation/cover-letters/${id}`, {
      method: 'PUT',
      body: JSON.stringify({ content }),
    }),
  exportCoverLetter: (id, fileFormat = 'pdf') =>
    request(`/preparation/cover-letters/${id}/export?file_format=${fileFormat}`, {
      method: 'POST',
    }),
  listGeneratedDocuments: (jobId) => request('/preparation/documents' + (jobId ? '?job_id=' + jobId : '')),
  getDocumentDownloadUrl: (documentId) =>
    `${API_BASE_URL}/preparation/documents/${documentId}/download`,

  // Referral Intelligence (Phase 5)
  listReferralContacts: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v);
    });
    const q = qs.toString();
    return request(`/referrals/contacts${q ? `?${q}` : ''}`);
  },
  createReferralContact: (payload) =>
    request('/referrals/contacts', { method: 'POST', body: JSON.stringify(payload) }),
  discoverReferralContacts: (payload) =>
    request('/referrals/contacts/discover', { method: 'POST', body: JSON.stringify(payload) }),
  deleteReferralContact: (id) =>
    request(`/referrals/contacts/${id}`, { method: 'DELETE' }),
  draftOutreach: (payload) =>
    request('/referrals/outreach/draft', { method: 'POST', body: JSON.stringify(payload) }),
  listOutreaches: (contactId) =>
    request(`/referrals/outreach${contactId ? `?contact_id=${contactId}` : ''}`),
  updateOutreach: (id, payload) =>
    request(`/referrals/outreach/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),

  // Application Automation (Phase 6)
  createApplication: (payload) =>
    request('/applications', { method: 'POST', body: JSON.stringify(payload) }),
  listApplications: () => request('/applications'),
  inspectApplication: (id) =>
    request(`/applications/${id}/inspect`, { method: 'POST' }),
  fillApplication: (id, tailoredResumeId, coverLetterId) => {
    const qs = new URLSearchParams();
    if (tailoredResumeId) qs.set('tailored_resume_id', String(tailoredResumeId));
    if (coverLetterId) qs.set('cover_letter_id', String(coverLetterId));
    const q = qs.toString();
    return request(`/applications/${id}/fill${q ? `?${q}` : ''}`, { method: 'POST' });
  },
  getApplicationBrowserSession: (id) => request(`/applications/${id}/browser-session`),
  closeApplicationBrowserSession: (id) => request(`/applications/${id}/browser-session/close`, { method: 'POST' }),
  syncApplicationBrowserForm: (id) => request(`/applications/${id}/browser-session/sync`, { method: 'POST' }),
  updateApplicationFields: (id, updates) =>
    request(`/applications/${id}/fields`, { method: 'PUT', body: JSON.stringify(updates) }),
  submitApplication: (id, payload) =>
    request(`/applications/${id}/submit`, { method: 'POST', body: JSON.stringify(payload) }),

  // Application Tracker (Phase 7)
  getApplicationStats: () => request('/applications/stats'),
  updateApplicationStatus: (id, payload) =>
    request(`/applications/${id}/status`, { method: 'PUT', body: JSON.stringify(payload) }),
  updateApplicationFollowUp: (id, payload) =>
    request(`/applications/${id}/follow-up`, { method: 'PUT', body: JSON.stringify(payload) }),
  addApplicationNote: (id, content) =>
    request(`/applications/${id}/notes`, { method: 'POST', body: JSON.stringify({ content }) }),
  deleteApplicationNote: (id, noteId) =>
    request(`/applications/${id}/notes/${noteId}`, { method: 'DELETE' }),
  uploadApplicationProof: (id, file, proofType = 'confirmation') => {
    const fd = new FormData();
    fd.append('file', file);
    return request(`/applications/${id}/proofs?proof_type=${encodeURIComponent(proofType)}`, {
      method: 'POST',
      body: fd,
    });
  },
  getProofDownloadUrl: (proofId) =>
    `${API_BASE_URL}/applications/proofs/${proofId}/download`,

  // Notifications & Preferences (Phase 8)
  listNotifications: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    const q = qs.toString();
    return request(`/notifications${q ? `?${q}` : ''}`);
  },
  getUnreadCount: () => request('/notifications/unread-count'),
  generateNotifications: () => request('/notifications/generate', { method: 'POST' }),
  markNotificationRead: (id) => request(`/notifications/${id}/read`, { method: 'PUT' }),
  markAllNotificationsRead: () => request('/notifications/read-all', { method: 'PUT' }),
  deleteNotification: (id) => request(`/notifications/${id}`, { method: 'DELETE' }),
  getNotificationPreferences: () => request('/notifications/preferences'),
  updateNotificationPreferences: (payload) =>
    request('/notifications/preferences', { method: 'PUT', body: JSON.stringify(payload) }),

  // Analytics (Phase 8)
  getAnalyticsOverview: (range = 'all') => request(`/analytics/overview?range=${range}`),
};
