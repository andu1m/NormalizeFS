import React from 'react';
import { Supplier } from '../../types';
import { Badge } from '../common/Badge';
import { COMPARE_PALETTE } from './CompareRadarChart';
import './compare.css';

interface CompareSignalSummaryProps {
  suppliers: Supplier[];
}

export const CompareSignalSummary: React.FC<CompareSignalSummaryProps> = ({ suppliers }) => {
  const cols = suppliers.length <= 3 ? `repeat(${suppliers.length}, 1fr)` : `repeat(${suppliers.length}, minmax(200px, 1fr))`;

  return (
    <div className="compare-signal-grid" style={{ gridTemplateColumns: cols }}>
      {suppliers.map((sup, i) => {
        const signals = sup.signals || [];
        const bySeverity = {
          critical: signals.filter(s => s.severity === 'critical').length,
          high: signals.filter(s => s.severity === 'high').length,
          medium: signals.filter(s => s.severity === 'medium').length,
          low: signals.filter(s => s.severity === 'low').length,
        };

        return (
          <div key={sup.id} className="compare-signal-col">
            <div className="compare-signal-header">
              <span
                className="compare-metadata-color-dot"
                style={{ backgroundColor: COMPARE_PALETTE[i % COMPARE_PALETTE.length] }}
              />
              {sup.name}
            </div>

            <div className="compare-signal-stat">
              <span style={{ color: 'var(--color-text-secondary)' }}>Total Signals</span>
              <span className="compare-signal-count">{signals.length}</span>
            </div>

            <div className="compare-signal-severity-row">
              {bySeverity.critical > 0 && <Badge label={`${bySeverity.critical} Critical`} variant="critical" />}
              {bySeverity.high > 0 && <Badge label={`${bySeverity.high} High`} variant="danger" />}
              {bySeverity.medium > 0 && <Badge label={`${bySeverity.medium} Medium`} variant="warning" />}
              {bySeverity.low > 0 && <Badge label={`${bySeverity.low} Low`} variant="success" />}
              {signals.length === 0 && (
                <span style={{ fontSize: '13px', color: 'var(--color-text-tertiary)' }}>No signals detected</span>
              )}
            </div>

            {signals.length > 0 && (
              <div className="compare-signal-stat">
                <span style={{ color: 'var(--color-text-secondary)', fontSize: '12px' }}>Most recent</span>
                <span style={{ fontSize: '12px', color: 'var(--color-text-tertiary)' }}>
                  {new Date(signals.sort((a, b) =>
                    new Date(b.date).getTime() - new Date(a.date).getTime()
                  )[0].date).toLocaleDateString()}
                </span>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};
