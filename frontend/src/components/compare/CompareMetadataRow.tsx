import React from 'react';
import { Supplier } from '../../types';
import { Badge } from '../common/Badge';
import { ConfidenceBar } from '../common/ConfidenceBar';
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

function getRiskColor(label: string): string {
  switch (label) {
    case 'critical': return 'var(--color-critical)';
    case 'high': return 'var(--color-danger)';
    case 'medium': return 'var(--color-warning)';
    default: return 'var(--color-success)';
  }
}

function formatCategory(cat?: string): string {
  if (!cat) return 'Other';
  return cat.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
}

interface CompareMetadataRowProps {
  suppliers: Supplier[];
}

export const CompareMetadataRow: React.FC<CompareMetadataRowProps> = ({ suppliers }) => {
  const cols = suppliers.length <= 3 ? `repeat(${suppliers.length}, 1fr)` : `repeat(${suppliers.length}, minmax(200px, 1fr))`;

  return (
    <div className="compare-metadata-grid" style={{ gridTemplateColumns: cols }}>
      {suppliers.map((sup, i) => (
        <div key={sup.id} className="compare-metadata-col">
          <div className="compare-metadata-header">
            <span
              className="compare-metadata-color-dot"
              style={{ backgroundColor: COMPARE_PALETTE[i % COMPARE_PALETTE.length] }}
            />
            <span className="compare-metadata-name">{sup.name}</span>
          </div>

          <div className="compare-metadata-row">
            <span className="compare-metadata-label">Overall Risk</span>
            <span className="compare-metadata-value">
              <span
                className="compare-metadata-score"
                style={{ color: getRiskColor(sup.riskProfile.overallLabel) }}
              >
                {Math.round(sup.riskProfile.overall * 100)}
              </span>
              <span style={{ fontSize: '12px', color: 'var(--color-text-tertiary)', marginLeft: '2px' }}>/100</span>
            </span>
          </div>

          <div className="compare-metadata-row">
            <span className="compare-metadata-label">Risk Level</span>
            <Badge label={sup.riskProfile.overallLabel} variant={getRiskVariant(sup.riskProfile.overallLabel)} />
          </div>

          <div className="compare-metadata-row">
            <span className="compare-metadata-label">Country</span>
            <span className="compare-metadata-value">{sup.countryName || sup.country}</span>
          </div>

          <div className="compare-metadata-row">
            <span className="compare-metadata-label">Category</span>
            <span className="compare-metadata-value">{formatCategory(sup.category)}</span>
          </div>

          <div className="compare-metadata-row">
            <span className="compare-metadata-label">Parent</span>
            <span className="compare-metadata-value">{sup.parentName || '—'}</span>
          </div>

          <div style={{ marginTop: '4px' }}>
            <ConfidenceBar score={sup.riskProfile.overallConfidence} label="Data Confidence" />
          </div>
        </div>
      ))}
    </div>
  );
};
