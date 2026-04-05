import React from 'react';
import {
  DollarSign, RefreshCcw, Activity, ShieldCheck, Globe, Fingerprint
} from 'lucide-react';
import { Supplier, RiskDimension } from '../../types';
import { TrendArrow } from '../common/TrendArrow';
import { ConfidenceBar } from '../common/ConfidenceBar';
import { COMPARE_PALETTE } from './CompareRadarChart';
import './compare.css';

const DIMENSIONS: {
  key: 'financial' | 'operational' | 'reputational' | 'compliance' | 'geopolitical' | 'cyber';
  label: string;
  icon: React.ReactNode;
}[] = [
  { key: 'financial', label: 'Financial', icon: <DollarSign size={16} /> },
  { key: 'operational', label: 'Operational', icon: <RefreshCcw size={16} /> },
  { key: 'reputational', label: 'Reputational', icon: <Activity size={16} /> },
  { key: 'compliance', label: 'Compliance', icon: <ShieldCheck size={16} /> },
  { key: 'geopolitical', label: 'Geopolitical', icon: <Globe size={16} /> },
  { key: 'cyber', label: 'Cyber', icon: <Fingerprint size={16} /> },
];

function getRiskColor(score: number): string {
  if (score > 0.8) return 'var(--color-critical)';
  if (score > 0.6) return 'var(--color-danger)';
  if (score > 0.4) return 'var(--color-warning)';
  return 'var(--color-success)';
}

interface CompareDimensionTableProps {
  suppliers: Supplier[];
}

export const CompareDimensionTable: React.FC<CompareDimensionTableProps> = ({ suppliers }) => {
  return (
    <div className="compare-dim-table-wrap">
      <table className="compare-dim-table">
        <thead>
          <tr>
            <th>Dimension</th>
            {suppliers.map((sup, i) => (
              <th key={sup.id}>
                <div className="compare-dim-col-header">
                  <span
                    className="compare-dim-col-swatch"
                    style={{ backgroundColor: COMPARE_PALETTE[i % COMPARE_PALETTE.length] }}
                  />
                  <span className="compare-dim-col-name">{sup.name}</span>
                </div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {DIMENSIONS.map(dim => {
            const scores = suppliers.map(s => s.riskProfile[dim.key].score);
            const min = Math.min(...scores);
            const max = Math.max(...scores);
            const delta = max - min;

            return (
              <tr key={dim.key}>
                <td>
                  <span className="compare-dim-icon">
                    {dim.icon}
                    {dim.label}
                  </span>
                </td>
                {suppliers.map((sup, i) => {
                  const d: RiskDimension = sup.riskProfile[dim.key];
                  const score = d.score;
                  const isBest = delta > 0.10 && score === min;
                  const isWorst = delta > 0.10 && score === max;

                  return (
                    <td
                      key={sup.id}
                      className={isBest ? 'compare-dim-best' : isWorst ? 'compare-dim-worst' : ''}
                    >
                      <div className="compare-dim-cell">
                        <div className="compare-dim-score-row">
                          <span
                            className="compare-dim-score"
                            style={{ color: getRiskColor(score) }}
                          >
                            {Math.round(score * 100)}
                          </span>
                          <TrendArrow trend={d.trend} size={14} />
                        </div>
                        <ConfidenceBar score={d.confidence} />
                        {d.topFactors && d.topFactors.length > 0 && (
                          <span className="compare-dim-factor" title={d.topFactors[0]}>
                            {d.topFactors[0]}
                          </span>
                        )}
                      </div>
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};
