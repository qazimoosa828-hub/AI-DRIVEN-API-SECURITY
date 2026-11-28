import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { AuthProvider, ProtectedRoute } from './context/AuthContext';
import ErrorBoundary from './components/common/ErrorBoundary';
import DashboardLayout from './layouts/DashboardLayout';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import DashboardPage from './pages/DashboardPage';
import ProjectsPage from './pages/ProjectsPage';
import ProjectDetailPage from './pages/ProjectDetailPage';
import NewScanPage from './pages/NewScanPage';
import ScansPage from './pages/ScansPage';
import ScanDetailPage from './pages/ScanDetailPage';
import VulnerabilitiesPage from './pages/VulnerabilitiesPage';
import VulnerabilityDetailPage from './pages/VulnerabilityDetailPage';
import ReportsPage from './pages/ReportsPage';
import SettingsPage from './pages/SettingsPage';

function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/" element={<ProtectedRoute><DashboardLayout /></ProtectedRoute>}>
              <Route index element={<DashboardPage />} />
              <Route path="projects" element={<ProjectsPage />} />
              <Route path="projects/:id" element={<ProjectDetailPage />} />
              <Route path="scans/new" element={<NewScanPage />} />
              <Route path="scans" element={<ScansPage />} />
              <Route path="scans/:id" element={<ScanDetailPage />} />
              <Route path="vulnerabilities" element={<VulnerabilitiesPage />} />
              <Route path="vulnerabilities/:id" element={<VulnerabilityDetailPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
          <Toaster position="top-right" toastOptions={{
            style: { background: '#1C1C1E', color: '#F5F5F5', border: '1px solid #303033', fontSize: '13px' },
            success: { iconTheme: { primary: '#22c55e', secondary: '#F5F5F5' } },
            error: { iconTheme: { primary: '#ef4444', secondary: '#F5F5F5' } },
          }} />
        </AuthProvider>
      </BrowserRouter>
    </ErrorBoundary>
  );
}

export default App;
