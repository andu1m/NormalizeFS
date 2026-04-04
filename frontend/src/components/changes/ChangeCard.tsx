import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ChangeEvent } from '../../types';
import { getSupplierById } from '../../data/suppliers';
import { Badge } from '../common/Badge';
import './ChangeCard.css';

interface ChangeCardProps {
  change: ChangeEvent;
}

export const ChangeCard: React.FC<ChangeCardProps> = ({ change }) => {
  const navigate = useNavigate();
  const supplier = getSupplierById(change.supplierId);

  return (
    <div className="cc-card">
      <div className="cc-header">
        <span className="cc-supplier" onClick={() => navigate(`/suppliers/${change.supplierId}`)}>
          {supplier ? supplier.name : 'Unknown Supplier'}
        </span>
        <span className="cc-date">{new Date(change.detectedAt).toLocaleDateString()}</span>
      </div>

      <div className="cc-meta">
        <Badge label={change.dimension} variant="neutral" />
        <Badge label={change.severity} variant={change.severity === 'critical' ? 'critical' : change.severity === 'high' ? 'danger' : change.severity === 'medium' ? 'warning' : 'success'} />
      </div>

      <div className="cc-diff-box">
        {change.type === 'changed' && change.before && (
          <>
            <span className="cc-before">{change.before}</span>
            <span className="cc-arrow">&rarr;</span>
            <span className="cc-after">{change.after}</span>
          </>
        )}
        {change.type !== 'changed' && (
          <span className="cc-after">{change.after}</span>
        )}
      </div>

      <p className="cc-explanation">{change.explanation}</p>
    </div>
  );
};
