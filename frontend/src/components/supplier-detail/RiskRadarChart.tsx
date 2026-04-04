import React from 'react';
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer } from 'recharts';
import { RiskProfile } from '../../types';

interface RiskRadarChartProps {
  riskProfile: RiskProfile;
}

export const RiskRadarChart: React.FC<RiskRadarChartProps> = ({ riskProfile }) => {
  const data = [
    { subject: 'Financial', A: riskProfile.financial.score * 100, fullMark: 100 },
    { subject: 'Operational', A: riskProfile.operational.score * 100, fullMark: 100 },
    { subject: 'Reputational', A: riskProfile.reputational.score * 100, fullMark: 100 },
    { subject: 'Compliance', A: riskProfile.compliance.score * 100, fullMark: 100 },
    { subject: 'Geo-Political', A: riskProfile.geopolitical.score * 100, fullMark: 100 },
    { subject: 'Cyber', A: riskProfile.cyber.score * 100, fullMark: 100 }
  ];

  let color = 'var(--color-primary)';
  if (riskProfile.overallLabel === 'critical') color = 'var(--color-critical)';
  else if (riskProfile.overallLabel === 'high') color = 'var(--color-danger)';
  else if (riskProfile.overallLabel === 'medium') color = 'var(--color-warning)';

  return (
    <div style={{ width: '100%', height: 320 }}>
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart cx="50%" cy="50%" outerRadius="70%" data={data}>
          <PolarGrid stroke="var(--color-border)" />
          {/* @ts-ignore - Recharts mismatch with React 18+ typings */}
          <PolarAngleAxis dataKey="subject" tick={{ fill: 'var(--color-text-secondary)', fontSize: 12, fontWeight: 500 }} />
          {/* @ts-ignore - Recharts mismatch with React 18+ typings */}
          <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} axisLine={false} />
          <Radar name="Risk" dataKey="A" stroke={color} fill={color} fillOpacity={0.3} strokeWidth={2} />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
};
