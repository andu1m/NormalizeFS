import React from 'react';
import { RiskDimension } from '../../types';
import { ConfidenceBar } from '../common/ConfidenceBar';
import { TrendArrow } from '../common/TrendArrow';
import { Activity, ShieldCheck, Globe, DollarSign, Fingerprint, RefreshCcw, Sparkles } from 'lucide-react';
import { useAssistant } from '../../context/AssistantContext';
import './DimensionCard.css';

interface DimensionCardProps {
  name: string;
  dimension: RiskDimension;
  supplierName?: string;
  supplierId?: string;
}

export const DimensionCard: React.FC<DimensionCardProps> = ({
  name, dimension, supplierName, supplierId,
}) => {
  const { open } = useAssistant();

  const getIcon = () => {
    switch(name) {
      case 'Financial': return <DollarSign size={18} />;
      case 'Operational': return <RefreshCcw size={18} />;
      case 'Reputational': return <Activity size={18} />;
      case 'Compliance': return <ShieldCheck size={18} />;
      case 'Geopolitical': return <Globe size={18} />;
      case 'Cyber': return <Fingerprint size={18} />;
      default: return <Activity size={18} />;
    }
  };

  const noData = dimension.confidence === 0 && dimension.score === 0;

  let color = 'var(--color-success)';
  if (noData) color = 'var(--color-text-tertiary, #9ca3af)';
  else if (dimension.score > 0.8) color = 'var(--color-critical)';
  else if (dimension.score > 0.6) color = 'var(--color-danger)';
  else if (dimension.score > 0.4) color = 'var(--color-warning)';

  const handleAskAI = () => {
    const dimLower = name.toLowerCase();
    const scoreStr = `${(dimension.score * 100).toFixed(0)}%`;
    const confStr = `${(dimension.confidence * 100).toFixed(0)}%`;
    const factors = dimension.topFactors.length > 0
      ? dimension.topFactors.join('; ')
      : 'no specific factors identified';

    const supplier = supplierName ? ` for **${supplierName}**` : '';
    const q = `Why is the **${name}** risk score${supplier} at ${scoreStr}? ` +
      `Confidence is ${confStr} and the trend is **${dimension.trend}**. ` +
      `Key factors identified: ${factors}. ` +
      `Please explain what's driving this score and whether it needs immediate attention.`;

    open(q);
  };

  return (
    <div className="dim-card">
      <div className="dim-card-header">
        <div className="dim-card-title">
          <div className="dim-card-icon">{getIcon()}</div>
          <h3>{name}</h3>
          {noData && <span style={{ fontSize: '0.65rem', fontWeight: 600, padding: '2px 6px', borderRadius: '4px', backgroundColor: 'rgba(217, 119, 6, 0.1)', color: 'var(--color-warning)', marginLeft: '6px' }}>No Data</span>}
        </div>
        <div className="dim-card-header-right">
          <div className="dim-card-score" style={{ color }}>
            {noData ? '--' : (dimension.score * 100).toFixed(0)}
          </div>
          <button
            className="dim-card-ask-ai"
            onClick={handleAskAI}
            title={`Ask AI why ${name} risk is ${(dimension.score * 100).toFixed(0)}%`}
          >
            <Sparkles size={12} />
            Ask AI
          </button>
        </div>
      </div>
      
      <div className="dim-card-factors">
        <h4>Key Factors</h4>
        <ul>
          {dimension.topFactors.map((factor, idx) => (
            <li key={idx}>{factor}</li>
          ))}
        </ul>
      </div>

      <div className="dim-card-footer">
        <div className="dim-card-conf">
          <ConfidenceBar score={dimension.confidence} label="Confidence" />
        </div>
        <div className="dim-card-trend">
          <span className="dim-card-trend-label">Trend:</span>
          <TrendArrow trend={dimension.trend} />
        </div>
      </div>
    </div>
  );
};

