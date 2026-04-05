import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronLeft, Scale } from 'lucide-react';
import { Supplier } from '../../types';
import { Badge } from '../common/Badge';
import { ConfidenceBar } from '../common/ConfidenceBar';
import './SupplierHeader.css';

interface SupplierHeaderProps {
  supplier: Supplier;
}

export const SupplierHeader: React.FC<SupplierHeaderProps> = ({ supplier }) => {
  const navigate = useNavigate();
  const { riskProfile } = supplier;

  // Let's assume an aggregate confidence based on financial/operational
  const aggregateConfidence = (riskProfile.financial.confidence + riskProfile.operational.confidence) / 2;

  let riskVariant: any = 'success';
  if (riskProfile.overallLabel === 'critical') riskVariant = 'critical';
  else if (riskProfile.overallLabel === 'high') riskVariant = 'danger';
  else if (riskProfile.overallLabel === 'medium') riskVariant = 'warning';

  return (
    <div className="supplier-header-container">
      <button className="back-btn" onClick={() => navigate(-1)}>
        <ChevronLeft size={20} />
        Back
      </button>

      <div className="sh-main">
        <div className="sh-info">
          <h2 className="sh-name">{supplier.name}</h2>
          <div className="sh-meta">
            <span className="sh-parent">Subsidiary of {supplier.parentName}</span>
            <span className="sh-location">{supplier.city}, {supplier.countryName}</span>
          </div>
        </div>

        <div className="sh-stats">
          <div className="sh-badge-wrapper">
            <span className="sh-label">Overall Risk:</span>
            <Badge label={riskProfile.overallLabel} variant={riskVariant} />
          </div>
          <div className="sh-confidence">
            <ConfidenceBar score={aggregateConfidence} label="Data Confidence" />
          </div>
          <button
            className="sh-compare-btn"
            onClick={() => navigate(`/compare?ids=${supplier.id}`)}
          >
            <Scale size={15} />
            Compare with...
          </button>
        </div>
      </div>
    </div>
  );
};
