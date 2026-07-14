import { useDispatch, useSelector } from 'react-redux';
import { setMode } from '../store/crmSlice';
import FormMode from './FormMode';
import ChatMode from './ChatMode';

export default function LogInteractionScreen() {
  const dispatch = useDispatch();
  const mode = useSelector((s) => s.crm.mode);

  return (
    <div className="card">
      <div className="card-header">
        <h2>Log Interaction</h2>
        <div className="mode-toggle">
          <button
            className={mode === 'form' ? 'active' : ''}
            onClick={() => dispatch(setMode('form'))}
          >
            Structured Form
          </button>
          <button
            className={mode === 'chat' ? 'active' : ''}
            onClick={() => dispatch(setMode('chat'))}
          >
            AI Chat
          </button>
        </div>
      </div>
      <div className="card-body">
        {mode === 'form' ? <FormMode /> : <ChatMode />}
      </div>
    </div>
  );
}
