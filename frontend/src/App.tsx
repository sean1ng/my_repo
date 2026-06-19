import { Routes, Route, Navigate } from 'react-router-dom';
import AppLayout from './components/Layout';
import LoginPage from './pages/Login';
import DashboardPage from './pages/Dashboard';
import StandardsPage from './pages/Standards';
import ProjectsPage from './pages/Projects';
import DesignWorkspacePage from './pages/DesignWorkspace';
import AIChatPage from './pages/AIChat';
import { useAuthStore } from './store/authStore';

/** Protected route wrapper */
function Protected({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  return (
    <Routes>
      <Route path="/login" element={
        isAuthenticated ? <Navigate to="/" replace /> : <LoginPage />
      } />
      <Route path="/" element={
        <Protected><AppLayout /></Protected>
      }>
        <Route index element={<DashboardPage />} />
        <Route path="standards" element={<StandardsPage />} />
        <Route path="standards/:id" element={<StandardsPage />} />
        <Route path="projects" element={<ProjectsPage />} />
        <Route path="projects/:id/design" element={<DesignWorkspacePage />} />
        <Route path="ai-chat" element={<AIChatPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
