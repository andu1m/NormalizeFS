import React, { useState, useRef, useEffect } from 'react';
import { Send, Sparkles, User, ShieldAlert } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Badge } from '../components/common/Badge';
import './Assistant.css';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: React.ReactNode;
}

export const Assistant: React.FC = () => {
  const navigate = useNavigate();
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'msg-1',
      role: 'assistant',
      content: 'Hello. I am the Due Diligence AI. Ask me anything about your supplier network, geopolitical risks, or specific entity assessments.'
    }
  ]);

  const predefinedQuestions = [
    "Summarize the recent risk for Global Logistics Solutions.",
    "Which suppliers are exposed to cyber risks?",
    "Tell me about the sanctions evasion allegations.",
    "What is our overall portfolio health?"
  ];

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  const handleSend = (text: string) => {
    if (!text.trim()) return;

    const userMessage: Message = { id: Date.now().toString(), role: 'user', content: text };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsTyping(true);

    // Mock AI response logic
    setTimeout(() => {
      setIsTyping(false);
      let reply: React.ReactNode = "I'm a demonstration assistant. In the full version, I would query OpenRouter to process this.";

      if (text.includes("Global Logistics Solutions")) {
        reply = (
          <div>
            <p><strong>Global Logistics Solutions Inc.</strong> (US) is currently categorized as <Badge label="high" variant="danger" /> risk.</p>
            <p>There was an abrupt departure of their CFO which led to their financial risk score spiking to 90%. I recommend reviewing their <strong style={{cursor: 'pointer', color: 'var(--color-primary)'}} onClick={() => navigate('/suppliers/sup-2')}>Detailed Report</strong>.</p>
          </div>
        );
      } else if (text.includes("cyber risks")) {
        reply = (
          <div>
            <p>There is currently 1 critical cyber risk event:</p>
            <div style={{ backgroundColor: 'var(--color-bg)', padding: '12px', borderRadius: '8px', borderLeft: '3px solid var(--color-critical)', marginTop: '8px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <strong style={{cursor: 'pointer', color: 'var(--color-primary)'}} onClick={() => navigate('/suppliers/sup-4')}>Carpathian Transport Network SRL</strong>
                <Badge label="critical" variant="critical" />
              </div>
              <p style={{ margin: '8px 0 0 0', fontSize: '0.9rem' }}>A major ransomware group claims to have breached their IT infrastructure.</p>
            </div>
          </div>
        );
      } else if (text.includes("sanctions evasion")) {
        reply = (
          <div>
            <p>Investigative journalists allege that <strong style={{cursor: 'pointer', color: 'var(--color-primary)'}} onClick={() => navigate('/suppliers/sup-6')}>Trans-Pacific Textiles Inc.</strong> is using shell entities to bypass international trade embargoes.</p>
            <p>Severity: <Badge label="high" variant="danger" /> | Category: Compliance</p>
          </div>
        );
      }

      setMessages(prev => [...prev, { id: (Date.now() + 1).toString(), role: 'assistant', content: reply }]);
    }, 1000);
  };

  return (
    <div className="assistant-container">
      <div className="chat-window">
        <div className="chat-history">
          {messages.map(msg => (
            <div key={msg.id} className={`chat-message ${msg.role}`}>
              <div className="chat-avatar">
                {msg.role === 'assistant' ? <Sparkles size={16} /> : <User size={16} />}
              </div>
              <div className="chat-bubble">
                {msg.content}
              </div>
            </div>
          ))}
          {isTyping && (
            <div className="chat-message assistant">
              <div className="chat-avatar"><Sparkles size={16} /></div>
              <div className="chat-bubble typing-indicator">
                <span>.</span><span>.</span><span>.</span>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <div className="chat-input-area">
          <div className="chat-suggestions">
            {predefinedQuestions.map((q, idx) => (
              <button key={idx} className="suggestion-chip" onClick={() => handleSend(q)}>
                {q}
              </button>
            ))}
          </div>
          
          <div className="chat-input-wrapper">
            <input 
              type="text" 
              className="chat-input"
              placeholder="Ask about a supplier, risk trend, or event..."
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleSend(input)}
            />
            <button className="chat-send-btn" onClick={() => handleSend(input)} disabled={!input.trim()}>
              <Send size={20} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
