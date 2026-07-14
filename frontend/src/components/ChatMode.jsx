import { useState, useRef, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { sendChatMessage, clearChat } from '../store/crmSlice';

const SUGGESTIONS = [
  'Search for Dr. Sarah Chen',
  'Log an in-person visit with Dr. James Rodriguez about CardioMax clinical data',
  'Show interaction history for Dr. Emily Watson',
  'Schedule a follow-up with Dr. Michael Park next week',
  'Suggest next best action for HCP ID 1',
];

export default function ChatMode() {
  const dispatch = useDispatch();
  const { chatMessages, lastToolCalls, repName } = useSelector((s) => s.crm);
  const chatSessionId = useSelector((s) => s.crm.chatSessionId);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatMessages]);

  const handleSend = async (text) => {
    const message = text || input;
    if (!message.trim() || sending) return;
    setSending(true);
    setInput('');
    await dispatch(
      sendChatMessage({ message, sessionId: chatSessionId, repName })
    );
    setSending(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="chat-container">
      {chatMessages.length === 0 && (
        <div className="chat-suggestions">
          {SUGGESTIONS.map((s) => (
            <button key={s} onClick={() => handleSend(s)}>
              {s}
            </button>
          ))}
        </div>
      )}

      <div className="chat-messages">
        {chatMessages.length === 0 && (
          <div className="empty-state">
            <p>Chat with the AI agent to log interactions naturally.</p>
            <p style={{ marginTop: '0.5rem', fontSize: '0.8125rem' }}>
              Try: &quot;I just met Dr. Chen and discussed our new oncology drug&quot;
            </p>
          </div>
        )}
        {chatMessages.map((msg, i) => (
          <div key={i} className={`chat-message ${msg.role}`}>
            {msg.content}
          </div>
        ))}
        {lastToolCalls.length > 0 && (
          <div className="tool-calls">
            {lastToolCalls.map((tc, i) => (
              <span
                key={i}
                className={`tool-badge ${tc.success ? 'success' : 'fail'}`}
              >
                {tc.tool}: {tc.success ? 'OK' : 'Failed'}
              </span>
            ))}
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="chat-input-area">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Describe your HCP interaction..."
          disabled={sending}
        />
        <button
          className="btn btn-primary"
          onClick={() => handleSend()}
          disabled={sending || !input.trim()}
        >
          {sending ? '...' : 'Send'}
        </button>
        {chatMessages.length > 0 && (
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => dispatch(clearChat())}
          >
            Clear
          </button>
        )}
      </div>
    </div>
  );
}
