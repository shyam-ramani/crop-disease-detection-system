import { History } from "lucide-react";
import { EmptyState } from "../components/EmptyState.jsx";

export function HistoryPage() {
  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Prediction History</h1>
          <p className="page-subtitle">Inspect past disease diagnoses and recommendations.</p>
        </div>
      </div>

      <EmptyState
        icon={<History size={36} color="var(--brand-primary)" />}
        title="Prediction History Ready for Phase 1.11 Integration"
        description="This foundation route will connect to GET /api/v1/predictions and /summary in Phase 1.11."
      />
    </div>
  );
}
