import { Link } from "react-router-dom";

export function NotFoundPage() {
  return (
    <div className="auth-page">
      <div className="card empty-state" style={{ maxWidth: 420 }}>
        <h1 style={{ marginTop: 0 }}>404 — Page Not Found</h1>
        <p>The page you requested does not exist.</p>
        <Link to="/dashboard" className="btn btn-primary" style={{ marginTop: 10 }}>
          Go to Dashboard
        </Link>
      </div>
    </div>
  );
}
