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
import { AnalyticsPage } from './pages/AnalyticsPage';
import { ApplicationTrackerPage } from './pages/ApplicationTrackerPage';
import { AutomationCenterPage } from './pages/AutomationCenterPage';
import { DashboardPage } from './pages/DashboardPage';
import { DiscoverPage } from './pages/DiscoverPage';
import { MatchesPage } from './pages/MatchesPage';
import { NotificationsPage } from './pages/NotificationsPage';
import { PreparationPage } from './pages/PreparationPage';
import { ReferralsPage } from './pages/ReferralsPage';
import { ResumesPage } from './pages/ResumesPage';
import { SettingsPage } from './pages/SettingsPage';
import { PlaceholderPage } from './pages/PlaceholderPage';

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/discover" element={<DiscoverPage />} />
          <Route path="/matches" element={<MatchesPage />} />
          <Route path="/resumes" element={<ResumesPage />} />
          <Route path="/referrals" element={<ReferralsPage />} />
          <Route path="/applications" element={<PreparationPage />} />
          <Route path="/tracker" element={<ApplicationTrackerPage />} />
          <Route path="/automation" element={<AutomationCenterPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/notifications" element={<NotificationsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
