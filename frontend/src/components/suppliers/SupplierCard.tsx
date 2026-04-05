import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Check, Scale } from 'lucide-react';
import { Supplier } from '../../types';
import { Badge } from '../common/Badge';
import { ConfidenceBar } from '../common/ConfidenceBar';
import { TrendArrow } from '../common/TrendArrow';
import '../compare/compare.css';
import './SupplierCard.css';

interface SupplierCardProps {
  supplier: Supplier;
  selectable?: boolean;
  selected?: boolean;
  onToggleSelect?: (id: string) => void;
}

export const SupplierCard: React.FC<SupplierCardProps> = ({ supplier, selectable, selected, onToggleSelect }) => {
  const navigate = useNavigate();
  const { riskProfile } = supplier;

  let riskColor = 'var(--color-success)';
  if (riskProfile.overallLabel === 'critical') riskColor = 'var(--color-critical)';
  else if (riskProfile.overallLabel === 'high') riskColor = 'var(--color-danger)';
  else if (riskProfile.overallLabel === 'medium') riskColor = 'var(--color-warning)';

  const dimensions = [
    { label: 'FIN', data: riskProfile.financial },
    { label: 'OPS', data: riskProfile.operational },
    { label: 'REP', data: riskProfile.reputational },
    { label: 'CMP', data: riskProfile.compliance },
    { label: 'GEO', data: riskProfile.geopolitical },
    { label: 'CYB', data: riskProfile.cyber }
  ];

  return (
    <div className="supplier-card" onClick={() => navigate(`/suppliers/${supplier.id}`)}>

      <div className="sc-header">
        <div className="sc-titles">
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <h3 className="sc-name">{supplier.name}</h3>
            {supplier.id.startsWith('watched-') && (
              <span style={{ fontSize: '0.7rem', fontWeight: 600, padding: '2px 7px', borderRadius: '99px', backgroundColor: 'rgba(99,102,241,0.12)', color: 'var(--color-primary, #6366f1)', whiteSpace: 'nowrap' }}>Watched</span>
            )}
          </div>
          <span className="sc-parent">Parent: {supplier.parentName}</span>
          {supplier.category && <span className="sc-category" style={{ fontSize: '0.75rem', color: 'var(--color-text-tertiary)', marginTop: '4px', display: 'block' }}>Category: {supplier.category}</span>}
        </div>
        <div className="sc-location">
          <span className="sc-country-code">{supplier.country}</span>
          <span className="sc-city">{supplier.city}</span>
        </div>
      </div>

      <div className="sc-risk-overview">
        <div className="sc-risk-main">
          <span className="sc-risk-label">Overall Risk</span>
          <div className="sc-risk-score" style={{ backgroundColor: riskColor, opacity: 0.15 }} />
          <span className="sc-risk-value" style={{ color: riskColor }}>{(riskProfile.overall * 100).toFixed(0)}</span>
          <TrendArrow trend={riskProfile.overall > 0.6 ? 'worsening' : 'stable'} />
        </div>
        <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
          <Badge label={riskProfile.overallLabel} variant={riskProfile.overallLabel === 'critical' ? 'critical' : riskProfile.overallLabel === 'high' ? 'danger' : riskProfile.overallLabel === 'medium' ? 'warning' : 'success'} />
          {riskProfile.dataQuality === 'insufficient' && <Badge label="No Data" variant="insufficient" />}
        </div>
      </div>

      <div className="sc-dimensions">
        {dimensions.map(dim => {
          let c = 'var(--color-success)';
          if (dim.data.score > 0.8) c = 'var(--color-critical)';
          else if (dim.data.score > 0.6) c = 'var(--color-danger)';
          else if (dim.data.score > 0.4) c = 'var(--color-warning)';
          
          return (
            <div key={dim.label} className="sc-dim-col" title={`${dim.label}: ${Math.round(dim.data.score * 100)}%`}>
              <div className="sc-dim-bar-bg">
                <div className="sc-dim-bar-fill" style={{ height: `${dim.data.score * 100}%`, backgroundColor: c }} />
              </div>
              <span className="sc-dim-label">{dim.label}</span>
            </div>
          );
        })}
      </div>

      <div className="sc-footer">
        <ConfidenceBar score={riskProfile.overallConfidence} label="Data Confidence" dataQuality={riskProfile.dataQuality} />
      </div>

      {selectable && (
        <div style={{ display: 'flex', justifyContent: 'center' }}>
          <button
            className={`sc-compare-btn ${selected ? 'sc-compare-btn--active' : ''}`}
            onClick={e => { e.stopPropagation(); onToggleSelect?.(supplier.id); }}
          >
            <Check size={13} style={{ opacity: selected ? 1 : 0, position: 'absolute', left: '10px' }} />
            <Scale size={13} />
            {selected ? 'In comparison' : 'Compare'}
          </button>
        </div>
      )}
    </div>
  );
};
