import { useEffect, useState } from "react";
import {
  Activity,
  Bell,
  Camera,
  Cpu,
  History,
  LayoutDashboard,
  Leaf,
  LogOut,
  MapPin,
  Menu,
  Sprout,
  User,
  WifiOff,
  X,
} from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { StatusBadge } from "../components/StatusBadge.jsx";
import { useAuth } from "../context/auth-context.js";
import { useI18n } from "../context/i18n-context.js";
import { SUPPORTED_LANGUAGES } from "../i18n/translations.js";
import { authService } from "../services/auth.service.js";

const NAV_ITEMS = [
  { to: "/dashboard", labelKey: "nav.dashboard", icon: LayoutDashboard },
  { to: "/farms", labelKey: "nav.farms", icon: MapPin },
  { to: "/crops", labelKey: "nav.crops", icon: Sprout },
  { to: "/diagnose", labelKey: "nav.diagnose", icon: Camera },
  { to: "/history", labelKey: "nav.history", icon: History },
  { to: "/iot", labelKey: "nav.iot", icon: Cpu },
  { to: "/alerts", labelKey: "nav.alerts", icon: Bell },
  { to: "/profile", labelKey: "nav.profile", icon: User },
];

export function AppLayout() {
  const { user, logout } = useAuth();
  const { language, setLanguage, t } = useI18n();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [apiStatus, setApiStatus] = useState("checking");
  const [lastSyncTime, setLastSyncTime] = useState("");
  const [isBrowserOnline, setIsBrowserOnline] = useState(() =>
    typeof navigator !== "undefined" ? navigator.onLine : true,
  );

  useEffect(() => {
    let active = true;
    authService
      .getHealth()
      .then(() => {
        if (active) {
          setApiStatus("online");
          setLastSyncTime(new Date().toLocaleTimeString());
        }
      })
      .catch(() => {
        if (active) {
          setApiStatus("offline");
        }
      });

    const handleOnline = () => setIsBrowserOnline(true);
    const handleOffline = () => setIsBrowserOnline(false);
    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);

    return () => {
      active = false;
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, []);

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  const displayName = user?.profile?.fullName || user?.email || "Farmer";
  const effectiveOnline = isBrowserOnline && apiStatus !== "offline";

  return (
    <div className="app-shell">
      <aside className="app-sidebar">
        <div className="brand-header">
          <div className="brand-icon">
            <Leaf size={20} />
          </div>
          <div>
            <div className="brand-title">Smart Crop Health</div>
            <div className="brand-subtitle">Farmer Workspace</div>
          </div>
        </div>

        <nav className={`sidebar-nav ${menuOpen ? "open" : ""}`} aria-label="Main navigation">
          {NAV_ITEMS.map(({ to, labelKey, icon: IconComponent }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
              onClick={() => setMenuOpen(false)}
            >
              <IconComponent size={18} />
              <span>{t(labelKey)}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div>Role: {user?.role || "FARMER"}</div>
          <label style={{ display: "block", marginTop: 6 }}>
            <span style={{ display: "block", marginBottom: 4 }}>Language</span>
            <select
              aria-label="Select display language"
              className="form-control"
              style={{ padding: "4px 8px", fontSize: "0.8rem" }}
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
            >
              {SUPPORTED_LANGUAGES.map((opt) => (
                <option key={opt.code} value={opt.code}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>
        </div>
      </aside>

      <div className="app-main">
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="btn btn-secondary mobile-menu-btn"
              onClick={() => setMenuOpen((prev) => !prev)}
              aria-label="Toggle navigation menu"
            >
              {menuOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
            <StatusBadge
              variant={
                !effectiveOnline
                  ? "danger"
                  : apiStatus === "online"
                    ? "success"
                    : "neutral"
              }
            >
              {!effectiveOnline ? <WifiOff size={13} /> : <Activity size={13} />}
              <span>
                {!effectiveOnline
                  ? t("status.offline")
                  : apiStatus === "online"
                    ? t("status.online")
                    : t("status.checking")}
              </span>
            </StatusBadge>
            {lastSyncTime ? (
              <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                Sync: {lastSyncTime}
              </span>
            ) : null}
          </div>

          <div className="topbar-right">
            <span style={{ fontSize: "0.9rem", fontWeight: 600 }}>{displayName}</span>
            <button type="button" className="btn btn-secondary" onClick={handleLogout}>
              <LogOut size={16} />
              <span>{t("actions.logout")}</span>
            </button>
          </div>
        </header>

        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
