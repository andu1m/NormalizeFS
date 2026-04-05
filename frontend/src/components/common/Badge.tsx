import React from 'react';
import './Badge.css';

interface BadgeProps {
  label: string;
  variant: 'success' | 'warning' | 'danger' | 'critical' | 'neutral' | 'primary' | 'insufficient';
}

export const Badge: React.FC<BadgeProps> = ({ label, variant }) => {
  return (
    <span className={`badge-pill badge-${variant}`}>
      {label}
    </span>
  );
};
