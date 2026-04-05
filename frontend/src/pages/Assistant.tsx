/**
 * /assistant page — full-screen version of the AI assistant.
 * Shares state with the floating popup via AssistantContext.
 */
import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Send, User, Bot, Trash2, Loader, ChevronRight,
} from 'lucide-react';
import { useAssistant } from '../context/AssistantContext';
import './Assistant.css';

// ─── Example prompts ─────────────────────────────────────────────────────────

const EXAMPLE_PROMPTS = [
  { label: '📊 Portfolio health', q: 'What is our overall portfolio risk and health score?' },
  { label: '🔴 Critical risks', q: 'Which suppliers are at critical or high risk right now?' },
  { label: '🔄 Find alternatives', q: 'Find me lower-risk alternatives for our top at-risk suppliers.' },
  { label: '📰 Latest alerts', q: 'Show me the latest critical and high severity signals.' },
  { label: '💻 IT replacements', q: 'I want to replace all HP laptops — which IT/software suppliers do we have as alternatives?' },
  { label: '⚖️ Sanctions check', q: 'Which of our suppliers might have sanctions exposure?' },
];

// ─── Markdown renderer ───────────────────────────────────────────────────────

function renderMarkdown(text: string, navigate: ReturnType<typeof useNavigate>): React.ReactNode {
  const parts: React.ReactNode[] = [];
  const pattern = /\*\*(.+?)\*\*|\[([^\]]+)\]\((\/[^)]*)\)/g;
  let last = 0;
  let match: RegExpExecArray | null;
  while ((match = pattern.exec(text)) !== null) {
    if (match.index > last) parts.push(text.slice(last, match.index));
    if (match[1] !== undefined) {
      parts.push(<strong key={match.index}>{match[1]}</strong>);
    } else {
      parts.push(
        <button key={match.index} className="ai-inline-link" onClick={() => navigate(match![3])}>
          {match[2]} <ChevronRight size={12} />
        </button>
      );
    }
    last = pattern.lastIndex;
  }
  if (last < text.length) parts.push(text.slice(last));

  const lines = parts.flatMap<React.ReactNode>((p, pi) => {
    if (typeof p !== 'string') return [p];
    return p.split('\n').flatMap<React.ReactNode>((line, li) => {
      const key = `l${pi}-${li}`;
      if (line.startsWith('- ') || line.startsWith('* '))
        return [<li key={key}>{line.slice(2)}</li>];
      if (line.trim() === '') return [<br key={key} />];
      return [<span key={key}>{line}</span>, <br key={`${key}br`} />];
    });
  });

  const result: React.ReactNode[] = [];
  let ulBuf: React.ReactNode[] = [];
  lines.forEach((node, i) => {
    if (React.isValidElement(node) && (node as any).type === 'li') {
      ulBuf.push(node);
    } else {
      if (ulBuf.length) { result.push(<ul key={`ul${i}`}>{ulBuf}</ul>); ulBuf = []; }
      result.push(node);
    }
  });
  if (ulBuf.length) result.push(<ul key="ul-end">{ulBuf}</ul>);
  return <>{result}</>;
}

// ─── Page component ───────────────────────────────────────────────────────────

export const Assistant: React.FC = () => {
  const navigate = useNavigate();
  const { messages, isStreaming, sendMessage, clearHistory } = useAssistant();
  const [input, setInput] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isStreaming]);

  const handleSend = () => {
    const t = input.trim();
    if (!t || isStreaming) return;
    setInput('');
    sendMessage(t);
  };

  return (
    <div className="ai-page">
      {/* Header */}
      <div className="ai-page-header">
        <div className="ai-page-header-left">
          <div className="ai-page-avatar">
            <Bot size={22} />
          </div>
          <div>
            <h1 className="ai-page-title">Due Diligence AI</h1>
            <p className="ai-page-subtitle">
              Ask anything about your supplier network, risk profiles, or procurement decisions.
            </p>
          </div>
        </div>
        <button className="ai-clear-btn" onClick={clearHistory}>
          <Trash2 size={15} /> Clear
        </button>
      </div>

      {/* Example prompts (only on first load) */}
      {messages.length <= 1 && (
        <div className="ai-examples">
          <p className="ai-examples-label">Try asking:</p>
          <div className="ai-examples-grid">
            {EXAMPLE_PROMPTS.map((p, i) => (
              <button key={i} className="ai-example-card" onClick={() => sendMessage(p.q)}>
                <span className="ai-example-label">{p.label}</span>
                <span className="ai-example-q">{p.q}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Messages */}
      <div className="ai-messages">
        {messages.map(msg => (
          <div key={msg.id} className={`ai-msg ai-msg--${msg.role}`}>
            <div className="ai-msg-avatar">
              {msg.role === 'assistant' ? <Bot size={15} /> : <User size={15} />}
            </div>
            <div className="ai-msg-body">
              {msg.thinkingSteps && msg.thinkingSteps.length > 0 && (
                <div className="ai-thinking">
                  {msg.thinkingSteps.map((s, i) => (
                    <div key={i} className="ai-thinking-step">
                      <Loader size={11} className="ai-spin" />
                      {s}
                    </div>
                  ))}
                </div>
              )}
              <div className={`ai-bubble ${msg.isStreaming ? 'ai-bubble--streaming' : ''}`}>
                {renderMarkdown(msg.content, navigate)}
                {msg.isStreaming && !msg.content && <span className="ai-cursor">▋</span>}
              </div>
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="ai-input-area">
        <textarea
          className="ai-input"
          placeholder="Ask about a supplier, risk trend, portfolio health, alternatives…"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => {
            if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
          }}
          disabled={isStreaming}
          rows={2}
        />
        <button
          className="ai-send-btn"
          onClick={handleSend}
          disabled={!input.trim() || isStreaming}
        >
          {isStreaming ? <Loader size={20} className="ai-spin" /> : <Send size={20} />}
        </button>
      </div>
    </div>
  );
};
