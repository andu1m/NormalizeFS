/**
 * AssistantContext — global state for the floating AI assistant popup.
 *
 * Provides:
 *   isOpen          — whether the popup is visible
 *   messages        — full conversation history (user + assistant)
 *   isStreaming     — true while the AI is generating a response
 *   thinkingSteps   — current tool calls being executed
 *   open(msg?)      — show the popup; if msg provided, send it immediately
 *   close()         — hide the popup
 *   sendMessage(t)  — send a user message
 *   clearHistory()  — wipe conversation
 */
import React, {
  createContext, useContext, useState, useRef, useCallback, useEffect
} from 'react';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000';
const SESSION_KEY = 'ai_assistant_session_id';

// ─── Types ───────────────────────────────────────────────────────────────────

export interface AssistantComponent {
  kind: string;
  payload: any;
}

export interface AssistantMsg {
  id: string;
  role: 'user' | 'assistant';
  content: string;         // final text (may be partial during streaming)
  isStreaming?: boolean;
  thinkingSteps?: string[];
  components?: AssistantComponent[];
}

interface AssistantContextValue {
  isOpen: boolean;
  messages: AssistantMsg[];
  isStreaming: boolean;
  open: (preloadedMessage?: string) => void;
  close: () => void;
  sendMessage: (text: string) => void;
  clearHistory: () => void;
}

// ─── Context ─────────────────────────────────────────────────────────────────

const AssistantContext = createContext<AssistantContextValue | null>(null);

export const useAssistant = (): AssistantContextValue => {
  const ctx = useContext(AssistantContext);
  if (!ctx) throw new Error('useAssistant must be used within AssistantProvider');
  return ctx;
};

// ─── Session ID ──────────────────────────────────────────────────────────────

function getSessionId(): string {
  let id = localStorage.getItem(SESSION_KEY);
  if (!id) {
    id = `sess-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
    localStorage.setItem(SESSION_KEY, id);
  }
  return id;
}

// ─── SSE reader ──────────────────────────────────────────────────────────────

async function* readSSE(
  response: Response
): AsyncGenerator<{ type: string; [k: string]: any }> {
  const reader = response.body!.getReader();
  const decoder = new TextDecoder();
  let buf = '';
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    const lines = buf.split('\n');
    buf = lines.pop() || '';
    for (const line of lines) {
      if (!line.startsWith('data: ')) continue;
      const raw = line.slice(6).trim();
      if (raw === '[DONE]') return;
      try {
        yield JSON.parse(raw);
      } catch { /* skip malformed */ }
    }
  }
}

// ─── Provider ────────────────────────────────────────────────────────────────

const WELCOME: AssistantMsg = {
  id: 'welcome',
  role: 'assistant',
  content:
    "Hello! I'm your **Due Diligence AI**. I have real-time access to your full supplier risk database.\n\n" +
    'Ask me anything — supplier risk scores, alternatives, comparisons, signals, or run an analysis on any company.',
};

export const AssistantProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const sessionId = useRef(getSessionId());
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<AssistantMsg[]>([WELCOME]);
  const [isStreaming, setIsStreaming] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const loadedHistory = useRef(false);

  // Load previous conversation from Supabase on first open
  useEffect(() => {
    if (!isOpen || loadedHistory.current) return;
    loadedHistory.current = true;
    fetch(`${API_BASE}/api/assistant/history/${sessionId.current}`)
      .then(r => r.json())
      .then(data => {
        if (data.messages && data.messages.length > 0) {
          const loaded: AssistantMsg[] = data.messages.map((m: any, i: number) => ({
            id: `hist-${i}`,
            role: m.role,
            content: m.content,
          }));
          setMessages([WELCOME, ...loaded]);
        }
      })
      .catch(() => {/* Supabase unavailable — start fresh */});
  }, [isOpen]);

  const sendMessage = useCallback(async (text: string) => {
    if (!text.trim() || isStreaming) return;

    // Append user message
    const userMsg: AssistantMsg = { id: `u-${Date.now()}`, role: 'user', content: text };
    const assistantId = `a-${Date.now() + 1}`;
    const assistantPlaceholder: AssistantMsg = {
      id: assistantId, role: 'assistant', content: '', isStreaming: true, thinkingSteps: [],
    };

    setMessages(prev => [...prev, userMsg, assistantPlaceholder]);
    setIsStreaming(true);

    // Build conversation for API (exclude welcome message, only user+assistant roles)
    const history = [...messages.filter(m => m.id !== 'welcome'), userMsg].map(m => ({
      role: m.role,
      content: m.content,
    }));

    abortRef.current = new AbortController();

    try {
      const response = await fetch(`${API_BASE}/api/assistant/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: history, session_id: sessionId.current }),
        signal: abortRef.current.signal,
      });

      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      let accumulated = '';

      for await (const event of readSSE(response)) {
        if (event.type === 'thinking') {
          setMessages(prev => prev.map(m =>
            m.id === assistantId
              ? { ...m, thinkingSteps: [...(m.thinkingSteps || []), event.message] }
              : m
          ));
        } else if (event.type === 'component') {
          setMessages(prev => prev.map(m =>
            m.id === assistantId
              ? { ...m, components: [...(m.components || []), { kind: event.kind, payload: event.payload }] }
              : m
          ));
        } else if (event.type === 'token') {
          accumulated += event.text;
          setMessages(prev => prev.map(m =>
            m.id === assistantId ? { ...m, content: accumulated } : m
          ));
        } else if (event.type === 'done') {
          setMessages(prev => prev.map(m =>
            m.id === assistantId
              ? { ...m, content: event.fullText || accumulated, isStreaming: false, thinkingSteps: [] }
              : m
          ));
        } else if (event.type === 'error') {
          setMessages(prev => prev.map(m =>
            m.id === assistantId
              ? { ...m, content: `⚠️ ${event.message}`, isStreaming: false }
              : m
          ));
        }
      }
    } catch (err: any) {
      if (err.name !== 'AbortError') {
        setMessages(prev => prev.map(m =>
          m.id === assistantId
            ? { ...m, content: '⚠️ Connection error. Please try again.', isStreaming: false }
            : m
        ));
      }
    } finally {
      setIsStreaming(false);
    }
  }, [isStreaming, messages]);

  const open = useCallback((preloadedMessage?: string) => {
    setIsOpen(true);
    if (preloadedMessage) {
      // Small delay so the popup renders before sending
      setTimeout(() => sendMessage(preloadedMessage), 150);
    }
  }, [sendMessage]);

  const close = useCallback(() => {
    abortRef.current?.abort();
    setIsOpen(false);
  }, []);

  const clearHistory = useCallback(() => {
    setMessages([WELCOME]);
    loadedHistory.current = false;
  }, []);

  return (
    <AssistantContext.Provider value={{ isOpen, messages, isStreaming, open, close, sendMessage, clearHistory }}>
      {children}
    </AssistantContext.Provider>
  );
};
