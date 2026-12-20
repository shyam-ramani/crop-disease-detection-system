import { MapPin } from "lucide-react";
import { EmptyState } from "../components/EmptyState.jsx";

export function FarmsPage() {
  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Farms</h1>
          <p className="page-subtitle">Create and manage your agricultural plots.</p>
        </div>
      </div>

      <EmptyState
        icon={<MapPin size={36} color="var(--brand-primary)" />}
        title="Farm Management Ready for Phase 1.11 Integration"
        description="This foundation route will connect to GET/POST/PATCH/DELETE /api/v1/farms in Phase 1.11."
      />
    </div>
  );
}
