import { StatusBadge } from "./StatusBadge.jsx";

export function PredictionIntelligencePanel({ prediction }) {
  if (!prediction) {
    return null;
  }

  const assessment = prediction.severityAssessment || null;
  const explanation = prediction.farmerExplanation || null;
  const recommendations = Array.isArray(prediction.recommendations)
    ? prediction.recommendations
    : [];

  return (
    <div style={{ marginTop: 16 }}>
      {assessment ? (
        <div
          className="rec-item"
          style={{
            marginBottom: 14,
            borderLeft:
              assessment.status === "ASSESSED"
                ? "3px solid var(--color-primary)"
                : "3px solid #9ca3af",
          }}
        >
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: 8,
              flexWrap: "wrap",
            }}
          >
            <strong>Severity Assessment</strong>
            <StatusBadge
              variant={
                assessment.status === "NOT_APPLICABLE_HEALTHY"
                  ? "success"
                  : assessment.status === "ASSESSED"
                    ? "info"
                    : "neutral"
              }
            >
              {assessment.severity ? assessment.severity : "UNDETERMINED"}
            </StatusBadge>
          </div>
          <p style={{ margin: "6px 0 4px", fontSize: "0.9rem" }}>
            {assessment.message}
          </p>
          {assessment.confidenceNote ? (
            <small style={{ color: "var(--color-muted)" }}>
              {assessment.confidenceNote}
            </small>
          ) : null}
        </div>
      ) : null}

      {explanation ? (
        <div className="rec-item" style={{ marginBottom: 16 }}>
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: 8,
              flexWrap: "wrap",
              marginBottom: 8,
            }}
          >
            <h4 style={{ margin: 0 }}>Farmer Guidance &amp; Explanation</h4>
            <StatusBadge
              variant={
                explanation.verificationStatus === "VERIFIED"
                  ? "success"
                  : "warning"
              }
            >
              {explanation.verificationStatus === "VERIFIED"
                ? "Grounded Knowledge"
                : "Expert Verification Advised"}
            </StatusBadge>
          </div>

          <p style={{ margin: "0 0 10px", fontSize: "0.92rem" }}>
            {explanation.whatItIs}
          </p>

          {Array.isArray(explanation.visibleSymptoms) &&
          explanation.visibleSymptoms.length > 0 ? (
            <div style={{ marginBottom: 10 }}>
              <strong style={{ fontSize: "0.86rem" }}>
                Visible Symptoms to Cross-Check:
              </strong>
              <ul
                style={{
                  margin: "4px 0 0",
                  paddingLeft: 18,
                  fontSize: "0.88rem",
                }}
              >
                {explanation.visibleSymptoms.map((symptom, idx) => (
                  <li key={idx}>{symptom}</li>
                ))}
              </ul>
            </div>
          ) : null}

          {explanation.whyInspectionMatters ? (
            <p style={{ margin: "0 0 10px", fontSize: "0.88rem" }}>
              <strong>Field Inspection Note:</strong>{" "}
              {explanation.whyInspectionMatters}
            </p>
          ) : null}

          {Array.isArray(explanation.doNotDoWithoutExpert) &&
          explanation.doNotDoWithoutExpert.length > 0 ? (
            <div className="alert alert-error" style={{ marginBottom: 0 }}>
              <strong>Safety Precautions (Do Not Act Blindly):</strong>
              <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>
                {explanation.doNotDoWithoutExpert.map((warning, idx) => (
                  <li key={idx}>{warning}</li>
                ))}
              </ul>
            </div>
          ) : null}
        </div>
      ) : null}

      <h4 style={{ margin: "16px 0 10px" }}>
        Agricultural Recommendations ({recommendations.length})
      </h4>

      {recommendations.length > 0 ? (
        <div className="card-list">
          {recommendations.map((rec) => {
            const steps = Array.isArray(rec.actionSteps) ? rec.actionSteps : [];
            const precautions = Array.isArray(rec.safetyPrecautions)
              ? rec.safetyPrecautions
              : [];

            return (
              <div key={rec.id || rec.title} className="rec-item">
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 8,
                    flexWrap: "wrap",
                  }}
                >
                  <strong>{rec.title}</strong>
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                    <StatusBadge variant="info">{rec.category}</StatusBadge>
                    <StatusBadge
                      variant={rec.isVerified ? "success" : "warning"}
                    >
                      {rec.isVerified ? "Verified Source" : "Unverified"}
                    </StatusBadge>
                  </div>
                </div>

                <p style={{ margin: "6px 0 6px", fontSize: "0.9rem" }}>
                  {rec.explanation || rec.description}
                </p>

                {steps.length > 0 ? (
                  <ol
                    style={{
                      margin: "4px 0 8px",
                      paddingLeft: 18,
                      fontSize: "0.87rem",
                    }}
                  >
                    {steps.map((step, idx) => (
                      <li key={idx}>{step}</li>
                    ))}
                  </ol>
                ) : null}

                {precautions.length > 0 ? (
                  <div
                    style={{
                      fontSize: "0.83rem",
                      color: "var(--color-muted)",
                      marginBottom: 6,
                    }}
                  >
                    <strong>Precautions:</strong> {precautions.join(" ")}
                  </div>
                ) : null}

                {rec.source ? (
                  <small style={{ color: "var(--color-muted)" }}>
                    Source:{" "}
                    {rec.sourceUrl ? (
                      <a
                        href={rec.sourceUrl}
                        target="_blank"
                        rel="noreferrer"
                        style={{ color: "inherit" }}
                      >
                        {rec.source}
                      </a>
                    ) : (
                      rec.source
                    )}
                  </small>
                ) : (
                  <small style={{ color: "var(--color-muted)" }}>
                    Source: Expert verification required
                  </small>
                )}
              </div>
            );
          })}
        </div>
      ) : (
        <p className="page-subtitle" style={{ margin: 0 }}>
          No additional recommendations were attached to this prediction.
        </p>
      )}
    </div>
  );
}
