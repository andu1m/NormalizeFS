import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Supplier } from '../../types';
import './RiskHeatmap.css';

interface RiskHeatmapProps {
  suppliers: Supplier[];
  selectedDimension: string | null;
}

export const RiskHeatmap: React.FC<RiskHeatmapProps> = ({ suppliers, selectedDimension }) => {
  const navigate = useNavigate();
  const dimensions = ['Financial', 'Operational', 'Reputational', 'Compliance', 'Geopolitical', 'Cyber'];

  const getDimValue = (supplier: Supplier, dim: string) => {
    switch (dim) {
      case 'Financial': return supplier.riskProfile.financial.score;
      case 'Operational': return supplier.riskProfile.operational.score;
      case 'Reputational': return supplier.riskProfile.reputational.score;
      case 'Compliance': return supplier.riskProfile.compliance.score;
      case 'Geopolitical': return supplier.riskProfile.geopolitical.score;
      case 'Cyber': return supplier.riskProfile.cyber.score;
      default: return 0;
    }
  };

  const sortedSuppliers = [...suppliers].sort((a, b) => b.riskProfile.overall - a.riskProfile.overall);

  const getCellColor = (score: number, isDimSelected: boolean) => {
    if (selectedDimension && !isDimSelected) return 'var(--color-bg)';
    
    if (score > 0.8) return 'var(--color-critical)';
    if (score > 0.6) return 'var(--color-danger)';
    if (score > 0.4) return 'var(--color-warning)';
    return 'var(--color-success)';
  };

  return (
    <div className="heatmap-container">
      <table className="heatmap-table">
        <thead>
          <tr>
            <th className="hm-th hm-supplier">Supplier</th>
            {dimensions.map(dim => (
              <th 
                key={dim} 
                className={`hm-th hm-dim ${selectedDimension === dim ? 'selected' : ''}`}
              >
                {dim.substring(0, 3).toUpperCase()}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sortedSuppliers.map(sup => (
            <tr key={sup.id} className="hm-tr">
              <td 
                className="hm-td hm-name" 
                onClick={() => navigate(`/suppliers/${sup.id}`)}
              >
                {sup.name}
              </td>
              {dimensions.map(dim => {
                const score = getDimValue(sup, dim);
                const isSelected = selectedDimension === null || selectedDimension === dim;
                return (
                  <td 
                    key={dim} 
                    className="hm-td hm-cell-wrap"
                    onClick={() => navigate(`/suppliers/${sup.id}`)}
                    title={`${sup.name} - ${dim}: ${Math.round(score * 100)}%`}
                  >
                    <div 
                      className={`hm-cell ${isSelected ? '' : 'dimmed'}`} 
                      style={{ backgroundColor: getCellColor(score, isSelected) }}
                    >
                      {isSelected && score > 0.6 && <span className="hm-cell-val">{Math.round(score * 100)}</span>}
                    </div>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};
