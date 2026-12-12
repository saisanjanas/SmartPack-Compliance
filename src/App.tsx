import React, { useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ToastProvider } from './components/common/Feedback';
import { AppShell } from './components/layout/AppShell';
import { CinematicIntro } from './components/visualisations/CinematicIntro';
import { AppModeProvider } from './contexts/AppModeContext';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { DemoStoreProvider } from './contexts/DemoStoreContext';
import { AdminDashboard } from './pages/admin/AdminDashboard';
import { AdminInspectionsPage } from './pages/admin/AdminInspectionsPage';
import { AuditLogsPage } from './pages/admin/AuditLogsPage';
import { RegulatoryRulesPage } from './pages/admin/RegulatoryRulesPage';
import { UserManagementPage } from './pages/admin/UserManagementPage';
import { LoginPage } from './pages/auth/LoginPage';
import { RegisterPage } from './pages/auth/RegisterPage';
import { NotFoundPage } from './pages/common/NotFoundPage';
import { ProfilePage } from './pages/common/ProfilePage';
import { InspectionHistoryPage } from './pages/officer/InspectionHistoryPage';
import { InspectionResultPage } from './pages/officer/InspectionResultPage';
import { NewInspectionPage } from './pages/officer/NewInspectionPage';
import { OfficerDashboard } from './pages/officer/OfficerDashboard';
import { ExpiryMonitoringPage } from './pages/shopkeeper/ExpiryMonitoringPage';
import { InventoryPage } from './pages/shopkeeper/InventoryPage';
import { ProductDetailPage } from './pages/shopkeeper/ProductDetailPage';
import { ShopkeeperDashboard } from './pages/shopkeeper/ShopkeeperDashboard';
import { ShopkeeperInspectionsPage } from './pages/shopkeeper/ShopkeeperInspectionsPage';
import { defaultHomeForRole, ProtectedRoute } from './routes/ProtectedRoute';

const INTRO_SESSION_KEY = 'smartpack_intro_seen_v1';

const RootRedirect: React.FC = () => {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={defaultHomeForRole(user.role)} replace />;
};

const AppRoutes: React.FC<{ onReplayIntro: () => void }> = ({ onReplayIntro }) => {
  return (
    <Routes>
      <Route path="/" element={<RootRedirect />} />
      <Route path="/login" element={<LoginPage onReplayIntro={onReplayIntro} />} />
      <Route path="/register" element={<RegisterPage />} />

      {/* Authenticated Shell */}
      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/inspections/:id" element={<InspectionResultPage />} />

          {/* Shared Inspection Result route accessible across Officer, Shopkeeper, Admin */}
          <Route
            path="/officer/inspections/:id"
            element={<InspectionResultPage />}
          />

          {/* Customs Officer Portal */}
          <Route element={<ProtectedRoute allowedRoles={['officer']} />}>
            <Route path="/officer/dashboard" element={<OfficerDashboard />} />
            <Route path="/officer/new-inspection" element={<NewInspectionPage />} />
            <Route path="/officer/history" element={<InspectionHistoryPage />} />
          </Route>

          {/* Shopkeeper Portal */}
          <Route element={<ProtectedRoute allowedRoles={['shopkeeper']} />}>
            <Route path="/shopkeeper/dashboard" element={<ShopkeeperDashboard />} />
            <Route path="/shopkeeper/inventory" element={<InventoryPage />} />
            <Route path="/shopkeeper/products/:id" element={<ProductDetailPage />} />
            <Route path="/shopkeeper/expiry" element={<ExpiryMonitoringPage />} />
            <Route
              path="/shopkeeper/inspections"
              element={<ShopkeeperInspectionsPage />}
            />
          </Route>

          {/* Admin Portal */}
          <Route element={<ProtectedRoute allowedRoles={['admin']} />}>
            <Route path="/admin/dashboard" element={<AdminDashboard />} />
            <Route path="/admin/users" element={<UserManagementPage />} />
            <Route path="/admin/rules" element={<RegulatoryRulesPage />} />
            <Route path="/admin/inspections" element={<AdminInspectionsPage />} />
            <Route path="/admin/audit-logs" element={<AuditLogsPage />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
};

export const App: React.FC = () => {
  const [showIntro, setShowIntro] = useState<boolean>(() => {
    try {
      return sessionStorage.getItem(INTRO_SESSION_KEY) !== '1';
    } catch {
      return true;
    }
  });

  const handleIntroComplete = () => {
    try {
      sessionStorage.setItem(INTRO_SESSION_KEY, '1');
    } catch {
      // Ignore storage failures
    }
    setShowIntro(false);
  };

  const handleReplayIntro = () => {
    setShowIntro(true);
  };

  return (
    <AppModeProvider>
      <AuthProvider>
        <DemoStoreProvider>
          <ToastProvider>
            <BrowserRouter>
              {showIntro && <CinematicIntro onComplete={handleIntroComplete} />}
              <AppRoutes onReplayIntro={handleReplayIntro} />
            </BrowserRouter>
          </ToastProvider>
        </DemoStoreProvider>
      </AuthProvider>
    </AppModeProvider>
  );
};

export default App;
