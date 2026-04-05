/**
 * AssistantPopup — floating chat bubble + expanding drawer.
 *
 * Always rendered in the Layout.  Toggled via AssistantContext.
 * Renders markdown-style content: **bold**, links, bullet lists.
 */
import React, { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles, X, Send, Trash2, Bot, User, Loader, ChevronRight } from 'lucide-react';
import { useAssistant } from '../../context/AssistantContext';
import './AssistantPopup.css';

// ─── Markdown-lite renderer ──────────────────────────────────────────────────

function renderContent(text: string, navigate: ReturnType<typeof useNavigate>): React.ReactNode {
  if (!text) return null;

  // Split on internal links [label](/path) and **bold**
  const parts: React.ReactNode[] = [];
  // Regex: match **bold** or [text](/path)
  const pattern = /\*\*(.+?)\*\*|\[([^\]]+)\]\((\/[^)]*)\)/g;
  let last = 0;
  let match: RegExpExecArray | null;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > last) {
      parts.push(text.slice(last, match.index));
    }
    if (match[1] !== undefined) {
      // **bold**
      parts.push(<strong key={match.index}>{match[1]}</strong>);
    } else {
      // [link](/path)
      const label = match[2];
      const path = match[3];
      parts.push(
        <button
          key={match.index}
          className="ap-inline-link"
          onClick={() => navigate(path)}
        >
          {label} <ChevronRight size={12} />
        </button>
      );
    }
    last = pattern.lastIndex;
  }
  if (last < text.length) parts.push(text.slice(last));

  // Now split on newlines and render bullet lists
  const lines = parts.flatMap<React.ReactNode>((p, pi) => {
    if (typeof p !== 'string') return [p];
    return p.split('\n').flatMap<React.ReactNode>((line, li) => {
      const key = `${pi}-${li}`;
      if (line.startsWith('- ') || line.startsWith('* ')) {
        return [<li key={key}>{line.slice(2)}</li>];
      }
      if (line.trim() === '') return [<br key={key} />];
      return [<span key={key}>{line}</span>, <br key={`${key}-br`} />];
    });
  });

  // Group consecutive <li> into <ul>
  const result: React.ReactNode[] = [];
  let ulBuf: React.ReactNode[] = [];
  lines.forEach((node, i) => {
    if (React.isValidElement(node) && (node as any).type === 'li') {
      ulBuf.push(node);
    } else {
      if (ulBuf.length) {
        result.push(<ul key={`ul-${i}`}>{ulBuf}</ul>);
        ulBuf = [];
      }
      result.push(node);
    }
  });
  if (ulBuf.length) result.push(<ul key="ul-end">{ulBuf}</ul>);

  return <>{result}</>;
}

// ─── Predefined questions ────────────────────────────────────────────────────

const SUGGESTED_QUESTIONS = [
  "What is our overall portfolio risk?",
  "Which suppliers are critical risk?",
  "Find me alternatives for high-risk IT suppliers",
  "Show me the latest critical signals",
];

// ─── Component ───────────────────────────────────────────────────────────────

export const AssistantPopup: React.FC = () => {
  const navigate = useNavigate();
  const { isOpen, messages, isStreaming, open, close, sendMessage, clearHistory } = useAssistant();
  const [input, setInput] = React.useState('');
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isStreaming]);

  const handleSend = () => {
    const text = input.trim();
    if (!text || isStreaming) return;
    setInput('');
    sendMessage(text);
  };

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <>
      {/* FAB — always visible when popup is closed */}
      {!isOpen && (
        <button className="ap-fab" onClick={() => open()} aria-label="Open AI Assistant">
          <Sparkles size={22} />
        </button>
      )}

      {/* Popup drawer */}
      <div className={`ap-drawer ${isOpen ? 'ap-drawer--open' : ''}`}>
        {/* Header */}
        <div className="ap-header">
          <div className="ap-header-left">
            <div className="ap-avatar">
              <Bot size={18} />
            </div>
            <div>
              <div className="ap-title">Due Diligence AI</div>
              <div className="ap-subtitle">Powered by your live pipeline</div>
            </div>
          </div>
          <div className="ap-header-actions">
            <button className="ap-icon-btn" onClick={clearHistory} title="Clear conversation">
              <Trash2 size={16} />
            </button>
            <button className="ap-icon-btn" onClick={close} title="Close">
              <X size={18} />
            </button>
          </div>
        </div>

        {/* Messages */}
        <div className="ap-messages">
          {messages.map(msg => (
            <div key={msg.id} className={`ap-msg ap-msg--${msg.role}`}>
              <div className="ap-msg-avatar">
                {msg.role === 'assistant' ? <Bot size={14} /> : <User size={14} />}
              </div>
              <div className="ap-msg-body">
                {/* Thinking steps */}
                {msg.thinkingSteps && msg.thinkingSteps.length > 0 && (
                  <div className="ap-thinking">
                    {msg.thinkingSteps.map((step, i) => (
                      <div key={i} className="ap-thinking-step">
                        <Loader size={11} className="ap-thinking-spinner" />
                        {step}
                      </div>
                    ))}
                  </div>
                )}
                {/* Message content */}
                <div className={`ap-bubble ${msg.isStreaming ? 'ap-bubble--streaming' : ''}`}>
                  {renderContent(msg.content, navigate)}
                  {msg.isStreaming && !msg.content && (
                    <span className="ap-cursor-blink">▋</span>
                  )}
                </div>
              </div>
            </div>
          ))}
          <div ref={bottomRef} />
        </div>

        {/* Suggestions (shown only when 1 message = welcome) */}
        {messages.length === 1 && (
          <div className="ap-suggestions">
            {SUGGESTED_QUESTIONS.map((q, i) => (
              <button key={i} className="ap-chip" onClick={() => sendMessage(q)}>
                {q}
              </button>
            ))}
          </div>
        )}

        {/* Input */}
        <div className="ap-input-area">
          <textarea
            className="ap-input"
            placeholder="Ask anything about your suppliers…"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKey}
            disabled={isStreaming}
            rows={1}
          />
          <button
            className="ap-send-btn"
            onClick={handleSend}
            disabled={!input.trim() || isStreaming}
          >
            <Send size={18} />
          </button>
        </div>
      </div>
    </>
  );
};
