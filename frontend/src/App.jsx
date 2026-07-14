import { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { fetchHcps, fetchInteractions, setRepName } from './store/crmSlice';
import LogInteractionScreen from './components/LogInteractionScreen';
import InteractionList from './components/InteractionList';
import ToolsDemo from './components/ToolsDemo';
import './App.css';

export default function App() {
  const dispatch = useDispatch();
  const repName = useSelector((s) => s.crm.repName);

  useEffect(() => {
    dispatch(fetchHcps());
    dispatch(fetchInteractions());
  }, [dispatch]);

  return (
    <div className="app">
      <header className="app-header">
        <div>
          <h1>HCP CRM <span className="subtitle">| Log Interaction</span></h1>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <input
            type="text"
            value={repName}
            onChange={(e) => dispatch(setRepName(e.target.value))}
            placeholder="Your name"
            style={{
              padding: '0.375rem 0.75rem',
              border: '1px solid var(--gray-300)',
              borderRadius: 'var(--radius)',
              fontSize: '0.875rem',
            }}
          />
          <span className="header-badge">LangGraph + Groq</span>
        </div>
      </header>

      <main className="app-main">
        <div className="log-screen">
          <LogInteractionScreen />
          <InteractionList />
        </div>
        <ToolsDemo />
      </main>
    </div>
  );
}
