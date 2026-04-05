import React from 'react';
import {
  Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  ResponsiveContainer, Legend
} from 'recharts';
import { Supplier } from '../../types';
import { Badge } from '../common/Badge';
import './compare.css';

export const COMPARE_PALETTE = [
  '#4A90D9', '#E67E22', '#2ECC71', '#E74C3C', '#9B59B6', '#1ABC9C',
];

const DIMENSIONS: { key: keyof Supplier['riskProfile']; label: string }[] = [
  { key: 'financial', label: 'Financial' },
  { key: 'operational', label: 'Operational' },
  { key: 'reputational', label: 'Reputational' },
  { key: 'compliance', label: 'Compliance' },
  { key: 'geopolitical', label: 'Geo-Political' },
  { key: 'cyber', label: 'Cyber' },
];

function getRiskVariant(label: string): 'success' | 'warning' | 'danger' | 'critical' {
  switch (label) {
    case 'critical': return 'critical';
    case 'high': return 'danger';
    case 'medium': return 'warning';
    default: return 'success';
  }
}

interface CompareRadarChartProps {
  suppliers: Supplier[];
}

export const CompareRadarChart: React.FC<CompareRadarChartProps> = ({ suppliers }) => {
  if (suppliers.length === 0) return null;

  const data = DIMENSIONS.map(dim => {
    const entry: Record<string, string | number> = { subject: dim.label };
    suppliers.forEach((s, i) => {
      const dimension = s.riskProfile[dim.key];
      if (typeof dimension === 'object' && 'score' in dimension) {
        entry[`sup${i}`] = Math.round(dimension.score * 100);
      }
    });
    return entry;
  });

  const fillOpacity = Math.max(0.08, 0.30 - suppliers.length * 0.05);

  const CustomLegend = () => (
    <div className="compare-radar-legend">
      {suppliers.map((sup, i) => (
        <div key={sup.id} className="compare-radar-legend-item">
          <span
            className="compare-radar-legend-swatch"
            style={{ backgroundColor: COMPARE_PALETTE[i % COMPARE_PALETTE.length] }}
          />
          <span className="compare-radar-legend-name">{sup.name}</span>
          <Badge
            label={sup.riskProfile.overallLabel}
            variant={getRiskVariant(sup.riskProfile.overallLabel)}
          />
        </div>
      ))}
    </div>
  );

  return (
    <div className="compare-radar-wrapper">
      <ResponsiveContainer width="100%" height={400}>
        <RadarChart cx="50%" cy="50%" outerRadius="70%" data={data}>
          <PolarGrid stroke="var(--color-border)" />
          {/* @ts-ignore - Recharts mismatch with React 18+ typings */}
          <PolarAngleAxis
            dataKey="subject"
            tick={{ fill: 'var(--color-text-secondary)', fontSize: 12, fontWeight: 500 }}
          />
          {/* @ts-ignore - Recharts mismatch with React 18+ typings */}
          <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} axisLine={false} />
          {suppliers.map((sup, i) => (
            <Radar
              key={sup.id}
              name={sup.name}
              dataKey={`sup${i}`}
              stroke={COMPARE_PALETTE[i % COMPARE_PALETTE.length]}
              fill={COMPARE_PALETTE[i % COMPARE_PALETTE.length]}
              fillOpacity={fillOpacity}
              strokeWidth={2}
              dot={{ r: 3, fill: COMPARE_PALETTE[i % COMPARE_PALETTE.length] }}
            />
          ))}
          <Legend content={<CustomLegend />} />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
};
