import { useState, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  submitInteraction,
  clearSubmitSuccess,
  fetchInteractions,
} from '../store/crmSlice';

const INTERACTION_TYPES = [
  { value: 'in_person', label: 'In Person' },
  { value: 'virtual', label: 'Virtual' },
  { value: 'phone', label: 'Phone' },
  { value: 'email', label: 'Email' },
  { value: 'conference', label: 'Conference' },
];

const OUTCOMES = [
  { value: 'positive', label: 'Positive' },
  { value: 'neutral', label: 'Neutral' },
  { value: 'negative', label: 'Negative' },
  { value: 'follow_up_required', label: 'Follow-up Required' },
];

export default function FormMode() {
  const dispatch = useDispatch();
  const { hcps, submitSuccess, loading } = useSelector((s) => s.crm);
  const repName = useSelector((s) => s.crm.repName);

  const [form, setForm] = useState({
    hcp_id: '',
    interaction_type: 'in_person',
    interaction_date: new Date().toISOString().slice(0, 16),
    duration_minutes: '',
    products_discussed: '',
    topics: '',
    notes: '',
    outcome: 'neutral',
  });

  useEffect(() => {
    if (submitSuccess) {
      const timer = setTimeout(() => dispatch(clearSubmitSuccess()), 4000);
      setForm((f) => ({
        ...f,
        duration_minutes: '',
        products_discussed: '',
        topics: '',
        notes: '',
      }));
      dispatch(fetchInteractions());
      return () => clearTimeout(timer);
    }
  }, [submitSuccess, dispatch]);

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    dispatch(
      submitInteraction({
        ...form,
        hcp_id: Number(form.hcp_id),
        rep_name: repName,
        duration_minutes: form.duration_minutes
          ? Number(form.duration_minutes)
          : null,
        interaction_date: new Date(form.interaction_date).toISOString(),
      })
    );
  };

  return (
    <form onSubmit={handleSubmit}>
      {submitSuccess && (
        <div className="success-banner">
          Interaction logged successfully! AI summary and entities extracted.
        </div>
      )}

      <div className="form-grid">
        <div className="form-group">
          <label htmlFor="hcp_id">Healthcare Professional *</label>
          <select
            id="hcp_id"
            name="hcp_id"
            value={form.hcp_id}
            onChange={handleChange}
            required
          >
            <option value="">Select HCP...</option>
            {hcps.map((h) => (
              <option key={h.id} value={h.id}>
                {h.name} — {h.specialty}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="interaction_type">Interaction Type *</label>
          <select
            id="interaction_type"
            name="interaction_type"
            value={form.interaction_type}
            onChange={handleChange}
          >
            {INTERACTION_TYPES.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="interaction_date">Date & Time *</label>
          <input
            type="datetime-local"
            id="interaction_date"
            name="interaction_date"
            value={form.interaction_date}
            onChange={handleChange}
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="duration_minutes">Duration (minutes)</label>
          <input
            type="number"
            id="duration_minutes"
            name="duration_minutes"
            value={form.duration_minutes}
            onChange={handleChange}
            min="1"
            placeholder="30"
          />
        </div>

        <div className="form-group">
          <label htmlFor="products_discussed">Products Discussed</label>
          <input
            type="text"
            id="products_discussed"
            name="products_discussed"
            value={form.products_discussed}
            onChange={handleChange}
            placeholder="e.g. OncoDrug-X, CardioMax"
          />
        </div>

        <div className="form-group">
          <label htmlFor="outcome">Outcome</label>
          <select
            id="outcome"
            name="outcome"
            value={form.outcome}
            onChange={handleChange}
          >
            {OUTCOMES.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group full-width">
          <label htmlFor="topics">Topics</label>
          <input
            type="text"
            id="topics"
            name="topics"
            value={form.topics}
            onChange={handleChange}
            placeholder="e.g. Clinical trial results, dosing, side effects"
          />
        </div>

        <div className="form-group full-width">
          <label htmlFor="notes">Interaction Notes *</label>
          <textarea
            id="notes"
            name="notes"
            value={form.notes}
            onChange={handleChange}
            required
            placeholder="Describe the interaction details. The AI will summarize and extract key entities..."
          />
        </div>
      </div>

      <div style={{ marginTop: '1.5rem', display: 'flex', justifyContent: 'flex-end' }}>
        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? 'Logging...' : 'Log Interaction'}
        </button>
      </div>
    </form>
  );
}
