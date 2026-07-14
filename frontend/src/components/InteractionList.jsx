import { useSelector } from 'react-redux';

const TYPE_LABELS = {
  in_person: 'In Person',
  virtual: 'Virtual',
  phone: 'Phone',
  email: 'Email',
  conference: 'Conference',
};

export default function InteractionList() {
  const interactions = useSelector((s) => s.crm.interactions);

  return (
    <div className="card">
      <div className="card-header">
        <h2>Recent Interactions</h2>
        <span style={{ fontSize: '0.8125rem', color: 'var(--gray-500)' }}>
          {interactions.length} total
        </span>
      </div>
      <div className="card-body">
        {interactions.length === 0 ? (
          <div className="empty-state">No interactions logged yet.</div>
        ) : (
          <div className="interaction-list">
            {interactions.map((item) => (
              <div key={item.id} className="interaction-item">
                <h4>{item.hcp?.name || `HCP #${item.hcp_id}`}</h4>
                <div className="meta">
                  {TYPE_LABELS[item.interaction_type] || item.interaction_type}
                  {' · '}
                  {new Date(item.interaction_date).toLocaleDateString()}
                  {item.duration_minutes && ` · ${item.duration_minutes} min`}
                </div>
                {item.summary && (
                  <p className="summary">{item.summary}</p>
                )}
                <div style={{ marginTop: '0.5rem' }}>
                  <span className={`outcome-badge ${item.outcome}`}>
                    {item.outcome?.replace('_', ' ')}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
