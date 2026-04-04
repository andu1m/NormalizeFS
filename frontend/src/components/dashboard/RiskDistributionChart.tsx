import React from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip as RechartsTooltip, ResponsiveContainer, Cell } from 'recharts';
import { useNavigate } from 'react-router-dom';
import { Supplier } from '../../types';


interface RiskDistributionChartProps {
  suppliers: Supplier[];
}

export const RiskDistributionChart: React.FC<RiskDistributionChartProps> = ({ suppliers }) => {
  const navigate = useNavigate();

  const distribution = {
    low: 0,
    medium: 0,
    high: 0,
    critical: 0
  };

  suppliers.forEach(s => {
    distribution[s.riskProfile.overallLabel]++;
  });

  const data = [
    { name: 'Low', value: distribution.low, color: 'var(--color-success)' },
    { name: 'Medium', value: distribution.medium, color: 'var(--color-warning)' },
    { name: 'High', value: distribution.high, color: 'var(--color-danger)' },
    { name: 'Critical', value: distribution.critical, color: 'var(--color-critical)' },
  ];

  const handleClick = (entry: any) => {
    navigate(`/suppliers?risk=${entry.name.toLowerCase()}`);
  };

  return (
    <div style={{ width: '100%', height: 250 }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          layout="vertical"
          data={data}
          margin={{ top: 20, right: 30, left: 20, bottom: 5 }}
        >
          <XAxis type="number" hide />
          <YAxis type="category" dataKey="name" axisLine={false} tickLine={false} width={80} style={{ fontWeight: 600, fill: 'var(--color-text-secondary)' }} />
          <RechartsTooltip 
            cursor={{fill: 'var(--color-border)', opacity: 0.4}} 
            contentStyle={{ backgroundColor: 'var(--color-card)', borderColor: 'var(--color-border)', borderRadius: '8px' }}
          />
          <Bar dataKey="value" radius={[0, 4, 4, 0]} onClick={handleClick} style={{ cursor: 'pointer' }}>
            {data.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};
