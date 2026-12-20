import { User } from "lucide-react";
import { EmptyState } from "../components/EmptyState.jsx";
import { useAuth } from "../context/auth-context.js";

export function ProfilePage() {
  const { user } = useAuth();

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Farmer Profile</h1>
          <p className="page-subtitle">Signed in as {user?.email}</p>
        </div>
      </div>

      <EmptyState
        icon={<User size={36} color="var(--brand-primary)" />}
        title="Profile Editor Ready for Phase 1.11 Integration"
        description="This foundation route will connect to GET/PATCH /api/v1/users/profile and /password in Phase 1.11."
      />
    </div>
  );
}
