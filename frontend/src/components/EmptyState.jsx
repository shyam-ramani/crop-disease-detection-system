export function EmptyState({ icon, title, description, action = null }) {
  return (
    <div className="card empty-state">
      {icon ? <div aria-hidden="true">{icon}</div> : null}
      <h3>{title}</h3>
      <p>{description}</p>
      {action ? <div style={{ marginTop: 14 }}>{action}</div> : null}
    </div>
  );
}
