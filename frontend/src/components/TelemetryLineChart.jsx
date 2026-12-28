export function TelemetryLineChart({ series = [], title = "Sensor Trend", unit = "" }) {
  if (!series || series.length < 2) {
    return (
      <div
        style={{
          padding: "28px 16px",
          textAlign: "center",
          border: "1px dashed var(--border-color)",
          borderRadius: "var(--radius-md)",
          color: "var(--text-secondary)",
          fontSize: "0.9rem",
        }}
      >
        At least 2 sensor readings in the selected range are needed to render the trend line.
      </div>
    );
  }

  const width = 640;
  const height = 210;
  const padX = 44;
  const padY = 22;
  const innerW = width - padX * 2;
  const innerH = height - padY * 2;

  const values = series.map((p) => p.value);
  const rawMin = Math.min(...values);
  const rawMax = Math.max(...values);
  const span = rawMax - rawMin || 1;
  const minVal = rawMin - span * 0.08;
  const maxVal = rawMax + span * 0.08;
  const totalSpan = maxVal - minVal || 1;

  const points = series.map((point, idx) => {
    const x = padX + (idx / Math.max(1, series.length - 1)) * innerW;
    const y = padY + innerH - ((point.value - minVal) / totalSpan) * innerH;
    return { ...point, x, y };
  });

  const polyline = points.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
  const firstLabel = new Date(series[0].timestamp).toLocaleString();
  const lastLabel = new Date(series[series.length - 1].timestamp).toLocaleString();

  return (
    <div>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`${title} chart`}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        {[0, 0.5, 1].map((ratio) => {
          const y = padY + innerH * ratio;
          const labelVal = (maxVal - ratio * totalSpan).toFixed(1);
          return (
            <g key={ratio}>
              <line
                x1={padX}
                y1={y}
                x2={width - padX}
                y2={y}
                stroke="#dbe4dc"
                strokeDasharray="4 4"
              />
              <text x={4} y={y + 4} fontSize="10" fill="#6f8275">
                {labelVal}
              </text>
            </g>
          );
        })}

        <polyline
          fill="none"
          stroke="#166534"
          strokeWidth="2.5"
          strokeLinejoin="round"
          strokeLinecap="round"
          points={polyline}
        />

        {points.map((pt) => (
          <circle key={pt.id} cx={pt.x} cy={pt.y} r="3.2" fill="#16a34a">
            <title>
              {pt.value} {unit} at {new Date(pt.timestamp).toLocaleString()}
            </title>
          </circle>
        ))}
      </svg>

      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          fontSize: "0.78rem",
          color: "var(--text-muted)",
          marginTop: 6,
        }}
      >
        <span>Start: {firstLabel}</span>
        <span>Latest: {lastLabel}</span>
      </div>
    </div>
  );
}
