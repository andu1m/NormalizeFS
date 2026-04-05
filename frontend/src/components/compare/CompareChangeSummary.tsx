import React from 'react';
import { Supplier } from '../../types';
import { Badge } from '../common/Badge';
import { COMPARE_PALETTE } from './CompareRadarChart';
import './compare.css';

function getSeverityVariant(severity: string): 'success' | 'warning' | 'danger' | 'critical' {
  switch (severity) {
    case 'critical': return 'critical';
    case 'high': return 'danger';
    case 'medium': return 'warning';
    default: return 'success';
  }
}

interface CompareChangeSummaryProps {
  suppliers: Supplier[];
}

export const CompareChangeSummary: React.FC<CompareChangeSummaryProps> = ({ suppliers }) => {
  const cols = suppliers.length <= 3 ? `repeat(${suppliers.length}, 1fr)` : `repeat(${suppliers.length}, minmax(200px, 1fr))`;

  return (
    <div className="compare-change-grid" style={{ gridTemplateColumns: cols }}>
      {suppliers.map((sup, i) => {
        const changes = sup.changes || [];
        const byType = {
          new: changes.filter(c => c.type === 'new').length,
          changed: changes.filter(c => c.type === 'changed').length,
          resolved: changes.filter(c => c.type === 'resolved').length,
        };

        // Find the most severe recent change
        const severityOrder = ['critical', 'high', 'medium', 'low'];
        const sorted = [...changes].sort((a, b) =>
          severityOrder.indexOf(a.severity) - severityOrder.indexOf(b.severity)
        );
        const mostSevere = sorted[0];

        return (
          <div key={sup.id} className="compare-change-col">
            <div className="compare-change-header">
              <span
                className="compare-metadata-color-dot"
                style={{ backgroundColor: COMPARE_PALETTE[i % COMPARE_PALETTE.length] }}
              />
              {sup.name}
            </div>

            {changes.length === 0 ? (
              <span style={{ fontSize: '13px', color: 'var(--color-text-tertiary)' }}>
                No changes detected
              </span>
            ) : (
              <>
                <div className="compare-change-type-row">
                  {byType.new > 0 && (
                    <div className="compare-change-type">
                      <span className="compare-change-type-count">{byType.new}</span>
                      <span className="compare-change-type-label">New</span>
                    </div>
                  )}
                  {byType.changed > 0 && (
                    <div className="compare-change-type">
                      <span className="compare-change-type-count">{byType.changed}</span>
                      <span className="compare-change-type-label">Changed</span>
                    </div>
                  )}
                  {byType.resolved > 0 && (
                    <div className="compare-change-type">
                      <span className="compare-change-type-count">{byType.resolved}</span>
                      <span className="compare-change-type-label">Resolved</span>
                    </div>
                  )}
                </div>

                {mostSevere && (
                  <div className="compare-change-latest">
                    <Badge label={mostSevere.severity} variant={getSeverityVariant(mostSevere.severity)} />
                    {' '}
                    <strong>{mostSevere.dimension}</strong>
                    {' — '}
                    {mostSevere.explanation}
                  </div>
                )}
              </>
            )}
          </div>
        );
      })}
    </div>
  );
};
