import { useEffect, useState } from "react";
import {
  Activity,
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
  X,
} from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { StatusBadge } from "../components/StatusBadge.jsx";
import { useAuth } from "../context/auth-context.js";
import { authService } from "../services/auth.service.js";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/farms", label: "Farms", icon: MapPin },
  { to: "/crops", label: "Crops", icon: Sprout },
  { to: "/diagnose", label: "Diagnose Leaf", icon: Camera },
  { to: "/history", label: "Prediction History", icon: History },
  { to: "/iot", label: "IoT & Sensors", icon: Cpu },
  { to: "/profile", label: "Profile", icon: User },
];

export function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [apiStatus, setApiStatus] = useState("checking");

  useEffect(() => {
    let active = true;
    authService
      .getHealth()
      .then(() => {
        if (active) {
          setApiStatus("online");
        }
      })
      .catch(() => {
        if (active) {
          setApiStatus("offline");
        }
      });

    return () => {
      active = false;
    };
  }, []);

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  const displayName = user?.profile?.fullName || user?.email || "Farmer";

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
          {NAV_ITEMS.map(({ to, label, icon: IconComponent }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
              onClick={() => setMenuOpen(false)}
            >
              <IconComponent size={18} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div>Role: {user?.role || "FARMER"}</div>
          <div>Language: {user?.profile?.preferredLanguage || "en"}</div>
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
                apiStatus === "online"
                  ? "success"
                  : apiStatus === "offline"
                    ? "danger"
                    : "neutral"
              }
            >
              <Activity size={13} />
              <span>
                API{" "}
                {apiStatus === "online"
                  ? "Connected"
                  : apiStatus === "offline"
                    ? "Unavailable"
                    : "Checking..."}
              </span>
            </StatusBadge>
          </div>

          <div className="topbar-right">
            <span style={{ fontSize: "0.9rem", fontWeight: 600 }}>{displayName}</span>
            <button type="button" className="btn btn-secondary" onClick={handleLogout}>
              <LogOut size={16} />
              <span>Logout</span>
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
