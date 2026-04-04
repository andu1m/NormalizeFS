import React from 'react';

interface FilterChipsProps {
  options: string[];
  selected: string[];
  onChange: (selected: string[]) => void;
}

export const FilterChips: React.FC<FilterChipsProps> = ({ options, selected, onChange }) => {
  const toggleSelection = (option: string) => {
    if (selected.includes(option)) {
      onChange(selected.filter(o => o !== option));
    } else {
      onChange([...selected, option]);
    }
  };

  return (
    <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
      {options.map(option => {
        const isSelected = selected.includes(option);
        return (
          <button
            key={option}
            onClick={() => toggleSelection(option)}
            style={{
              padding: '6px 12px',
              borderRadius: '16px',
              border: `1px solid ${isSelected ? 'var(--color-primary)' : 'var(--color-border)'}`,
              backgroundColor: isSelected ? 'var(--color-primary-light)' : 'var(--color-bg)',
              color: isSelected ? 'var(--color-primary)' : 'var(--color-text-secondary)',
              fontSize: '0.85rem',
              fontWeight: 500,
              cursor: 'pointer',
              transition: 'all 0.2s ease'
            }}
          >
            {option}
          </button>
        );
      })}
    </div>
  );
};
