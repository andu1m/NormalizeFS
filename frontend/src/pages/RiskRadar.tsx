import React, { useState, useEffect } from 'react';
import { fetchSuppliers } from '../data/api';
import { RiskHeatmap } from '../components/risk/RiskHeatmap';
import { DimensionOverview } from '../components/risk/DimensionOverview';
import { Supplier } from '../types';
import { Loader } from 'lucide-react';
import './RiskRadar.css';

export const RiskRadar: React.FC = () => {
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedDimension, setSelectedDimension] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    fetchSuppliers().then(data => {
      if (!mounted) return;
      setSuppliers(data);
      setLoading(false);
    }).catch(err => {
      if (!mounted) return;
      console.error('Error fetching suppliers:', err);
      setLoading(false);
    });
    return () => { mounted = false; };
  }, []);

  if (loading) {
    return (
      <div style={{ padding: '40px', textAlign: 'center', color: 'var(--color-text-secondary)', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}>
        <Loader className="spin" size={24} />
        <span>Loading risk data...</span>
      </div>
    );
  }

  const dimensions = ['Financial', 'Operational', 'Reputational', 'Compliance', 'Geopolitical', 'Cyber'];

  const handleDimClick = (dim: string) => {
    if (selectedDimension === dim) {
      setSelectedDimension(null); // toggle off
    } else {
      setSelectedDimension(dim);
    }
  };

  const highRiskCount = suppliers.filter(s => s.riskProfile.overall > 0.6).length;

  return (
    <div className="risk-radar-container">
      <div className="rr-header">
        <p className="rr-subtitle">
          {highRiskCount} suppliers currently classified as High or Critical risk across the entire portfolio.
        </p>
      </div>

      <div className="rr-section">
        <div className="rr-heatmap-wrapper">
          <RiskHeatmap suppliers={suppliers} selectedDimension={selectedDimension} />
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
              suppliers={suppliers} 
              isSelected={selectedDimension === dim}
              onClick={() => handleDimClick(dim)}
            />
          ))}
        </div>
      </div>
    </div>
  );
};
