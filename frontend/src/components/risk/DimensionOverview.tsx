import React from 'react';
import { Supplier } from '../../types';
import './DimensionOverview.css';

interface DimensionOverviewProps {
  dimension: string;
  suppliers: Supplier[];
  isSelected: boolean;
  onClick: () => void;
}

export const DimensionOverview: React.FC<DimensionOverviewProps> = ({ dimension, suppliers, isSelected, onClick }) => {
  const getDimValue = (sup: Supplier) => {
    switch(dimension) {
      case 'Financial': return sup.riskProfile.financial.score;
      case 'Operational': return sup.riskProfile.operational.score;
      case 'Reputational': return sup.riskProfile.reputational.score;
      case 'Compliance': return sup.riskProfile.compliance.score;
      case 'Geopolitical': return sup.riskProfile.geopolitical.score;
      case 'Cyber': return sup.riskProfile.cyber.score;
      default: return 0;
    }
  };

  const scores = suppliers.map(s => ({ sup: s, val: getDimValue(s) }));
  scores.sort((a, b) => b.val - a.val);

  const avg = scores.reduce((acc, curr) => acc + curr.val, 0) / scores.length;
  const worst = scores[0];
  const highRiskCount = scores.filter(s => s.val > 0.6).length;

  let color = 'var(--color-success)';
  if (avg > 0.8) color = 'var(--color-critical)';
  else if (avg > 0.6) color = 'var(--color-danger)';
  else if (avg > 0.4) color = 'var(--color-warning)';

  return (
    <div className={`do-card ${isSelected ? 'selected' : ''}`} onClick={onClick}>
      <div className="do-header">
        <h4 className="do-title">{dimension}</h4>
        <div className="do-avg" style={{ color }}>{Math.round(avg * 100)} avg</div>
      </div>
      
      <div className="do-stats">
        <div className="do-stat-row">
          <span className="do-label">High Risk:</span>
          <span className="do-val">{highRiskCount} suppliers</span>
        </div>
        <div className="do-stat-row">
          <span className="do-label">Worst:</span>
          <span className="do-val do-worst" title={worst.sup.name}>{worst.sup.name} ({Math.round(worst.val * 100)})</span>
        </div>
      </div>
    </div>
  );
};
