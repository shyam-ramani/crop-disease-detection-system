import { Camera } from "lucide-react";
import { EmptyState } from "../components/EmptyState.jsx";

export function DiagnosePage() {
  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Leaf Disease Diagnosis</h1>
          <p className="page-subtitle">Upload a crop leaf image and run AI disease analysis.</p>
        </div>
      </div>

      <EmptyState
        icon={<Camera size={36} color="var(--brand-primary)" />}
        title="Image Upload & AI Diagnosis Ready for Phase 1.11 Integration"
        description="This foundation route will connect to POST /api/v1/uploads and POST /api/v1/predictions in Phase 1.11."
      />
    </div>
  );
}
