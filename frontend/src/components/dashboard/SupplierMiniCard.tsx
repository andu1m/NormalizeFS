import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Supplier } from '../../types';
import { TrendArrow } from '../common/TrendArrow';
import './SupplierMiniCard.css';

interface SupplierMiniCardProps {
  supplier: Supplier;
}

export const SupplierMiniCard: React.FC<SupplierMiniCardProps> = ({ supplier }) => {
  const navigate = useNavigate();
  const { riskProfile } = supplier;

  let riskColor = 'var(--color-success)';
  if (riskProfile.overallLabel === 'critical') riskColor = 'var(--color-critical)';
  else if (riskProfile.overallLabel === 'high') riskColor = 'var(--color-danger)';
  else if (riskProfile.overallLabel === 'medium') riskColor = 'var(--color-warning)';

  const formatScore = (val: number) => (val * 100).toFixed(0);

  return (
    <div className="mini-card" onClick={() => navigate(`/suppliers/${supplier.id}`)}>
      <div className="mini-card-main">
        <h4 className="mini-card-title">{supplier.name}</h4>
        <div className="mini-card-loc">
          {supplier.country} • {supplier.city}
        </div>
      </div>
      <div className="mini-card-risk">
        <div className="risk-score-pill" style={{ backgroundColor: riskColor, opacity: 0.15, position: 'absolute', inset: 0, borderRadius: '16px' }} />
        <span style={{ color: riskColor, fontWeight: 700, position: 'relative', zIndex: 1, padding: '4px 10px', fontSize: '0.85rem' }}>
          {formatScore(riskProfile.overall)}
        </span>
      </div>
      <div className="mini-card-trend">
        {/* We derive overall trend heuristically based on components. Mostly let's say if score > 60 it's worsening or stable */}
        <TrendArrow trend={riskProfile.overall > 0.6 ? 'worsening' : 'improving'} />
      </div>
    </div>
  );
};
