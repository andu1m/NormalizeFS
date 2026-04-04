import React, { useState } from 'react';
import { mockSuppliers } from '../data/suppliers';
import { RiskHeatmap } from '../components/risk/RiskHeatmap';
import { DimensionOverview } from '../components/risk/DimensionOverview';
import './RiskRadar.css';

export const RiskRadar: React.FC = () => {
  const [selectedDimension, setSelectedDimension] = useState<string | null>(null);

  const dimensions = ['Financial', 'Operational', 'Reputational', 'Compliance', 'Geopolitical', 'Cyber'];

  const handleDimClick = (dim: string) => {
    if (selectedDimension === dim) {
      setSelectedDimension(null); // toggle off
    } else {
      setSelectedDimension(dim);
    }
  };

  const highRiskCount = mockSuppliers.filter(s => s.riskProfile.overall > 0.6).length;

  return (
    <div className="risk-radar-container">
      <div className="rr-header">
        <p className="rr-subtitle">
          {highRiskCount} suppliers currently classified as High or Critical risk across the entire portfolio.
        </p>
      </div>

      <div className="rr-section">
        <div className="rr-heatmap-wrapper">
          <RiskHeatmap suppliers={mockSuppliers} selectedDimension={selectedDimension} />
        </div>
      </div>

      <div className="rr-section">
        <h3 className="section-title">Dimension Overview</h3>
        <p className="section-subtitle">Click a card to filter the heatmap</p>
        <div className="rr-dimensions-grid">
          {dimensions.map(dim => (
            <DimensionOverview 
              key={dim} 
              dimension={dim} 
              suppliers={mockSuppliers} 
              isSelected={selectedDimension === dim}
              onClick={() => handleDimClick(dim)}
            />
          ))}
        </div>
      </div>
    </div>
  );
};
