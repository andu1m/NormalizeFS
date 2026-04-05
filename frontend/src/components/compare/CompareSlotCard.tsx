import React from 'react';
import { X, Plus, Loader, AlertCircle } from 'lucide-react';
import { Supplier } from '../../types';
import { Badge } from '../common/Badge';
import { COMPARE_PALETTE } from './CompareRadarChart';
import './compare.css';

function getRiskVariant(label: string): 'success' | 'warning' | 'danger' | 'critical' {
  switch (label) {
    case 'critical': return 'critical';
    case 'high': return 'danger';
    case 'medium': return 'warning';
    default: return 'success';
  }
}

interface CompareSlotCardProps {
  supplier?: Supplier | null;
  loading?: boolean;
  error?: string | null;
  slotIndex: number;
  onRemove?: () => void;
  onClickEmpty?: () => void;
}

export const CompareSlotCard: React.FC<CompareSlotCardProps> = ({
  supplier, loading, error, slotIndex, onRemove, onClickEmpty,
}) => {
  if (loading) {
    return (
      <div className="compare-slot compare-slot--loading">
        <Loader size={16} className="spin" />
        <span>Analyzing...</span>
      </div>
    );
  }

  if (error && !supplier) {
    return (
      <div className="compare-slot" style={{ borderColor: 'var(--color-danger)' }}>
        <AlertCircle size={16} style={{ color: 'var(--color-danger)', flexShrink: 0 }} />
        <div className="compare-slot-info">
          <div className="compare-slot-name" style={{ color: 'var(--color-danger)' }}>Error</div>
          <div className="compare-slot-detail">{error}</div>
        </div>
        {onRemove && (
          <button className="compare-slot-remove" onClick={onRemove} title="Remove">
            <X size={14} />
          </button>
        )}
      </div>
    );
  }

  if (!supplier) {
    return (
      <div className="compare-slot compare-slot--empty" onClick={onClickEmpty}>
        <Plus size={18} />
        <span>Add Supplier</span>
      </div>
    );
  }

  const paletteColor = COMPARE_PALETTE[slotIndex % COMPARE_PALETTE.length];

  return (
    <div className="compare-slot">
      <div className="compare-slot-color" style={{ backgroundColor: paletteColor }} />
      <div className="compare-slot-info">
        <div className="compare-slot-name">{supplier.name}</div>
        <div className="compare-slot-detail">
          {supplier.countryName || supplier.country}
          {' '}
          <Badge
            label={supplier.riskProfile.overallLabel}
            variant={getRiskVariant(supplier.riskProfile.overallLabel)}
          />
        </div>
      </div>
      {onRemove && (
        <button className="compare-slot-remove" onClick={onRemove} title="Remove">
          <X size={14} />
        </button>
      )}
    </div>
  );
};
