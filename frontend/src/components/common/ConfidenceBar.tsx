import React from 'react';

interface ConfidenceBarProps {
  score: number; // 0 to 1
  label?: string;
}

export const ConfidenceBar: React.FC<ConfidenceBarProps> = ({ score, label }) => {
  const percentage = Math.round(score * 100);
  
  let color = 'var(--color-success)';
  if (score < 0.5) color = 'var(--color-danger)';
  else if (score < 0.8) color = 'var(--color-warning)';

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', width: '100%' }}>
      {label && <div style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)', display: 'flex', justifyContent: 'space-between' }}>
        <span>{label}</span>
        <span>{percentage}%</span>
      </div>}
      <div style={{ height: '6px', backgroundColor: 'var(--color-border)', borderRadius: '3px', overflow: 'hidden' }}>
        <div style={{ width: `${percentage}%`, height: '100%', backgroundColor: color, transition: 'width 0.5s ease-in-out' }} />
      </div>
    </div>
  );
};
