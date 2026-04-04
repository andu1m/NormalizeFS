import React from 'react';
import { SearchX } from 'lucide-react';

interface EmptyStateProps {
  title: string;
  description: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({ title, description }) => {
  return (
    <div style={{ 
      display: 'flex', 
      flexDirection: 'column', 
      alignItems: 'center', 
      justifyContent: 'center',
      padding: '48px 24px',
      textAlign: 'center',
      color: 'var(--color-text-tertiary)'
    }}>
      <SearchX size={48} style={{ marginBottom: '16px', opacity: 0.5 }} />
      <h3 style={{ margin: '0 0 8px 0', color: 'var(--color-text)', fontSize: '1.25rem' }}>{title}</h3>
      <p style={{ margin: 0, maxWidth: '400px', lineHeight: 1.5 }}>{description}</p>
    </div>
  );
};
