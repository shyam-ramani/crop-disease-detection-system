import { Camera, History, MapPin, Sprout } from "lucide-react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/auth-context.js";

const QUICK_LINKS = [
  {
    to: "/farms",
    title: "Manage Farms",
    description: "Register farm plots, soil types, and irrigation setups.",
    icon: MapPin,
  },
  {
    to: "/crops",
    title: "Cultivation Cycles",
    description: "Track active crop varieties, planting dates, and harvests.",
    icon: Sprout,
  },
  {
    to: "/diagnose",
    title: "Diagnose Leaf Image",
    description: "Upload crop photos to run AI disease detection.",
    icon: Camera,
  },
  {
    to: "/history",
    title: "Prediction History",
    description: "Review past diagnoses and agricultural recommendations.",
    icon: History,
  },
];

export function DashboardPage() {
  const { user } = useAuth();
  const displayName = user?.profile?.fullName || user?.email || "Farmer";

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Welcome, {displayName}</h1>
          <p className="page-subtitle">
            Frontend foundation workspace connected to Smart Crop Health API.
          </p>
        </div>
        <Link to="/diagnose" className="btn btn-primary">
          <Camera size={16} />
          <span>New Leaf Diagnosis</span>
        </Link>
      </div>

      <div className="grid-cards">
        {QUICK_LINKS.map(({ to, title, description, icon: IconComponent }) => (
          <Link key={to} to={to} className="card" style={{ color: "inherit", textDecoration: "none" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
              <IconComponent size={20} color="var(--brand-primary)" />
              <h2 style={{ margin: 0, fontSize: "1.05rem" }}>{title}</h2>
            </div>
            <p style={{ margin: 0, fontSize: "0.9rem", color: "var(--text-secondary)" }}>
              {description}
            </p>
          </Link>
        ))}
      </div>
    </div>
  );
}
