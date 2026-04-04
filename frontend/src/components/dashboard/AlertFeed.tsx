import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Supplier, Signal } from '../../types';
import { Badge } from '../common/Badge';
import { Tooltip } from '../common/Tooltip';
import { FileText, Rss, MessageCircle, AlertCircle, Globe } from 'lucide-react';
import './AlertFeed.css';

interface AlertFeedProps {
  signals: Signal[];
  suppliers: Supplier[];
}

export const AlertFeed: React.FC<AlertFeedProps> = ({ signals, suppliers }) => {
  const navigate = useNavigate();

  const getSourceIcon = (type: string) => {
    switch(type) {
      case 'official_filing': return <FileText size={16} />;
      case 'news_wire': return <Globe size={16} />;
      case 'blog': return <Rss size={16} />;
      case 'social_media': return <MessageCircle size={16} />;
      default: return <AlertCircle size={16} />;
    }
  };

  const getSupplierName = (id: string) => {
    const s = suppliers.find(sup => sup.id === id);
    return s ? s.name : 'Unknown Supplier';
  };

  const formatDate = (dateString: string) => {
    const d = new Date(dateString);
    return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
  };

  return (
    <div className="alert-feed">
      {signals.map(signal => (
        <div key={signal.id} className="alert-feed-item">
          <div className="alert-header">
            <span 
              className="alert-supplier-link"
              onClick={() => navigate(`/suppliers/${signal.supplierId}`)}
            >
              {getSupplierName(signal.supplierId)}
            </span>
            <span className="alert-date">{formatDate(signal.date)}</span>
          </div>
          
          <h4 className="alert-title">{signal.title}</h4>
          
          <div className="alert-meta">
            <Badge label={signal.severity} variant={signal.severity === 'critical' ? 'critical' : signal.severity === 'high' ? 'danger' : 'warning'} />
            <Tooltip content={<div style={{maxWidth: 200}}>Epistemic Status: Models assessment of whether this is verified fact, stated opinion, or derived inference.</div>}>
              <Badge label={signal.epistemic} variant="neutral" />
            </Tooltip>
            <div className="alert-source">
              {getSourceIcon(signal.sourceType)}
              <span>{signal.source}</span>
            </div>
          </div>
        </div>
      ))}
      <button className="view-all-btn" onClick={() => navigate('/signals')}>
        View all signals &rarr;
      </button>
    </div>
  );
};
