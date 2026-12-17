import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import {
  BarChart3,
  Bell,
  Bot,
  Briefcase,
  Compass,
  FileText,
  Sparkles,
  Users,
} from 'lucide-react';
import { AppShell } from './layouts/AppShell';
import { DashboardPage } from './pages/DashboardPage';
import { SettingsPage } from './pages/SettingsPage';
import { PlaceholderPage } from './pages/PlaceholderPage';

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell />}>
          <Route path="/" element={<DashboardPage />} />
          <Route
            path="/discover"
            element={
              <PlaceholderPage
                title="Discover Jobs"
                subtitle="Search company career pages, ATS boards, and public hiring feeds."
                icon={Compass}
                emptyTitle="Job Discovery Not Yet Active"
                emptyDescription="Source adapters for Greenhouse, Lever, Ashby, SmartRecruiters, job portals, and RSS feeds will be connected in Phase 1."
              />
            }
          />
          <Route
            path="/matches"
            element={
              <PlaceholderPage
                title="AI Matches"
                subtitle="Semantic similarity and eligibility evaluation against your profile."
                icon={Sparkles}
                emptyTitle="No AI Matches Yet"
                emptyDescription="Once jobs are discovered and your resume is parsed, local Sentence Transformers and Scikit-learn matching will rank opportunities here."
              />
            }
          />
          <Route
            path="/resumes"
            element={
              <PlaceholderPage
                title="My Resumes"
                subtitle="Manage base resumes and tailored documents stored locally."
                icon={FileText}
                emptyTitle="No Resumes Uploaded"
                emptyDescription="Resume parsing (PyMuPDF / python-docx) and tailored document generation will be enabled in upcoming phases."
              />
            }
          />
          <Route
            path="/referrals"
            element={
              <PlaceholderPage
                title="Referrals"
                subtitle="Track publicly available referral contacts and outreach."
                icon={Users}
                emptyTitle="No Referral Contacts"
                emptyDescription="Referral discovery and outreach tracking will appear here once configured."
              />
            }
          />
          <Route
            path="/applications"
            element={
              <PlaceholderPage
                title="Applications"
                subtitle="Track submitted applications, statuses, and proofs."
                icon={Briefcase}
                emptyTitle="No Applications Tracked"
                emptyDescription="Your submitted applications, generated cover letters, and status timeline will appear here."
              />
            }
          />
          <Route
            path="/automation"
            element={
              <PlaceholderPage
                title="Automation Center"
                subtitle="Scheduled discovery tasks and supported form automation."
                icon={Bot}
                emptyTitle="Automation Center Idle"
                emptyDescription="APScheduler discovery jobs and Playwright-assisted workflows will be managed here in later phases."
              />
            }
          />
          <Route
            path="/analytics"
            element={
              <PlaceholderPage
                title="Analytics"
                subtitle="Application funnel, match score distribution, and response rates."
                icon={BarChart3}
                emptyTitle="No Analytics Data Yet"
                emptyDescription="Charts and metrics will populate from real application and discovery data."
              />
            }
          />
          <Route
            path="/notifications"
            element={
              <PlaceholderPage
                title="Notifications"
                subtitle="Daily digests, high-match alerts, and automation updates."
                icon={Bell}
                emptyTitle="You're All Caught Up"
                emptyDescription="Daily notifications and match alerts will appear here."
              />
            }
          />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
