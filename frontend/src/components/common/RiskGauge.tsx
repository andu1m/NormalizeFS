import React from 'react';
import { PieChart, Pie, Cell } from 'recharts';

interface RiskGaugeProps {
  score: number; // 0 to 1
  size?: number;
}

export const RiskGauge: React.FC<RiskGaugeProps> = ({ score, size = 120 }) => {
  const value = score * 100;
  const remainder = 100 - value;
  
  let color = 'var(--color-success)';
  if (score >= 0.8) color = 'var(--color-critical)';
  else if (score >= 0.6) color = 'var(--color-danger)';
  else if (score >= 0.4) color = 'var(--color-warning)';

  const data = [
    { name: 'Risk', value: value, color },
    { name: 'Safe', value: remainder, color: 'var(--color-border)' }
  ];

  return (
    <div style={{ position: 'relative', width: size, height: size }}>
      <PieChart width={size} height={size}>
        <Pie
          data={data}
          cx="50%"
          cy="50%"
          innerRadius={size * 0.35}
          outerRadius={size * 0.45}
          startAngle={225}
          endAngle={-45}
          dataKey="value"
          stroke="none"
          cornerRadius={size * 0.05}
        >
          {data.map((entry, index) => (
            <Cell key={`cell-${index}`} fill={entry.color} />
          ))}
        </Pie>
      </PieChart>
      <div style={{ 
        position: 'absolute', 
        top: 0, left: 0, right: 0, bottom: 0, 
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        flexDirection: 'column'
      }}>
        <span style={{ fontSize: `${size * 0.25}px`, fontWeight: 700, color: 'var(--color-text)', lineHeight: 1 }}>
          {Math.round(value)}
        </span>
      </div>
    </div>
  );
};
