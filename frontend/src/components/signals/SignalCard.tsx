import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Signal, Supplier } from '../../types';
import { Badge } from '../common/Badge';
import { ConfidenceBar } from '../common/ConfidenceBar';
import { getSupplierById } from '../../data/suppliers';
import { Globe, FileText, Rss, MessageCircle, AlertCircle, ShieldCheck, ShieldAlert } from 'lucide-react';
import './SignalCard.css';

interface SignalCardProps {
  signal: Signal;
}

export const SignalCard: React.FC<SignalCardProps> = ({ signal }) => {
  const navigate = useNavigate();
  const supplier: Supplier | undefined = getSupplierById(signal.supplierId);

  const getSourceIcon = (type: string) => {
    switch(type) {
      case 'official_filing': return <FileText size={16} />;
      case 'news_wire': return <Globe size={16} />;
      case 'blog': return <Rss size={16} />;
      case 'social_media': return <MessageCircle size={16} />;
      default: return <AlertCircle size={16} />;
    }
  };

  return (
    <div className="sig-card">
      <div className="sig-header">
        <div className="sig-supplier" onClick={() => navigate(`/suppliers/${signal.supplierId}`)}>
          {supplier ? supplier.name : 'Unknown Supplier'}
        </div>
        <div className="sig-date">{new Date(signal.date).toLocaleDateString()}</div>
      </div>

      <h3 className="sig-title">{signal.title}</h3>
      <p className="sig-summary">{signal.summary}</p>

      <div className="sig-meta-row">
        <div className="sig-source">
          {getSourceIcon(signal.sourceType)}
          <span>{signal.source}</span>
          {/* Source credibility indicator mockup */}
          {['official_filing', 'news_wire'].includes(signal.sourceType) 
            ? <span title="Verified Source" style={{ marginLeft: 4, display: 'flex' }}><ShieldCheck size={14} color="var(--color-success)" /></span>
            : <span title="Unverified Source" style={{ marginLeft: 4, display: 'flex' }}><ShieldAlert size={14} color="var(--color-warning)" /></span>
          }
        </div>
        
        <div className="sig-badges">
          <Badge label={signal.category} variant="primary" />
          <Badge label={signal.severity} variant={signal.severity === 'critical' ? 'critical' : signal.severity === 'high' ? 'danger' : signal.severity === 'medium' ? 'warning' : 'success'} />
        </div>
      </div>

      <details className="sig-why">
        <summary>Why it matters</summary>
        <div className="sig-why-content">
          {signal.whyItMatters}
          <div className="sig-relevance-bar">
            <ConfidenceBar score={signal.relevanceScore} label="Signal Relevance" />
          </div>
        </div>
      </details>
    </div>
  );
};
