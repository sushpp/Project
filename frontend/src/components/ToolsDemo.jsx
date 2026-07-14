import { useState } from 'react';
import { api } from '../api/client';

const TOOLS = [
  {
    name: 'log_interaction',
    title: 'Log Interaction',
    description: 'Captures HCP interaction with LLM summarization and entity extraction.',
    defaultPayload: {
      hcp_id: 1,
      interaction_type: 'in_person',
      products_discussed: 'OncoDrug-X',
      topics: 'Efficacy data, patient selection',
      notes: 'Discussed Phase III trial results. Dr. Chen showed strong interest in the new indication.',
      outcome: 'positive',
      rep_name: 'Field Rep',
    },
  },
  {
    name: 'edit_interaction',
    title: 'Edit Interaction',
    description: 'Modify logged interaction data. Reprocess with LLM when notes change.',
    defaultPayload: {
      interaction_id: 1,
      notes: 'Updated notes: Dr. Chen requested additional clinical data packet.',
      reprocess_with_llm: true,
    },
  },
  {
    name: 'search_hcp',
    title: 'Search HCP',
    description: 'Find healthcare professionals by name, specialty, or territory.',
    defaultPayload: { query: 'Chen', specialty: 'Oncology' },
  },
  {
    name: 'get_interaction_history',
    title: 'Get Interaction History',
    description: 'Retrieve past interactions for an HCP to inform strategy.',
    defaultPayload: { hcp_id: 1, limit: 5 },
  },
  {
    name: 'schedule_follow_up',
    title: 'Schedule Follow-Up',
    description: 'Schedule a follow-up visit or call with an HCP.',
    defaultPayload: {
      hcp_id: 1,
      scheduled_date: new Date(Date.now() + 7 * 86400000).toISOString(),
      purpose: 'Deliver clinical data packet and discuss formulary placement',
    },
  },
  {
    name: 'suggest_next_action',
    title: 'Suggest Next Action',
    description: 'AI-powered recommendation for the next best sales action.',
    defaultPayload: { hcp_id: 1 },
  },
];

export default function ToolsDemo() {
  const [results, setResults] = useState({});
  const [loading, setLoading] = useState({});

  const runTool = async (tool) => {
    setLoading((l) => ({ ...l, [tool.name]: true }));
    try {
      const result = await api.invokeTool(tool.name, tool.defaultPayload);
      setResults((r) => ({ ...r, [tool.name]: result }));
    } catch (err) {
      setResults((r) => ({
        ...r,
        [tool.name]: { success: false, message: err.message },
      }));
    }
    setLoading((l) => ({ ...l, [tool.name]: false }));
  };

  return (
    <div className="tools-demo">
      <div className="card">
        <div className="card-header">
          <h2>LangGraph Agent Tools</h2>
          <span style={{ fontSize: '0.8125rem', color: 'var(--gray-500)' }}>
            6 sales-related tools
          </span>
        </div>
        <div className="card-body">
          <div className="tools-grid">
            {TOOLS.map((tool) => (
              <div key={tool.name} className="card tool-card">
                <h3>{tool.title}</h3>
                <p>{tool.description}</p>
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => runTool(tool)}
                  disabled={loading[tool.name]}
                >
                  {loading[tool.name] ? 'Running...' : 'Run Tool'}
                </button>
                {results[tool.name] && (
                  <div className="tool-result">
                    {JSON.stringify(results[tool.name], null, 2)}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
