import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute, PublicOnlyRoute } from "./components/ProtectedRoute.jsx";
import { AuthProvider } from "./context/AuthContext.jsx";
import { I18nProvider } from "./context/I18nContext.jsx";
import { AppLayout } from "./layouts/AppLayout.jsx";
import { LoginPage } from "./pages/LoginPage.jsx";
import { NotFoundPage } from "./pages/NotFoundPage.jsx";
import { RegisterPage } from "./pages/RegisterPage.jsx";

const DashboardPage = lazy(() =>
  import("./pages/DashboardPage.jsx").then((m) => ({ default: m.DashboardPage })),
);
const FarmsPage = lazy(() =>
  import("./pages/FarmsPage.jsx").then((m) => ({ default: m.FarmsPage })),
);
const CropsPage = lazy(() =>
  import("./pages/CropsPage.jsx").then((m) => ({ default: m.CropsPage })),
);
const DiagnosePage = lazy(() =>
  import("./pages/DiagnosePage.jsx").then((m) => ({ default: m.DiagnosePage })),
);
const HistoryPage = lazy(() =>
  import("./pages/HistoryPage.jsx").then((m) => ({ default: m.HistoryPage })),
);
const IotDashboardPage = lazy(() =>
  import("./pages/IotDashboardPage.jsx").then((m) => ({ default: m.IotDashboardPage })),
);
const AlertsPage = lazy(() =>
  import("./pages/AlertsPage.jsx").then((m) => ({ default: m.AlertsPage })),
);
const ProfilePage = lazy(() =>
  import("./pages/ProfilePage.jsx").then((m) => ({ default: m.ProfilePage })),
);

function RouteLoadingFallback() {
  return (
    <div style={{ padding: 24, color: "var(--text-secondary)", fontSize: "0.9rem" }}>
      Loading workspace view...
    </div>
  );
}

function App() {
  return (
    <BrowserRouter>
      <I18nProvider>
        <AuthProvider>
          <Suspense fallback={<RouteLoadingFallback />}>
            <Routes>
              <Route element={<PublicOnlyRoute />}>
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
              </Route>

              <Route element={<ProtectedRoute />}>
                <Route element={<AppLayout />}>
                  <Route path="/" element={<Navigate to="/dashboard" replace />} />
                  <Route path="/dashboard" element={<DashboardPage />} />
                  <Route path="/farms" element={<FarmsPage />} />
                  <Route path="/crops" element={<CropsPage />} />
                  <Route path="/diagnose" element={<DiagnosePage />} />
                  <Route path="/history" element={<HistoryPage />} />
                  <Route path="/iot" element={<IotDashboardPage />} />
                  <Route path="/alerts" element={<AlertsPage />} />
                  <Route path="/profile" element={<ProfilePage />} />
                </Route>
              </Route>

              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </Suspense>
        </AuthProvider>
      </I18nProvider>
    </BrowserRouter>
  );
}

export default App;
