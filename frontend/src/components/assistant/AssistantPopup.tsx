/**
 * AssistantPopup — floating chat bubble + expanding drawer.
 *
 * Always rendered in the Layout.  Toggled via AssistantContext.
 * Renders markdown-style content: **bold**, links, bullet lists.
 */
import React, { useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles, X, Send, Trash2, Bot, User, Loader, ChevronRight } from 'lucide-react';
import { useAssistant } from '../../context/AssistantContext';
import { ChatComponent } from './ChatComponents';
import type { ChatAction } from './ChatComponents';
import './AssistantPopup.css';

// ─── Markdown-lite renderer ──────────────────────────────────────────────────

function renderContent(text: string, navigate: ReturnType<typeof useNavigate>): React.ReactNode {
  if (!text) return null;

  const parts: React.ReactElement[] = [];
  const pattern = /\*\*(.+?)\*\*|\[([^\]]+)\]\((\/[^)]*)\)/g;
  let last = 0;
  let match: RegExpExecArray | null;
  let keyIdx = 0;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > last) {
      parts.push(<span key={`txt-${keyIdx++}`}>{text.slice(last, match.index)}</span>);
    }
    if (match[1] !== undefined) {
      parts.push(<strong key={`b-${keyIdx++}`}>{match[1]}</strong>);
    } else {
      const label = match[2];
      const path = match[3];
      parts.push(
        <button key={`lnk-${keyIdx++}`} className="ap-inline-link" onClick={() => navigate(path)}>
          {label} <ChevronRight size={12} />
        </button>
      );
    }
    last = pattern.lastIndex;
  }
  if (last < text.length) {
    parts.push(<span key={`txt-${keyIdx++}`}>{text.slice(last)}</span>);
  }

  // Expand each part's text into line-level elements
  const lines: React.ReactElement[] = [];
  parts.forEach((part, pi) => {
    const str = typeof (part.props as any).children === 'string' ? (part.props as any).children as string : null;
    if (!str || part.type !== 'span') {
      lines.push(part);
      return;
    }
    str.split('\n').forEach((line: string, li: number) => {
      const key = `${pi}-${li}`;
      if (line.startsWith('- ') || line.startsWith('* ')) {
        lines.push(<li key={key}>{line.slice(2)}</li>);
      } else if (line.trim() === '') {
        lines.push(<br key={key} />);
      } else {
        lines.push(<span key={key}>{line}</span>);
        lines.push(<br key={`${key}-br`} />);
      }
    });
  });

  // Group consecutive <li> into <ul>
  const result: React.ReactElement[] = [];
  let ulBuf: React.ReactElement[] = [];
  lines.forEach((node, i) => {
    if (node.type === 'li') {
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

  const handleAction = useCallback((action: ChatAction) => {
    if (action.type === 'send') sendMessage(action.text);
    else if (action.type === 'navigate') navigate(action.path);
  }, [sendMessage, navigate]);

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
                {/* Rich components */}
                {msg.components && msg.components.length > 0 && msg.components.map((c, ci) => (
                  <ChatComponent key={ci} kind={c.kind} payload={c.payload} onAction={handleAction} />
                ))}
                {/* Message text bubble */}
                {msg.content && (
                  <div className={`ap-bubble ${msg.isStreaming ? 'ap-bubble--streaming' : ''}`}>
                    {renderContent(msg.content, navigate)}
                    {msg.isStreaming && !msg.content && (
                      <span className="ap-cursor-blink">▋</span>
                    )}
                  </div>
                )}
                {/* Streaming cursor when no content yet */}
                {msg.isStreaming && !msg.content && !msg.components?.length && (
                  <div className="ap-bubble ap-bubble--streaming">
                    <span className="ap-cursor-blink">▋</span>
                  </div>
                )}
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
