import { Sprout } from "lucide-react";
import { EmptyState } from "../components/EmptyState.jsx";

export function CropsPage() {
  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Crops & Cultivation Cycles</h1>
          <p className="page-subtitle">Monitor active plantings, varieties, and harvests.</p>
        </div>
      </div>

      <EmptyState
        icon={<Sprout size={36} color="var(--brand-primary)" />}
        title="Crop Management Ready for Phase 1.11 Integration"
        description="This foundation route will connect to /api/v1/crops and /api/v1/crops/varieties in Phase 1.11."
      />
    </div>
  );
}
