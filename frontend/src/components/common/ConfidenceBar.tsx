import React from 'react';

interface ConfidenceBarProps {
  score: number; // 0 to 1
  label?: string;
  dataQuality?: 'sufficient' | 'limited' | 'insufficient';
}

export const ConfidenceBar: React.FC<ConfidenceBarProps> = ({ score, label, dataQuality }) => {
  const percentage = Math.round(score * 100);
  const isInsufficient = dataQuality === 'insufficient';
  const isLimited = dataQuality === 'limited';

  let color = 'var(--color-success)';
  if (isInsufficient) color = 'var(--color-text-tertiary, #9ca3af)';
  else if (score < 0.5) color = 'var(--color-danger)';
  else if (score < 0.8) color = 'var(--color-warning)';

  const displayLabel = isInsufficient ? 'Insufficient Data' : isLimited ? 'Limited Data' : label;
  const displayValue = isInsufficient ? '--' : `${percentage}%`;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', width: '100%' }}>
      {(label || displayLabel) && <div style={{ fontSize: '0.75rem', color: isInsufficient ? 'var(--color-warning)' : 'var(--color-text-secondary)', display: 'flex', justifyContent: 'space-between', fontWeight: isInsufficient ? 600 : 400 }}>
        <span>{displayLabel || label}</span>
        <span>{displayValue}</span>
      </div>}
      <div style={{ height: '6px', backgroundColor: 'var(--color-border)', borderRadius: '3px', overflow: 'hidden' }}>
        {isInsufficient ? (
          <div style={{ width: '100%', height: '100%', background: 'repeating-linear-gradient(90deg, var(--color-border) 0px, var(--color-border) 4px, transparent 4px, transparent 8px)', opacity: 0.6 }} />
        ) : (
          <div style={{ width: `${percentage}%`, height: '100%', backgroundColor: color, transition: 'width 0.5s ease-in-out' }} />
        )}
      </div>
    </div>
  );
};
