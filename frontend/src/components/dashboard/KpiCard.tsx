import React, { ReactNode } from 'react';
import { TrendArrow } from '../common/TrendArrow';
import { Sparkline } from '../common/Sparkline';
import './KpiCard.css';

interface KpiCardProps {
  title: string;
  value: string | number;
  icon: ReactNode;
  deltaLabel?: string;
  trend?: 'improving' | 'stable' | 'worsening';
  sparklineData?: number[];
  sparklineColor?: string;
}

export const KpiCard: React.FC<KpiCardProps> = ({
  title, value, icon, deltaLabel, trend, sparklineData, sparklineColor
}) => {
  return (
    <div className="kpi-card">
      <div className="kpi-header">
        <span className="kpi-title">{title}</span>
        <div className="kpi-icon">{icon}</div>
      </div>
      <div className="kpi-body">
        <div className="kpi-value-group">
          <h2 className="kpi-value">{value}</h2>
          {deltaLabel && (
            <div className="kpi-delta">
              {trend && <TrendArrow trend={trend} />}
              <span className={`delta-label trend-${trend || 'stable'}`}>{deltaLabel}</span>
            </div>
          )}
        </div>
        {sparklineData && (
          <div className="kpi-sparkline">
            <Sparkline data={sparklineData} color={sparklineColor} width={80} height={32} />
          </div>
        )}
      </div>
    </div>
  );
};
